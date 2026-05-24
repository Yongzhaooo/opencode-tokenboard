"""Parse model JSON column to extract providerID, modelID, variant."""
from typing import Optional, NamedTuple
import json


class ParsedModel(NamedTuple):
    provider_id: str
    model_id: str
    variant: Optional[str]


def parse_model(model_json: str) -> ParsedModel:
    """Extract (provider_id, model_id, variant) from opencode session.model JSON."""
    if not model_json:
        return ParsedModel("unknown", "unknown", None)
    try:
        obj = json.loads(model_json)
        return ParsedModel(
            provider_id=obj.get("providerID", "unknown"),
            model_id=obj.get("id", "unknown"),
            variant=obj.get("variant"),
        )
    except (json.JSONDecodeError, TypeError):
        return ParsedModel("unknown", "unknown", None)
