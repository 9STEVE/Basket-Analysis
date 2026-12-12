import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from basket_system import (
    AlgorithmService,
    BasketAnalytics,
    BasketRecord,
    BasketRepository,
    DataCleaner,
    DataLoader,
    DatabaseManager,
    ReportExporter,
    VisualisationService,
)

try:
    from basket_system.gui import BasketDesktopApp
except ImportError as error:
    if error.name not in {"tkinter", "_tkinter"}:
        raise
    BasketDesktopApp = None


class DataCleaningTests(unittest.TestCase):
    def test_normalizes_dates_and_item_names_and_removes_exact_duplicates(self):
        report = DataCleaner().clean(
            [
                {"Member_number": "12", "Date": "21-07-2015", "itemDescription": "  Whole   Milk "},
                {"Member_number": "12", "Date": "2015-07-21", "itemDescription": "whole milk"},
                {"Member_number": "12", "Date": "31-02-2015", "itemDescription": "bread"},
                {"Member_number": "", "Date": "01-01-2015", "itemDescription": "bread"},
            ]
        )
        self.assertEqual(report.records, [BasketRecord(12, "2015-07-21", "whole milk")])
        self.assertEqual(report.duplicate_rows, 1)
        self.assertEqual(report.invalid_rows, 1)
        self.assertEqual(report.missing_rows, 1)

    def test_missing_csv_columns_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "incomplete.csv"
            path.write_text("Member_number,Date\n1,2015-01-01\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "itemDescription"):
                DataLoader().load(path)

    def test_non_positive_member_numbers_are_rejected(self):
        report = DataCleaner().clean(
            [
                {"Member_number": "0", "Date": "2015-01-01", "itemDescription": "milk"},
                {"Member_number": "-1", "Date": "2015-01-01", "itemDescription": "bread"},
            ]
        )
        self.assertEqual(report.records, [])
        self.assertEqual(report.invalid_rows, 2)


class BasketDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = DatabaseManager(Path(self.temp.name) / "baskets.sqlite3")
        self.repository = BasketRepository(self.database)
        self.database.replace_records(
            [
                BasketRecord(1, "2015-01-01", "milk"),
                BasketRecord(1, "2015-01-01", "bread"),
                BasketRecord(2, "2015-01-02", "milk"),
                BasketRecord(2, "2015-01-02", "eggs"),
            ]
        )

    def tearDown(self):
        self.database.close()
        self.temp.cleanup()

    def test_graph_recommendations_and_analytics(self):
        service = AlgorithmService(self.repository)
        results = service.recommend("milk", minimum_baskets=1, ranking="count")
        self.assertEqual(results[0]["item"], "bread")
        self.assertEqual(results[0]["co_baskets"], 1)
        self.assertEqual(results[0]["lift"], 1.0)
        self.assertEqual(service.connected_component("milk"), ["bread", "eggs", "milk"])
        summary = BasketAnalytics(self.database.connection, self.repository).summary()
        self.assertEqual(summary["totals"], {"records": 4, "members": 2, "items": 3, "baskets": 2})
        self.assertEqual(summary["basket_sizes"], [{"basket_size": 2, "baskets": 2}])

    def test_lift_ranking_respects_minimum_baskets(self):
        records = []
        for basket in range(1, 11):
            if basket <= 8:
                records.append(BasketRecord(basket, f"2015-01-{basket:02d}", "seed"))
            if basket <= 6 or basket >= 9:
                records.append(BasketRecord(basket, f"2015-01-{basket:02d}", "popular"))
            if basket <= 4:
                records.append(BasketRecord(basket, f"2015-01-{basket:02d}", "specific"))
        self.database.replace_records(records)
        service = AlgorithmService(self.repository)

        count_results = service.recommend("seed", ranking="count", minimum_baskets=4)
        lift_results = service.recommend("seed", ranking="lift", minimum_baskets=4)
        self.assertEqual([row["item"] for row in count_results], ["popular", "specific"])
        self.assertEqual([row["item"] for row in lift_results], ["specific", "popular"])
        self.assertEqual(lift_results[0]["lift"], 1.25)
        self.assertEqual(
            [row["item"] for row in service.recommend("seed", minimum_baskets=5)],
            ["popular"],
        )

    def test_bounded_breadth_first_search(self):
        service = AlgorithmService(self.repository)
        self.assertEqual(
            service.related_items("milk", max_hops=1, min_weight=1),
            [
                {"item": "bread", "hops": 1, "strongest_edge": 1},
                {"item": "eggs", "hops": 1, "strongest_edge": 1},
            ],
        )
        self.assertEqual(
            service.related_items("milk", max_hops=1, min_weight=2),
            [],
        )

    def test_import_audit_counts_are_queryable(self):
        self.database.record_import("source.csv", 6, 4, 2, 0, 0)
        row = self.database.connection.execute(
            """
            SELECT source_rows, cleaned_rows, duplicate_rows, invalid_rows, missing_rows
            FROM import_history ORDER BY import_id DESC LIMIT 1
            """
        ).fetchone()
        self.assertEqual(
            tuple(row),
            (6, 4, 2, 0, 0),
        )

    def test_update_is_atomic_when_target_record_already_exists(self):
        with self.assertRaises(ValueError):
            self.repository.update_record(1, "2015-01-01", "milk", BasketRecord(1, "2015-01-01", "bread"))
        records = self.repository.records(member_number=1)
        self.assertEqual({row["item_description"] for row in records}, {"milk", "bread"})

    def test_crud_and_sql_filters(self):
        self.repository.add_record(BasketRecord(3, "03-01-2015", "tea"))
        self.assertEqual(len(self.repository.records(member_number=3, date_from="2015-01-03")), 1)
        self.repository.update_record(3, "2015-01-03", "tea", BasketRecord(3, "2015-01-04", "coffee"))
        self.assertEqual(self.repository.records(item_description="coffee")[0]["transaction_date"], "2015-01-04")
        self.assertTrue(self.repository.delete_record(3, "2015-01-04", "coffee"))
        self.assertEqual(self.repository.records(member_number=3), [])

    def test_percent_and_underscore_are_literal_search_characters(self):
        self.database.replace_records(
            [
                BasketRecord(1, "2015-01-01", "100% juice"),
                BasketRecord(2, "2015-01-02", "10x juice"),
                BasketRecord(3, "2015-01-03", "cold_brew"),
                BasketRecord(4, "2015-01-04", "cold brew"),
            ]
        )
        self.assertEqual(
            [row["item_description"] for row in self.repository.records(item_description="%")],
            ["100% juice"],
        )
        self.assertEqual(
            [row["item_description"] for row in self.repository.records(item_description="_")],
            ["cold_brew"],
        )

    @unittest.skipIf(BasketDesktopApp is None, "Tkinter is not available")
    def test_gui_import_records_history(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            source.write_text(
                "Member_number,Date,itemDescription\n"
                "1,01-01-2015,milk\n"
                "1,01-01-2015,milk\n",
                encoding="utf-8",
            )
            database = DatabaseManager(Path(directory) / "gui.sqlite3")
            repository = BasketRepository(database)
            app = SimpleNamespace(
                ROOT=Path(directory),
                DEFAULT_DATASET=source,
                cleaner=DataCleaner(),
                loader=DataLoader(),
                database=database,
                repository=repository,
                algorithm=AlgorithmService(repository),
                logger=SimpleNamespace(record=lambda _message: None),
                import_status=SimpleNamespace(configure=lambda **_kwargs: None),
                filtered_records=[],
                root=None,
                _refresh_dashboard=lambda: None,
                _search=lambda: None,
            )
            try:
                with (
                    patch("basket_system.gui.filedialog.askopenfilename", return_value=str(source)),
                    patch("basket_system.gui.messagebox.showinfo"),
                ):
                    BasketDesktopApp._import_dataset(app)
                row = database.connection.execute(
                    """
                    SELECT source_rows, cleaned_rows, duplicate_rows
                    FROM import_history
                    """
                ).fetchone()
                self.assertEqual(tuple(row), (2, 1, 1))
            finally:
                database.close()

    def test_schema_omits_redundant_member_index(self):
        indexes = {
            row["name"]
            for row in self.database.connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
        self.assertNotIn("idx_transactions_member", indexes)

    def test_date_range_must_be_valid_and_ordered(self):
        with self.assertRaisesRegex(ValueError, "Start date cannot be after end date"):
            self.repository.records(date_from="2015-01-03", date_to="2015-01-01")
        with self.assertRaisesRegex(ValueError, "Invalid date"):
            self.repository.records(date_from="not-a-date")

    def test_invalid_member_number_and_unknown_recommendation(self):
        for member_number in (0, -1):
            with self.subTest(member_number=member_number):
                with self.assertRaisesRegex(ValueError, "Member number must be positive"):
                    self.repository.add_record(BasketRecord(member_number, "2015-01-03", "tea"))
        self.assertEqual(AlgorithmService(self.repository).recommend("unknown item"), [])

    @unittest.skipIf(BasketDesktopApp is None, "Tkinter is not available")
    def test_gui_displays_recommendation_confidence_as_percentage(self):
        self.assertEqual(BasketDesktopApp._format_confidence(0.65), "65.0%")

    @unittest.skipIf(BasketDesktopApp is None, "Tkinter is not available")
    def test_monthly_chart_keeps_final_labels_apart(self):
        class RecordingCanvas:
            def __init__(self):
                self.text = []

            def delete(self, *_args):
                pass

            def winfo_width(self):
                return 400

            def winfo_height(self):
                return 300

            def create_text(self, x, y, text, **_kwargs):
                self.text.append((x, y, text))

            def create_line(self, *_args, **_kwargs):
                pass

            def create_oval(self, *_args, **_kwargs):
                pass

        canvas = RecordingCanvas()
        labels = [f"2025-{month:02d}" for month in range(1, 15)]
        BasketDesktopApp._draw_line_chart(canvas, "Baskets by month", labels, list(range(14)))

        month_labels = [(x, text) for x, y, text in canvas.text if y == 272]
        self.assertEqual(month_labels[-1][1], labels[-1])
        self.assertGreaterEqual(month_labels[-1][0] - month_labels[-2][0], 50)

    def test_csv_export_contains_expected_records(self):
        rows = self.repository.records(member_number=1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.csv"
            exported = ReportExporter.export_records(rows, path)
            contents = path.read_text(encoding="utf-8-sig")
        self.assertEqual(exported, 2)
        self.assertIn("1,2015-01-01,bread", contents)
        self.assertIn("1,2015-01-01,milk", contents)

    def test_visualizations_write_three_svg_files(self):
        summary = BasketAnalytics(self.database.connection, self.repository).summary()
        output = Path(self.temp.name) / "charts"
        files = VisualisationService().create_charts(summary, output)
        self.assertEqual(len(files), 3)
        self.assertTrue(all(path.is_file() and path.read_text(encoding="utf-8").startswith("<svg") for path in files))

    def test_basket_size_chart_uses_singular_for_one_item(self):
        summary = {
            "popular_items": [],
            "monthly_activity": [],
            "basket_sizes": [{"basket_size": 1, "baskets": 2}],
            "totals": {"baskets": 2},
        }
        files = VisualisationService().create_charts(summary, Path(self.temp.name) / "singular-chart")
        chart = files[2].read_text(encoding="utf-8")
        self.assertIn(">1 item</text>", chart)
        self.assertNotIn(">1 items</text>", chart)

    def test_empty_dataset_has_safe_summary_and_charts(self):
        self.database.replace_records([])
        summary = BasketAnalytics(self.database.connection, self.repository).summary()
        self.assertEqual(summary["totals"], {"records": 0, "members": 0, "items": 0, "baskets": 0})
        self.assertEqual(self.repository.records(), [])
        files = VisualisationService().create_charts(summary, Path(self.temp.name) / "empty-charts")
        self.assertEqual(len(files), 3)
        self.assertTrue(
            all(path.is_file() and path.read_text(encoding="utf-8").startswith("<svg") for path in files)
        )


class FullDatasetSmokeTests(unittest.TestCase):
    def test_full_csv_smoke(self):
        dataset = Path(__file__).resolve().parents[1] / "Supermarket_dataset_PAI.csv"
        raw_rows = DataLoader().load(dataset)
        cleaning = DataCleaner().clean(raw_rows)

        with tempfile.TemporaryDirectory() as directory:
            database = DatabaseManager(Path(directory) / "smoke.sqlite3")
            try:
                stored = database.replace_records(cleaning.records)
                repository = BasketRepository(database)
                summary = BasketAnalytics(database.connection, repository).summary()
                algorithm = AlgorithmService(repository)
                charts = VisualisationService().create_charts(
                    summary,
                    Path(directory) / "charts",
                )

                self.assertEqual(len(raw_rows), 38765)
                self.assertEqual(cleaning.duplicate_rows, 759)
                self.assertEqual(stored, 38006)
                self.assertEqual(summary["totals"], {
                    "records": 38006,
                    "members": 3898,
                    "items": 167,
                    "baskets": 14963,
                })
                self.assertEqual(summary["popular_items"][0], {
                    "description": "whole milk",
                    "frequency": 2363,
                })
                self.assertTrue(algorithm.recommend("whole milk"))
                self.assertEqual(len(charts), 3)
                self.assertTrue(
                    all(path.is_file() and path.read_text(encoding="utf-8").startswith("<svg") for path in charts)
                )
            finally:
                database.close()


if __name__ == "__main__":
    unittest.main()
