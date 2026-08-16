"""installer 模块测试：launcher 可执行位、按 manifest 卸载。"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from installer import install


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.bin_dir = self.dir / "bin"
        self.bin_dir.mkdir()
        for name, value in (
            ("CONFIG_DIR", self.dir),
            ("MANIFEST_PATH", self.dir / "install-manifest.json"),
        ):
            patcher = mock.patch.object(install, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    @unittest.skipIf(sys.platform == "win32", "POSIX only")
    def test_launcher_is_executable(self):
        generated = install._install_launcher(self.bin_dir)
        self.assertTrue(generated)
        for path in generated:
            self.assertTrue(os.access(path, os.X_OK), f"启动器缺可执行位: {path}")

    @unittest.skipIf(sys.platform == "win32", "POSIX only")
    def test_uninstall_removes_recorded_launcher_not_recomputed_dir(self):
        """卸载必须按 manifest 记录的路径删，而不是重新猜测 bin 目录。

        模拟场景：安装后 PATH/python 环境变化，_pick_bin_dir 会选出另一个目录
        （other_dir）。若卸载重猜目录，会删掉 other_dir 里的无关文件、漏删真正
        安装的 launcher。"""
        other_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(other_tmp.cleanup)
        other_dir = Path(other_tmp.name)
        decoy = other_dir / "wiki-ingest"
        decoy.write_text("#!/bin/sh\n", encoding="utf-8")

        install._install_launcher(self.bin_dir)
        install._save_manifest([str(self.bin_dir / "wiki-ingest")])

        with mock.patch.object(install, "_pick_bin_dir", return_value=other_dir), \
             mock.patch.object(install, "ADAPTERS", {}):
            rc = install.cmd_uninstall(None)

        self.assertEqual(rc, 0)
        self.assertFalse((self.bin_dir / "wiki-ingest").exists())  # 真正的 launcher 已删
        self.assertTrue(decoy.exists())  # 重猜目录里的无关文件未被误删
        self.assertEqual(install._manifest(), [])  # manifest 已清空

    @unittest.skipIf(sys.platform == "win32", "POSIX only")
    def test_launcher_points_to_lib_not_repo_root(self):
        """launcher 指向 ~/.wiki-ingest/lib，与源仓库位置解耦。"""
        install._install_launcher(self.bin_dir)
        content = (self.bin_dir / "wiki-ingest").read_text(encoding="utf-8")
        self.assertIn(".wiki-ingest/lib", content)
        self.assertNotIn(str(install.ROOT), content)

    def test_install_lib_copies_code_and_templates(self):
        entries = install._install_lib()
        self.assertEqual(entries, [str(self.dir / "lib")])
        self.assertTrue((self.dir / "lib" / "wiki_ingest" / "cli.py").exists())
        self.assertTrue((self.dir / "lib" / "templates" / "CLAUDE.md").exists())

    def test_uninstall_removes_lib_dir(self):
        install._install_lib()
        install._save_manifest([str(self.dir / "lib")])
        with mock.patch.object(install, "ADAPTERS", {}):
            rc = install.cmd_uninstall(None)
        self.assertEqual(rc, 0)
        self.assertFalse((self.dir / "lib").exists())
        self.assertEqual(install._manifest(), [])

    def test_adapter_overwrite_backed_up_and_restored(self):
        """覆盖用户已有同名文件前先备份，卸载时自动还原。"""
        src = self.dir / "src" / "agents"
        src.mkdir(parents=True)
        (src / "demo.md").write_text("new-version", encoding="utf-8")
        dst = self.dir / "tool" / "agents"
        dst.mkdir(parents=True)
        target = dst / "demo.md"
        target.write_text("user-original", encoding="utf-8")
        fake_adapters = {"tool": {"src": self.dir / "src", "dst": self.dir / "tool",
                                  "map": {"agents": "agents"}}}
        with mock.patch.object(install, "ADAPTERS", fake_adapters):
            install._install_adapters(set())
            self.assertEqual(target.read_text(encoding="utf-8"), "new-version")
            bak = target.with_name("demo.md.pre-wiki-ingest.bak")
            self.assertEqual(bak.read_text(encoding="utf-8"), "user-original")
            install._uninstall_adapters([str(target)])
        self.assertEqual(target.read_text(encoding="utf-8"), "user-original")
        self.assertFalse(bak.exists())


if __name__ == "__main__":
    unittest.main()
