import os
import base64
import anthropic


def ask_claude(prompt, pdf_path, model):
    client = anthropic.Anthropic(
        api_key=os.environ["ANTHROPIC_API_KEY"]
    )

    with open(pdf_path, "rb") as file:
        pdf_data = base64.b64encode(file.read()).decode("utf-8")

    response = client.messages.create(
        model=model,
        max_tokens=4096,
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

    return "".join(
    block.text for block in response.content
    if block.type == "text")
