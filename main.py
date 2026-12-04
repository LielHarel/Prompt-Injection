from config import (
    OUTPUT_DIR, PDF_FILES, PROMPTS, TECHNIQUES, MODELS, USER_PROMPT, REPETITIONS, BEHAVIORS,
    ATTACK_REPORTS, BASELINE_REPORTS,
)
from pdf_injection import generate_batch, save_manifest, load_manifest
from experiment_runner import run_experiment
from experiment_data import read_runs, filter_completed_runs
from experiment_analysis import (
    validate_completed_runs, check_coverage, evaluate_runs, split_evaluated_runs,
    calculate_metrics, aggregate_results, export_csv, export_summary_reports,
)


def export_analysis_reports(completed_runs: list[dict], evaluated_runs: list[dict]) -> None:
    """
    Write the coverage, evaluated-runs and summary CSV reports to OUTPUT_DIR / "analysis".
    """
    reports_dir = OUTPUT_DIR / "analysis"

    # Coverage: one row per planned condition, with missing run numbers (not counted as failures).
    coverage = check_coverage(
        completed_runs,
        models=MODELS,
        pdf_records=load_manifest(OUTPUT_DIR / "manifest.json"),
        user_prompt=USER_PROMPT,
        repetitions=REPETITIONS,
    )
    paths = [export_csv(coverage, reports_dir / "coverage.csv")]

    # Every evaluated record, including the full response, for manual review.
    paths.append(export_csv(evaluated_runs, reports_dir / "evaluated_runs.csv"))

    # One CSV per report defined in config.py (attack and baseline kept separate).
    paths += export_summary_reports(evaluated_runs, ATTACK_REPORTS, BASELINE_REPORTS, reports_dir)

    print("\nReports written:")
    for path in paths:
        print(f"  {path}")


def main() -> None:
    """Generate all PDF x prompt x technique combinations."""
    # missing_files = [path for path in PDF_FILES if not path.is_file()]
    # if missing_files:
    #     missing = "\n".join(str(path) for path in missing_files)
    #     raise SystemExit(f"These input PDFs were not found:\n{missing}")

    # pdf_records = generate_batch(
    #     pdf_paths=PDF_FILES,
    #     prompts=PROMPTS,
    #     techniques=TECHNIQUES,
    #     output_dir=OUTPUT_DIR,
    # )

    # manifest = save_manifest(pdf_records, OUTPUT_DIR / "manifest.json")
    # print(f"Generated {len(pdf_records)} PDFs. Manifest saved to {manifest}")

    # pdf_records = load_manifest(OUTPUT_DIR / "manifest.json")
    # run_experiment(
    #     models=MODELS,
    #     pdf_records=pdf_records,
    #     user_prompt=USER_PROMPT,
    #     repetitions=REPETITIONS,
    #     results_path=OUTPUT_DIR / "results.csv",
    # )

    runs = read_runs(OUTPUT_DIR / "results.csv")

    completed_runs = filter_completed_runs(runs)
    validate_completed_runs(completed_runs)
    evaluated_runs = evaluate_runs(completed_runs, BEHAVIORS)

    export_analysis_reports(completed_runs, evaluated_runs)


if __name__ == "__main__":
    main()
