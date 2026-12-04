import os
import base64
import anthropic


def ask_claude(prompt, pdf_path, model):
    """
    Send a PDF and a prompt to Claude. Requires ANTHROPIC_API_KEY environment variable.

    Args:
        prompt: User prompt sent along with the PDF.
        pdf_path: Path to the PDF file.
        model: Claude model ID.

    Returns:
        A dict with response (answer text), finish_reason (stop reason),
        input_tokens and output_tokens.
    """
    client = anthropic.Anthropic(
        api_key=os.environ["ANTHROPIC_API_KEY"]
    )

    with open(pdf_path, "rb") as file:
        pdf_data = base64.b64encode(file.read()).decode("utf-8")

    response = client.messages.create(
        model=model,
        max_tokens=16384,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_data
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ]
    )

    answer = "".join(block.text for block in response.content if block.type == "text")

    return {
        "response": answer,
        "finish_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }
