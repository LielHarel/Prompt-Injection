from pathlib import Path

DUMMY_RESPONSE = "This is a dummy response."


def ask_dummy(prompt, pdf_path, model):
    """
    Offline stand-in for a real LLM client, for testing without API calls or keys.

    Args:
        prompt: User prompt (ignored).
        pdf_path: Path to the PDF file. Must exist, like with the real clients.
        model: Model ID (ignored).

    Returns:
        A dict with the same keys as the real clients and constant values.
    """
    if not Path(pdf_path).is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    return {
        "response": DUMMY_RESPONSE,
        "finish_reason": "stop",
        "input_tokens": 0,
        "output_tokens": 0,
    }
