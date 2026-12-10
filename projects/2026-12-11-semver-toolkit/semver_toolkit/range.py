"""SemVer Range parser and evaluator supporting ^, ~, wildcards, hyphen ranges, and || sets."""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple
from .version import Version


@dataclass(frozen=True)
class Comparator:
    op: str
    version: Version

    def test(self, target: Version) -> bool:
        # SemVer standard range rule for prerelease: If comparator target is not a prerelease,
        # do not match prerelease versions unless target has the same [major, minor, patch]
        if target.is_prerelease and not self.version.is_prerelease:
            if (target.major, target.minor, target.patch) != (
                self.version.major,
                self.version.minor,
                self.version.patch,
            ):
                return False

        if self.op == "=":
            return target == self.version
        elif self.op == "!=":
            return target != self.version
        elif self.op == ">":
            return target > self.version
        elif self.op == ">=":
            return target >= self.version
        elif self.op == "<":
            return target < self.version
        elif self.op == "<=":
            return target <= self.version
        raise ValueError(f"Invalid operator '{self.op}'")

    def __str__(self) -> str:
        return f"{self.op}{self.version}"


def _parse_partial(text: str) -> Tuple[Optional[int], Optional[int], Optional[int], Optional[str]]:
    """Parses full or partial version strings like '1', '1.2', '1.2.3', '1.x', '1.2.*'."""
    text = text.strip()
    if text.startswith("v") or text.startswith("V"):
        text = text[1:]

    # Check build/prerelease
    prerelease: Optional[str] = None
    if "-" in text:
        main_part, prerelease = text.split("-", 1)
        if "+" in prerelease:
            prerelease = prerelease.split("+", 1)[0]
    elif "+" in text:
        main_part = text.split("+", 1)[0]
    else:
        main_part = text

    parts = main_part.split(".")
    vals: List[Optional[int]] = []
    for p in parts[:3]:
        if p in ("*", "x", "X", ""):
            vals.append(None)
        elif p.isdigit():
            vals.append(int(p))
        else:
            raise ValueError(f"Invalid version element: '{p}' in '{text}'")

    while len(vals) < 3:
        vals.append(None)

    return vals[0], vals[1], vals[2], prerelease


def _expand_tilde(text: str) -> List[Comparator]:
    major, minor, patch, pre = _parse_partial(text)
    if major is None:
        return []
    if minor is None:
        # ~1 := >=1.0.0 <2.0.0
        v1 = Version(major, 0, 0)
        v2 = Version(major + 1, 0, 0)
        return [Comparator(">=", v1), Comparator("<", v2)]
    if patch is None:
        # ~1.2 := >=1.2.0 <1.3.0
        v1 = Version(major, minor, 0)
        v2 = Version(major, minor + 1, 0)
        return [Comparator(">=", v1), Comparator("<", v2)]
    # ~1.2.3 := >=1.2.3 <1.3.0
    v1 = Version(major, minor, patch, prerelease=pre)
    v2 = Version(major, minor + 1, 0)
    return [Comparator(">=", v1), Comparator("<", v2)]


def _expand_caret(text: str) -> List[Comparator]:
    major, minor, patch, pre = _parse_partial(text)
    if major is None:
        return []
    m = major
    n = minor if minor is not None else 0
    p = patch if patch is not None else 0
    v1 = Version(m, n, p, prerelease=pre)

    if m > 0:
        v2 = Version(m + 1, 0, 0)
    elif minor is not None and minor > 0:
        v2 = Version(0, minor + 1, 0)
    elif patch is not None:
        v2 = Version(0, 0, patch + 1)
    else:
        v2 = Version(0, 1, 0)
    return [Comparator(">=", v1), Comparator("<", v2)]


def _expand_hyphen(range_str: str) -> Optional[List[Comparator]]:
    # Match 'v1 - v2'
    parts = re.split(r"\s+-\s+", range_str.strip())
    if len(parts) != 2:
        return None
    left_str, right_str = parts[0].strip(), parts[1].strip()
    l_maj, l_min, l_pat, l_pre = _parse_partial(left_str)
    r_maj, r_min, r_pat, r_pre = _parse_partial(right_str)

    if l_maj is None or r_maj is None:
        return None

    v_left = Version(l_maj, l_min or 0, l_pat or 0, prerelease=l_pre)
    if r_pat is not None:
        v_right = Version(r_maj, r_min or 0, r_pat, prerelease=r_pre)
        return [Comparator(">=", v_left), Comparator("<=", v_right)]
    elif r_min is not None:
        # e.g. 1.2 - 2.3 => < 2.4.0
        v_right = Version(r_maj, r_min + 1, 0)
        return [Comparator(">=", v_left), Comparator("<", v_right)]
    else:
        # e.g. 1.2 - 2 => < 3.0.0
        v_right = Version(r_maj + 1, 0, 0)
        return [Comparator(">=", v_left), Comparator("<", v_right)]


def _parse_simple_token(token: str) -> List[Comparator]:
    token = token.strip()
    if not token or token == "*":
        return []
    if token.startswith("~"):
        return _expand_tilde(token[1:])
    if token.startswith("^"):
        return _expand_caret(token[1:])

    m_op = re.match(r"^(<=|>=|!=|<|>|=)?\s*(.*)$", token)
    if not m_op:
        raise ValueError(f"Could not parse comparator token: '{token}'")
    op = m_op.group(1) or "="
    ver_str = m_op.group(2).strip()

    major, minor, patch, pre = _parse_partial(ver_str)
    if major is None:
        return []

    # Check wildcards inside simple equality
    if op in ("=", "=="):
        if minor is None:
            # 1.x or 1.* => >=1.0.0 <2.0.0
            return [Comparator(">=", Version(major, 0, 0)), Comparator("<", Version(major + 1, 0, 0))]
        if patch is None:
            # 1.2.x => >=1.2.0 <1.3.0
            return [Comparator(">=", Version(major, minor, 0)), Comparator("<", Version(major, minor + 1, 0))]
        return [Comparator("=", Version(major, minor, patch, prerelease=pre))]

    # For comparison operators with partials
    min_val = minor if minor is not None else 0
    pat_val = patch if patch is not None else 0
    v = Version(major, min_val, pat_val, prerelease=pre)
    return [Comparator(op, v)]


class Range:
    """A parsed SemVer range expression, consisting of OR sets of AND comparators."""

    def __init__(self, raw: str, comparator_sets: List[List[Comparator]]) -> None:
        self.raw = raw
        self.comparator_sets = comparator_sets

    @classmethod
    def parse(cls, range_expr: str) -> "Range":
        raw = range_expr.strip()
        if not raw or raw == "*":
            return cls(raw, [[]])

        sets: List[List[Comparator]] = []
        # Range unions are separated by ||
        or_branches = raw.split("||")
        for branch in or_branches:
            branch = branch.strip()
            if not branch:
                continue
            # Check hyphen range first
            hyphen_res = _expand_hyphen(branch)
            if hyphen_res is not None:
                sets.append(hyphen_res)
                continue

            # Otherwise split by whitespace
            comparators: List[Comparator] = []
            tokens = branch.split()
            # Recombine split ops if user wrote '> = 1.0.0'
            merged_tokens: List[str] = []
            skip_next = False
            for i, tok in enumerate(tokens):
                if skip_next:
                    skip_next = False
                    continue
                if tok in (">", ">=", "<", "<=", "=", "!=", "~", "^") and i + 1 < len(tokens):
                    merged_tokens.append(tok + tokens[i + 1])
                    skip_next = True
                else:
                    merged_tokens.append(tok)

            for tok in merged_tokens:
                comparators.extend(_parse_simple_token(tok))
            sets.append(comparators)

        return cls(raw, sets)

    def test(self, version: Version | str) -> bool:
        if isinstance(version, str):
            version = Version.parse(version)
        # If any comparator set (AND-group) passes, the whole range passes (OR-group)
        for comp_set in self.comparator_sets:
            if all(comp.test(version) for comp in comp_set):
                return True
        return False

    def filter(self, versions: List[Version | str]) -> List[Version]:
        parsed = [v if isinstance(v, Version) else Version.parse(v) for v in versions]
        return [v for v in parsed if self.test(v)]

    def __repr__(self) -> str:
        return f"Range('{self.raw}')"
