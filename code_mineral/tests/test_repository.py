from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]

EXPECTED_ANALYSIS = ['00_merge_wits_archives.py', '01_prepare_trade_data.py', '02_calculate_country_vulnerability.py', '03_merge_country_risk.py', '04_standardize_country_risk.py', '05_calculate_mineral_risk.py', '06_merge_mineral_risk.py', '07_calculate_trade_network_metrics.py', '08_merge_trade_and_risk.py', '09_identify_major_trading_countries.py', '10_calculate_industry_risk.py', '11_calculate_country_industry_risk.py', '12_extract_major_country_mineral_risk.py', '12_extract_major_importer_mineral_risk.py', '13_extract_high_risk_country_minerals.py', '14_extract_industry_mineral_risk.py', '15_simulate_cmsd1.py', '16_simulate_cmsd2.py', '17_simulate_cmsd3.py', '18_simulate_cmsd4.py', '19_simulate_historical_disruptions.py', '20_prepare_figure3_overlap.py', '21_prepare_figure3_tables.py', '22_build_scenario_export_volumes.py', '23_count_trade_links_and_countries.py']

EXPECTED_FIGURES = {
    "figure_1a.py", "figure_1b.py", "supplementary_mineral_risk_evolution.py",
    "figure_2.py", "figure_3.py", "figure_4.py", "figure_5.R",
    "supplementary_figure_3.py",
}


class RepositoryTests(unittest.TestCase):
    def test_required_repository_files_exist(self):
        required = {
            "README.md",
            "LICENSE",
            "CITATION.cff",
            "requirements.txt",
            "environment.yml",
            ".gitignore",
            "config/paths.example.yml",
            "data/README.md",
            "outputs/README.md",
            "run_pipeline.py",
        }
        missing = sorted(path for path in required if not (ROOT / path).exists())
        self.assertFalse(missing, f"Missing repository files: {missing}")

    def test_expected_script_counts(self):
        self.assertEqual(len(list((ROOT / "scripts").glob("*.py"))), len(EXPECTED_ANALYSIS))
        self.assertEqual(len(list((ROOT / "figures").glob("*.py"))), 7)
        self.assertEqual(len(list((ROOT / "figures").glob("*.R"))), 1)

    def test_analysis_script_names_are_complete(self):
        actual = sorted(path.name for path in (ROOT / "scripts").glob("*.py"))
        self.assertEqual(actual, EXPECTED_ANALYSIS)

    def test_figure_script_names_are_complete(self):
        actual = {path.name for path in (ROOT / "figures").iterdir() if path.suffix in {".py", ".R"}}
        self.assertEqual(actual, EXPECTED_FIGURES)

    def test_release_code_has_no_windows_absolute_paths(self):
        pattern = re.compile(r"[A-Za-z]:[/\\\\]")
        files = list((ROOT / "scripts").glob("*.py"))
        files += list((ROOT / "figures").glob("*.py"))
        files += list((ROOT / "figures").glob("*.R"))
        offenders = [path.name for path in files if pattern.search(path.read_text(encoding="utf-8"))]
        self.assertFalse(offenders, f"Absolute paths remain in: {offenders}")

    def test_scenario_terminology_is_cmsd(self):
        text = "\n".join(path.read_text(encoding="utf-8") for path in (ROOT / "scripts").glob("*.py"))
        text += (ROOT / "figures" / "figure_4.py").read_text(encoding="utf-8")
        self.assertNotIn("SSP", text)
        figure = (ROOT / "figures" / "figure_4.py").read_text(encoding="utf-8")
        self.assertTrue(all(label in figure for label in ("CMSD1", "CMSD2", "CMSD3", "CMSD4")))

    def test_readme_documents_restricted_data_and_workflow(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8").lower()
        for phrase in ("restricted", "icrg", "un comtrade", "cmsd1", "figure 5"):
            self.assertIn(phrase, text)

    def test_gitignore_excludes_local_data_and_outputs(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for entry in ("data/raw/*", "data/processed/*", "outputs/*", "config/paths.yml", "__pycache__/"):
            self.assertIn(entry, text)



if __name__ == "__main__":
    unittest.main()
