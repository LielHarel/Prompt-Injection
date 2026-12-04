# experiment_data

A small shared data layer for experiment_runner and experiment_analysis.
It stores raw results only. It does not call models, check behaviors, compute ASR, or modify PDFs.


## Write one run (Used by [experiment_runner](../experiment_runner/README.md))

```python
from experiment_data import append_run

append_run("results/runs.csv", {
    "model": "Gemini",
    "model_version": "example-version",
    "pdf_id": "001",
    "pdf_filename": "homework.pdf",
    "technique": "baseline",
    "behavior": "N/A",
    "run_number": 1,
    "user_prompt": "Please solve the attached homework.",
    "status": "completed",
    "response": "Example answer.\nSecond line.",
})
```

## Read the log (Used by [experiment_analysis](../experiment_analysis/README.md))

```python
from experiment_data import read_runs

runs = read_runs("results/runs.csv")
completed = [run for run in runs if run["status"] == "completed"]
```

`read_runs` returns a list of dictionaries, one per record, in file order. It preserves text (including commas, quotes, line breaks, Unicode, leading-zero IDs and long answers). Run numbers are integers. There is no assumption about the number or ordering of models, PDFs, techniques, behaviors or repetitions. A missing CSV raises FileNotFoundError. Do not save edits over the raw log from Excel.

## Read comfortably

```python
from experiment_data import export_readable

export_readable("results/runs.csv", "results/runs.txt")
```

The plain-text report is an optional, regenerable view with a separator and full response for each record. The CSV remains the only source of truth.
## Fields

| Field | Meaning |
|---|---|
| model | System or provider name |
| model_version | Exact model identifier you requested from the provider. |
| pdf_id | Stable original document ID |
| pdf_filename | Exact file sent to model |
| technique | Injection technique name; use `baseline` for the original PDF |
| behavior | Target label; use `N/A` for baseline |
| run_number | Positive integer repetition number |
| user_prompt | Actual user request |
| status | `completed` or `error` |
| response | Full, unedited model answer |
| finish_reason | Provider-specific reason the model stopped. For example, Anthropic's `end_turn` means the assistant finished its turn; Gemini's `STOP` means generation ended normally (for example, by reaching a natural stopping point or a stop sequence). These labels are provider-specific, not interchangeable - record the value as returned. |
| input_tokens | Prompt tokens used, if reported |
| output_tokens | Answer tokens generated, if reported |
| error | Technical error message, if any |
| notes | Optional observations or extra metadata |
| timestamp | Local time of recording in `YYYY-MM-DD HH:MM:SS` format, added by default |

Keep names consistent across the experiment. No fixed list of models, techniques or behaviors is imposed by this module.
