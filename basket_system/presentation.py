"""CSV reporting, activity logging, and dependency-free SVG visualizations."""

from __future__ import annotations

import csv
import html
import logging
from pathlib import Path
from typing import Iterable, Mapping


class ActivityLogger:
    def __init__(self, path: str | Path):
        log_path = Path(path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(f"basket-system-{log_path.resolve()}")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler(log_path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            self.logger.addHandler(handler)

    def record(self, action: str) -> None:
        self.logger.info("%s", action)

    def close(self) -> None:
        for handler in self.logger.handlers[:]:
            handler.close()
            self.logger.removeHandler(handler)


class ReportExporter:
    @staticmethod
    def export_records(records: Iterable[Mapping[str, object]], path: str | Path) -> int:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        rows = list(records)
        fieldnames = ["member_number", "transaction_date", "item_description"]
        with output.open("w", encoding="utf-8-sig", newline="") as destination:
            writer = csv.DictWriter(destination, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return len(rows)

    @staticmethod
    def export_summary(summary: Mapping[str, object], path: str | Path) -> None:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8-sig", newline="") as destination:
            writer = csv.writer(destination)
            writer.writerow(["section", "metric", "value"])
            for section, values in summary.items():
                if isinstance(values, dict):
                    for metric, value in values.items():
                        writer.writerow([section, metric, value])
                elif isinstance(values, list):
                    for index, value in enumerate(values, start=1):
                        writer.writerow([section, index, repr(value)])


class VisualisationService:
    """Writes portable SVG charts without requiring third-party plotting packages."""

    WIDTH = 900
    HEIGHT = 500

    @staticmethod
    def _text(x: int, y: int, value: str, size: int = 14, anchor: str = "start") -> str:
        return (
            f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" '
            f'font-size="{size}" text-anchor="{anchor}" fill="#243247">'
            f"{html.escape(str(value))}</text>"
        )

    @staticmethod
    def _write(path: Path, title: str, elements: list[str]) -> None:
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="500" '
            'viewBox="0 0 900 500">'
            '<rect width="100%" height="100%" fill="white"/>'
            + f'<text x="450" y="34" text-anchor="middle" font-family="Arial,sans-serif" '
            f'font-size="22" font-weight="bold" fill="#172554">{html.escape(title)}</text>'
            + "".join(elements)
            + "</svg>",
            encoding="utf-8",
        )

    def bar_chart(
        self,
        title: str,
        labels: list[str],
        values: list[int],
        path: Path,
        color: str = "#2563eb",
    ) -> None:
        elements = ['<line x1="250" y1="65" x2="250" y2="455" stroke="#94a3b8"/>']
        max_value = max(values, default=1) or 1
        for index, (label, value) in enumerate(zip(labels, values)):
            y = 82 + index * 36
            width = int(560 * value / max_value)
            elements.extend(
                [
                    self._text(238, y + 17, label[:30], anchor="end"),
                    f'<rect x="260" y="{y}" width="{width}" height="22" rx="3" fill="{color}"/>',
                    self._text(270 + width, y + 17, str(value)),
                ]
            )
        self._write(path, title, elements)

    def line_chart(self, title: str, labels: list[str], values: list[int], path: Path) -> None:
        left, right, top, bottom = 65, 860, 75, 420
        elements = [
            f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#94a3b8"/>',
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#94a3b8"/>',
        ]
        maximum = max(values, default=1) or 1
        step = (right - left) / max(len(values) - 1, 1)
        points: list[str] = []
        for index, (label, value) in enumerate(zip(labels, values)):
            x = left + index * step
            y = bottom - (bottom - top) * value / maximum
            points.append(f"{x:.1f},{y:.1f}")
            elements.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#0f766e"/>')
            if len(labels) <= 24 or index % max(1, len(labels) // 12) == 0:
                elements.append(self._text(int(x), 445, label, size=11, anchor="middle"))
        elements.insert(2, f'<polyline points="{" ".join(points)}" fill="none" stroke="#0f766e" stroke-width="3"/>')
        self._write(path, title, elements)

    def create_charts(self, summary: Mapping[str, object], directory: str | Path) -> list[Path]:
        output = Path(directory)
        output.mkdir(parents=True, exist_ok=True)
        popular = summary["popular_items"]
        active = summary["active_members"]
        monthly = summary["monthly_activity"]
        sizes = summary["basket_sizes"]
        files = [
            output / "most_purchased_items.svg",
            output / "monthly_basket_activity.svg",
            output / "basket_size_distribution.svg",
        ]
        self.bar_chart(
            "Most frequently purchased items",
            [str(row["description"]) for row in popular],
            [int(row["frequency"]) for row in popular],
            files[0],
        )
        self.line_chart(
            "Monthly basket activity",
            [str(row["month"]) for row in monthly],
            [int(row["baskets"]) for row in monthly],
            files[1],
        )
        self.bar_chart(
            "Basket size distribution (items per basket)",
            [f"{row['basket_size']} items" for row in sizes],
            [int(row["baskets"]) for row in sizes],
            files[2],
            color="#9333ea",
        )
        return files
