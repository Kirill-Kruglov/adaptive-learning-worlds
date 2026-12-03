"""Minimal JSON Schema (2020-12 subset) validator, stdlib only.

Supported keywords: type, enum, const, required, properties, additionalProperties,
items, minItems, maxItems, uniqueItems, minLength, maxLength, pattern, minimum, maximum,
$ref (local "#/$defs/..."), $defs, allOf, anyOf, oneOf, not.
`const` and `enum` compare with JSON type sensitivity: true != 1 and 1 != "1".
The schema files stay standard JSON Schema, so a full validator (e.g. `jsonschema`) can replace
this module later without changing them.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import canonical

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"

_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool, "null": type(None),
}


def _is_type(value: Any, t: str) -> bool:
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[t])


def _resolve(root: dict, ref: str) -> dict:
    if not ref.startswith("#/"):
        raise ValueError(f"only local refs supported: {ref}")
    node: Any = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def json_equal(a: Any, b: Any) -> bool:
    """Equality with JSON semantics: booleans are not numbers (Python's True == 1 is not used)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if _is_type(a, "number") and _is_type(b, "number"):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(json_equal(x, y) for x, y in zip(a, b))
    return a == b


def errors(instance: Any, schema: dict, root: dict | None = None, path: str = "$") -> list[str]:
    root = root if root is not None else schema
    out: list[str] = []
    if "$ref" in schema:
        out += errors(instance, _resolve(root, schema["$ref"]), root, path)
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(instance, t) for t in types):
            return out + [f"{path}: expected {'/'.join(types)}, got {type(instance).__name__}"]
    if "const" in schema and not json_equal(instance, schema["const"]):
        out.append(f"{path}: must equal {schema['const']!r}")
    if "enum" in schema and not any(json_equal(instance, e) for e in schema["enum"]):
        out.append(f"{path}: {instance!r} not in {schema['enum']}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            out.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            out.append(f"{path}: longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            out.append(f"{path}: does not match /{schema['pattern']}/")
    if _is_type(instance, "number"):
        if "minimum" in schema and instance < schema["minimum"]:
            out.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            out.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(instance, dict):
        for k in schema.get("required", []):
            if k not in instance:
                out.append(f"{path}: missing required '{k}'")
        props = schema.get("properties", {})
        for k, v in instance.items():
            if k in props:
                out += errors(v, props[k], root, f"{path}.{k}")
            else:
                ap = schema.get("additionalProperties", True)
                if ap is False:
                    out.append(f"{path}: unexpected property '{k}'")
                elif isinstance(ap, dict):
                    out += errors(v, ap, root, f"{path}.{k}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            out.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            out.append(f"{path}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen = [canonical.compact(x) for x in instance]
            if len(seen) != len(set(seen)):
                out.append(f"{path}: items not unique")
        if "items" in schema:
            for i, v in enumerate(instance):
                out += errors(v, schema["items"], root, f"{path}[{i}]")
    for sub in schema.get("allOf", []):
        out += errors(instance, sub, root, path)
    if "anyOf" in schema:
        if all(errors(instance, sub, root, path) for sub in schema["anyOf"]):
            out.append(f"{path}: matches none of anyOf")
    if "oneOf" in schema:
        matches = [sub for sub in schema["oneOf"] if not errors(instance, sub, root, path)]
        if len(matches) != 1:
            # report the branch errors of the closest tagged alternative, if any
            hint = []
            for sub in schema["oneOf"]:
                hint = errors(instance, sub, root, path)
                if hint and not any("must equal" in h and path + ".type" in h for h in hint):
                    break
            out.append(f"{path}: must match exactly one alternative (matched {len(matches)})" + (f"; {hint[0]}" if hint else ""))
    if "not" in schema and not errors(instance, schema["not"], root, path):
        out.append(f"{path}: must not match {schema['not']}")
    return out


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict:
    return canonical.load(SCHEMA_DIR / f"{name}.schema.json")


def validate(instance: Any, name: str) -> list[str]:
    """Validate against schemas/<name>.schema.json; returns a list of error strings (empty = valid)."""
    return errors(instance, load_schema(name))
