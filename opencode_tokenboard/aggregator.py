"""Aggregation logic: build board and DeepSeek payloads from session data."""
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any

from .providers import parse_model
from .pricing import PricingTable, get_price

CST = timezone(timedelta(hours=8))


@dataclass
class SessionRow:
    """Processed session data extracted from DB row."""
    agent: str
    provider_id: str
    model_id: str
    variant: Optional[str]
    cost: float
    tokens_input: int
    tokens_output: int
    tokens_cache_read: int
    tokens_cache_write: int


def _process_sessions(raw_sessions: List[Dict[str, Any]]) -> List[SessionRow]:
    rows = []
    for s in raw_sessions:
        parsed = parse_model(s.get("model", ""))
        rows.append(SessionRow(
            agent=s.get("agent", "unknown"),
            provider_id=parsed.provider_id,
            model_id=parsed.model_id,
            variant=parsed.variant,
            cost=float(s.get("cost", 0) or 0),
            tokens_input=int(s.get("tokens_input", 0) or 0),
            tokens_output=int(s.get("tokens_output", 0) or 0),
            tokens_cache_read=int(s.get("tokens_cache_read", 0) or 0),
            tokens_cache_write=int(s.get("tokens_cache_write", 0) or 0),
        ))
    return rows


def _safe_hit_rate(cache_read: int, total_input: int) -> float:
    if total_input + cache_read == 0:
        return 0.0
    return round(cache_read / (total_input + cache_read) * 100, 1)


def _compact_num(n: float) -> str:
    """Format large numbers succinctly."""
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(int(n))


def build_board_payload(
    raw_sessions: List[Dict[str, Any]],
    pricing: PricingTable,
    now: Optional[datetime] = None,
) -> dict:
    """Build the multi-provider board JSON payload."""
    rows = _process_sessions(raw_sessions)
    tz = now.tzinfo if now else CST
    now = now or datetime.now(CST)

    # Per-provider aggregation
    providers: Dict[str, dict] = {}
    for r in rows:
        pid = r.provider_id
        if pid not in providers:
            providers[pid] = {
                "id": pid,
                "sessions": 0,
                "cost": 0.0,
                "tokens_in": 0,
                "tokens_out": 0,
                "tokens_total": 0,
                "cache_read": 0,
                "cache_write": 0,
            }
        p = providers[pid]
        p["sessions"] += 1
        p["cost"] += r.cost
        p["tokens_in"] += r.tokens_input
        p["tokens_out"] += r.tokens_output
        p["tokens_total"] += r.tokens_input + r.tokens_output
        p["cache_read"] += r.tokens_cache_read
        p["cache_write"] += r.tokens_cache_write

    for p in providers.values():
        p["hit_rate"] = _safe_hit_rate(p["cache_read"], p["tokens_in"])
        p["cost"] = round(p["cost"], 4)

    # Per-agent × provider matrix
    agent_matrix: Dict[str, Dict[str, dict]] = {}
    for r in rows:
        agent_matrix.setdefault(r.agent, {}).setdefault(r.provider_id, {
            "sessions": 0, "cost": 0.0, "tokens_total": 0,
        })
        a = agent_matrix[r.agent][r.provider_id]
        a["sessions"] += 1
        a["cost"] += r.cost
        a["tokens_total"] += r.tokens_input + r.tokens_output
    for agent_data in agent_matrix.values():
        for pdata in agent_data.values():
            pdata["cost"] = round(pdata["cost"], 4)

    # Per-model breakdown
    models: Dict[str, dict] = {}
    for r in rows:
        key = f"{r.provider_id}/{r.model_id}"
        if key not in models:
            models[key] = {
                "provider": r.provider_id, "model": r.model_id,
                "sessions": 0, "cost": 0.0,
                "tokens_in": 0, "tokens_out": 0,
                "cache_read": 0, "cache_write": 0,
            }
        m = models[key]
        m["sessions"] += 1
        m["cost"] += r.cost
        m["tokens_in"] += r.tokens_input
        m["tokens_out"] += r.tokens_output
        m["cache_read"] += r.tokens_cache_read
        m["cache_write"] += r.tokens_cache_write

    for m in models.values():
        m["hit_rate"] = _safe_hit_rate(m["cache_read"], m["tokens_in"])
        m["cost"] = round(m["cost"], 4)

    total_sessions = len(rows)
    total_cost = round(sum(r.cost for r in rows), 4)
    total_tokens = sum(r.tokens_input + r.tokens_output for r in rows)
    total_cache_read = sum(r.tokens_cache_read for r in rows)
    total_cache_write = sum(r.tokens_cache_write for r in rows)

    return {
        "updated": now.astimezone(CST).strftime("%m/%d %H:%M:%S"),
        "range": "all",
        "providers": sorted(providers.values(), key=lambda x: x["cost"], reverse=True),
        "agents": [
            {"agent": agent, "by_provider": provs}
            for agent, provs in sorted(agent_matrix.items())
        ],
        "models": sorted(models.values(), key=lambda x: x["tokens_in"], reverse=True),
        "totals": {
            "sessions": total_sessions,
            "cost": total_cost,
            "tokens_total": total_tokens,
            "cache_read": total_cache_read,
            "cache_write": total_cache_write,
            "hit_rate": _safe_hit_rate(total_cache_read,
                sum(r.tokens_input for r in rows)),
        },
    }


def build_ds_payload(
    raw_sessions: List[Dict[str, Any]],
    pricing: PricingTable,
    balance: Optional[float],
    now: Optional[datetime] = None,
) -> dict:
    """Build the DeepSeek-only panel JSON payload (Hermes-compatible shape)."""
    rows = _process_sessions(raw_sessions)
    # Filter to DeepSeek only
    ds_rows = [r for r in rows if "deepseek" in r.provider_id.lower()]
    tz = now.tzinfo if now else CST
    now = now or datetime.now(CST)

    sessions = []
    by_model: Dict[str, dict] = {}
    total_in, total_out, total_cache_r, total_cache_w = 0, 0, 0, 0

    for r in ds_rows:
        sessions.append({
            "agent": r.agent,
            "model": r.model_id,
            "cost": round(r.cost, 4),
            "tokens_in": r.tokens_input,
            "tokens_out": r.tokens_output,
            "cache_read": r.tokens_cache_read,
            "cache_write": r.tokens_cache_write,
            "hit_rate": _safe_hit_rate(r.tokens_cache_read, r.tokens_input),
        })
        total_in += r.tokens_input
        total_out += r.tokens_output
        total_cache_r += r.tokens_cache_read
        total_cache_w += r.tokens_cache_write

        mid = r.model_id
        if mid not in by_model:
            by_model[mid] = {"model": mid, "sessions": 0, "cost": 0.0,
                             "tokens_in": 0, "tokens_out": 0,
                             "cache_read": 0, "cache_write": 0}
        by_model[mid]["sessions"] += 1
        by_model[mid]["cost"] += r.cost
        by_model[mid]["tokens_in"] += r.tokens_input
        by_model[mid]["tokens_out"] += r.tokens_output
        by_model[mid]["cache_read"] += r.tokens_cache_read
        by_model[mid]["cache_write"] += r.tokens_cache_write

    for m in by_model.values():
        m["cost"] = round(m["cost"], 4)
        m["hit_rate"] = _safe_hit_rate(m["cache_read"], m["tokens_in"])

    return {
        "updated": now.astimezone(CST).strftime("%m/%d %H:%M:%S"),
        "balance": balance,
        "totals": {
            "sessions": len(ds_rows),
            "cost": round(sum(r.cost for r in ds_rows), 4),
            "tokens_in": total_in,
            "tokens_out": total_out,
            "tokens_total": total_in + total_out,
            "cache_read": total_cache_r,
            "cache_write": total_cache_w,
            "hit_rate": _safe_hit_rate(total_cache_r, total_in),
        },
        "sessions": sessions,
        "models": sorted(by_model.values(), key=lambda x: x["tokens_in"], reverse=True),
    }
