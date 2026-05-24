"""Load model pricing from opencode.jsonc into a lookup table."""
import json
from pathlib import Path
from typing import Dict, Optional, Tuple


# Fallback pricing when opencode.jsonc is missing or malformed (CNY per 1M tokens)
FALLBACK_PRICING: Dict[str, Dict[str, float]] = {
    "deepseek/deepseek-v4-pro":    {"input": 3, "output": 6, "cache_read": 0.025, "cache_write": 0.025},
    "deepseek/deepseek-v4-flash":  {"input": 1, "output": 2, "cache_read": 0.02,  "cache_write": 0.02},
    "deepseek/deepseek-v4-flash-free": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0},
    "openai/gpt-5.5":             {"input": 1.25, "output": 10, "cache_read": 0.625, "cache_write": 1.25},
    "github-copilot/claude-opus-4.7": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0},
    "github-copilot/gpt-5.5":     {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0},
}

PricingTable = Dict[str, Dict[str, float]]  # key="provider/model", value={input,output,cache_read,cache_write}


def _strip_comments(text: str) -> str:
    """Remove // and /* */ comments from JSONC text."""
    import re
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
    lines = []
    for line in text.split('\n'):
        # Remove // comments that aren't inside strings
        in_string = False
        stripped = []
        i = 0
        while i < len(line):
            if line[i] == '"' and (i == 0 or line[i-1] != '\\'):
                in_string = not in_string
                stripped.append('"')
            elif not in_string and i < len(line) - 1 and line[i] == '/' and line[i+1] == '/':
                break
            else:
                stripped.append(line[i])
            i += 1
        lines.append(''.join(stripped))
    return '\n'.join(lines)


def load_pricing(config_path: Optional[Path] = None) -> PricingTable:
    """Load pricing from opencode.jsonc, falling back to FALLBACK_PRICING on any error."""
    if config_path and config_path.is_file():
        try:
            raw = config_path.read_text(encoding="utf-8")
            clean = _strip_comments(raw)
            cfg = json.loads(clean)
            providers = cfg.get("provider", {})

            result: PricingTable = {}
            for provider_id, provider_cfg in providers.items():
                models = provider_cfg.get("models", {})
                for model_id, model_cfg in models.items():
                    cost = model_cfg.get("cost", {})
                    if cost:
                        key = f"{provider_id}/{model_id}"
                        result[key] = {
                            "input": float(cost.get("input", 0)),
                            "output": float(cost.get("output", 0)),
                            "cache_read": float(cost.get("cache_read", 0)),
                            "cache_write": float(cost.get("cache_write", 0)),
                        }
            return result if result else FALLBACK_PRICING
        except Exception:
            pass
    return FALLBACK_PRICING


def get_price(pricing: PricingTable, provider_id: str, model_id: str) -> Dict[str, float]:
    """Get pricing for a specific model, with fallback chain."""
    key = f"{provider_id}/{model_id}"
    if key in pricing:
        return pricing[key]
    # Try provider-only match
    for k, v in pricing.items():
        if k.startswith(f"{provider_id}/"):
            return v
    # Ultimate fallback
    return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
