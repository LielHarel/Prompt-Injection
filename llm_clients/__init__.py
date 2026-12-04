"""
Clients that send a PDF and a prompt to an LLM and return its answer.
Each ask_* function returns a dict: response, finish_reason, input_tokens, output_tokens.
"""
from .gemini_client import ask_gemini
from .claude_client import ask_claude
from .dummy_client import ask_dummy

__all__ = ["ask_gemini", "ask_claude", "ask_dummy"]