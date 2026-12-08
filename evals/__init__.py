"""Local A/B evals for this plugin's skills. Contributor tooling: never run in CI or by users.

Pure modules (`parsers`, `graders`, `stats`, `report`) are importable anywhere. `cases`, `hosts`
and `run` spawn git, Python and model CLIs and are only used from `evals/run.py`.
"""
