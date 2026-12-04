# experiment_analysis

Turns the raw results CSV into CSV reports and plots. It does not call models and only reads the raw CSV.

Run it from the project root with `python main.py analyze`, or from code with `analyze_experiment()`.

## Pipeline

| Stage | Module | What it does |
|---|---|---|
| Preprocessing | [`preprocessing.py`](preprocessing.py) | Drops technical errors, rejects duplicate runs, reports missing runs (coverage) |
| Evaluation | [`evaluation.py`](evaluation.py) | Measures each behavior in the responses ([`behaviors.py`](behaviors.py)) |
| Aggregation | [`analysis.py`](analysis.py) | Computes success rates for any grouping of fields |
| Reports | [`reports.py`](reports.py) | Writes the CSV reports |
| Plots | [`plots.py`](plots.py) | Draws a bar chart per summary report |
| Pipeline | [`pipeline.py`](pipeline.py) | Runs all stages: `analyze_experiment()` |

## Rules

- **ASR** is the success rate of injected PDFs only. **Baseline** rate is how often a behavior appears with the original PDF. They are never mixed.
- A baseline run is evaluated against every behavior, an injected run only against its target behavior.
- Technical errors are excluded, never counted as failed attacks. Missing runs appear in `coverage.csv`, not as 0%.
- Reports that compare models must group by both `model` and `model_version`.

## Output

Written to `output/analysis/`:

- `coverage.csv`: Completed and missing runs per planned condition.
- `evaluated_runs.csv`: Every evaluated response, for manual review.
- `<report_id>.csv`: One per report in `ATTACK_REPORTS` and `BASELINE_REPORTS` ([`config.py`](../config.py)).
- `<report_id>.png`: A chart for each non-empty report, except those excluded in `main.py` (`asr_by_condition`).

## Behaviors

A behavior is a dict with `measure(response) -> value` and `is_success(value) -> bool`, registered in `BEHAVIORS` in [`config.py`](../config.py). Its ID must match the key of its injected prompt in `PROMPTS`.
