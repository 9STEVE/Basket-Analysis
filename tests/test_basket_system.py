import tempfile
import unittest
from pathlib import Path

from basket_system import (
    AlgorithmService,
    BasketAnalytics,
    BasketRecord,
    BasketRepository,
    DataCleaner,
    DatabaseManager,
    VisualisationService,
)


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
        self.assertEqual(service.recommend("milk")[0]["item"], "bread")
        self.assertEqual(service.recommend("milk")[0]["co_baskets"], 1)
        self.assertEqual(service.connected_component("milk"), ["bread", "eggs", "milk"])
        summary = BasketAnalytics(self.database.connection, self.repository).summary()
        self.assertEqual(summary["totals"], {"records": 4, "members": 2, "items": 3, "baskets": 2})
        self.assertEqual(summary["basket_sizes"], [{"basket_size": 2, "baskets": 2}])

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

    def test_visualizations_write_three_svg_files(self):
        summary = BasketAnalytics(self.database.connection, self.repository).summary()
        output = Path(self.temp.name) / "charts"
        files = VisualisationService().create_charts(summary, output)
        self.assertEqual(len(files), 3)
        self.assertTrue(all(path.is_file() and path.read_text(encoding="utf-8").startswith("<svg") for path in files))


if __name__ == "__main__":
    unittest.main()
