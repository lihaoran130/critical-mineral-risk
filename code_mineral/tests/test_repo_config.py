from pathlib import Path
import tempfile
import unittest

from repo_config import DataRequirementError, load_paths, require_file


class RepoConfigTests(unittest.TestCase):
    def test_load_paths_resolves_relative_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "paths.yml"
            config.write_text("raw_data_dir: data/raw\noutput_dir: outputs\n", encoding="utf-8")
            paths = load_paths(config, repository_root=root)
            self.assertEqual(paths["raw_data_dir"], root / "data" / "raw")
            self.assertEqual(paths["output_dir"], root / "outputs")

    def test_require_file_reports_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "ICRG.xlsx"
            with self.assertRaisesRegex(DataRequirementError, "ICRG.xlsx"):
                require_file(missing, "International Country Risk Guide workbook")


if __name__ == "__main__":
    unittest.main()
