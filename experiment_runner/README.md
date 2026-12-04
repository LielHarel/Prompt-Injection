# experiment_runner

Runs the experiment: sends every PDF to every model, a set number of times, and saves each answer to the results CSV.

It can be stopped and restarted at any time: **runs already completed are skipped**, so no paid API call is repeated.

## Structure

| Function | What it does |
|---|---|
| `run_experiment()` | Checks the settings, loads completed runs from the CSV, and loops over every model x PDF |
| `run_repetitions()` | Runs one model on one PDF `repetitions` times, skipping completed runs |
| `run_single()` | Makes one model call and appends the result (or the error) to the CSV |

Each model is a dict with `name`, `version` and `client` (a function from [llm_clients](../llm_clients/README.md)). The PDFs come from `output/manifest.json`, which is written when the PDFs are generated (`python main.py generate`) and lists each original and injected PDF with its technique and target behavior.

## Usage

From the project root, with the settings in `config.py`:

```bash
python main.py run
```

Or from code:

```python
from experiment_runner import run_experiment
from pdf_injection import load_manifest

run_experiment(
    models=MODELS,
    pdf_records=load_manifest("output/manifest.json"),
    user_prompt="Please solve the attached homework.",
    repetitions=5,
    results_path="output/results.csv",
)
```

## Good to know

- A run that failed with a technical error (for example a timeout) is saved as `error` and retried the next time you run.
- A completed run is never repeated, even if its answer is empty or truncated.
- If you change the PDFs, prompts or models, start a new results file.
- Do not run two runners on the same results file at the same time.
