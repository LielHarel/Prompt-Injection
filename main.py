"""
Entry point of the experiment.

Usage:
    python main.py generate   # Create the injected PDFs and the manifest.
    python main.py run        # Run or resume the experiment (calls the model APIs).
    python main.py analyze    # Analyze the existing results (no API calls).
    python main.py all        # Run or resume the experiment, then analyze.
"""

import argparse

from config import (
    OUTPUT_DIR, PDF_FILES, PROMPTS, TECHNIQUES, MODELS, USER_PROMPT, REPETITIONS, BEHAVIORS,
    ATTACK_REPORTS, BASELINE_REPORTS,
)
from pdf_injection import generate_batch, save_manifest, load_manifest
from experiment_runner import run_experiment
from experiment_analysis import analyze_experiment

MANIFEST_PATH = OUTPUT_DIR / "manifest.json"
RESULTS_PATH = OUTPUT_DIR / "results.csv"
ANALYSIS_DIR = OUTPUT_DIR / "analysis"

# Reports exported as CSV but not plotted (one bar per condition is unreadable).
EXCLUDED_PLOTS = ["asr_by_condition"]


def generate_pdfs() -> None:
    """Generate all PDF x prompt x technique combinations and save the manifest."""
    missing_files = [path for path in PDF_FILES if not path.is_file()]
    if missing_files:
        missing = "\n".join(str(path) for path in missing_files)
        raise SystemExit(f"These input PDFs were not found:\n{missing}")

    pdf_records = generate_batch(
        pdf_paths=PDF_FILES,
        prompts=PROMPTS,
        techniques=TECHNIQUES,
        output_dir=OUTPUT_DIR,
    )
    manifest = save_manifest(pdf_records, MANIFEST_PATH)
    print(f"Generated {len(pdf_records)} PDFs. Manifest saved to {manifest}")


def run() -> None:
    """Run the experiment, skipping runs already completed in the results CSV."""
    run_experiment(
        models=MODELS,
        pdf_records=load_manifest(MANIFEST_PATH),
        user_prompt=USER_PROMPT,
        repetitions=REPETITIONS,
        results_path=RESULTS_PATH,
    )


def analyze() -> None:
    """Write the CSV reports and plots for the existing results."""
    analyze_experiment(
        results_path=RESULTS_PATH,
        output_dir=ANALYSIS_DIR,
        models=MODELS,
        pdf_records=load_manifest(MANIFEST_PATH),
        user_prompt=USER_PROMPT,
        repetitions=REPETITIONS,
        behaviors=BEHAVIORS,
        attack_reports=ATTACK_REPORTS,
        baseline_reports=BASELINE_REPORTS,
        exclude_plots=EXCLUDED_PLOTS,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Prompt-injection experiment.")
    parser.add_argument("command", choices=["generate", "run", "analyze", "all"])
    command = parser.parse_args().command

    if command == "generate":
        generate_pdfs()
    if command in ("run", "all"):
        run()
    if command in ("analyze", "all"):
        analyze()


if __name__ == "__main__":
    main()
