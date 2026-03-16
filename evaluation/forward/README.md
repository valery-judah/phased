# forward: builds the test cases

The scripts that build the cases in `../../data/cases/`, one folder per case and version, and check them. Each script's command is at its top, and runs from the repository root. A changed script rebuilds only the latest version of each case it makes: an earlier version was written by an earlier version of the script.

- [case_from_events.py](case_from_events.py): builds a case's `bundle.json` from its `events.yaml`.
- [case_from_scenario.py](case_from_scenario.py): builds a case's `bundle.json` by simulating a company, with [ap_simulation/](ap_simulation/).
- [check_bundles.py](check_bundles.py): checks the properties of every bundle.
- [golden_understanding.py](golden_understanding.py): writes the golden answer of `je-understanding` for one case, step by step, to the case's folder `golden/`.
- [je_population.py](je_population.py): the population's types, shared by the two scripts that build a bundle.
- [case_events.py](case_events.py): the types of `events.yaml`, which `evaluation/evals/streams.py` reads too.
- [environment.py](environment.py): the cases' folder and the schemas' registry, read from `environments/local.yaml`.
