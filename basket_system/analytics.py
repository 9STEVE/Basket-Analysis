"""SQL-backed supermarket analytics and item co-occurrence algorithms."""

from __future__ import annotations

import heapq
import itertools
import sqlite3
from collections import defaultdict, deque

from .core import BasketRepository


class BasketAnalytics:
    """Produces summary metrics and filtered data from the relational store."""

    def __init__(self, connection: sqlite3.Connection, repository: BasketRepository):
        self.connection = connection
        self.repository = repository

    def summary(self) -> dict[str, object]:
        totals = self.connection.execute(
            """
            SELECT (SELECT COUNT(*) FROM basket_items) AS records,
                   (SELECT COUNT(*) FROM members) AS members,
                   (SELECT COUNT(*) FROM items) AS items,
                   (SELECT COUNT(*) FROM transactions) AS baskets
            """
        ).fetchone()
        popular = self.connection.execute(
            """
            SELECT i.description, COUNT(*) AS frequency
            FROM basket_items bi JOIN items i ON i.item_id = bi.item_id
            GROUP BY i.item_id ORDER BY frequency DESC, i.description LIMIT 10
            """
        ).fetchall()
        least = self.connection.execute(
            """
            SELECT i.description, COUNT(*) AS frequency
            FROM basket_items bi JOIN items i ON i.item_id = bi.item_id
            GROUP BY i.item_id ORDER BY frequency, i.description LIMIT 10
            """
        ).fetchall()
        active_members = self.connection.execute(
            """
            SELECT t.member_number, COUNT(DISTINCT t.transaction_id) AS purchases
            FROM transactions t JOIN basket_items bi ON bi.transaction_id = t.transaction_id
            GROUP BY t.member_number ORDER BY purchases DESC, t.member_number LIMIT 10
            """
        ).fetchall()
        daily_activity = self.connection.execute(
            """
            SELECT transaction_date, COUNT(*) AS baskets FROM transactions
            GROUP BY transaction_date ORDER BY transaction_date
            """
        ).fetchall()
        monthly_activity = self.connection.execute(
            """
            SELECT substr(transaction_date, 1, 7) AS month, COUNT(*) AS baskets
            FROM transactions GROUP BY month ORDER BY month
            """
        ).fetchall()
        basket_sizes = self.connection.execute(
            """
            SELECT basket_size, COUNT(*) AS baskets FROM (
                SELECT t.transaction_id, COUNT(bi.item_id) AS basket_size
                FROM transactions t LEFT JOIN basket_items bi
                    ON bi.transaction_id = t.transaction_id
                GROUP BY t.transaction_id
            )
            GROUP BY basket_size ORDER BY basket_size
            """
        ).fetchall()
        combinations = self.top_combinations(10)

        return {
            "totals": dict(totals),
            "popular_items": [dict(row) for row in popular],
            "least_items": [dict(row) for row in least],
            "active_members": [dict(row) for row in active_members],
            "daily_activity": [dict(row) for row in daily_activity],
            "monthly_activity": [dict(row) for row in monthly_activity],
            "basket_sizes": [dict(row) for row in basket_sizes],
            "combinations": combinations,
        }

    def top_combinations(self, limit: int = 10) -> list[dict[str, object]]:
        counts: dict[tuple[str, str], int] = defaultdict(int)
        for _, _, items in self.repository.baskets():
            for pair in itertools.combinations(sorted(set(items)), 2):
                counts[pair] += 1
        ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
        return [
            {"item_a": pair[0], "item_b": pair[1], "baskets": frequency}
            for pair, frequency in ranked
        ]


class AlgorithmService:
    """Builds an item co-occurrence graph and ranks related-item recommendations."""

    def __init__(self, repository: BasketRepository):
        self.repository = repository
        self.graph: dict[str, dict[str, int]] = {}
        self.item_basket_counts: dict[str, int] = {}
        self.build_graph()

    def build_graph(self) -> dict[str, dict[str, int]]:
        graph: dict[str, dict[str, int]] = defaultdict(dict)
        item_basket_counts: dict[str, int] = defaultdict(int)
        for _, _, basket_items in self.repository.baskets():
            unique_items = sorted(set(basket_items))
            for item in unique_items:
                item_basket_counts[item] += 1
            for item_a, item_b in itertools.combinations(unique_items, 2):
                graph[item_a][item_b] = graph[item_a].get(item_b, 0) + 1
                graph[item_b][item_a] = graph[item_b].get(item_a, 0) + 1
        for item in item_basket_counts:
            graph.setdefault(item, {})
        self.graph = dict(graph)
        self.item_basket_counts = dict(item_basket_counts)
        return self.graph

    def recommend(self, item_description: str, limit: int = 5) -> list[dict[str, object]]:
        normalized = " ".join(item_description.split()).casefold()
        if limit < 1:
            raise ValueError("Recommendation limit must be greater than zero")
        neighbors = self.graph.get(normalized)
        if neighbors is None:
            return []
        ranked = heapq.nsmallest(
            limit,
            neighbors.items(),
            key=lambda neighbor: (-neighbor[1], neighbor[0]),
        )
        item_baskets = self.item_basket_counts[normalized]
        return [
            {
                "item": related_item,
                "co_baskets": co_baskets,
                "confidence": co_baskets / item_baskets if item_baskets else 0.0,
            }
            for related_item, co_baskets in ranked
        ]

    def most_connected_items(self, limit: int = 10) -> list[dict[str, object]]:
        ranked = heapq.nsmallest(
            limit,
            self.graph.items(),
            key=lambda entry: (-len(entry[1]), entry[0]),
        )
        return [
            {"item": item, "connected_items": len(neighbors)}
            for item, neighbors in ranked
        ]

    def connected_component(self, item_description: str) -> list[str]:
        """Return the graph component reachable from an item using breadth-first search."""
        start = " ".join(item_description.split()).casefold()
        if start not in self.graph:
            return []
        visited = {start}
        pending = deque([start])
        while pending:
            current = pending.popleft()
            for neighbor in self.graph[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    pending.append(neighbor)
        return sorted(visited)
