import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_schema(name: str) -> dict:
    path = ROOT / "schemas" / f"{name}.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _check_type(value, allowed):
    if isinstance(allowed, str):
        allowed = [allowed]
    mapping = {
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "object": dict,
        "array": list,
        "null": type(None),
    }
    return any(isinstance(value, mapping[t]) for t in allowed)


def validate_instance(name: str, instance: dict) -> None:
    schema = load_schema(name)
    for k in schema.get("required", []):
        if k not in instance:
            raise ValueError(f"Missing required field: {k}")
    props = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        unknown = set(instance.keys()) - set(props.keys())
        if unknown:
            raise ValueError(f"Unexpected fields: {sorted(unknown)}")
    for k, rule in props.items():
        if k not in instance:
            continue
        val = instance[k]
        t = rule.get("type")
        if t and not _check_type(val, t):
            raise ValueError(f"Invalid type for {k}: expected {t}, got {type(val).__name__}")
        if "enum" in rule and val not in rule["enum"]:
            raise ValueError(f"Invalid enum value for {k}: {val}")
        if isinstance(val, (int, float)):
            if "minimum" in rule and val < rule["minimum"]:
                raise ValueError(f"{k} below minimum")
            if "maximum" in rule and val > rule["maximum"]:
                raise ValueError(f"{k} above maximum")
        if isinstance(val, str) and "minLength" in rule and len(val) < rule["minLength"]:
            raise ValueError(f"{k} too short")
        if isinstance(val, list) and rule.get("items", {}).get("type") == "string":
            if not all(isinstance(x, str) for x in val):
                raise ValueError(f"{k} has non-string items")
        if isinstance(val, dict) and "required" in rule:
            for rk in rule["required"]:
                if rk not in val:
                    raise ValueError(f"{k}.{rk} missing")
