# AdMetrics — Evidence-Grounded Marketing Decision Agent

**HackerRank Orchestrate, December 2026** — Python 3.11, local SQLite / CSV and media evidence, native Gemini JSON API, auditable deterministic budget and guardrail calculations. No frontend is required.

## Agent approach

The request is resolved by `case_id`, the shared campaign brief by `campaign_id`, and each eligible client `scope_id` against the ad catalog and delivery-level performance reports. The evidence layer uses the request's `as_of` cutoff, distinguishes reported/pending outcomes, and checks the primary event, the secondary metric, eligibility, scope caps and ad-specific limits. Completed A/B reports are summarized by comparison arms without asserting causal attribution from non-comparable observations. Video-segment performance and recorded copy/CTA support limited, evidence-cited creative hypotheses. A semantic LLM interprets source-quoted requirements; it does not overwrite verified budget arithmetic. Signed economics and full-block bookings are calculated where explicit terms are available. Unsupported decisions leave budget unallocated rather than fabricating performance.

Agent modules are in `admetrics/`. The model client in `admetrics/llm.py` supports native Gemini or compatible JSON APIs. `admetrics/semantic_agent.py` verifies quoted source spans; `admetrics/decision_engine.py`, `admetrics/optimizer.py`, `admetrics/constraints.py` and `admetrics/allocation_validator.py` control funding; `admetrics/completed_comparisons.py`, `admetrics/experiment_feasibility.py`, and `admetrics/creative.py` analyze comparisons and creative evidence. The output writer is `admetrics/batch.py`.

## One-command reproduction

Extract the **contents** of `code.zip` to a folder (no extra `code/` wrapping level) and supply the official challenge `dataset/` directory.

```powershell
py -3.11 -m pip install -r requirements.txt
py -3.11 main.py --dataset ..\dataset --output ..\output.csv --batch-dir .\traces
```

The bundled 500 scored case checkpoints in `traces/` support **deterministic replay** from the original agent's persisted execution. This replay requires no credentials and does not make new API calls. The actual submitted results were originally generated through the configured semantic-agent API; replay is a reproducibility convenience, not a claim of fresh model execution.

For an **independent fresh agent API run**, configure `ADMETRICS_API_*` variables in a local `.env` based on `.env.example` and choose a new, empty directory:

```powershell
py -3.11 main.py --dataset ..\dataset --output ..\fresh_output.csv --batch-dir .\fresh_checkpoints
```

Changing model versions, model availability, quotas, or source data can change semantic responses. Checkpoints prevent needless API retries and preserve the original run. Never commit or submit actual `.env` or credentials.

## Evaluation and integrity

Run from the extracted code directory or repository root:

```powershell
py -3.11 -m unittest discover -s tests
py -3.11 -m admetrics.output_validation --dataset ..\dataset --csv ..\output.csv
py -3.11 -m admetrics.quality_evaluator --batch .\traces --csv ..\output.csv --output .\evaluation\quality_audit.json
py -3.11 -m admetrics.submission_report --dataset ..\dataset --batch .\traces --output .\evaluation
```

- `evaluation/evaluation.md`: one case verdict and retrieval/decision steps for each of the 500 scored requests. Structural and numerical checks do **not** certify semantic correctness against hidden answers.
- `evaluation/quality_audit.json`: independent arithmetic/guardrail checks and *screening flags*, which are not equivalent to adjudicated errors.
- `evaluation/usage_report.md`: per-model recorded calls, token totals and averages, plus a paid-tier price estimate for the recorded Gemini 3.5 Flash-Lite usage. Estimate uses Google's published standard API rates; it may differ from actual free-tier billing and excludes unpersisted failed calls.
- `traces/case_*.json`: 500 execution packets with retrieval records, calculations, semantic requirements, diagnostics, and model usage metadata (no API credentials).
- `tests/`: unit and regression checks. The 37 sample cases supply development validation only; scored cases have no public hidden-answer key.

Known limitations: semantic/creative claim coverage is incomplete for some requests; context effects are descriptive rather than causal, some proposed tests require further human design review, and unseen-creative visual interpretation is not claimed. The evaluator reports these limitations instead of altering the submitted CSV or inventing ground truth.

## Official submission

The release expects three uploads: `code.zip`, generated `output.csv`, and `chat_transcript.zip`. Inside `chat_transcript.zip`, put authentic `log.txt` and **raw coding-agent session exports** as `agent-trace.zip`. Execution packets are not substitutes for coding-assistant conversation exports.

From this GitHub development checkout, with `..\dataset` and `artifacts\final_batch` as already generated, run:

```powershell
py -3.11 submission_packager.py --dataset ..\dataset --batch artifacts\final_batch
```

This refreshes the evaluation, runs validation and emits fresh `..\AdMetrics_Submission\code.zip` and `output.csv`. It also creates the transcript archive only when an authentic development log and raw coding-agent traces are available, otherwise it reports precisely what is missing. It never fabricates conversations. When actual exports exist:

```powershell
py -3.11 submission_packager.py --dataset ..\dataset --batch artifacts\final_batch --log ..\log.txt --agent-traces ..\agent-trace
```

Follow [official SUBMISSION.md](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/main/SUBMISSION.md), [AGENTS.md](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/main/AGENTS.md) and [agent_trace_instructions.md](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/main/agent_trace_instructions.md). Upload the three files to the [December challenge](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working).

## Development checkout

`Glitchfing/Ad_Metrics-` is the development repository; the official kickoff data remains under `interviewstreet/hackerrank-orchestrate-december26/dataset`. Keep the supplied dataset unchanged. Do not include datasets, virtual environments, downloaded dependencies, Git history, secrets, or private authentication material in the ZIP.
