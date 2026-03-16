# Protocol: remove a version

## When

To take a version out of the repository: a file the code no longer reads, a mistake, or a version whose ref is also another file's. A version is removed whole and never edited: each file that names it is removed with it, or gets a new version that doesn't name it. This was done on 2025-11-25 for the evaluators that held their prompts in their own files, and for the run manifest and the experiment that shared a ref ([[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]], "The files removed the same night").

## What it costs

No model call, unless a judging that depended on the version is judged again with LLM judges: then records × cases × LLM judges × repeat calls, after the user's yes, given with the count.

## Steps

1. **Look at what names it** before anything moves: Find All References (Shift-F12) on its ref in VS Code, or `grep -rn "<name>@<version>" --exclude-dir=.git --exclude-dir=.venv .`. List the files that name it as current (systems, run manifests, experiments, sets, judging manifests, analysis manifests, files of a person's results in `evaluation/person-results/`, tests, docs), and the records, judgings and analyses in `runs/` that used it. An analysis depends on a version through the judgings it reads: when a judging's results go, so does every analysis manifest and analysis record that reads that judging.
2. **Move it to the Trash,** in the same tree as in the repository, so it can be put back: one folder for the removal, such as `~/.Trash/phased-removed-2025-11-25/`, with `mkdir -p` for each file's folder in it, then `mv`. The records, judgings and analyses in `runs/` that hold its results go the same way.
3. **Tell Git:** `git add -A -- <paths>`, with the paths moved. A file that was committed becomes a deletion, committed when the user asks; a file that was staged and never committed leaves the index. Of `runs/`, only the experiments `.gitignore` lists are in Git: a record, judging or analysis moved out of one of them becomes a deletion too, and the rest of `runs/` is outside Git.
4. **The files that named it:** each gets a new version that doesn't name it, or is removed the same way. A `#` comment that names it as current may be edited: no model, prompt or record reads the comments.
5. **Judge again what depended on it:** a judging whose results were removed, after its records are made again if they went too, as the smoke checks of [[docs/runbooks/runbook|the runbook]] make theirs ([[docs/protocols/judge-records|Judge records]]); then an analysis whose judgings were removed, with a new version of its manifest that names the new judgings, marked `exploratory: true` if its results were read ([[docs/protocols/analyse-an-experiment|Analyse an experiment]]).
6. **The docs:** change each passage that describes it as current, and add a history note: what was removed, why, and what takes its place.

## Checks

- `node vscode-refs/check.js`: the removed ref is among the refs that name no file, named only in history passages, in `#` comments and in old records. No ref names two files.
- `task quality:test -- tests/test_refs.py`, from `evaluation/evals/`: no file of `artifacts/registry/`, `artifacts/run-manifests/`, `evaluation/experiments/`, `evaluation/judgings/`, `evaluation/analyses/` or `evaluation/person-results/` names it.
- The tests of each folder that changed pass, and so do the smoke checks of the runbook.
- A removed version's number is never used again. This lists every version a name has had, removed ones included:

```bash
grep -rhoE "(^|[^a-z0-9.-])<name>@[0-9.]*[0-9]" --exclude-dir=.git --exclude-dir=.venv --exclude-dir=node_modules --exclude-dir=var . | sed -E 's/^[^a-z0-9]//' | sort -uV
```

Versions that exist only on other branches count too: `git log --all --format= --name-only -- '<folder>/<name>/' | sort -u` lists every file a name has had on any branch. The grep reads every file, so it also lists versions named only as plans, such as a prompt version a plan names and no file holds, which don't count, and the versions of every kind that uses the name: `understanding@1` is a deterministic evaluator, and `understanding@3.2` a prompt.

## Done

No file of the repository names the version as current, everything that depended on it has taken its place or is removed too, and the removal is in the history.

## Written down

The history note, in the page about the kind of file removed, as "The files removed the same night" is in [[docs/evaluation/evaluators/evaluator-requirements|the evaluator requirements]].
