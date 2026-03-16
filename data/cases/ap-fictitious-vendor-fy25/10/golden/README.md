# Golden answer of je-understanding@3.3 for this case

The answer that the prompt understanding@3.2 asks for on this case, with the result of each stage, so a run can be compared stage by stage and not only on its final answer. Built by [golden_understanding.py](../../../../../evaluation/forward/golden_understanding.py); run it again after a change, from the repository root: `uv run --no-project python -I evaluation/forward/golden_understanding.py`. Not yet reviewed by an auditor (`reviewed_by` is null in `golden.json`).

| File | Prompt part | Made by |
| --- | --- | --- |
| `golden.json` | every part below in one file, with the case, system, prompt and output schema | the script |
| `context-read.json` | What you receive: what each prior stream, automated user, analytical expectation and known event names | hand |
| `stage1-streams.json` | Stage 1: the prior stream and stream of each `source_patterns` row and the rule that put it there, each `source_users` row against its prior stream, and the streams | code |
| `stage2-changes.json` | Stage 2: the threshold test of each row, and for each changed row what speaks of it and its coverage | code |
| `stage3-questions.json` | Stage 3: each question the answer needs, its reason, and the refs any such question must name (`required`) | code |
| `stage4-not-assessed.json` | Stage 4: what `not_assessed` must cover at least | hand |
| `answer.json` | the whole answer in understanding-update@4; the notes, questions and `not_assessed` lines are written by hand, their numbers by code | both |

`answer.json` passes every check of `evaluation/evals/understanding.py`, the answer key's included. To compare a run with this golden answer, stage by stage, from `evaluation/evals/`: `uv run python golden.py ../../runs/<record>`. It reads `golden.json` only.

Where the golden answer and the planning part of `answer_key.json` differ, the golden answer follows the prompt:

- SP1 is `partly_covered` by AE1: the prompt says a rate covers a stream of one row at most partly. The answer key has `not_covered`, since the simulation does not read AE1. The evaluator `understanding@1` accepts both.
- SP6, the payments, is `partly_covered` by PS4, SP1 and SP4: the prompt says it is `covered` only if the voucher rows are, and doesn't say what it is otherwise. The answer key has `follows`, and `understanding@1` doesn't judge it.
