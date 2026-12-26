"""Unit tests for CSV Lens core profiler."""

import json
import unittest
from csv_lens.core import profile_csv, _infer_value_type, _compute_pearson


class TestTypeInference(unittest.TestCase):
    def test_null_inference(self):
        t, val = _infer_value_type("")
        self.assertEqual(t, "null")
        self.assertIsNone(val)

        t2, val2 = _infer_value_type("   ")
        self.assertEqual(t2, "null")

    def test_boolean_inference(self):
        for positive in ("true", "TRUE", "yes", "t"):
            t, val = _infer_value_type(positive)
            self.assertEqual(t, "boolean")
            self.assertTrue(val)
        for negative in ("false", "FALSE", "no", "f"):
            t, val = _infer_value_type(negative)
            self.assertEqual(t, "boolean")
            self.assertFalse(val)

    def test_integer_inference(self):
        t, val = _infer_value_type("42")
        self.assertEqual(t, "integer")
        self.assertEqual(val, 42)

        t2, val2 = _infer_value_type("-1005")
        self.assertEqual(t2, "integer")
        self.assertEqual(val2, -1005)

    def test_float_inference(self):
        t, val = _infer_value_type("3.14159")
        self.assertEqual(t, "float")
        self.assertAlmostEqual(val, 3.14159)

        t2, val2 = _infer_value_type("-0.05")
        self.assertEqual(t2, "float")
        self.assertAlmostEqual(val2, -0.05)

    def test_datetime_inference(self):
        t, val = _infer_value_type("2026-12-26")
        self.assertEqual(t, "datetime")
        self.assertEqual(val.year, 2026)

        t2, val2 = _infer_value_type("2026-12-26T14:30:00")
        self.assertEqual(t2, "datetime")
        self.assertEqual(val2.hour, 14)

    def test_string_inference(self):
        t, val = _infer_value_type("Engineering")
        self.assertEqual(t, "string")
        self.assertEqual(val, "Engineering")


class TestCSVLensProfile(unittest.TestCase):
    def setUp(self):
        self.sample_csv = """id,name,age,salary,is_active,joined
1,Alice,30,75000.50,true,2021-01-15
2,Bob,25,50000.00,false,2022-03-10
3,Charlie,35,90000.00,true,2019-11-01
4,David,,65000.00,true,2020-07-20
5,Eve,28,68000.25,false,2023-05-12
"""

    def test_basic_profiling(self):
        profile = profile_csv(self.sample_csv)
        self.assertEqual(profile.row_count, 5)
        self.assertEqual(profile.col_count, 6)

        col_names = [c.name for c in profile.columns]
        self.assertEqual(col_names, ["id", "name", "age", "salary", "is_active", "joined"])

    def test_numeric_metrics(self):
        profile = profile_csv(self.sample_csv)
        salary_col = profile.get_column("salary")
        self.assertIsNotNone(salary_col)
        self.assertEqual(salary_col.inferred_type, "float")
        self.assertEqual(salary_col.null_count, 0)
        self.assertAlmostEqual(salary_col.numeric_stats.min, 50000.0)
        self.assertAlmostEqual(salary_col.numeric_stats.max, 90000.0)
        self.assertGreater(salary_col.numeric_stats.mean, 60000.0)

    def test_null_detection(self):
        profile = profile_csv(self.sample_csv)
        age_col = profile.get_column("age")
        self.assertIsNotNone(age_col)
        self.assertEqual(age_col.null_count, 1)
        self.assertEqual(age_col.non_null_count, 4)
        self.assertAlmostEqual(age_col.null_percentage, 20.0)

    def test_categorical_metrics(self):
        profile = profile_csv(self.sample_csv)
        name_col = profile.get_column("name")
        self.assertIsNotNone(name_col)
        self.assertEqual(name_col.inferred_type, "string")
        self.assertEqual(name_col.categorical_stats.distinct_count, 5)
        self.assertAlmostEqual(name_col.categorical_stats.uniqueness_ratio, 1.0)

    def test_datetime_metrics(self):
        profile = profile_csv(self.sample_csv)
        joined_col = profile.get_column("joined")
        self.assertIsNotNone(joined_col)
        self.assertEqual(joined_col.inferred_type, "datetime")
        self.assertEqual(joined_col.datetime_stats.earliest.year, 2019)
        self.assertEqual(joined_col.datetime_stats.latest.year, 2023)

    def test_correlations(self):
        # High correlation dataset
        csv_data = """x,y,noise
1,10,5
2,20,2
3,30,8
4,40,1
5,50,9
"""
        profile = profile_csv(csv_data)
        corr = profile.correlations
        self.assertIn("x", corr)
        self.assertIn("y", corr)
        self.assertAlmostEqual(corr["x"]["y"], 1.0, places=3)

    def test_empty_csv(self):
        profile = profile_csv("")
        self.assertEqual(profile.row_count, 0)
        self.assertEqual(profile.col_count, 0)
        self.assertEqual(profile.to_json(), '{\n  "summary": {\n    "total_rows": 0,\n    "total_columns": 0\n  },\n  "columns": [],\n  "correlations": {}\n}')

    def test_column_selection_and_sample(self):
        profile = profile_csv(
            self.sample_csv,
            sample_size=3,
            selected_columns=["name", "salary"],
        )
        self.assertEqual(profile.row_count, 3)
        self.assertEqual(profile.col_count, 2)
        self.assertEqual([c.name for c in profile.columns], ["name", "salary"])

    def test_tsv_delimiter(self):
        tsv_data = "colA\tcolB\nhello\t123\nworld\t456\n"
        profile = profile_csv(tsv_data, delimiter="\t")
        self.assertEqual(profile.row_count, 2)
        self.assertEqual(profile.get_column("colB").inferred_type, "integer")

    def test_output_formats(self):
        profile = profile_csv(self.sample_csv)
        txt = profile.to_text()
        self.assertIn("=== CSV Lens Report:", txt)
        self.assertIn("[Column: salary]", txt)

        md = profile.to_markdown()
        self.assertIn("# CSV Lens Profile Report", md)
        self.assertIn("| `salary` |", md)

        json_str = profile.to_json()
        loaded = json.loads(json_str)
        self.assertEqual(loaded["summary"]["total_rows"], 5)
        self.assertEqual(len(loaded["columns"]), 6)


if __name__ == "__main__":
    unittest.main()
