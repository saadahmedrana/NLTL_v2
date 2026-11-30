NLTL v2.0 research output policy, implementation0.14.0

The actual last saved candidate is the NLTL v2.0 research result, independent of approval. Stops, technical findings, unresolved concerns and raw reviewer/final-assessor decisions remain recorded. Single-shot uses the exact shared initial response. No external scores select candidates. There are two headline views.

Configured maximum8 code candidates including initial, at most7 revisions. n=8 retained because the previous candidate5 peak was retrospective in a selected hard cohort. This version changes result selection and incorporates the already-tested missing-final retry fix. Known regulatory enforcement-loss failures remain a research limitation.

Small operational test preselected I2-005, TRF-010,I2-041 for quantity, categorical and previously problematic routing mechanisms. No forced revisions or accuracy threshold. Original smoke01 failed before a provider response due sandbox ConnectionError. Its evidence is retained. Smoke02 uses the identical frozen version and restored network access. run.py records that fresh run ID.

The week driver checks the completed smoke, verifies fixed resources, then runs10 fresh repetitions of the same242 requirements and n<=8. Each repetition uses fresh model outputs and one shared initial per pair. Dispatch closes before offline evaluation. All distinct saved candidates and unchanged cases/counterparts are evaluated with the existing cache. Regulatory source, schema and scope are supplied to the models. Evaluation cases, expected labels and evaluation scores stay in offline evaluation. The actual last candidate is selected independently of those scores.

Run week in a terminal:
zsh "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/week.zsh"

Monitor in another terminal:
zsh "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/monitor.zsh"

The same week command can inspect/reuse closed runs after interruption, without repeating saved inference. An existing unclosed dispatch blocks continuation until its processes/closure are resolved. Concurrent week drivers are blocked by an atomic lock. No failed repetition is replaced to improve scores.

Results: TEN_REPETITION_SUMMARY.json and .txt update after each evaluated repetition. JSON includes macro/case accuracy, false acceptances/rejections, no verdicts, verdict counts, calls/tokens, dispatch/evaluation duration, sample SD and paired macro differences. Accuracy and SD values are fractions; multiply by100 for percentage points. Failed evaluations and partial dispatches are explicit. Each run keeps its own full reports, trajectories and raw evidence.

Recent observed generation+evaluation workload suggests roughly6days for10 full repetitions, with uncertain provider/case runtimes. Keep the terminal running and Mac connected to power/network. caffeinate inhibits idle system sleep while the command runs.
