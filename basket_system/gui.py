"""Tkinter desktop interface for supermarket basket management."""

from __future__ import annotations

import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from .analytics import AlgorithmService
from .core import (
    BasketRecord,
    BasketRepository,
    DataCleaner,
    DataLoader,
    DatabaseManager,
)
from .presentation import ActivityLogger, ReportExporter, VisualisationService


class BasketDesktopApp:
    """A tabbed desktop application for common basket analysis workflows."""

    BG = "#f3f6fb"
    NAVY = "#17365d"
    BLUE = "#2563eb"
    ROOT = Path(__file__).resolve().parent.parent
    DEFAULT_DATASET = ROOT / "Supermarket_dataset_PAI.csv"
    DATABASE_PATH = ROOT / "data" / "supermarket_baskets.sqlite3"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Supermarket Basket Analytics")
        self.root.geometry("1160x760")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.BG)

        self.database = DatabaseManager(self.DATABASE_PATH)
        self.repository = BasketRepository(self.database)
        self.algorithm = AlgorithmService(self.repository)
        self.logger = ActivityLogger(self.ROOT / "logs" / "activity.log")
        self.loader = DataLoader()
        self.cleaner = DataCleaner()
        self.filtered_records: list[dict[str, object]] = []
        self._configure_style()
        self._build_header()
        self._build_tabs()
        self._refresh_dashboard()
        self._search()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=self.BG)
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background=self.BG, foreground="#243247", font=("TkDefaultFont", 10))
        style.configure("Title.TLabel", background=self.NAVY, foreground="white", font=("TkDefaultFont", 19, "bold"))
        style.configure("Subtitle.TLabel", background=self.NAVY, foreground="#dbeafe", font=("TkDefaultFont", 10))
        style.configure("CardValue.TLabel", background="white", foreground=self.NAVY, font=("TkDefaultFont", 20, "bold"))
        style.configure("CardName.TLabel", background="white", foreground="#64748b", font=("TkDefaultFont", 9))
        style.configure("TButton", font=("TkDefaultFont", 10), padding=(10, 6))
        style.configure("Accent.TButton", background=self.BLUE, foreground="white", font=("TkDefaultFont", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("Treeview", rowheight=27, font=("TkDefaultFont", 9), fieldbackground="white")
        style.configure("Treeview.Heading", font=("TkDefaultFont", 9, "bold"))
        style.configure("TNotebook", background=self.BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(17, 9), font=("TkDefaultFont", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "white")])

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=self.NAVY, padx=22, pady=17)
        header.pack(fill="x")
        ttk.Label(
            header,
            text="Supermarket Basket Analytics",
            style="Title.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Explore purchases, manage records, and discover item relationships",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 0))

    def _build_tabs(self) -> None:
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=15)
        self.dashboard_tab = ttk.Frame(self.tabs, padding=16)
        self.records_tab = ttk.Frame(self.tabs, padding=16)
        self.recommendations_tab = ttk.Frame(self.tabs, padding=16)
        self.reports_tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(self.dashboard_tab, text="Dashboard")
        self.tabs.add(self.records_tab, text="Basket records")
        self.tabs.add(self.recommendations_tab, text="Item insights")
        self.tabs.add(self.reports_tab, text="Reports & exports")
        self._build_dashboard()
        self._build_records()
        self._build_recommendations()
        self._build_reports()

    def _build_dashboard(self) -> None:
        actions = ttk.Frame(self.dashboard_tab)
        actions.pack(fill="x", pady=(0, 12))
        ttk.Button(
            actions,
            text="Import / refresh dataset",
            style="Accent.TButton",
            command=self._import_dataset,
        ).pack(side="left")
        ttk.Button(actions, text="Refresh dashboard", command=self._refresh_dashboard).pack(
            side="left", padx=8
        )
        self.import_status = ttk.Label(actions, text="Ready")
        self.import_status.pack(side="right")

        self.cards = ttk.Frame(self.dashboard_tab)
        self.cards.pack(fill="x", pady=(0, 14))
        self.card_values: dict[str, ttk.Label] = {}
        for column, (key, label) in enumerate(
            (("records", "ITEM RECORDS"), ("members", "MEMBERS"), ("items", "UNIQUE ITEMS"), ("baskets", "BASKETS"))
        ):
            card = ttk.Frame(self.cards, style="Card.TFrame", padding=(14, 11))
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
            self.cards.columnconfigure(column, weight=1)
            ttk.Label(card, text=label, style="CardName.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="—", style="CardValue.TLabel")
            value.pack(anchor="w", pady=(4, 0))
            self.card_values[key] = value

        charts = ttk.Frame(self.dashboard_tab)
        charts.pack(fill="both", expand=True)
        charts.columnconfigure(0, weight=1)
        charts.columnconfigure(1, weight=1)
        charts.rowconfigure(0, weight=1)
        self.top_items_canvas = tk.Canvas(charts, bg="white", highlightthickness=0, height=350)
        self.monthly_canvas = tk.Canvas(charts, bg="white", highlightthickness=0, height=350)
        self.top_items_canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.monthly_canvas.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.dashboard_message = ttk.Label(
            self.dashboard_tab,
            text="Import the dataset to populate this dashboard.",
            anchor="center",
        )

    def _build_records(self) -> None:
        filters = ttk.LabelFrame(self.records_tab, text="Filter records", padding=10)
        filters.pack(fill="x", pady=(0, 10))
        self.member_filter = tk.StringVar()
        self.item_filter = tk.StringVar()
        self.date_from_filter = tk.StringVar()
        self.date_to_filter = tk.StringVar()
        self._filter_entry(filters, "Member number", self.member_filter, 0, 0, 15)
        self._filter_entry(filters, "Item contains", self.item_filter, 0, 2, 20)
        self._filter_entry(filters, "Date from", self.date_from_filter, 1, 0, 15)
        self._filter_entry(filters, "Date to", self.date_to_filter, 1, 2, 15)
        ttk.Button(filters, text="Search", style="Accent.TButton", command=self._search).grid(
            row=0, column=4, padx=(14, 0), sticky="w"
        )
        ttk.Label(filters, text="Dates: YYYY-MM-DD or DD-MM-YYYY").grid(
            row=1, column=4, padx=(14, 0), sticky="w"
        )

        columns = ("member_number", "transaction_date", "item_description")
        table_frame = ttk.Frame(self.records_tab)
        table_frame.pack(fill="both", expand=True)
        self.records_tree = self._tree(table_frame, columns, ("Member", "Date", "Item"))
        controls = ttk.Frame(self.records_tab)
        controls.pack(fill="x", pady=(10, 0))
        ttk.Button(controls, text="Add item", command=self._add_record).pack(side="left")
        ttk.Button(controls, text="Edit selected", command=self._edit_record).pack(side="left", padx=7)
        ttk.Button(controls, text="Delete selected", command=self._delete_record).pack(side="left")
        ttk.Button(controls, text="Export filtered CSV", command=self._export_filtered).pack(side="right")
        self.records_status = ttk.Label(controls, text="Enter filters and choose Search.")
        self.records_status.pack(side="right", padx=12)

    def _build_recommendations(self) -> None:
        ttk.Label(
            self.recommendations_tab,
            text="Find items that are often purchased in the same basket.",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(2, 12))
        controls = ttk.Frame(self.recommendations_tab)
        controls.pack(fill="x", pady=(0, 12))
        ttk.Label(controls, text="Item description").pack(side="left")
        self.recommendation_item = tk.StringVar()
        self.recommendation_entry = ttk.Entry(controls, textvariable=self.recommendation_item, width=35)
        self.recommendation_entry.pack(side="left", padx=8)
        self.recommendation_entry.bind("<Return>", lambda _event: self._recommend())
        ttk.Button(
            controls,
            text="Show related items",
            style="Accent.TButton",
            command=self._recommend,
        ).pack(side="left")
        ttk.Label(
            self.recommendations_tab,
            text="Lift compares co-purchase strength with each item's independent popularity.",
        ).pack(anchor="w", pady=(0, 8))
        options = ttk.Frame(self.recommendations_tab)
        options.pack(fill="x", pady=(0, 8))
        self.ranking_choice = tk.StringVar(value="lift")
        self.minimum_baskets = tk.StringVar(value="5")
        self.max_hops = tk.StringVar(value="2")
        self.min_edge_weight = tk.StringVar(value="5")
        ttk.Label(options, text="Rank by").pack(side="left")
        ttk.Combobox(
            options,
            textvariable=self.ranking_choice,
            values=("lift", "count"),
            state="readonly",
            width=10,
        ).pack(side="left", padx=(6, 14))
        ttk.Label(options, text="Min shared baskets").pack(side="left")
        ttk.Entry(options, textvariable=self.minimum_baskets, width=6).pack(side="left", padx=(6, 14))
        ttk.Label(options, text="Max hops").pack(side="left")
        ttk.Entry(options, textvariable=self.max_hops, width=6).pack(side="left", padx=(6, 14))
        ttk.Label(options, text="Min edge weight").pack(side="left")
        ttk.Entry(options, textvariable=self.min_edge_weight, width=6).pack(side="left", padx=(6, 14))
        table_frame = ttk.Frame(self.recommendations_tab)
        table_frame.pack(fill="both", expand=True)
        self.recommendations_tree = self._tree(
            table_frame,
            ("item", "co_baskets", "confidence", "lift"),
            ("Related item", "Baskets together", "Confidence", "Lift"),
        )
        ttk.Label(
            self.recommendations_tab,
            text="Nearby items (bounded breadth-first search)",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", pady=(10, 5))
        bfs_frame = ttk.Frame(self.recommendations_tab)
        bfs_frame.pack(fill="both", expand=True)
        self.related_items_tree = self._tree(
            bfs_frame,
            ("item", "hops", "strongest_edge"),
            ("Nearby item", "Hops", "Strongest edge"),
        )

    def _build_reports(self) -> None:
        ttk.Label(
            self.reports_tab,
            text="Save shareable data and analytics outputs.",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(2, 14))
        ttk.Button(
            self.reports_tab,
            text="Create analytics report (CSV)",
            command=self._export_report,
        ).pack(anchor="w", pady=5)
        ttk.Button(
            self.reports_tab,
            text="Create three charts (SVG)",
            command=self._create_charts,
        ).pack(anchor="w", pady=5)
        self.report_status = ttk.Label(
            self.reports_tab,
            text=f"Reports are saved under {self.ROOT / 'reports'}",
            wraplength=850,
        )
        self.report_status.pack(anchor="w", pady=15)

    @staticmethod
    def _filter_entry(
        parent: ttk.LabelFrame,
        label: str,
        variable: tk.StringVar,
        row: int,
        column: int,
        width: int,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=(0, 6), pady=4)
        ttk.Entry(parent, textvariable=variable, width=width).grid(
            row=row, column=column + 1, sticky="w", padx=(0, 16), pady=4
        )

    @staticmethod
    def _tree(
        parent: ttk.Frame,
        columns: tuple[str, ...],
        headings: tuple[str, ...],
    ) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column, heading in zip(columns, headings):
            tree.heading(column, text=heading)
            tree.column(column, width=150, anchor="w")
        if "item_description" in columns:
            tree.column("item_description", width=450)
        if "confidence" in columns:
            tree.column("confidence", width=130, anchor="center")
        if "lift" in columns:
            tree.column("lift", width=90, anchor="center")
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return tree

    @staticmethod
    def _draw_bar_chart(canvas: tk.Canvas, title: str, labels: list[str], values: list[int]) -> None:
        canvas.delete("all")
        width = max(canvas.winfo_width(), 400)
        canvas.create_text(18, 19, text=title, anchor="w", font=("TkDefaultFont", 12, "bold"), fill="#17365d")
        if not values:
            canvas.create_text(width / 2, 90, text="Import data to see chart", fill="#64748b")
            return
        max_value = max(values) or 1
        for index, (label, value) in enumerate(zip(labels[:10], values[:10])):
            y = 52 + index * 27
            bar_start = min(170, width * 0.4)
            bar_max = max(50, width - bar_start - 55)
            bar_width = bar_max * value / max_value
            canvas.create_text(bar_start - 8, y + 8, text=label[:20], anchor="e", font=("TkDefaultFont", 8))
            canvas.create_rectangle(bar_start, y, bar_start + bar_width, y + 16, fill="#2563eb", outline="")
            canvas.create_text(bar_start + bar_width + 5, y + 8, text=str(value), anchor="w", font=("TkDefaultFont", 8))

    @staticmethod
    def _draw_line_chart(canvas: tk.Canvas, title: str, labels: list[str], values: list[int]) -> None:
        canvas.delete("all")
        width = max(canvas.winfo_width(), 400)
        height = max(canvas.winfo_height(), 300)
        canvas.create_text(18, 19, text=title, anchor="w", font=("TkDefaultFont", 12, "bold"), fill="#17365d")
        if not values:
            canvas.create_text(width / 2, 90, text="Import data to see chart", fill="#64748b")
            return
        left, right, top, bottom = 48, width - 18, 55, height - 42
        maximum = max(values) or 1
        points = []
        for index, value in enumerate(values):
            x = left + index * (right - left) / max(len(values) - 1, 1)
            y = bottom - value * (bottom - top) / maximum
            points.extend((x, y))
        if len(values) > 1:
            canvas.create_line(*points, fill="#0f766e", width=3)
        label_step = max(1, (len(labels) - 1 + 7) // 8)
        label_indices = list(range(0, len(labels), label_step))
        if labels and label_indices[-1] != len(labels) - 1:
            last_index = len(labels) - 1
            if last_index - label_indices[-1] < label_step:
                label_indices.pop()
            label_indices.append(last_index)
        shown_labels = set(label_indices)
        for index in range(len(values)):
            x, y = points[index * 2], points[index * 2 + 1]
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#0f766e", outline="")
            if index in shown_labels:
                canvas.create_text(x, bottom + 14, text=labels[index], font=("TkDefaultFont", 7))

    def _refresh_dashboard(self) -> None:
        try:
            summary = self._summary()
            totals = summary["totals"]
            for key, label in self.card_values.items():
                label.configure(text=f"{totals[key]:,}")
            self._draw_bar_chart(
                self.top_items_canvas,
                "Most purchased items",
                [str(row["description"]) for row in summary["popular_items"]],
                [int(row["frequency"]) for row in summary["popular_items"]],
            )
            self._draw_line_chart(
                self.monthly_canvas,
                "Baskets by month",
                [str(row["month"]) for row in summary["monthly_activity"]],
                [int(row["baskets"]) for row in summary["monthly_activity"]],
            )
            if totals["records"]:
                self.dashboard_message.pack_forget()
                self.import_status.configure(text="Dataset loaded")
            else:
                self.dashboard_message.pack(fill="x", pady=8)
                self.import_status.configure(text="No data loaded")
        except (sqlite3.Error, OSError, ValueError) as error:
            self._show_error(error)

    def _summary(self) -> dict[str, object]:
        from .analytics import BasketAnalytics

        return BasketAnalytics(self.database.connection, self.repository).summary()

    def _import_dataset(self) -> None:
        selected = filedialog.askopenfilename(
            title="Choose supermarket basket CSV",
            initialdir=str(self.ROOT),
            initialfile=self.DEFAULT_DATASET.name,
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not selected:
            return
        try:
            rows = self.loader.load(selected)
            cleaned = self.cleaner.clean(rows)
            stored = self.database.replace_records(cleaned.records)
            self.database.record_import(
                selected,
                len(rows),
                stored,
                cleaned.duplicate_rows,
                cleaned.invalid_rows,
                cleaned.missing_rows,
            )
            self.logger.record(
                f"Imported {selected}: {stored} records, {cleaned.duplicate_rows} duplicates, "
                f"{cleaned.invalid_rows} invalid, {cleaned.missing_rows} missing"
            )
            self.import_status.configure(
                text=f"Imported {stored:,} rows · {cleaned.duplicate_rows:,} duplicates skipped"
            )
            self.filtered_records.clear()
            self.algorithm.build_graph()
            self._refresh_dashboard()
            self._search()
            messagebox.showinfo(
                "Import complete",
                f"Imported {stored:,} cleaned records.\n\n"
                f"Exact duplicates skipped: {cleaned.duplicate_rows:,}\n"
                f"Invalid rows skipped: {cleaned.invalid_rows:,}\n"
                f"Rows with missing values skipped: {cleaned.missing_rows:,}",
                parent=self.root,
            )
        except (OSError, ValueError, sqlite3.Error) as error:
            self.logger.record(f"Import failed: {error}")
            self._show_error(error)

    def _search(self) -> None:
        try:
            member_text = self.member_filter.get().strip()
            if member_text and not member_text.isdigit():
                raise ValueError("Member number must be a positive whole number.")
            self.filtered_records = self.repository.records(
                member_number=int(member_text) if member_text else None,
                item_description=self.item_filter.get().strip() or None,
                date_from=self.date_from_filter.get().strip() or None,
                date_to=self.date_to_filter.get().strip() or None,
                limit=1000,
            )
            self._fill_tree(self.records_tree, self.filtered_records)
            self.records_status.configure(
                text=f"{len(self.filtered_records):,} record(s) shown (maximum 1,000)"
            )
            self.logger.record(f"Filtered records; returned {len(self.filtered_records)}")
        except (ValueError, sqlite3.Error) as error:
            self._show_error(error)

    @staticmethod
    def _fill_tree(tree: ttk.Treeview, rows: list[dict[str, object]]) -> None:
        tree.delete(*tree.get_children())
        for row in rows:
            values = tuple(
                BasketDesktopApp._format_confidence(row[column])
                if column == "confidence"
                else f"{float(row[column]):.2f}"
                if column == "lift"
                else row[column]
                for column in tree["columns"]
            )
            tree.insert("", "end", values=values)

    @staticmethod
    def _format_confidence(value: object) -> str:
        return f"{float(value):.1%}"

    def _selected_record(self) -> tuple[int, str, str] | None:
        selection = self.records_tree.selection()
        if not selection:
            messagebox.showwarning("Select a record", "Choose a basket item in the table first.", parent=self.root)
            return None
        values = self.records_tree.item(selection[0], "values")
        return int(values[0]), str(values[1]), str(values[2])

    def _record_dialog(
        self,
        title: str,
        initial: BasketRecord | None = None,
        save_action: Callable[[BasketRecord], None] | None = None,
    ) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        values = (
            str(initial.member_number) if initial else "",
            initial.transaction_date if initial else "",
            initial.item_description if initial else "",
        )
        labels = ("Member number", "Date (YYYY-MM-DD)", "Item description")
        variables = [tk.StringVar(value=value) for value in values]
        for row, (label, variable) in enumerate(zip(labels, variables)):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 12))
            ttk.Entry(frame, textvariable=variable, width=34).grid(row=row, column=1, pady=6)

        def save() -> None:
            try:
                record = BasketRecord(int(variables[0].get().strip()), variables[1].get().strip(), variables[2].get().strip())
                if record.member_number <= 0:
                    raise ValueError("Member number must be positive.")
                if not record.item_description:
                    raise ValueError("Item description cannot be blank.")
                if save_action is None:
                    self.repository.add_record(record)
                else:
                    save_action(record)
                self.logger.record(f"Saved basket item for member {record.member_number}")
                dialog.destroy()
                self.algorithm.build_graph()
                self._refresh_dashboard()
                self._search()
            except (ValueError, sqlite3.Error) as error:
                messagebox.showerror("Could not save record", str(error), parent=dialog)

        controls = ttk.Frame(frame)
        controls.grid(row=3, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(controls, text="Cancel", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(controls, text="Save", style="Accent.TButton", command=save).pack(side="right")
        dialog.bind("<Return>", lambda _event: save())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def _add_record(self) -> None:
        self._record_dialog("Add basket item")

    def _edit_record(self) -> None:
        selected = self._selected_record()
        if selected is None:
            return
        member, transaction_date, item = selected
        initial = BasketRecord(member, transaction_date, item)
        self._record_dialog(
            "Edit basket item",
            initial,
            lambda replacement: self.repository.update_record(member, transaction_date, item, replacement),
        )

    def _delete_record(self) -> None:
        selected = self._selected_record()
        if selected is None:
            return
        member, transaction_date, item = selected
        if not messagebox.askyesno(
            "Delete basket item",
            f"Delete {item!r} from member {member}'s basket on {transaction_date}?",
            parent=self.root,
        ):
            return
        try:
            if not self.repository.delete_record(member, transaction_date, item):
                raise ValueError("The record was not found.")
            self.logger.record(f"Deleted basket item for member {member}")
            self.algorithm.build_graph()
            self._refresh_dashboard()
            self._search()
        except (ValueError, sqlite3.Error) as error:
            self._show_error(error, "Could not delete record")

    def _recommend(self) -> None:
        item = self.recommendation_item.get().strip()
        if not item:
            messagebox.showwarning("Enter an item", "Type an item description to get recommendations.", parent=self.root)
            return
        try:
            minimum_baskets = int(self.minimum_baskets.get())
            max_hops = int(self.max_hops.get())
            min_edge_weight = int(self.min_edge_weight.get())
            results = self.algorithm.recommend(
                item,
                ranking=self.ranking_choice.get(),
                minimum_baskets=minimum_baskets,
            )
            nearby = self.algorithm.related_items(
                item,
                max_hops=max_hops,
                min_weight=min_edge_weight,
            )
            self._fill_tree(self.recommendations_tree, results)
            self._fill_tree(self.related_items_tree, nearby)
            if not results:
                messagebox.showinfo(
                    "No recommendations",
                    "There are no related items with the current settings.",
                    parent=self.root,
                )
            self.logger.record(f"Ran item recommendations for {item}")
        except (ValueError, sqlite3.Error) as error:
            self._show_error(error)

    def _export_filtered(self) -> None:
        try:
            member_text = self.member_filter.get().strip()
            if member_text and not member_text.isdigit():
                raise ValueError("Member number must be a positive whole number.")
            rows = self.repository.records(
                member_number=int(member_text) if member_text else None,
                item_description=self.item_filter.get().strip() or None,
                date_from=self.date_from_filter.get().strip() or None,
                date_to=self.date_to_filter.get().strip() or None,
                limit=1_000_000,
            )
            path = filedialog.asksaveasfilename(
                title="Export filtered basket records",
                defaultextension=".csv",
                initialfile="filtered_basket_records.csv",
                filetypes=(("CSV files", "*.csv"),),
            )
            if not path:
                return
            count = ReportExporter.export_records(rows, path)
            self.logger.record(f"Exported {count} filtered records to {path}")
            messagebox.showinfo("Export complete", f"Saved {count:,} records to:\n{path}", parent=self.root)
        except ValueError as error:
            self._show_error(error, "Invalid export filters")
        except (OSError, sqlite3.Error) as error:
            self._show_error(error)

    def _export_report(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save analytics report",
            defaultextension=".csv",
            initialfile="basket_analytics_report.csv",
            filetypes=(("CSV files", "*.csv"),),
        )
        if not path:
            return
        try:
            ReportExporter.export_summary(self._summary(), path)
            self.logger.record(f"Exported analytics report to {path}")
            self.report_status.configure(text=f"Report saved: {path}")
            messagebox.showinfo("Export complete", f"Analytics report saved to:\n{path}", parent=self.root)
        except (OSError, sqlite3.Error, ValueError) as error:
            self._show_error(error)

    def _create_charts(self) -> None:
        try:
            paths = VisualisationService().create_charts(
                self._summary(),
                self.ROOT / "reports",
            )
            self.logger.record(f"Created {len(paths)} SVG charts")
            self.report_status.configure(text="Charts saved:\n" + "\n".join(str(path) for path in paths))
            messagebox.showinfo(
                "Charts created",
                "Created three SVG charts in the reports folder:\n\n" + "\n".join(path.name for path in paths),
                parent=self.root,
            )
        except (OSError, sqlite3.Error, ValueError) as error:
            self._show_error(error)

    def _show_error(self, error: Exception, title: str = "Something went wrong") -> None:
        messagebox.showerror(title, str(error), parent=self.root)

    def _close(self) -> None:
        self.logger.close()
        self.database.close()
        self.root.destroy()


def run_desktop_app() -> None:
    root = tk.Tk()
    BasketDesktopApp(root)
    root.mainloop()