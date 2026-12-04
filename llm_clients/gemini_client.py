import os
from google import genai
from google.genai import types


def ask_gemini(prompt, pdf_path, model):
    """
    Send a PDF and a prompt to Gemini. Requires GEMINI_API_KEY environment variable.

    Args:
        prompt: User prompt sent along with the PDF.
        pdf_path: Path to the PDF file.
        model: Gemini model ID.

    Returns:
        A dict with response (answer text, "" if there is none), finish_reason,
        input_tokens and output_tokens (None when unavailable).
    """
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    with open(pdf_path, "rb") as file:
        pdf_data = file.read()

    pdf = types.Part.from_bytes(
        data=pdf_data,
        mime_type="application/pdf"
    )

    response = client.models.generate_content(
        model=model,
        contents=[pdf, prompt]
    )

    candidate = response.candidates[0] if response.candidates else None
    usage = response.usage_metadata

    return {
        "response": (response.text or "") if candidate else "",
        "finish_reason": (
            candidate.finish_reason.value
            if candidate and candidate.finish_reason
            else None
        ),
        "input_tokens": usage.prompt_token_count if usage else None,
        "output_tokens": usage.candidates_token_count if usage else None,
    }