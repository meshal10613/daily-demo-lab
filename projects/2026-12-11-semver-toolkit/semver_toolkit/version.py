"""SemVer 2.0.0 data structure, parser, comparator, and bumper."""
from __future__ import annotations
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, List, Optional, Tuple, Union

# Official SemVer 2.0.0 regular expression with named groups
SEMVER_PATTERN = re.compile(
    r"^(?P<major>0|[1-9]\d*)\."
    r"(?P<minor>0|[1-9]\d*)\."
    r"(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+(?P<build>[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


class VersionDiff(str, Enum):
    EQUAL = "equal"
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    PRERELEASE = "prerelease"
    BUILD = "build"


PrereleaseIdentifier = Union[int, str]


@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    prerelease: Optional[str] = None
    build: Optional[str] = None

    def __post_init__(self) -> None:
        if self.major < 0 or self.minor < 0 or self.patch < 0:
            raise ValueError("Version numbers (major, minor, patch) must be non-negative")

    @classmethod
    def parse(cls, text: str) -> "Version":
        text = text.strip()
        if text.startswith("v") or text.startswith("V"):
            text = text[1:]
        match = SEMVER_PATTERN.match(text)
        if not match:
            raise ValueError(f"Invalid Semantic Version string: '{text}'")
        groups = match.groupdict()
        return cls(
            major=int(groups["major"]),
            minor=int(groups["minor"]),
            patch=int(groups["patch"]),
            prerelease=groups.get("prerelease") or None,
            build=groups.get("build") or None,
        )

    @property
    def is_prerelease(self) -> bool:
        return self.prerelease is not None

    @property
    def prerelease_identifiers(self) -> Tuple[PrereleaseIdentifier, ...]:
        if not self.prerelease:
            return ()
        ids: List[PrereleaseIdentifier] = []
        for part in self.prerelease.split("."):
            if part.isdigit():
                ids.append(int(part))
            else:
                ids.append(part)
        return tuple(ids)

    def _cmp_tuple(self) -> Tuple[int, int, int]:
        return (self.major, self.minor, self.patch)

    def __str__(self) -> str:
        res = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            res += f"-{self.prerelease}"
        if self.build:
            res += f"+{self.build}"
        return res

    def __repr__(self) -> str:
        return f"Version('{self}')"

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Version):
            return False
        return (
            self.major == other.major
            and self.minor == other.minor
            and self.patch == other.patch
            and self.prerelease_identifiers == other.prerelease_identifiers
        )

    def __lt__(self, other: Any) -> bool:
        if not isinstance(other, Version):
            return NotImplemented

        # 1. Compare major, minor, patch
        if self._cmp_tuple() != other._cmp_tuple():
            return self._cmp_tuple() < other._cmp_tuple()

        # 2. When major, minor, patch are equal:
        # A normal version has greater precedence than a pre-release version.
        if self.prerelease is None and other.prerelease is not None:
            return False
        if self.prerelease is not None and other.prerelease is None:
            return True
        if self.prerelease is None and other.prerelease is None:
            return False

        # Both are prereleases: compare identifier by identifier
        s_ids = self.prerelease_identifiers
        o_ids = other.prerelease_identifiers
        for s_part, o_part in zip(s_ids, o_ids):
            if s_part == o_part:
                continue
            s_is_int = isinstance(s_part, int)
            o_is_int = isinstance(o_part, int)
            # Numeric identifiers always have lower precedence than non-numeric
            if s_is_int and not o_is_int:
                return True
            if not s_is_int and o_is_int:
                return False
            return s_part < o_part

        # If all shared identifiers are equal, the longer prerelease wins
        return len(s_ids) < len(o_ids)

    def __le__(self, other: Any) -> bool:
        return self == other or self < other

    def __gt__(self, other: Any) -> bool:
        return not (self <= other)

    def __ge__(self, other: Any) -> bool:
        return not (self < other)

    def bump(self, part: str, pre_id: Optional[str] = None, build: Optional[str] = None) -> "Version":
        part = part.lower().strip()
        if part == "major":
            return Version(self.major + 1, 0, 0, build=build)
        elif part == "minor":
            return Version(self.major, self.minor + 1, 0, build=build)
        elif part == "patch":
            if self.is_prerelease:
                # If currently prerelease on this patch, bumping patch just releases it
                return Version(self.major, self.minor, self.patch, build=build)
            return Version(self.major, self.minor, self.patch + 1, build=build)
        elif part == "release":
            if not self.is_prerelease:
                return Version(self.major, self.minor, self.patch, build=build or self.build)
            return Version(self.major, self.minor, self.patch, build=build)
        elif part in ("prerelease", "pre"):
            tag = pre_id or "alpha"
            if not self.is_prerelease:
                return Version(self.major, self.minor, self.patch + 1, prerelease=f"{tag}.0", build=build)
            # Increment existing prerelease sequence if matching
            parts = list(self.prerelease.split("."))
            # If last part is number, increment it
            if parts[-1].isdigit():
                parts[-1] = str(int(parts[-1]) + 1)
                return Version(self.major, self.minor, self.patch, prerelease=".".join(parts), build=build)
            # Else append .0 or tag
            if parts[0] == tag:
                parts.append("0")
            else:
                parts = [tag, "0"]
            return Version(self.major, self.minor, self.patch, prerelease=".".join(parts), build=build)
        else:
            raise ValueError(f"Unknown bump action: '{part}'. Choose from major, minor, patch, prerelease, release.")

    def diff(self, other: "Version") -> VersionDiff:
        if self == other:
            if self.build != other.build:
                return VersionDiff.BUILD
            return VersionDiff.EQUAL
        if self.major != other.major:
            return VersionDiff.MAJOR
        if self.minor != other.minor:
            return VersionDiff.MINOR
        if self.patch != other.patch:
            return VersionDiff.PATCH
        if self.prerelease != other.prerelease:
            return VersionDiff.PRERELEASE
        return VersionDiff.BUILD

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw": str(self),
            "major": self.major,
            "minor": self.minor,
            "patch": self.patch,
            "prerelease": self.prerelease,
            "build": self.build,
            "is_prerelease": self.is_prerelease,
        }
