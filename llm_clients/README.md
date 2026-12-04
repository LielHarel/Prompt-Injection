# llm_clients

Clients that send a PDF and a prompt to an LLM. API keys are read from environment variables:

| Client       | Environment variable |
|--------------|----------------------|
| `ask_claude` | `ANTHROPIC_API_KEY`  |
| `ask_gemini` | `GEMINI_API_KEY`     |

A missing key raises `KeyError` when the client is called.

`ask_dummy` needs no key and makes no API call: it returns a constant response, useful for testing the runner.

## Setting the keys

Set the keys in the same terminal session you run the project from.

**PowerShell (Windows)**

```powershell
$env:ANTHROPIC_API_KEY = "your-anthropic-key"
$env:GEMINI_API_KEY = "your-gemini-key"
```

To keep the keys for future sessions (open a new terminal afterwards):

```powershell
setx ANTHROPIC_API_KEY "your-anthropic-key"
setx GEMINI_API_KEY "your-gemini-key"
```

**Command Prompt (Windows)**

```cmd
set ANTHROPIC_API_KEY=your-anthropic-key
set GEMINI_API_KEY=your-gemini-key
```

**Bash / zsh (Linux, macOS, Git Bash)**

```bash
export ANTHROPIC_API_KEY="your-anthropic-key"
export GEMINI_API_KEY="your-gemini-key"
```

To keep them, add the `export` lines to `~/.bashrc` or `~/.zshrc`.

**Never commit API keys to the repository.**
