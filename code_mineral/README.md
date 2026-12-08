# Global Critical Mineral Risk Assessment and Supply Disruption Simulations

This repository contains the analysis and figure code accompanying the paper.

## Reproduce the analysis

Use Python 3.11 and run the following commands from the repository root.

```sh
python -m pip install -r requirements.txt
python run_pipeline.py --list
python run_pipeline.py --start 0
```

Place the UN Comtrade/WITS archives and other inputs under `data/raw/` as described in [data/README.md](data/README.md). Restricted ICRG data must be obtained under licence. If you already have the merged trade CSV, place it in `data/processed/` and run `python run_pipeline.py`.

The pipeline computes risk indices and the CMSD1–CMSD4 disruption scenarios. Run a plotting script from `figures/` using the repository root as the working directory, for example `python figures/figure_4.py`. For Figure 5 run `Rscript figures/figure_5.R` after installing the R packages listed in that script.

See [CITATION.cff](CITATION.cff) for citation metadata and [LICENSE](LICENSE) for the code licence.
