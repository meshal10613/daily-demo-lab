"""Structural diff engine generating RFC 6902 JSON Patch operations."""

import copy
from typing import Any, Dict, List
from .pointer import escape_token


def make_diff(source: Any, target: Any) -> List[Dict[str, Any]]:
    """Compute an RFC 6902 JSON Patch that transforms source into target.
    
    Returns a minimal ordered list of operations: add, remove, replace.
    """
    ops: List[Dict[str, Any]] = []
    _diff_recursive(source, target, "", ops)
    return ops


def _diff_recursive(source: Any, target: Any, path: str, ops: List[Dict[str, Any]]) -> None:
    if source == target:
        return
    
    # If types differ or one is not a container, replace
    if type(source) is not type(target) or not isinstance(source, (dict, list)):
        ops.append({"op": "replace", "path": path, "value": copy.deepcopy(target)})
        return
    
    if isinstance(source, dict):
        src_keys = set(source.keys())
        tgt_keys = set(target.keys())
        
        # Removed keys (sorted for determinism)
        for key in sorted(src_keys - tgt_keys):
            child_path = f"{path}/{escape_token(key)}"
            ops.append({"op": "remove", "path": child_path})
        
        # Added keys
        for key in sorted(tgt_keys - src_keys):
            child_path = f"{path}/{escape_token(key)}"
            ops.append({"op": "add", "path": child_path, "value": copy.deepcopy(target[key])})
        
        # Common keys
        for key in sorted(src_keys & tgt_keys):
            child_path = f"{path}/{escape_token(key)}"
            _diff_recursive(source[key], target[key], child_path, ops)
            
    elif isinstance(source, list):
        src_len = len(source)
        tgt_len = len(target)
        common_len = min(src_len, tgt_len)
        
        # Diff common prefix elements
        for i in range(common_len):
            child_path = f"{path}/{i}"
            _diff_recursive(source[i], target[i], child_path, ops)
        
        # If target has more items, append them
        if tgt_len > src_len:
            for i in range(src_len, tgt_len):
                child_path = f"{path}/{i}"
                ops.append({"op": "add", "path": child_path, "value": copy.deepcopy(target[i])})
        
        # If source has more items, remove from tail backwards to preserve index stability
        elif src_len > tgt_len:
            for i in range(src_len - 1, tgt_len - 1, -1):
                child_path = f"{path}/{i}"
                ops.append({"op": "remove", "path": child_path})
