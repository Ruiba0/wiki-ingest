"""config 模块测试：目标注册表的增删查重。"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from wiki_ingest import config


class ConfigTests(unittest.TestCase):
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

    def test_add_list_remove_roundtrip(self):
        entry = config.add_target("学习", "/tmp/vault-learn", theme="FastAPI")
        self.assertEqual(entry["vault"], "/tmp/vault-learn")
        self.assertEqual(entry["theme"], "FastAPI")
        self.assertIn("学习", config.list_targets())
        config.remove_target("学习")
        self.assertNotIn("学习", config.list_targets())

    def test_duplicate_add_raises(self):
        config.add_target("学习", "/tmp/vault-a")
        with self.assertRaises(config.ConfigError):
            config.add_target("学习", "/tmp/vault-b")

    def test_remove_missing_raises(self):
        with self.assertRaises(config.ConfigError):
            config.remove_target("不存在")

    def test_theme_fields_omitted_when_empty(self):
        entry = config.add_target("works", "/tmp/vault-works")
        self.assertNotIn("theme", entry)
        self.assertNotIn("topic_scope", entry)


if __name__ == "__main__":
    unittest.main()
