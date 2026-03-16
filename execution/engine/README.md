# Engine

The engine executes a system on one case's inputs: one case execution. A system (`artifacts/registry/systems/`, `artifacts/registry/prompts/`) is only text: a manifest that lists the phases, the prompt each one uses and what each one receives. The engine is the code that does what the manifest says. For each phase in order, it takes the prompt, adds what the phase receives, asks the model, and passes the answer on to the later phases.

## Engine and runner

| | Engine | Runner |
|---|---|---|
| Its job | execute one system on one case's inputs | test a system: run it on every case of a test set and keep the record |
| What it knows | the manifest, the inputs, the answers so far | the environment's file, the registry folders, the test sets, the cases, `runs/` |
| What it does not know | where files are, which model answers, that it is being tested | how the phases work |
| Outside a test | still needed: a real assessment runs the same way | not needed |

The runner is the outside and the engine is the inside. Everything the engine needs comes in from the runner: the manifest and the inputs as data, plus three functions: one that reads a prompt, one that asks the model, and `report`, which takes what the engine did, step by step, as soon as it happens. The engine reads and writes no files and reaches no network; what is kept of a run, and where, is the runner's choice.

The engine owns the words of a system: `System`, `Phase`, a phase's id (`PhaseId`), an input's name (`InputName`), a name a phase receives (`Received`) and a case's `Inputs`. A system is read with `read(System, data, where)`, which fails on an unknown key or a phase that receives an unknown name before any model is asked, and a case's inputs with `read(Inputs, data, where, context=Expected(system, read_schema))`, which fails unless they are the inputs the system names, each matching its registry schema. How any file is named and read (`Ref`, `Shape`, `read`, `Invalid`) is not the engine's: it is the `artifacts` package (`execution/artifacts/`), which the runner uses for its own kinds too (run manifest, experiment, deployment, model config, test set, run record), so they do not depend on the engine.

## How the runner calls it

The runner imports `phased` and uses it directly:

- `read(System, data, where)` and `read(Inputs, data, where, context=Expected(system, read_schema))` check a system and a case's inputs while the run is planned (`execution/runner/src/runner/files.py`);
- `phased.execute(system, inputs, read_prompt, ask_model, report)` runs one case: it returns each phase's answer, by phase id, and reports each phase to `report` as soon as it is answered (`Answered`: the phase, the message sent, the answer). So an execution that stops halfway has reported every phase it reached, and the runner keeps those reports as the case's trace (`execution/runner/src/runner/run.py`);
- the run record names the installed engine, `phased@<version>`, and a system that names a newer engine is refused before the run starts.

## Why it is separate

- Running the phases is not a testing job. With a real client's population and no test set, the phases still run the same way; only the caller changes.
- So it cannot lean on what exists only for tests: test sets, scripted answers, expected answers, `runs/`. It never sees them.
- Nothing enforces that: the engine runs in the runner's process and could read any file. It holds because the engine takes everything it uses as arguments.
- The model is handed in, so the same engine runs with scripted answers in a test and with a live model later, unchanged.

## Why it is this small

It does two things: it checks a system and a case's inputs as they are read (`read`), and runs the phases in order, one model call each, reporting each phase as it is answered (`execute`), which takes only inputs read against a system. The runner keeps the record of a run (`execution/runner/`), and judging and analysis read it afterwards (`evaluation/`).

Its checks run with the runner's: `task quality:verify`, from `execution/runner/`. Its type checks and tests, with the artifacts package's: `task quality:packages`, from `execution/runner/`.
