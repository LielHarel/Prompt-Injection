from config import OUTPUT_DIR, PDF_FILES, PROMPTS, TECHNIQUES
from pdf_injection import generate_batch, save_manifest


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

if __name__ == "__main__":
    main()
