# The production backlog

What a production system would need that this prototype leaves out on purpose: the guarantees a person keeps by hand here, checked by code there. Written on 2025-11-25. Each item waits until the product is built for production, or until the user asks for it.

## How the prototype keeps versions unique

In the prototype a version is unique by hand. Whoever changes an artifact a run uses (a system, a prompt, a schema, a model config, a test set, a case), or the code of the engine or the runner, gives it a new version, and never edits a version in place ([[docs/var/artifacts|the artifacts]], "A published version never changes"). A record's refs are then enough to say what ran, and nothing needs to be committed to Git before a run. Since 2025-11-26 a record also keeps a digest beside each ref, so a version edited in place shows, and nothing refuses it. A production system can't rest on one person's care, so it checks the same thing with code.

## What a record would also hold

- **The Git commit, and whether the working tree had uncommitted changes,** in `run.yaml`. It says where the code that ran can be fetched again. In the prototype the engine's and the runner's versions move by hand when their code changes, and the digest of their source shows a change whose version was not moved; but some versions that records name were never committed, so their code can't be fetched again ([[docs/evaluation/guarantee-scenarios|the scenarios for the guarantees]], "After the run").
- **The environment by version,** beside its name. Today `environments/<name>.yaml` is named but not versioned ([[docs/var/artifacts|the artifacts]]).

## What would be checked

- **Refs against content across machines:** a server's registry and this machine's read the same files when their digests match ([[docs/adr/0001-running-one-plan-several-times|ADR 0001]], "Open").
- **Every file edited in place, everywhere,** by comparing each file with the digest its first record holds, and refusing a run that would read another content under the same ref. Since 2025-11-26 the prototype's records keep the digests, so two records show the edit when they are compared, but nothing compares them by itself ([[docs/evaluation/experiment-guarantees|the experiment guarantees]], "How the conventions break").
