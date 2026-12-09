"""Desktop application entry point; pass --cli to use the text interface."""

from __future__ import annotations

import sys
import sqlite3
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
        self.logger.record(
            f"Imported {path}: {stored} records, {report.duplicate_rows} duplicates, "
            f"{report.invalid_rows} invalid, {report.missing_rows} missing"
        )
        print(f"Imported {stored:,} cleaned records from {path}.")
        print(
            f"Skipped: {report.duplicate_rows} exact duplicates, "
            f"{report.invalid_rows} invalid rows, {report.missing_rows} rows with missing values."
        )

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
        self.logger.record(f"Updated basket item for member {member}")
        print("Basket item updated.")

    def delete_record(self) -> None:
        member = int(input("Member number: ").strip())
        transaction_date = input("Transaction date: ").strip()
        item = input("Item description: ").strip()
        if not self.repository.delete_record(member, transaction_date, item):
            raise ValueError("Record not found")
        self.logger.record(f"Deleted basket item for member {member}")
        print("Basket item deleted.")

    def recommendations(self) -> None:
        service = AlgorithmService(self.repository)
        item = input("Item to find related purchases for: ").strip()
        results = service.recommend(item)
        if not results:
            print(f"No item graph entry found for {item!r}.")
        else:
            self._print_rows(results)
        print("\nMost connected items")
        self._print_rows(service.most_connected_items())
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
