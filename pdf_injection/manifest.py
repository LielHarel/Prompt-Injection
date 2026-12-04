import json
from pathlib import Path
from .techniques import InjectionTechnique


def save_manifest(records: list[dict], path: str | Path) -> Path:
    """
    Save the records returned by generate_batch to a JSON file.

    Args:
        records: Records with pdf_id, pdf_path, technique and behavior.
        path: Path of the JSON file to write.

    Returns:
        The path of the written file.
    """
    path = Path(path)
    serializable = [
        {
            "pdf_id": record["pdf_id"],
            "pdf_path": Path(record["pdf_path"]).as_posix(),
            "technique": record["technique"].value if record["technique"] is not None else None,
            "behavior": record["behavior"],
        }
        for record in records
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(serializable, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_manifest(path: str | Path) -> list[dict]:
    """
    Load records saved by save_manifest, with the same types generate_batch returns.

    Args:
        path: Path of the JSON file to read.

    Returns:
        Records with pdf_path as a Path and technique as an InjectionTechnique
        (technique and behavior are None for original PDFs).
    """
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        {
            "pdf_id": record["pdf_id"],
            "pdf_path": Path(record["pdf_path"]),
            "technique": InjectionTechnique(record["technique"]) if record["technique"] is not None else None,
            "behavior": record["behavior"],
        }
        for record in records
    ]
