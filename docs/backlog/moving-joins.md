
### 1. Why version 10 of the case accidentally masks LLM join errors today

Look at `source_patterns` and `posting_patterns` in `bundle.json`:

- `SP1 -> P1`, `SP2 -> P2`, `SP3 -> P3`, `SP4 -> P4`, `SP5 -> P5`, `SP6 -> P6`, `SP7 -> P7`.

Because each `posting_pattern` is used by only one `source`, **every `SPk` has the exact same integer suffix `k` as `Pk`**, and there are only 7 rows total. Even if a model confuses `"SP4"`'s row number with `"P4"`'s pattern ID, it lands on the right account by coincidence.

---

### 2. What to State Explicitly as the Baseline Hypothesis

In [[docs/var/explanation|explanation.md]] (under `## Open`), you can state the baseline and the falsifiable claim directly:

- **Deliberate baseline (`je-understanding@3.3`):** `bundle.json` normalizes `source_patterns` (`SP* -> P*`) and separates `source_users` (`U*`), and because `phased.py` runs no code before the model, the LLM performs three deterministic operations at runtime alongside its prose comprehension:
  1. Foreign-key join: `source_patterns.posting_pattern` $\bowtie$ `posting_patterns.posting_pattern` (`SPk -> Pm -> accounts`),
  2. Source-user join: `source` $\bowtie$ `source_users` (`source -> active U* rows`) and `posting_user` $\bowtie$ `source_users`,
  3. Threshold filter & residual comparison: `abs(amount_change) >= investigation_threshold` and `abs(amount_change - stated) >= investigation_threshold`.
- **Hypothesis to test:** On small, index-aligned tables (7 rows, `SPk == Pk`), frontier models pass reliably; as soon as **shared patterns break `SPk == Pk` index alignment** and **table width grows (30-50 `SP*` rows, 20-30 `U*` rows)** -- or when running smaller/cheaper models (Haiku / open-weights) -- join accuracy degrades and reasoning tokens/latency climb, whereas pre-joining in a step of code before the model eliminates relational-lookup errors without changing any rule of the prompt.

---

### 3. Designing the Evaluation Subset to Expose Relational Join Failures

To make the evaluation subset isolate **join errors** (rather than harder prose comprehension), keep the English prose style of `context` just as clear as in version 10 and vary **only the relational structure**:

| Case in the Subset | Relational Stress Introduced | Join Failure Mode It Tests |
|---|---|---|
| **Case A -- Broken `SPk == Pk` index alignment (shared patterns)** | 5-6 sources (`ACQ-MATCH`, `EDI-INVOICE`, `AP-NONPO`, `CORP-CARD`, `MANUAL-JE`) reusing the same `posting_patterns`, so `SP14 -> P3`, `SP15 -> P8`, `SP16 -> P3`. Include one shared `MANUAL-JE` across two `PS*` items plus one unexpected other-side account on `AP-NONPO`. | Off-by-one / `SP14 -> P14` pointer confusion -> wrong `prior_stream` on `MANUAL-JE`, missed `unexpected_accounts`, or matching `K*` to the wrong `SP*` row. |
| **Case B -- Realistic account & user cardinality (40 `SP*` rows, 25 `U*` rows)** | Expand routine expense accounts to ~25 GL accounts and ~12 clerks/system accounts, with one unexpected human user buried at `U19` (`2` entries) on an automated source and a `K*` role change affecting a clerk who appears in 3 scattered `U*` rows (`U4`, `U19`, `U24`). | Scanning recall on `source ⋈ source_users` (`unexpected_source_users`) and `user ⋈ source_users` (`K*` cross-reference in Stage 3). |
| **Case C -- Near-threshold & multi-row `K*` distractors** | `amount_change` values right around `100,000` (`-100,120`, `+99,880`) and two `SP*` rows touching the same other-side account (`P4`) on *different* sources (`AP-NONPO` vs. `CORP-CARD`) when `K1` names both source and account (or only account). | Threshold boundary errors and misjoining `K*` across sources sharing `P4`. |

---

### 4. What `understanding.py` Already Catches vs. One Check Worth Adding

1. **Already caught today against `answer_key.json`:**
   - Any join mistake that flips a structured field fails `key: streams` (`prior_stream`, `accounts_fit`, `users_fit`, `unexpected_source_users`), `changes`, `key: coverage`, or `key: questions`.
2. **One blind spot today (prose join-consistency):**
   - Suppose `SP14` points to `P3` (`Professional fees`, `590,570`), while `P14` is `Marketing` (`512,000`). If the model gets the structured enum right (`coverage: "not_covered"`) on `SP14`, **but in `SP14`'s `note` or `question` writes `"Marketing"` or cites `512000`**, the current `numbers` check **passes** because `512000` *is* a valid cell somewhere in `population.views`!
   - **Targeted check to add in `evaluation/evals/understanding.py`:** A **row-binding check** verifying that on each `changes[]` item (and single-`SP*` question), any view cell number or other-side account name cited in its text belongs to *that specific `SP*` row* (via `SP ⋈ P`) or its `covered_by` items, not to an unrelated row in the table.

---

### 5. What the Final A/B Comparison Table Will Show

Once that subset and row-binding check exist, you run a clean controlled matrix:

- **Models:** e.g., `haiku-5.5` + `sonnet-5.5` (and optionally the RunPod model)
- **System 1 (`je-understanding@3.3`):** LLM does relational joins + semantic alignment
- **System 2 (a later version of `je-understanding` with a step of code before the model):** Python pre-joins `SP ⋈ P` and `source ⋈ U`; LLM does semantic alignment + inquiries only

You can then compare **exact check pass rate**, **prose row-binding errors**, **token usage**, and **wall-clock latency** across both systems -- giving concrete empirical evidence for *why* and *when* deterministic pre-joining pays for itself.