import os
from google import genai
from google.genai import types

def ask_gemini(prompt, pdf_path, model):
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

    return response.text