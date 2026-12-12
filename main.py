"""The GUI opens by default and --cli gives the text menu."""

from __future__ import annotations

import io
import sqlite3
import sys
import unittest
from pathlib import Path

from basket_system import (
    ActivityLogger,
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


ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT / "Supermarket_dataset_PAI.csv"
DATABASE_PATH = ROOT / "data" / "supermarket_baskets.sqlite3"
REPORTS_PATH = ROOT / "reports"


class UserInterface:
    """Interactive CLI for importing, managing, analysing, and exporting baskets."""

    def __init__(self) -> None:
        self.database = DatabaseManager(DATABASE_PATH)
        self.repository = BasketRepository(self.database)
        self.analytics = BasketAnalytics(self.database.connection, self.repository)
        self.algorithm = AlgorithmService(self.repository)
        self.logger = ActivityLogger(ROOT / "logs" / "activity.log")
        self.loader = DataLoader()
        self.cleaner = DataCleaner()

    @staticmethod
    def _prompt_optional(label: str) -> str | None:
        value = input(label).strip()
        return value or None

    @staticmethod
    def _print_rows(rows: list[dict[str, object]]) -> None:
        if not rows:
            print("No matching records.")
            return
        columns = list(rows[0].keys())
        widths = {
            column: min(32, max(len(column), *(len(str(row[column])) for row in rows)))
            for column in columns
        }
        print(" | ".join(column.replace("_", " ").title().ljust(widths[column]) for column in columns))
        print("-+-".join("-" * widths[column] for column in columns))
        for row in rows:
            print(" | ".join(str(row[column])[:32].ljust(widths[column]) for column in columns))

    def import_dataset(self) -> None:
        path = self._prompt_optional(f"CSV path [{DEFAULT_DATASET}]: ") or str(DEFAULT_DATASET)
        rows = self.loader.load(path)
        report = self.cleaner.clean(rows)
        stored = self.database.replace_records(report.records)
        self.database.record_import(
            path,
            len(rows),
            stored,
            report.duplicate_rows,
            report.invalid_rows,
            report.missing_rows,
        )
        self.algorithm.build_graph()
        self.logger.record(
            f"Imported {path}: {stored} records, {report.duplicate_rows} duplicates, "
            f"{report.invalid_rows} invalid, {report.missing_rows} missing"
        )
        print(f"Imported {stored:,} cleaned records from {path}.")
        print(
            f"Skipped: {report.duplicate_rows} exact duplicates, "
            f"{report.invalid_rows} invalid rows, {report.missing_rows} rows with missing values."
        )

    def show_sql_evidence(self) -> None:
        queries = [
            (
                "SELECT source_path, source_rows, cleaned_rows, duplicate_rows, "
                "invalid_rows, missing_rows FROM import_history "
                "ORDER BY import_id DESC LIMIT 1;",
                "Latest import and cleaning counts",
            ),
            (
                "SELECT COUNT(*) AS basket_item_records, "
                "(SELECT COUNT(*) FROM members) AS distinct_members, "
                "(SELECT COUNT(*) FROM items) AS distinct_items, "
                "(SELECT COUNT(*) FROM transactions) AS member_date_baskets "
                "FROM basket_items;",
                "Current cleaned database totals",
            ),
            (
                "SELECT i.description, COUNT(*) AS records "
                "FROM basket_items bi JOIN items i ON i.item_id = bi.item_id "
                "GROUP BY i.item_id ORDER BY records DESC, i.description LIMIT 1;",
                "Most frequent cleaned item",
            ),
        ]
        for sql, heading in queries:
            print(f"\n{heading}\nSQL> {sql}")
            row = self.database.connection.execute(sql).fetchone()
            if row is None:
                print("No import has been recorded. Choose option 1 to import the dataset.")
            else:
                print(" | ".join(f"{key}={value}" for key, value in dict(row).items()))
        self.logger.record("Viewed SQL evidence for dataset profile")

    def show_summary(self) -> None:
        summary = self.analytics.summary()
        print("\nDATASET TOTALS")
        self._print_rows([summary["totals"]])
        for key, title in (
            ("popular_items", "MOST FREQUENT ITEMS"),
            ("least_items", "LEAST FREQUENT ITEMS"),
            ("active_members", "MOST ACTIVE MEMBERS"),
            ("monthly_activity", "MONTHLY BASKET ACTIVITY"),
            ("basket_sizes", "BASKET SIZE DISTRIBUTION"),
            ("combinations", "COMMON ITEM COMBINATIONS"),
        ):
            print(f"\n{title}")
            self._print_rows(summary[key][:10])
        self.logger.record("Viewed analytics summary")

    def search_records(self) -> list[dict[str, object]]:
        member = self._prompt_optional("Member number (blank for any): ")
        if member is not None and not member.isdigit():
            raise ValueError("Member number must be a positive integer")
        item = self._prompt_optional("Item contains (blank for any): ")
        date_from = self._prompt_optional("Date from, YYYY-MM-DD or DD-MM-YYYY (blank for any): ")
        date_to = self._prompt_optional("Date to, YYYY-MM-DD or DD-MM-YYYY (blank for any): ")
        rows = self.repository.records(
            member_number=int(member) if member else None,
            item_description=item,
            date_from=date_from,
            date_to=date_to,
            limit=1000,
        )
        self._print_rows(rows)
        print(f"\nShowing {len(rows)} record(s), maximum 1,000.")
        self.logger.record(
            f"SQL search member={member or '*'} item={item or '*'} "
            f"date_from={date_from or '*'} date_to={date_to or '*'} returned={len(rows)}"
        )
        return rows

    def add_record(self) -> None:
        record = BasketRecord(
            int(input("Member number: ").strip()),
            input("Date (YYYY-MM-DD or DD-MM-YYYY): ").strip(),
            input("Item description: ").strip(),
        )
        self.repository.add_record(record)
        self.algorithm.build_graph()
        self.logger.record(f"Added basket item for member {record.member_number}")
        print("Basket item added.")

    def update_record(self) -> None:
        member = int(input("Existing member number: ").strip())
        old_date = input("Existing transaction date: ").strip()
        old_item = input("Existing item description: ").strip()
        replacement = BasketRecord(
            int(input("New member number: ").strip()),
            input("New transaction date: ").strip(),
            input("New item description: ").strip(),
        )
        self.repository.update_record(member, old_date, old_item, replacement)
        self.algorithm.build_graph()
        self.logger.record(f"Updated basket item for member {member}")
        print("Basket item updated.")

    def delete_record(self) -> None:
        member = int(input("Member number: ").strip())
        transaction_date = input("Transaction date: ").strip()
        item = input("Item description: ").strip()
        if not self.repository.delete_record(member, transaction_date, item):
            raise ValueError("Record not found")
        self.algorithm.build_graph()
        self.logger.record(f"Deleted basket item for member {member}")
        print("Basket item deleted.")

    def recommendations(self) -> None:
        item = input("Item to find related purchases for: ").strip()
        ranking = input("Rank by [lift/count] (default lift): ").strip().lower() or "lift"
        minimum = input("Minimum shared baskets (default 5): ").strip()
        minimum_baskets = int(minimum) if minimum else 5
        results = self.algorithm.recommend(
            item,
            ranking=ranking,
            minimum_baskets=minimum_baskets,
        )
        if not results:
            print(f"No item graph entry found for {item!r}.")
        else:
            self._print_rows(results)
        print("\nNearby items (bounded BFS)")
        self._print_rows(self.algorithm.related_items(item, max_hops=2, min_weight=5))
        print("\nMost connected items")
        self._print_rows(self.algorithm.most_connected_items())
        self.logger.record(f"Ran item recommendation for {item}")

    def create_visuals(self) -> None:
        paths = VisualisationService().create_charts(self.analytics.summary(), REPORTS_PATH)
        for path in paths:
            print(path)
        self.logger.record(f"Created {len(paths)} SVG charts")

    def export_filtered(self) -> None:
        print("Enter optional filters; use blank values to include all records.")
        member = self._prompt_optional("Member number: ")
        if member is not None and not member.isdigit():
            raise ValueError("Member number must be a positive integer")
        item = self._prompt_optional("Item contains: ")
        date_from = self._prompt_optional("Date from: ")
        date_to = self._prompt_optional("Date to: ")
        rows = self.repository.records(
            int(member) if member else None,
            item,
            date_from,
            date_to,
            limit=1_000_000,
        )
        default_path = REPORTS_PATH / "filtered_basket_records.csv"
        path = self._prompt_optional(f"Output CSV path [{default_path}]: ") or str(default_path)
        count = ReportExporter.export_records(rows, path)
        self.logger.record(f"Exported {count} filtered records to {path}")
        print(f"Exported {count:,} record(s) to {path}.")

    def export_report(self) -> None:
        default_path = REPORTS_PATH / "basket_analytics_report.csv"
        path = self._prompt_optional(f"Output CSV path [{default_path}]: ") or str(default_path)
        ReportExporter.export_summary(self.analytics.summary(), path)
        self.logger.record(f"Exported analytics report to {path}")
        print(f"Analytics report saved to {path}.")

    def run_verification(self) -> None:
        loader = unittest.defaultTestLoader
        suite = loader.discover(str(ROOT / "tests"), pattern="test_*.py")
        cases: list[unittest.TestCase] = []

        def collect(test_suite: unittest.TestSuite) -> None:
            for test in test_suite:
                if isinstance(test, unittest.TestSuite):
                    collect(test)
                else:
                    cases.append(test)

        collect(suite)
        output = io.StringIO()
        result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
        failed_ids = {test.id() for test, _ in result.failures + result.errors}
        skipped_ids = {test.id() for test, _ in result.skipped}
        categories = [
            (
                "Cleaning",
                "Mixed dates/case; duplicate, invalid and missing examples.",
                lambda test: test.__class__.__name__ == "DataCleaningTests",
            ),
            (
                "CRUD and filters",
                "Add, filter, update and delete; verify removal.",
                lambda test: test._testMethodName == "test_crud_and_sql_filters",
            ),
            (
                "Atomic update",
                "Duplicate target raises error and original rows remain.",
                lambda test: test._testMethodName == "test_update_is_atomic_when_target_record_already_exists",
            ),
            (
                "Graph and analytics",
                "Lift, minimum baskets, bounded traversal, totals and basket sizes.",
                lambda test: test._testMethodName in {
                    "test_graph_recommendations_and_analytics",
                    "test_lift_ranking_respects_minimum_baskets",
                    "test_bounded_breadth_first_search",
                },
            ),
            (
                "Search and import audit",
                "Literal %/_ search and GUI import-history recording.",
                lambda test: test._testMethodName in {
                    "test_percent_and_underscore_are_literal_search_characters",
                    "test_gui_import_records_history",
                },
            ),
            (
                "Visual output",
                "Three SVG files created and format checked.",
                lambda test: test._testMethodName == "test_visualizations_write_three_svg_files",
            ),
            (
                "Full CSV smoke",
                "Import all rows; calculate metrics, recommendations and charts.",
                lambda test: test._testMethodName == "test_full_csv_smoke",
            ),
        ]

        print("\nSYSTEM VERIFICATION")
        print(f"{'Area':<22} | {'Tested behaviour':<68} | Outcome")
        print(f"{'-' * 22}-+-{'-' * 68}-+---------")
        for area, behaviour, matches in categories:
            matching_cases = [case for case in cases if matches(case)]
            if not matching_cases:
                outcome = "NOT RUN"
            elif any(case.id() in failed_ids for case in matching_cases):
                outcome = "FAIL"
            elif any(case.id() in skipped_ids for case in matching_cases):
                outcome = "SKIP"
            else:
                outcome = "PASS"
            print(f"{area:<22} | {behaviour:<68} | {outcome}")

        print(
            f"\nTests run: {result.testsRun}; failures: {len(result.failures)}; "
            f"errors: {len(result.errors)}; skipped: {len(result.skipped)}."
        )
        if not result.wasSuccessful():
            print("\nTest details:")
            print(output.getvalue())
        self.logger.record(
            f"System verification: {result.testsRun} tests, "
            f"{len(result.failures)} failures, {len(result.errors)} errors"
        )

    def run(self) -> None:
        menu = {
            "1": ("Import or refresh CSV dataset", self.import_dataset),
            "2": ("View analytics and SQL summaries", self.show_summary),
            "3": ("Search/filter basket records", self.search_records),
            "4": ("Add a basket item", self.add_record),
            "5": ("Update a basket item", self.update_record),
            "6": ("Delete a basket item", self.delete_record),
            "7": ("Item recommendations and graph analysis", self.recommendations),
            "8": ("Generate three SVG charts", self.create_visuals),
            "9": ("Export filtered records to CSV", self.export_filtered),
            "10": ("Export analytics report to CSV", self.export_report),
            "11": ("Show SQL evidence for dataset profile", self.show_sql_evidence),
            "12": ("Run system verification checks", self.run_verification),
        }
        print("Supermarket Basket Data Management and AI-Ready Analytics System")
        print(f"SQLite database: {DATABASE_PATH}")
        while True:
            print("\n" + "\n".join(f"{key}. {label}" for key, (label, _) in menu.items()))
            print("0. Exit")
            choice = input("Choose an option: ").strip()
            if choice == "0":
                break
            action = menu.get(choice)
            if action is None:
                print("Invalid menu choice. Enter one of the listed numbers.")
                continue
            try:
                action[1]()
            except (ValueError, sqlite3.Error, OSError) as error:
                print(f"Operation failed: {error}")
                self.logger.record(f"Operation {choice} failed: {error}")
        self.database.close()
        self.logger.close()
        print("Goodbye.")


if __name__ == "__main__":
    if "--cli" in sys.argv[1:]:
        UserInterface().run()
    else:
        from basket_system.gui import run_desktop_app

        run_desktop_app()
