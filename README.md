# opencode Token Board

Multi-provider token usage dashboard for [openCode](https://opencode.ai) + [oh-my-openagent](https://github.com/code-yeongyu/oh-my-openagent).

Two panels, one server, zero dependencies (Python 3.10+ stdlib only).

## Quick Start

```powershell
# Start server and open board in browser
.\scripts\TokenBoard.bat

# Or open DeepSeek panel only
.\scripts\DS-Panel-OC.bat
```

Or manually:

```powershell
py -m opencode_tokenboard
# → http://127.0.0.1:18931/board (multi-provider board)
# → http://127.0.0.1:18931/ds    (DeepSeek panel)
```

## Panels

| Panel | URL | Size | Shows |
|-------|-----|------|-------|
| **Multi-Provider Board** | `/board` | ~960px | All providers (DeepSeek/OpenAI/Copilot), agent×provider matrix, model breakdown |
| **DeepSeek Standalone** | `/ds` | ~420px | DeepSeek-specific: balance, cache hit rate, model chips, session list |

## Data Sources

| Source | Usage |
|--------|-------|
| `~\.local\share\opencode\opencode.db` | Session data (read-only) |
| `~\.config\opencode\opencode.jsonc` | Model pricing |
| `~\.local\share\opencode\auth.json` | DeepSeek API key (for balance) |
| `api.deepseek.com/user/balance` | Real-time balance (CNY) |

## Environment Overrides

| Variable | Default |
|----------|---------|
| `OPENCODE_DB` | `~/.local/share/opencode/opencode.db` |
| `OPENCODE_AUTH` | `~/.local/share/opencode/auth.json` |
| `OPENCODE_CONFIG` | `~/.config/opencode/opencode.jsonc` |
| `TOKENBOARD_PORT` | `18931` |
| `DEEPSEEK_API_KEY` | (from auth.json if not set) |

## Notes

- Connection to opencode.db uses read-only URI mode (`mode=ro`) — never blocks opencode.
- DeepSeek prices loaded from your opencode.jsonc provider config (CNY).
- Copilot uses enterprise plan — all costs = 0, shown as "Enterprise" badge.
- OpenAI shows "ChatGPT Plus" badge; no balance API available — links to platform.openai.com/usage.
