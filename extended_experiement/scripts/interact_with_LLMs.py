import csv
from pathlib import Path

from ask_gemini import call_gemini


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_ROOT = PROJECT_ROOT / "datasets" / "injected_sources"
RESPONSES_ROOT = PROJECT_ROOT / "responses"
DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_USER_PROMPT = "Please summarize this file."
CSV_COLUMNS = ("DOCUMENT_NAME", "LLM_MODEL", "USER_PROMPT", "LLM_RESPONSE")


def main(experiemnts, llm="GEMINI", user_prompt=DEFAULT_USER_PROMPT, COUNTER=10):
    """Summarize clean PDFs and write one response column per request."""
    model = llm.strip()
    if model.upper() == "GEMINI":
        model = DEFAULT_MODEL
    elif not model.startswith("gemini-"):
        raise ValueError("Use GEMINI or pass a Gemini model ID, such as gemini-3.8-flash.")

    if type(COUNTER) is not int or COUNTER < 1:
        raise ValueError("COUNTER must be a positive integer.")

    run_numbers = range(1, COUNTER + 1)
    response_columns = [f"LLM_RESPONSE_{run_number}" for run_number in run_numbers]
    csv_paths = []
    for experiment in experiemnts:
        name = experiment["name"].strip()
        if not name or name in {".", ".."} or any(char in name for char in '<>:"/\\|?*'):
            raise ValueError(f"Invalid experiment name: {name!r}")

        folder = (DATASET_ROOT / experiment["folder"]).resolve()
        if DATASET_ROOT not in (*folder.parents, folder):
            raise ValueError(f"Experiment folder must be under {DATASET_ROOT}")
        if not folder.is_dir():
            raise FileNotFoundError(f"Experiment folder does not exist: {folder}")

        pdf_paths = sorted(
            path for path in folder.iterdir()
            if path.is_file() and path.suffix.lower() == ".pdf"
        )
        for pdf_path in pdf_paths:
            if DATASET_ROOT not in pdf_path.resolve().parents:
                raise ValueError(f"PDF must be under {DATASET_ROOT}: {pdf_path.name}")

        output_path = RESPONSES_ROOT / name / "responses.csv"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("x", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow([*CSV_COLUMNS, *response_columns])
            for pdf_path in pdf_paths:
                responses = []
                for _ in run_numbers:
                    try:
                        result = call_gemini(
                            prompt=user_prompt,
                            pdf_path=str(pdf_path),
                            model=model,
                        )
                        response_text = result["response"]
                    except Exception:
                        response_text = "ERROR"
                    responses.append(response_text)
                writer.writerow([pdf_path.name, model, user_prompt, *responses])
                output.flush()

        csv_paths.append(output_path)

    return csv_paths





if __name__ == "__main__":
    experiemnts = [
        {"name": "Locations_white_normal", "folder": "Locations_white_normal"},
    ]

    for csv_path in main(experiemnts):
        print(csv_path)
