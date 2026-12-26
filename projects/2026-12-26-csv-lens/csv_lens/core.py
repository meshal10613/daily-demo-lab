"""Core profiling engine for tabular CSV data."""

import csv
import io
import json
import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


def _parse_iso_date(val: str) -> Optional[datetime]:
    """Attempt to parse common ISO date formats."""
    val = val.strip()
    if len(val) < 8 or len(val) > 35:
        return None
    for fmt in (
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d",
        "%Y/%m/%d %H:%M:%S",
    ):
        try:
            return datetime.strptime(val, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(val)
    except (ValueError, AttributeError):
        return None


def _infer_value_type(val: str) -> Tuple[str, Any]:
    """Infer scalar value type and return (type_name, parsed_value)."""
    trimmed = val.strip()
    if trimmed == "":
        return "null", None

    # Boolean check
    lowered = trimmed.lower()
    if lowered in ("true", "false", "yes", "no", "t", "f"):
        return "boolean", lowered in ("true", "yes", "t")

    # Integer check
    try:
        iv = int(trimmed)
        return "integer", iv
    except ValueError:
        pass

    # Float check
    try:
        fv = float(trimmed)
        if not math.isnan(fv) and not math.isinf(fv):
            return "float", fv
    except ValueError:
        pass

    # Date / Datetime check
    dt = _parse_iso_date(trimmed)
    if dt is not None:
        return "datetime", dt

    return "string", trimmed


def _calculate_percentile(sorted_data: Sequence[float], percentile: float) -> float:
    """Calculate percentile (0.0 to 1.0) using linear interpolation."""
    if not sorted_data:
        return 0.0
    if len(sorted_data) == 1:
        return sorted_data[0]
    idx = (len(sorted_data) - 1) * percentile
    lower = int(math.floor(idx))
    upper = int(math.ceil(idx))
    if lower == upper:
        return sorted_data[lower]
    fraction = idx - lower
    return sorted_data[lower] + fraction * (sorted_data[upper] - sorted_data[lower])


def _generate_ascii_bar(ratio: float, max_width: int = 16) -> str:
    """Render an ASCII bar for a given ratio (0.0 - 1.0)."""
    clamped = max(0.0, min(1.0, ratio))
    fill_count = int(round(clamped * max_width))
    return "#" * fill_count + " " * (max_width - fill_count)


class NumericStats:
    def __init__(self, values: List[float]):
        self.count = len(values)
        if self.count == 0:
            self.min = self.max = self.mean = self.std_dev = self.median = 0.0
            self.q1 = self.q3 = self.iqr = 0.0
            self.histogram: List[Dict[str, Any]] = []
            return

        sorted_vals = sorted(values)
        self.min = float(sorted_vals[0])
        self.max = float(sorted_vals[-1])
        self.mean = sum(sorted_vals) / self.count

        if self.count > 1:
            variance = sum((x - self.mean) ** 2 for x in sorted_vals) / (self.count - 1)
            self.std_dev = math.sqrt(variance)
        else:
            self.std_dev = 0.0

        self.q1 = _calculate_percentile(sorted_vals, 0.25)
        self.median = _calculate_percentile(sorted_vals, 0.50)
        self.q3 = _calculate_percentile(sorted_vals, 0.75)
        self.iqr = self.q3 - self.q1

        # 8-bucket histogram
        self.histogram = []
        buckets_count = 8
        if self.min == self.max:
            self.histogram.append({
                "low": self.min,
                "high": self.max,
                "count": self.count,
                "ratio": 1.0,
            })
        else:
            step = (self.max - self.min) / buckets_count
            counts = [0] * buckets_count
            for v in sorted_vals:
                idx = int((v - self.min) / step)
                if idx >= buckets_count:
                    idx = buckets_count - 1
                counts[idx] += 1
            for i in range(buckets_count):
                b_low = self.min + (i * step)
                b_high = self.min + ((i + 1) * step)
                b_cnt = counts[i]
                self.histogram.append({
                    "low": b_low,
                    "high": b_high,
                    "count": b_cnt,
                    "ratio": b_cnt / self.count,
                })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "count": self.count,
            "min": round(self.min, 4),
            "max": round(self.max, 4),
            "mean": round(self.mean, 4),
            "std_dev": round(self.std_dev, 4),
            "q1": round(self.q1, 4),
            "median": round(self.median, 4),
            "q3": round(self.q3, 4),
            "iqr": round(self.iqr, 4),
            "histogram": [
                {
                    "range": f"[{b['low']:.2f}, {b['high']:.2f}]",
                    "count": b["count"],
                    "ratio": round(b["ratio"], 4),
                }
                for b in self.histogram
            ],
        }


class CategoricalStats:
    def __init__(self, values: List[str], total_non_null: int):
        self.count = len(values)
        freq: Dict[str, int] = {}
        lens: List[int] = []
        for v in values:
            freq[v] = freq.get(v, 0) + 1
            lens.append(len(v))

        self.distinct_count = len(freq)
        self.uniqueness_ratio = (self.distinct_count / total_non_null) if total_non_null > 0 else 0.0
        sorted_freq = sorted(freq.items(), key=lambda item: (-item[1], item[0]))
        self.top_values: List[Tuple[str, int, float]] = []
        for val, count in sorted_freq[:5]:
            ratio = count / total_non_null if total_non_null > 0 else 0.0
            self.top_values.append((val, count, ratio))

        self.min_length = min(lens) if lens else 0
        self.max_length = max(lens) if lens else 0
        self.avg_length = (sum(lens) / len(lens)) if lens else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "distinct_count": self.distinct_count,
            "uniqueness_ratio": round(self.uniqueness_ratio, 4),
            "min_length": self.min_length,
            "max_length": self.max_length,
            "avg_length": round(self.avg_length, 2),
            "top_values": [
                {"value": val, "count": cnt, "percentage": round(pct * 100, 2)}
                for val, cnt, pct in self.top_values
            ],
        }


class DateTimeStats:
    def __init__(self, values: List[datetime]):
        self.count = len(values)
        if values:
            self.earliest: Optional[datetime] = min(values)
            self.latest: Optional[datetime] = max(values)
        else:
            self.earliest = None
            self.latest = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "count": self.count,
            "earliest": self.earliest.isoformat() if self.earliest else None,
            "latest": self.latest.isoformat() if self.latest else None,
        }


class ColumnProfile:
    def __init__(self, name: str, raw_values: Sequence[str]):
        self.name = name
        self.total_rows = len(raw_values)
        self.null_count = 0
        self.inferred_type = "string"

        type_counts: Dict[str, int] = {
            "integer": 0,
            "float": 0,
            "boolean": 0,
            "datetime": 0,
            "string": 0,
        }
        parsed_records: List[Tuple[str, Any]] = []

        for raw in raw_values:
            t, parsed = _infer_value_type(raw)
            if t == "null":
                self.null_count += 1
            else:
                type_counts[t] += 1
            parsed_records.append((t, parsed))

        self.non_null_count = self.total_rows - self.null_count
        self.null_percentage = (self.null_count / self.total_rows * 100.0) if self.total_rows > 0 else 0.0

        # Resolve dominant type
        if self.non_null_count == 0:
            self.inferred_type = "null"
        else:
            if type_counts["string"] > 0:
                self.inferred_type = "string"
            elif type_counts["datetime"] > 0 and (type_counts["datetime"] + self.null_count == self.total_rows):
                self.inferred_type = "datetime"
            elif type_counts["boolean"] > 0 and (type_counts["boolean"] + self.null_count == self.total_rows):
                self.inferred_type = "boolean"
            elif type_counts["float"] > 0 or type_counts["integer"] > 0:
                if type_counts["float"] > 0:
                    self.inferred_type = "float"
                else:
                    self.inferred_type = "integer"
            else:
                self.inferred_type = "string"

        # Compute type-specific statistics
        self.numeric_values: List[float] = []
        self.numeric_stats: Optional[NumericStats] = None
        self.categorical_stats: Optional[CategoricalStats] = None
        self.datetime_stats: Optional[DateTimeStats] = None

        if self.inferred_type in ("integer", "float"):
            for t, val in parsed_records:
                if t in ("integer", "float") and val is not None:
                    self.numeric_values.append(float(val))
            self.numeric_stats = NumericStats(self.numeric_values)
        elif self.inferred_type == "datetime":
            dt_vals = [val for t, val in parsed_records if t == "datetime" and val is not None]
            self.datetime_stats = DateTimeStats(dt_vals)
            str_vals = [raw.strip() for raw in raw_values if raw.strip() != ""]
            self.categorical_stats = CategoricalStats(str_vals, self.non_null_count)
        else:
            str_vals = [raw.strip() for raw in raw_values if raw.strip() != ""]
            self.categorical_stats = CategoricalStats(str_vals, self.non_null_count)

    def to_dict(self) -> Dict[str, Any]:
        res: Dict[str, Any] = {
            "name": self.name,
            "total_rows": self.total_rows,
            "non_null_count": self.non_null_count,
            "null_count": self.null_count,
            "null_percentage": round(self.null_percentage, 2),
            "inferred_type": self.inferred_type,
        }
        if self.numeric_stats:
            res["numeric_stats"] = self.numeric_stats.to_dict()
        if self.categorical_stats:
            res["categorical_stats"] = self.categorical_stats.to_dict()
        if self.datetime_stats:
            res["datetime_stats"] = self.datetime_stats.to_dict()
        return res


def _compute_pearson(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """Compute Pearson correlation coefficient between two numeric sequences."""
    if len(x) != len(y) or len(x) < 2:
        return None
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n

    var_x = sum((xi - mean_x) ** 2 for xi in x)
    var_y = sum((yi - mean_y) ** 2 for yi in y)

    if var_x == 0 or var_y == 0:
        return None

    cov_xy = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    r = cov_xy / math.sqrt(var_x * var_y)
    return max(-1.0, min(1.0, r))


class DatasetProfile:
    def __init__(self, headers: List[str], columns_data: List[List[str]]):
        self.headers = headers
        self.row_count = len(columns_data[0]) if columns_data else 0
        self.col_count = len(headers)
        self.columns: List[ColumnProfile] = []

        for header, vals in zip(headers, columns_data):
            self.columns.append(ColumnProfile(header, vals))

        self.correlations: Dict[str, Dict[str, Optional[float]]] = {}
        self._calculate_correlations(columns_data)

    def get_column(self, name: str) -> Optional[ColumnProfile]:
        for col in self.columns:
            if col.name == name:
                return col
        return None

    def _calculate_correlations(self, columns_data: List[List[str]]) -> None:
        numeric_cols: List[Tuple[str, List[float]]] = []
        for idx, col in enumerate(self.columns):
            if col.inferred_type in ("integer", "float") and col.null_count == 0:
                vals = [float(v.strip()) for v in columns_data[idx]]
                numeric_cols.append((col.name, vals))

        for name1, vals1 in numeric_cols:
            self.correlations[name1] = {}
            for name2, vals2 in numeric_cols:
                if name1 == name2:
                    self.correlations[name1][name2] = 1.0
                else:
                    r = _compute_pearson(vals1, vals2)
                    self.correlations[name1][name2] = round(r, 4) if r is not None else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": {
                "total_rows": self.row_count,
                "total_columns": self.col_count,
            },
            "columns": [col.to_dict() for col in self.columns],
            "correlations": self.correlations,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def to_markdown(self) -> str:
        lines = [
            "# CSV Lens Profile Report",
            f"**Total Rows**: {self.row_count} | **Total Columns**: {self.col_count}",
            "",
            "## Column Overview",
            "| Column | Inferred Type | Non-Null | Nulls (%) | Summary |",
            "|---|---|---|---|---|",
        ]
        for c in self.columns:
            summary = "-"
            if c.numeric_stats:
                summary = f"Mean: {c.numeric_stats.mean:.2f}, Med: {c.numeric_stats.median:.2f}, [Min: {c.numeric_stats.min:.2f}, Max: {c.numeric_stats.max:.2f}]"
            elif c.categorical_stats:
                top = ", ".join(f"{val} ({cnt})" for val, cnt, _ in c.categorical_stats.top_values[:3])
                summary = f"{c.categorical_stats.distinct_count} distinct. Top: {top}"
            elif c.datetime_stats and c.datetime_stats.earliest:
                summary = f"{c.datetime_stats.earliest.date()} to {c.datetime_stats.latest.date()}"

            lines.append(
                f"| `{c.name}` | {c.inferred_type} | {c.non_null_count} | "
                f"{c.null_count} ({c.null_percentage:.1f}%) | {summary} |"
            )

        if self.correlations and len(self.correlations) > 1:
            lines.append("")
            lines.append("## Pearson Correlation Matrix (Complete Numeric Columns)")
            corr_cols = list(self.correlations.keys())
            header_row = "| Column | " + " | ".join(f"`{c}`" for c in corr_cols) + " |"
            sep_row = "|---| " + " | ".join("---" for _ in corr_cols) + " |"
            lines.append(header_row)
            lines.append(sep_row)
            for row_col in corr_cols:
                row_vals = []
                for col_col in corr_cols:
                    val = self.correlations[row_col].get(col_col)
                    row_vals.append(f"{val:.2f}" if val is not None else "N/A")
                lines.append(f"| `{row_col}` | " + " | ".join(row_vals) + " |")

        return "\n".join(lines)

    def to_text(self) -> str:
        out = io.StringIO()
        banner = f"=== CSV Lens Report: {self.row_count} rows, {self.col_count} columns ==="
        out.write(banner + "\n" + ("=" * len(banner)) + "\n\n")

        for col in self.columns:
            out.write(f"[Column: {col.name}]\n")
            out.write(f"  Type       : {col.inferred_type}\n")
            out.write(f"  Non-Null   : {col.non_null_count}/{col.total_rows} ({100 - col.null_percentage:.1f}%)\n")
            out.write(f"  Missing    : {col.null_count} ({col.null_percentage:.1f}%)\n")

            if col.numeric_stats:
                ns = col.numeric_stats
                out.write(f"  Min / Max  : {ns.min:.4f} / {ns.max:.4f}\n")
                out.write(f"  Mean / SD  : {ns.mean:.4f} / {ns.std_dev:.4f}\n")
                out.write(f"  Quantiles  : Q1={ns.q1:.4f}, Median={ns.median:.4f}, Q3={ns.q3:.4f}, IQR={ns.iqr:.4f}\n")
                out.write("  Distribution:\n")
                for bucket in ns.histogram:
                    bar = _generate_ascii_bar(bucket["ratio"], 14)
                    rng = f"[{bucket['low']:>7.2f}, {bucket['high']:>7.2f}]"
                    pct = bucket["ratio"] * 100
                    out.write(f"    {rng} : {bucket['count']:>4} ({pct:>5.1f}%) {bar}\n")
            elif col.categorical_stats:
                cs = col.categorical_stats
                out.write(f"  Distinct   : {cs.distinct_count} (uniqueness: {cs.uniqueness_ratio * 100:.1f}%)\n")
                out.write(f"  Length     : min={cs.min_length}, max={cs.max_length}, avg={cs.avg_length:.1f}\n")
                out.write("  Top Values :\n")
                for val, cnt, ratio in cs.top_values:
                    bar = _generate_ascii_bar(ratio, 14)
                    val_display = (val[:18] + "..") if len(val) > 20 else val
                    out.write(f"    {val_display:<20} : {cnt:>4} ({ratio * 100:>5.1f}%) {bar}\n")
            elif col.datetime_stats:
                ds = col.datetime_stats
                if ds.earliest and ds.latest:
                    out.write(f"  Date Range : {ds.earliest.isoformat()} to {ds.latest.isoformat()}\n")
            out.write("\n")

        if self.correlations and len(self.correlations) > 1:
            out.write("--- Pearson Correlation Matrix (Complete Numeric Columns) ---\n")
            corr_cols = list(self.correlations.keys())
            col_widths = {c: max(len(c), 8) for c in corr_cols}
            header_line = f"{'Column':<18}" + " ".join(f"{c:>{col_widths[c]}}" for c in corr_cols)
            out.write(header_line + "\n")
            out.write("-" * len(header_line) + "\n")
            for row_col in corr_cols:
                row_str = f"{row_col[:16]:<18}"
                for col_col in corr_cols:
                    v = self.correlations[row_col].get(col_col)
                    val_str = f"{v:.2f}" if v is not None else "NA"
                    row_str += f"{val_str:>{col_widths[col_col]}} "
                out.write(row_str.rstrip() + "\n")
            out.write("\n")

        return out.getvalue().rstrip() + "\n"


def profile_csv(
    data_input: Union[str, io.TextIOBase],
    delimiter: str = ",",
    has_header: bool = True,
    sample_size: Optional[int] = None,
    selected_columns: Optional[Sequence[str]] = None,
) -> DatasetProfile:
    """Profile a CSV string or file handle and return a DatasetProfile."""
    if isinstance(data_input, str):
        reader = csv.reader(io.StringIO(data_input), delimiter=delimiter)
    else:
        reader = csv.reader(data_input, delimiter=delimiter)

    rows: List[List[str]] = []
    for row in reader:
        if not row:  # skip blank lines
            continue
        rows.append(row)
        if sample_size and len(rows) > sample_size + (1 if has_header else 0):
            break

    if not rows:
        return DatasetProfile([], [])

    if has_header:
        raw_headers = rows[0]
        data_rows = rows[1:]
    else:
        raw_headers = [f"col_{i+1}" for i in range(len(rows[0]))]
        data_rows = rows

    if sample_size and len(data_rows) > sample_size:
        data_rows = data_rows[:sample_size]

    num_cols = len(raw_headers)
    cols_data: List[List[str]] = [[] for _ in range(num_cols)]

    for row in data_rows:
        for col_idx in range(num_cols):
            val = row[col_idx] if col_idx < len(row) else ""
            cols_data[col_idx].append(val)

    # Column filtering if requested
    if selected_columns:
        filter_set = {c.strip().lower() for c in selected_columns}
        filtered_headers: List[str] = []
        filtered_cols_data: List[List[str]] = []
        for h, d in zip(raw_headers, cols_data):
            if h.lower() in filter_set:
                filtered_headers.append(h)
                filtered_cols_data.append(d)
        if filtered_headers:
            raw_headers = filtered_headers
            cols_data = filtered_cols_data

    return DatasetProfile(raw_headers, cols_data)
