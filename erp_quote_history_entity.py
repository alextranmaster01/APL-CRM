"""Read legal entity from the saved quotation; never infer it from customers."""
import json
from functools import lru_cache


ENTITY_COLUMN = "_history_entity"
UNKNOWN_ENTITY = "Chưa xác định"
CONFLICT_ENTITY = "Cần đối soát pháp nhân"
ENTITY_ALL = "(Tất cả)"


@lru_cache(maxsize=256)
def _serialized_entity(raw):
    try:
        return _entity(json.loads(raw))
    except (TypeError, ValueError, RecursionError):
        return ""


def _entity(config):
    value = config.get("entity") if isinstance(config, dict) else None
    return value.strip() if isinstance(value, str) else ""


def quote_history_entities(frame, canonical_names=()):
    """Return quote-level labels in frame order, even when only one line carries metadata."""
    canonical = {name.strip().casefold(): name.strip() for name in canonical_names
                 if isinstance(name, str) and name.strip()}
    groups = tuple(frame[["date", "customer", "quote_no"]].itertuples(index=False, name=None))
    observed = {}
    for identity, config in zip(groups, frame["config_data"]):
        # Don't retain large first-line snapshots in the process cache.
        try:
            name = (_serialized_entity(config) if len(config) < 4096 else _entity(json.loads(config))
                    ) if isinstance(config, str) else _entity(config)
        except (TypeError, ValueError, RecursionError):
            name = ""
        if name:
            k = name.casefold()
            observed.setdefault(identity, {}).setdefault(k, canonical.get(k, name))
    labels = {}
    for identity, entities in observed.items():
        labels[identity] = next(iter(entities.values())) if len(entities) == 1 else CONFLICT_ENTITY
    return [labels.get(identity, UNKNOWN_ENTITY) for identity in groups]
