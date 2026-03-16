# WS001. Splitting one prompt into phases: an approach to analyze later

A placeholder, written on 2025-11-23. It records one way of improving a system that we expect to use often, what `je-streams` has shown about it, and the questions for a later analysis. Nothing here is decided or built: on 2025-11-23 `je-streams` was kept as one phase ([[docs/workstreams/ws001_prompt_refactor|the prompt refactor]], section 5.4, last row), and both WS001 systems are one phase today. Another answer to the same problem is [[docs/workstreams/ws001_sandbox_approach|an agent in a sandbox over the lines]].

## 1. The approach

A system starts as one prompt that does several jobs. This is the cheapest start: one call, one version, one answer to check. Each fix then adds rules to the same prompt, and the model does some of the jobs badly. The refactoring is to cut the prompt into phases. Each phase does one job, and what one phase hands to the next has a stated format.

`je-streams` is at this point. [[artifacts/registry/prompts/streams/3.3|streams@3.3]], the prompt of `je-streams@3.4`, is 130 lines and asks for six jobs in one call:

1. Link the rows of five views into streams.
2. Work out each stream's months from `trend`.
3. Set each stream's `direction` and `status`.
4. Find the streams that need a question.
5. Write the questions.
6. Give each question a topic, an assertion, a role to ask and a document to ask for.

## 2. Ways to cut a prompt

| Cut | What it means | In `je-streams` |
|---|---|---|
| In sequence | Phases run one after another, and a later phase receives an earlier phase's answer | `streams`, then `inquiries` ([[docs/workstreams/ws001_prompt_refactor\|the prompt refactor]], section 5.4, last row) |
| Side by side | Several calls run on the same input, each with one job or one item, and code joins their answers | One call for each stream that needs a question; or one call that links rows and one that works out months |
| Out of the model | A job with one right answer moves to code | `direction`, `status` and the triggers of the questions, worked out from the table of streams; jobs 1 to 3 once the entry lines are available ([[docs/workstreams/ws001_prompt_refactor\|the prompt refactor]], section 4) |
| Writer and checker | A second call reads the first call's answer against the rules and returns corrections | A call that checks that each question asks one matter and suggests no answer |

The third cut was taken for `je-understanding`, before its model is called: in the simulated case, code builds the views `source_patterns` and `source_users` from all the entries, with each row's months and `amount_change` ([[docs/workstreams/ws001_source_patterns|the views by two attributes]]). Its prompt, [[artifacts/registry/prompts/understanding/3.2|understanding@3.2]], is still one phase, with four stages. The rules the fourth cut would check, such as one matter for each question, are asked of `je-understanding`'s answers after the run, by LLM judges ([[docs/evaluation/evaluators/evaluation-basis|the evaluation basis]]); they correct nothing.

## 3. What `je-streams` shows so far

- **The jobs fail apart.** Sonnet 5.5 built every stream in its one run of `je-streams@3.3`. Haiku 5.5 worked out the months in one run of 3.1 and not in another, on the same case.
- **A mistake in one job hides the quality of another.** A question about a stream that was built wrongly can't be scored. With one phase, the questions are only ever scored on the model's own table of streams.
- **The jobs share one output limit.** Haiku spent about 15,700 of about 18,700 output tokens thinking, most of it on linking rows, and in three of the nine calls of its three runs of 3.1 the answer passed the limit of 16,000.
- **Each fix made the one prompt longer.** The fixes for tags, for questions that hold two matters and for the format of `"all"` all went into the same file.
- **The engine already runs several phases.** A phase can receive an earlier phase's answer, though both WS001 systems have one phase, and `je-streams` was started as one on purpose ([[docs/workstreams/ws001_claude_phase_suggestions|Claude's suggestions]]). The engine has no step that runs code between phases ([phased.py](../../execution/engine/phased.py)).

## 4. What a split costs

- More calls: more time, and the input is sent again to each phase.
- A mistake in an early phase passes on. The later phase can't catch it unless it receives the views too.
- What one phase hands to the next becomes a format to version and check.
- More versions to keep: each prompt, each format, each scripted answer.
- To score a later phase alone, the test set needs an input for it, such as the answer key's table of streams.
- A split adds no information. The five views fix each total and only bound how the totals combine, whichever way the prompt is cut. A split makes the linking cheaper to think through, and no more exact.

## 5. Questions for the later analysis

1. Which signs say a prompt should be split, and which of them can be read from records? Candidates: the share of output tokens spent thinking, failed checks counted for each job, and how much an answer changes between repeats. The records keep each phase's seconds since 2025-11-25 (`execution.phases` in `run.yaml`), and no tokens.
2. Which cut comes first for `je-streams`? My expectation, untested: in sequence, `streams` then `inquiries`, with code between them.
3. Does a split let a smaller model do a later phase? A direct test: Haiku writes the questions from the answer key's table of streams.
4. How is each phase scored alone, and how is the whole system scored after the split?
5. When does a split make answers worse, because a later phase lacks something the earlier phase saw?
6. How does this compare with the sandbox approach? If code builds the table of streams from the entry lines, the jobs left for the model may fit in one prompt again. `je-understanding` is a first case of this: code builds the views by two attributes, and its model does the rest in one prompt.
7. What rule for other systems comes out of this, beyond `je-streams`?
