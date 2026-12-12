"""CSV ingestion, data validation, SQLite schema, and basket CRUD."""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Mapping


REQUIRED_COLUMNS = ("Member_number", "Date", "itemDescription")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


@dataclass(frozen=True)
class BasketRecord:
    member_number: int
    transaction_date: str
    item_description: str


@dataclass(frozen=True)
class CleaningReport:
    records: list[BasketRecord]
    missing_rows: int
    invalid_rows: int
    duplicate_rows: int


class DataLoader:
    """Loads source CSV rows and checks the expected input columns."""

    def load(self, path: str | Path) -> list[dict[str, str]]:
        csv_path = Path(path)
        if not csv_path.is_file():
            raise FileNotFoundError(f"Dataset not found: {csv_path}")
        with csv_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            headers = set(reader.fieldnames or [])
            missing = set(REQUIRED_COLUMNS) - headers
            if missing:
                raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")
            return list(reader)


class DataCleaner:
    """Validates rows, normalizes values, and removes exact duplicate records."""

    @staticmethod
    def _parse_date(value: str) -> str:
        for date_format in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(value.strip(), date_format).date().isoformat()
            except ValueError:
                continue
        raise ValueError(f"Invalid date: {value!r}")

    def clean(self, rows: Iterable[Mapping[str, object]]) -> CleaningReport:
        cleaned: list[BasketRecord] = []
        seen: set[tuple[int, str, str]] = set()
        missing_rows = 0
        invalid_rows = 0
        duplicate_rows = 0

        for row in rows:
            member_value = str(row.get("Member_number", "") or "").strip()
            date_value = str(row.get("Date", "") or "").strip()
            item_value = " ".join(str(row.get("itemDescription", "") or "").split())
            if not member_value or not date_value or not item_value:
                missing_rows += 1
                continue
            try:
                member_number = int(member_value)
                if member_number <= 0:
                    raise ValueError("Member number must be positive")
                transaction_date = self._parse_date(date_value)
            except ValueError:
                invalid_rows += 1
                continue

            item_description = item_value.casefold()
            signature = (member_number, transaction_date, item_description)
            if signature in seen:
                duplicate_rows += 1
                continue
            seen.add(signature)
            cleaned.append(BasketRecord(member_number, transaction_date, item_description))

        return CleaningReport(cleaned, missing_rows, invalid_rows, duplicate_rows)


class DatabaseManager:
    """Creates and owns a SQLite connection with the normalized schema."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def _create_schema(self) -> None:
        self.connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.connection.commit()

    def record_import(
        self,
        source_path: str | Path,
        source_rows: int,
        cleaned_rows: int,
        duplicate_rows: int,
        invalid_rows: int,
        missing_rows: int,
    ) -> None:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO import_history(
                    source_path, source_rows, cleaned_rows,
                    duplicate_rows, invalid_rows, missing_rows
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(source_path),
                    source_rows,
                    cleaned_rows,
                    duplicate_rows,
                    invalid_rows,
                    missing_rows,
                ),
            )

    def replace_records(self, records: Iterable[BasketRecord]) -> int:
        """Atomically replace all imported records with the cleaned dataset."""
        records = list(records)
        with self.connection:
            self.connection.execute("DELETE FROM basket_items")
            self.connection.execute("DELETE FROM transactions")
            self.connection.execute("DELETE FROM items")
            self.connection.execute("DELETE FROM members")
            member_numbers = {(record.member_number,) for record in records}
            item_descriptions = {(record.item_description,) for record in records}
            transactions = {
                (record.member_number, record.transaction_date) for record in records
            }
            self.connection.executemany(
                "INSERT OR IGNORE INTO members(member_number) VALUES (?)",
                member_numbers,
            )
            self.connection.executemany(
                "INSERT OR IGNORE INTO items(description) VALUES (?)",
                item_descriptions,
            )
            self.connection.executemany(
                """
                INSERT OR IGNORE INTO transactions(member_number, transaction_date)
                VALUES (?, ?)
                """,
                transactions,
            )

            transaction_ids = {
                (row["member_number"], row["transaction_date"]): row["transaction_id"]
                for row in self.connection.execute(
                    "SELECT transaction_id, member_number, transaction_date FROM transactions"
                )
            }
            item_ids = {
                row["description"]: row["item_id"]
                for row in self.connection.execute("SELECT item_id, description FROM items")
            }
            basket_items = {
                (
                    transaction_ids[(record.member_number, record.transaction_date)],
                    item_ids[record.item_description],
                )
                for record in records
            }
            self.connection.executemany(
                "INSERT OR IGNORE INTO basket_items(transaction_id, item_id) VALUES (?, ?)",
                basket_items,
            )
        return len(records)

    def close(self) -> None:
        self.connection.close()


class BasketRepository:
    """SQL retrieval and CRUD operations for basket item records."""

    def __init__(self, database: DatabaseManager):
        self.connection = database.connection

    @staticmethod
    def normalize_date(value: str | date) -> str:
        if isinstance(value, date):
            return value.isoformat()
        for date_format in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(value.strip(), date_format).date().isoformat()
            except ValueError:
                continue
        raise ValueError(f"Invalid date: {value!r}")

    def records(
        self,
        member_number: int | None = None,
        item_description: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, object]]:
        if limit < 1:
            raise ValueError("Limit must be greater than zero")
        start_date = self.normalize_date(date_from) if date_from else None
        end_date = self.normalize_date(date_to) if date_to else None
        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")
        clauses: list[str] = []
        parameters: list[object] = []
        if member_number is not None:
            clauses.append("t.member_number = ?")
            parameters.append(member_number)
        if item_description:
            escaped = (
                item_description.strip()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            clauses.append("i.description LIKE ? ESCAPE '\\'")
            parameters.append(f"%{escaped}%")
        if start_date:
            clauses.append("t.transaction_date >= ?")
            parameters.append(start_date)
        if end_date:
            clauses.append("t.transaction_date <= ?")
            parameters.append(end_date)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        parameters.append(limit)
        rows = self.connection.execute(
            f"""
            SELECT t.member_number, t.transaction_date, i.description AS item_description
            FROM basket_items bi
            JOIN transactions t ON t.transaction_id = bi.transaction_id
            JOIN items i ON i.item_id = bi.item_id
            {where}
            ORDER BY t.transaction_date, t.member_number, i.description
            LIMIT ?
            """,
            parameters,
        ).fetchall()
        return [dict(row) for row in rows]

    def baskets(self) -> list[tuple[int, str, list[str]]]:
        rows = self.connection.execute(
            """
            SELECT t.transaction_id, t.member_number, t.transaction_date,
                   i.description AS item_description
            FROM transactions t
            LEFT JOIN basket_items bi ON bi.transaction_id = t.transaction_id
            LEFT JOIN items i ON i.item_id = bi.item_id
            ORDER BY t.transaction_id, i.description
            """
        ).fetchall()
        baskets: dict[int, tuple[int, str, list[str]]] = {}
        for row in rows:
            transaction_id = row["transaction_id"]
            if transaction_id not in baskets:
                baskets[transaction_id] = (
                    row["member_number"],
                    row["transaction_date"],
                    [],
                )
            if row["item_description"] is not None:
                baskets[transaction_id][2].append(row["item_description"])
        return list(baskets.values())

    def add_record(self, record: BasketRecord) -> None:
        if record.member_number <= 0 or not record.item_description.strip():
            raise ValueError("Member number must be positive and item description cannot be blank")
        transaction_date = self.normalize_date(record.transaction_date)
        item_description = " ".join(record.item_description.split()).casefold()
        with self.connection:
            self._insert_record(record.member_number, transaction_date, item_description)

    def _insert_record(self, member_number: int, transaction_date: str, item_description: str) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO members(member_number) VALUES (?)", (member_number,)
        )
        self.connection.execute(
            "INSERT OR IGNORE INTO items(description) VALUES (?)", (item_description,)
        )
        self.connection.execute(
            "INSERT OR IGNORE INTO transactions(member_number, transaction_date) VALUES (?, ?)",
            (member_number, transaction_date),
        )
        transaction_id = self.connection.execute(
            "SELECT transaction_id FROM transactions WHERE member_number = ? AND transaction_date = ?",
            (member_number, transaction_date),
        ).fetchone()["transaction_id"]
        item_id = self.connection.execute(
            "SELECT item_id FROM items WHERE description = ?", (item_description,)
        ).fetchone()["item_id"]
        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO basket_items(transaction_id, item_id) VALUES (?, ?)",
            (transaction_id, item_id),
        )
        if cursor.rowcount == 0:
            raise ValueError("That item is already present in this member's basket on that date")

    def delete_record(self, member_number: int, transaction_date: str, item_description: str) -> bool:
        transaction_date = self.normalize_date(transaction_date)
        with self.connection:
            cursor = self.connection.execute(
                """
                DELETE FROM basket_items
                WHERE transaction_id = (
                    SELECT t.transaction_id FROM transactions t
                    JOIN members m ON m.member_number = t.member_number
                    WHERE t.member_number = ? AND t.transaction_date = ?
                )
                AND item_id = (SELECT item_id FROM items WHERE description = ? COLLATE NOCASE)
                """,
                (member_number, transaction_date, item_description.strip()),
            )
            if cursor.rowcount:
                self.connection.execute(
                    """
                    DELETE FROM transactions
                    WHERE member_number = ? AND transaction_date = ?
                      AND NOT EXISTS (
                          SELECT 1 FROM basket_items bi
                          WHERE bi.transaction_id = transactions.transaction_id
                      )
                    """,
                    (member_number, transaction_date),
                )
                self.connection.execute(
                    """
                    DELETE FROM items
                    WHERE NOT EXISTS (
                        SELECT 1 FROM basket_items bi WHERE bi.item_id = items.item_id
                    )
                    """
                )
                self.connection.execute(
                    """
                    DELETE FROM members
                    WHERE member_number = ?
                      AND NOT EXISTS (
                          SELECT 1 FROM transactions t
                          WHERE t.member_number = members.member_number
                      )
                    """,
                    (member_number,),
                )
            return cursor.rowcount > 0

    def update_record(
        self,
        member_number: int,
        transaction_date: str,
        item_description: str,
        replacement: BasketRecord,
    ) -> None:
        old_date = self.normalize_date(transaction_date)
        new_date = self.normalize_date(replacement.transaction_date)
        new_item = " ".join(replacement.item_description.split()).casefold()
        if replacement.member_number <= 0 or not new_item:
            raise ValueError("Member number must be positive and item description cannot be blank")
        with self.connection:
            cursor = self.connection.execute(
                """
                DELETE FROM basket_items
                WHERE transaction_id = (
                    SELECT transaction_id FROM transactions
                    WHERE member_number = ? AND transaction_date = ?
                )
                AND item_id = (SELECT item_id FROM items WHERE description = ? COLLATE NOCASE)
                """,
                (member_number, old_date, item_description.strip()),
            )
            if cursor.rowcount == 0:
                raise ValueError("Record not found")
            self.connection.execute(
                """
                DELETE FROM transactions
                WHERE member_number = ? AND transaction_date = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM basket_items bi
                      WHERE bi.transaction_id = transactions.transaction_id
                  )
                """,
                (member_number, old_date),
            )
            self._insert_record(replacement.member_number, new_date, new_item)
            self.connection.execute(
                """
                DELETE FROM items
                WHERE NOT EXISTS (
                    SELECT 1 FROM basket_items bi WHERE bi.item_id = items.item_id
                )
                """
            )
            self.connection.execute(
                """
                DELETE FROM members
                WHERE NOT EXISTS (
                    SELECT 1 FROM transactions t
                    WHERE t.member_number = members.member_number
                )
                """
            )
