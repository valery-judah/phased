# Phased refs: a VS Code extension for moving between refs and their files

A system, run manifest, experiment, test set, evaluator set, judging manifest, analysis manifest or run record names other files by ref, such as `je-streams@3.4` or `ap-minimal-fy25@2`. An evaluator set names LLM judges, such as `one-matter@2`, which have a file, and deterministic evaluators, such as `golden@1`, which have a line in code. In any file of this repository (YAML, Markdown, Python, JSON, comments included), this extension makes each ref that names a file work as a link:

- **Cmd-click, F12 or Peek Definition (Option-F12)** on a ref opens its file, and on a deterministic evaluator the line that defines it. `environment: local` opens `environments/local.yaml`.
- **Hover** over a ref shows its file's path and the file itself, such as the whole run manifest, experiment, evaluator set or system, or a deterministic evaluator's definition. A file longer than 200 lines or 20,000 characters is cut, and the hover says so: only case bundles (`bundle.json`) are that long.
- **Find All References (Shift-F12)** on a ref, or anywhere in a versioned file, lists every place that names it: the manifests that run a system, the runs that ran a manifest (`runs/*/run.yaml`), the docs that mention it.
- **A line above `id:`** in each versioned file, and above each deterministic evaluator's definition, counts the places that name it; click it to list them. In `evaluation/evals/evaluators.py`, the line above `GOLDEN = Evaluator(` lists the evaluator sets and docs that name `golden@1`.
- **A run id**, such as `20251126T011617Z-bc6e36` in a judging's `judging.yaml` or in a result file, opens its run record, and a hover shows the record. In a run record, the line above `run:` and Shift-F12 list the judgings and docs that name its id.

The YAML schemas in `.vscode/settings.json` (from `artifacts/file-schemas/`) still check each file's fields; this extension only adds the links.

## Where a ref's file is

[refs.js](refs.js) holds the rule: `<name>@<version>` is the first of `<folder>/<name>/<version>.yaml` (`.md` for a prompt) that exists, in each registry and each kind of manifest that `environments/local.yaml` names, in the file's order, and then `<cases>/<name>/<version>/bundle.json`. A run record is a `run.yaml` in the file's `runs`. `refs.js` reads the file once for each folder: reload the window after changing it. Failing those, a deterministic evaluator is the first line of `evaluation/evals/evaluators.py`, `evaluation/evals/rules.py` or `evaluation/evals/measures.py` that holds the ref in double quotes, as in `EvaluatorRef.parse("golden@1")` or `evaluator("numbers@1", ...)`. A ref that names neither, such as `phased@0.13.0`, is plain text.

A run id, by the runner's rule (the UTC time and six hex digits), names the run record under `runs/` whose `run:` line holds it. The first nine records were made by hand and have names for ids, such as `2025-11-24-understanding-sonnet-subagent-1`; those don't link. JSON files, such as a judging's result files, aren't read for Shift-F12 and the count, because each result names its evaluator and case, and one judging would add dozens of places to each; a ref or run id in them still opens its file.

A name can be used in two places: `streams` and `understanding` are prompts and deterministic evaluators. That works while their versions differ (the prompts have two-part versions, such as `3.3`, and the evaluators `1`); a prompt `streams@1` would take the place of the evaluator. An LLM judge's prompt has a two-part version for the same reason: `one-matter@1.0` is the prompt, `one-matter@2` the evaluator.

## Install, and install again after a change

From the repository root:

```bash
sh vscode-refs/install.sh
```

Then reload the VS Code window (Developer: Reload Window). The extension starts only in a folder with `environments/local.yaml`.

`node vscode-refs/check.js` lists the refs in the repository that name no file (old versions in docs and test fixtures), and every ref that names two files, which is a mistake: a prompt `streams@1` beside the deterministic evaluator `streams@1`. In code each ref has a type of its kind, such as `PromptRef` or `EvaluatorRef` ([artifacts.py](../execution/artifacts/artifacts.py)), so code never takes one for the other; the extension reads text, where nothing gives the kind.
