$ErrorActionPreference = "Stop"
python -m unittest discover -s tests -v
python -m src.bond_engine.cli sample_data/evaluation.json | Out-Null
python benchmarks/benchmark_engine.py 10000 7
