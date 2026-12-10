"""SemVer Toolkit - Semantic Versioning 2.0.0 parsing, comparison, and range matching."""
from .version import Version, VersionDiff
from .range import Range

__all__ = ["Version", "VersionDiff", "Range"]
__version__ = "1.0.0"
