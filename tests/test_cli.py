"""cli 模块测试：targets add 的重名处理（不允许孤儿 vault）。"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from wiki_ingest import cli, config


def make_args(**kw):
    base = dict(name="学习", vault="", create=False,
                theme=None, topic_scope=None, raw_forms=None)
    base.update(kw)
    return SimpleNamespace(**base)


class TargetsAddTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name, value in (
            ("CONFIG_DIR", self.dir),
            ("CONFIG_PATH", self.dir / "config.json"),
        ):
            patcher = mock.patch.object(config, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _run(self, args):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            rc = cli.cmd_targets_add(args)
        return rc, stderr.getvalue()

    def test_add_with_create_scaffolds_vault(self):
        vault = self.dir / "vault-learn"
        rc, _ = self._run(make_args(vault=str(vault), create=True, theme="测试主题"))
        self.assertEqual(rc, 0)
        self.assertTrue((vault / "CLAUDE.md").exists())
        self.assertIn("学习", config.list_targets())

    def test_duplicate_add_fails_without_scaffolding(self):
        """重名时应先报错返回 1，且不创建第二个 vault（无孤儿目录）。"""
        rc, _ = self._run(make_args(vault=str(self.dir / "vault-a"), create=True))
        self.assertEqual(rc, 0)

        orphan = self.dir / "vault-b"
        rc, err = self._run(make_args(vault=str(orphan), create=True))
        self.assertEqual(rc, 1)
        self.assertIn("已存在", err)
        self.assertFalse(orphan.exists())
        # 原登记不受影响
        self.assertEqual(config.list_targets()["学习"]["vault"], str(self.dir / "vault-a"))


if __name__ == "__main__":
    unittest.main()
