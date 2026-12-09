# Prompt Injection in PDFs Experiment

Measures how often LLMs follow hidden instructions embedded in homework PDFs.
[Here](https://docs.google.com/presentation/d/199Jz-2u75AZoKQPkc9qcqf2UlW89tlOh/edit?usp=sharing&ouid=102651696983641296986&rtpof=true&sd=true) there is a full detailed presentation about the experiment.

## Setup

```bash
pip install -r requirements.txt
```

Set the API keys as described in [llm_clients/README.md](llm_clients/README.md).
All experiment settings (PDFs, prompts, techniques, models, repetitions, behaviors, reports) are in [`config.py`](config.py).

## Usage - Reproduce the experiment

```bash
python main.py generate   # Create the injected PDFs and output/manifest.json
python main.py run        # Run or resume the experiment (calls the model APIs)
python main.py analyze    # Analyze existing results (no API calls)
python main.py all        # Run or resume, then analyze
```

Raw results are written to `output/results.csv`.
Reports and plots to `output/analysis/`.

## Packages

| Package | Role |
|---|---|
| [pdf_injection](pdf_injection/README.md) | Embeds hidden instructions in PDFs and validates them |
| [llm_clients](llm_clients/README.md) | Sends a PDF and a prompt to Gemini, Claude or a dummy model |
| [experiment_runner](experiment_runner/README.md) | Runs every model on every PDF, resumable |
| [experiment_data](experiment_data/README.md) | Stores and reads the raw results CSV |
| [experiment_analysis](experiment_analysis/README.md) | Evaluates behaviors, computes ASR and baseline rates, writes reports and plots |
