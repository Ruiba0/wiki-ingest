"""scaffold 模块测试：骨架结构、主题替换、拒绝覆盖。"""
import tempfile
import unittest
from pathlib import Path

from wiki_ingest import scaffold


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name) / "vault"

    def test_creates_structure_and_substitutes_theme(self):
        scaffold.scaffold_vault(
            self.vault,
            vault_name="学习",
            params={"theme": "FastAPI 后端工程知识", "topic_scope": "Web 框架", "raw_forms": None},
        )
        self.assertTrue((self.vault / "CLAUDE.md").exists())
        for sub in scaffold.WIKI_SUBDIRS:
            self.assertTrue((self.vault / "wiki" / sub).is_dir(), sub)
        for sub in scaffold.RAW_SUBDIRS:
            self.assertTrue((self.vault / "raw" / sub).is_dir(), sub)
        self.assertTrue((self.vault / ".claude" / "commands" / "ingest.md").exists())
        self.assertTrue((self.vault / ".obsidian" / "app.json").exists())
        schema = (self.vault / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("FastAPI 后端工程知识", schema)
        self.assertNotIn("{{wiki_theme}}", schema)
        self.assertNotIn("{{raw_forms}}", schema)  # 未提供时用缺省值替换，不留占位符

    def test_theme_falls_back_to_vault_name(self):
        scaffold.scaffold_vault(self.vault, vault_name="学习", params={})
        schema = (self.vault / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("学习", schema)

    def test_refuses_overwrite_existing_vault(self):
        scaffold.scaffold_vault(self.vault, vault_name="学习", params={})
        with self.assertRaises(FileExistsError):
            scaffold.scaffold_vault(self.vault, vault_name="学习", params={})

    def test_merge_keeps_claude_md_and_fills_missing(self):
        """merge 模式：保留用户改过的 CLAUDE.md，只补缺失的命令/文件。"""
        scaffold.scaffold_vault(self.vault, vault_name="学习", params={})
        claude_md = self.vault / "CLAUDE.md"
        claude_md.write_text("# 手工定制 schema", encoding="utf-8")
        (self.vault / ".claude" / "commands" / "ingest.md").unlink()

        scaffold.scaffold_vault(self.vault, vault_name="学习", params={}, merge=True)

        self.assertEqual(claude_md.read_text(encoding="utf-8"), "# 手工定制 schema")
        self.assertTrue((self.vault / ".claude" / "commands" / "ingest.md").exists())

        # merge 对空 vault 同样适用：正常生成全部骨架
        fresh = self.vault.parent / "vault2"
        scaffold.scaffold_vault(fresh, vault_name="works", params={}, merge=True)
        self.assertTrue((fresh / "CLAUDE.md").exists())


if __name__ == "__main__":
    unittest.main()
