from config import OUTPUT_DIR, PDF_FILES, PROMPTS, TECHNIQUES, MODELS, USER_PROMPT, REPETITIONS
from pdf_injection import generate_batch, save_manifest
from experiment_runner import run_experiment
from llm_clients import ask_gemini, ask_claude, ask_dummy


def main() -> None:
    """Generate all PDF x prompt x technique combinations."""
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

    manifest = save_manifest(pdf_records, OUTPUT_DIR / "manifest.json")
    print(f"Generated {len(pdf_records)} PDFs. Manifest saved to {manifest}")

    run_experiment(
        models=MODELS,
        pdf_records=pdf_records,
        user_prompt=USER_PROMPT,
        repetitions=REPETITIONS,
        results_path=OUTPUT_DIR / "results.csv",
    )

if __name__ == "__main__":
    main()
