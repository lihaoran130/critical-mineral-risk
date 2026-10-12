from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReleaseAuditTests(unittest.TestCase):
    def test_code_availability_has_chinese_and_english_versions(self):
        text = (ROOT / "CODE_AVAILABILITY.md").read_text(encoding="utf-8")
        self.assertIn("## English", text)
        self.assertIn("## 中文", text)
        self.assertIn("restricted", text.lower())
        self.assertIn("受限", text)

    def test_audit_records_every_release_script(self):
        audit = (ROOT / "release_audit.md").read_text(encoding="utf-8")
        scripts = list((ROOT / "scripts").glob("*.py")) + list((ROOT / "figures").glob("*.*"))
        missing = [path.name for path in scripts if path.name not in audit]
        self.assertFalse(missing, f"Scripts missing from audit: {missing}")


if __name__ == "__main__":
    unittest.main()
