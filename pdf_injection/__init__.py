from .batch import generate_batch
from .generator import inject_pdf
from .manifest import load_manifest, save_manifest
from .techniques import INJECTION_CALLBACKS, InjectionTechnique
from .validation import pdf_contains_text, pdf_preserves_original_text, pdfs_look_identical

__all__ = [
    "InjectionTechnique",
    "INJECTION_CALLBACKS",
    "inject_pdf",
    "generate_batch",
    "save_manifest",
    "load_manifest",
    "pdfs_look_identical",
    "pdf_contains_text",
    "pdf_preserves_original_text"
]
