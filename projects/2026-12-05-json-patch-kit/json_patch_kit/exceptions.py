"""Custom exceptions for JSON Pointer and JSON Patch operations."""


class JsonPatchKitError(Exception):
    """Base exception for json-patch-kit."""
    pass


class JsonPointerError(JsonPatchKitError):
    """Base exception for JSON Pointer errors."""
    pass


class InvalidPointerError(JsonPointerError):
    """Raised when a pointer string is syntactically invalid."""
    pass


class PointerNotFoundError(JsonPointerError):
    """Raised when a pointer target does not exist in the document."""
    pass


class JsonPatchError(JsonPatchKitError):
    """Base exception for JSON Patch execution errors."""
    pass


class PatchTestFailedError(JsonPatchError):
    """Raised when a 'test' operation in a patch fails."""
    pass
