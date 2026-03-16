# Agent Contract

The evaluation's code, in the phased repository: it judges runs after they ran, from their records, and analyses an experiment's judgings. It runs nothing of the product and changes no record. The rules and the canonical sources of [[AGENTS|the root AGENTS.md]] hold here too. Paths below are from the repository root; commands run from `evaluation/evals/`.

## Canonical sources

### Repository and running it
- `evaluation/evals/README.md` - what a judging and an analysis do, and the command layer: the tasks, by namespace

### Architecture
- `evaluation/evals/docs/evergreen/architecture.md` - the modules of evals, what each holds, and which write files. Read it to find where a change goes.

## Commands
- `task -x` passes the module's own exit code through: 1 when something fails, 2 when the command line is wrong; without it, Task ends with 201.
- `task eval:judge` calls a model for each LLM judge of the set, records × cases × repeats calls (`docs/protocols/judge-records.md`, "What it costs"); a deterministic evaluator calls no model, and neither does any other task. Ask the user before it, with the count of calls; `.claude/settings.json` makes Claude Code ask.
- Each manifest version is judged or analysed once, so both refuse a version that is already in `runs/`.

## Validation
- Pyright runs in standard mode, since the code isn't typed enough for strict mode yet.
- A kept judging names this code's version, from `pyproject.toml`, and its digest: every `*.py` file in this folder, `pyproject.toml`, `uv.lock` and `evaluation/forward/case_events.py`. Once a version has judged a kept record, a change to any of these files needs a new version (`docs/protocols/new-deterministic-evaluator-version.md`). The tests aren't in the digest.

## Scratch scripts
- Put temporary, exploratory, and devex scripts in `scripts/devex/`; create it when the first script needs it.
