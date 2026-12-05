"""RFC 6902 JSON Patch implementation."""

import copy
from typing import Any, Dict, List
from .exceptions import JsonPatchError, PatchTestFailedError, PointerNotFoundError
from .pointer import parse_pointer, resolve_pointer, resolve_parent_and_token


def apply_op(doc: Any, op_dict: Dict[str, Any]) -> Any:
    """Apply a single RFC 6902 operation dict to doc in-place and return the updated doc."""
    if not isinstance(op_dict, dict):
        raise JsonPatchError(f"Operation must be an object, got {type(op_dict).__name__}")
    
    op = op_dict.get("op")
    if not op:
        raise JsonPatchError("Operation object missing 'op' member")
    
    path = op_dict.get("path")
    if path is None:
        raise JsonPatchError(f"Operation '{op}' missing 'path' member")
    
    tokens = parse_pointer(path)
    
    if op == "add":
        if "value" not in op_dict:
            raise JsonPatchError("Operation 'add' missing 'value' member")
        val = copy.deepcopy(op_dict["value"])
        if not tokens:
            return val
        parent, key = resolve_parent_and_token(doc, path, allow_end=True)
        if isinstance(parent, list):
            if key == len(parent):
                parent.append(val)
            else:
                parent.insert(key, val)
        else:
            parent[key] = val
        return doc
    
    elif op == "remove":
        if not tokens:
            raise JsonPatchError("Cannot remove root document")
        parent, key = resolve_parent_and_token(doc, path, allow_end=False)
        if isinstance(parent, list):
            del parent[key]
        else:
            if key not in parent:
                raise PointerNotFoundError(f"Key {key!r} not found for removal")
            del parent[key]
        return doc
    
    elif op == "replace":
        if "value" not in op_dict:
            raise JsonPatchError("Operation 'replace' missing 'value' member")
        val = copy.deepcopy(op_dict["value"])
        if not tokens:
            return val
        # RFC 6902: Target location MUST exist for replace
        parent, key = resolve_parent_and_token(doc, path, allow_end=False)
        if isinstance(parent, list):
            parent[key] = val
        else:
            if key not in parent:
                raise PointerNotFoundError(f"Target path {path!r} does not exist to replace")
            parent[key] = val
        return doc
    
    elif op == "move":
        from_path = op_dict.get("from")
        if from_path is None:
            raise JsonPatchError("Operation 'move' missing 'from' member")
        if from_path == path:
            return doc
        # Cannot move root or move ancestor into descendant
        if not parse_pointer(from_path):
            raise JsonPatchError("Cannot move root document")
        if path.startswith(from_path + "/"):
            raise JsonPatchError(f"Cannot move parent {from_path!r} into child {path!r}")
        
        val = resolve_pointer(doc, from_path)
        doc = apply_op(doc, {"op": "remove", "path": from_path})
        doc = apply_op(doc, {"op": "add", "path": path, "value": val})
        return doc
    
    elif op == "copy":
        from_path = op_dict.get("from")
        if from_path is None:
            raise JsonPatchError("Operation 'copy' missing 'from' member")
        val = resolve_pointer(doc, from_path)
        return apply_op(doc, {"op": "add", "path": path, "value": copy.deepcopy(val)})
    
    elif op == "test":
        if "value" not in op_dict:
            raise JsonPatchError("Operation 'test' missing 'value' member")
        expected = op_dict["value"]
        try:
            actual = resolve_pointer(doc, path)
        except PointerNotFoundError as e:
            raise PatchTestFailedError(f"Path {path!r} not found during test: {e}") from e
        if actual != expected:
            raise PatchTestFailedError(
                f"Test operation failed at path {path!r}. Expected {expected!r}, got {actual!r}"
            )
        return doc
    
    else:
        raise JsonPatchError(f"Unsupported operation: {op!r}")


def apply_patch(doc: Any, patch: List[Dict[str, Any]], in_place: bool = False) -> Any:
    """Apply a list of RFC 6902 operations to doc.
    
    Args:
        doc: Base JSON document (dict, list, or primitive).
        patch: List of operation dictionaries.
        in_place: If False, operates on a deep copy of doc.
    
    Returns:
        The updated document after applying all operations in order.
    """
    if not isinstance(patch, list):
        raise JsonPatchError(f"Patch must be a list of operations, got {type(patch).__name__}")
    
    working_doc = doc if in_place else copy.deepcopy(doc)
    for op_dict in patch:
        working_doc = apply_op(working_doc, op_dict)
    return working_doc
