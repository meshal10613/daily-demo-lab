# CSV Lens - Tabular Data Profiler

`csv-lens` is a zero-dependency Python CLI and library that profiles tabular CSV datasets. It automatically infers column types, computes descriptive statistical summaries (mean, standard deviation, quartiles, distinct counts), renders text-based ASCII distribution histograms, calculates Pearson correlation matrices, and exports reports to plain text, Markdown, or JSON.

## Features

- **Automatic Type Inference**: Detects integers, floats, booleans, ISO dates/datetimes, and categorical strings.
- **Descriptive Statistics**:
  - Numeric: Min, Max, Mean, Standard Deviation, Median, Q1 (25th percentile), Q3 (75th percentile), and IQR.
  - Categorical & Text: Distinct count, uniqueness ratio, top frequent values with percentage share, and string length metrics.
  - Temporal: Earliest and latest date boundaries.
- **ASCII Visualizations**: Frequency distribution histograms for numeric columns and frequency bar charts for categorical columns.
- **Correlation Matrix**: Computes pairwise Pearson correlation coefficients between numeric fields.
- **Multiple Export Formats**: Human-readable console text, clean GitHub-flavored Markdown, or structured JSON.
- **Streaming & Memory Friendly**: Supports file paths or streaming from standard input (`stdin`).
- **Pure Standard Library**: Zero external dependencies (no NumPy or Pandas required).

## Setup

Requires Python 3.9+.

```bash
chmod +x run.py
```

## Usage

### Command Line Interface

Profile a CSV file directly:
```bash
./run.py sample.csv
```

Pipe data through stdin:
```bash
cat sample.csv | ./run.py
```

Output formats:
```bash
# Markdown table output
./run.py sample.csv --format markdown

# JSON output for automated ingestion
./run.py sample.csv --format json
```

Filter columns and configure sampling:
```bash
# Profile specific columns
./run.py sample.csv --columns age,salary,department

# Limit profiling to first 500 rows with custom delimiter
./run.py data.tsv --delimiter '\t' --sample 500
```

### Python API

```python
from csv_lens import profile_csv

csv_data = """id,score,passed
1,88.5,true
2,92.0,true
3,45.0,false
4,,true
"""

profile = profile_csv(csv_data)
print(f"Rows: {profile.row_count}, Columns: {profile.col_count}")

score_col = profile.get_column("score")
print(f"Score Mean: {score_col.stats.mean:.2f}")
print(f"Nulls: {score_col.null_count}")

# Generate reports
print(profile.to_markdown())
```

## Running Tests

Run the test suite using Python's built-in `unittest` runner:

```bash
python3 -m unittest discover -s tests -v
```
