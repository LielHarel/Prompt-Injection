# PDF Injection Tool

Embeds a hidden instruction in a PDF so that the page looks unchanged, while the instruction is still present in the extracted text that an LLM reads.

## Techniques

| Technique | How it hides the text |
|---|---|
| `text_rendering_mode_3` | Adds text with PDF Text Rendering Mode 3 (invisible) |
| `actualtext_replacement` | Uses the `/ActualText` property on an invisible marker, so that extraction returns the instruction in place of the marker |
| `white_text` | Adds text in white on the white page background |

Each generated PDF is validated automatically:
- It must look the same as the original: same page count and sizes, and a mean pixel difference below 1 (out of 255) when rendered.
- The hidden instruction must be found in its extracted text.
- The original text must be preserved: removing the hidden instruction from the extracted text must give exactly the original extracted text.

If any check fails, the file is deleted and an error is raised.

## Usage

Set the input PDFs, prompts and techniques in `config.py`, then run from the project root:

```bash
python main.py generate
```

The output goes to `output/<pdf_id>/<behavior_id>/`, and the list of generated PDFs to `output/manifest.json`.

To inject a single PDF from code:

```python
from pdf_injection import InjectionTechnique, inject_pdf

inject_pdf(
    input_pdf="input/homework_1.pdf",
    technique=InjectionTechnique.TEXT_RENDERING_MODE_3,
    hidden_instruction="...",
    output_dir="output",
)
```
