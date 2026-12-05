"""RFC 6901 JSON Pointer implementation."""

from typing import Any, List, Tuple
from .exceptions import InvalidPointerError, PointerNotFoundError


def escape_token(token: str) -> str:
    """Escape a reference token according to RFC 6901 (~ -> ~0, / -> ~1)."""
    return str(token).replace("~", "~0").replace("/", "~1")


def unescape_token(token: str) -> str:
    """Unescape a reference token according to RFC 6901 (~1 -> /, ~0 -> ~)."""
    return token.replace("~1", "/").replace("~0", "~")


def parse_pointer(pointer: str) -> List[str]:
    """Parse a JSON Pointer string into a list of decoded reference tokens."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise InvalidPointerError(f"Pointer must begin with '/', got {pointer!r}")
    raw_tokens = pointer.split("/")[1:]
    return [unescape_token(t) for t in raw_tokens]


def format_pointer(tokens: List[str]) -> str:
    """Format a list of tokens into a JSON Pointer string."""
    if not tokens:
        return ""
    return "/" + "/".join(escape_token(t) for t in tokens)


def _parse_array_index(token: str, length: int, allow_end: bool = False) -> int:
    """Parse and validate an array index according to RFC 6901 rules."""
    if allow_end and token == "-":
        return length
    if not token.isdigit():
        raise PointerNotFoundError(f"Array index must be numeric integer, got {token!r}")
    if len(token) > 1 and token.startswith("0"):
        raise PointerNotFoundError(f"Array index must not have leading zeros: {token!r}")
    idx = int(token)
    limit = length + (1 if allow_end else 0)
    if idx < 0 or idx >= limit:
        raise PointerNotFoundError(f"Array index {idx} out of range [0, {limit - 1}]")
    return idx


def resolve_pointer(doc: Any, pointer: str) -> Any:
    """Resolve a JSON Pointer against a document and return the target value."""
    tokens = parse_pointer(pointer)
    current = doc
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise PointerNotFoundError(f"Key {token!r} not found in object")
            current = current[token]
        elif isinstance(current, list):
            idx = _parse_array_index(token, len(current), allow_end=False)
            current = current[idx]
        else:
            raise PointerNotFoundError(f"Cannot traverse into primitive {type(current).__name__} with token {token!r}")
    return current


def resolve_parent_and_token(doc: Any, pointer: str, allow_end: bool = False) -> Tuple[Any, Any]:
    """Resolve the parent container and the final token of a pointer.
    
    Returns:
        (parent_container, last_token_or_parsed_index)
    """
    tokens = parse_pointer(pointer)
    if not tokens:
        raise InvalidPointerError("Cannot resolve parent of root pointer ''")
    
    parent = doc
    for token in tokens[:-1]:
        if isinstance(parent, dict):
            if token not in parent:
                raise PointerNotFoundError(f"Path segment {token!r} does not exist")
            parent = parent[token]
        elif isinstance(parent, list):
            idx = _parse_array_index(token, len(parent), allow_end=False)
            parent = parent[idx]
        else:
            raise PointerNotFoundError(f"Cannot traverse into primitive {type(parent).__name__}")
    
    last_token = tokens[-1]
    if isinstance(parent, list):
        target_key = _parse_array_index(last_token, len(parent), allow_end=allow_end)
    elif isinstance(parent, dict):
        target_key = last_token
    else:
        raise PointerNotFoundError(f"Target parent is not a container: {type(parent).__name__}")
    
    return parent, target_key


def set_pointer(doc: Any, pointer: str, value: Any) -> Any:
    """Set a value at the location identified by pointer in doc (in-place mutation).
    
    If pointer is '', replaces root and returns value.
    Otherwise mutates doc and returns doc.
    """
    tokens = parse_pointer(pointer)
    if not tokens:
        return value
    
    parent, key = resolve_parent_and_token(doc, pointer, allow_end=True)
    if isinstance(parent, list):
        if key == len(parent):
            parent.append(value)
        else:
            parent.insert(key, value)
    else:
        parent[key] = value
    return doc


def delete_pointer(doc: Any, pointer: str) -> Any:
    """Remove the value at the location identified by pointer in doc (in-place mutation)."""
    tokens = parse_pointer(pointer)
    if not tokens:
        raise InvalidPointerError("Cannot delete root document via pointer")
    
    parent, key = resolve_parent_and_token(doc, pointer, allow_end=False)
    if isinstance(parent, list):
        del parent[key]
    else:
        if key not in parent:
            raise PointerNotFoundError(f"Key {key!r} not found for deletion")
        del parent[key]
    return doc
