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
        ranked = heapq.nsmallest(
            limit,
            counts.items(),
            key=lambda pair: (-pair[1], pair[0]),
        )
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
        self.total_baskets = 0
        self.build_graph()

    def build_graph(self) -> dict[str, dict[str, int]]:
        graph: dict[str, dict[str, int]] = defaultdict(dict)
        item_basket_counts: dict[str, int] = defaultdict(int)
        total_baskets = 0
        for _, _, basket_items in self.repository.baskets():
            total_baskets += 1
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
        self.total_baskets = total_baskets
        return self.graph

    def recommend(
        self,
        item_description: str,
        limit: int = 5,
        ranking: str = "lift",
        minimum_baskets: int = 5,
    ) -> list[dict[str, object]]:
        normalized = " ".join(item_description.split()).casefold()
        if limit < 1:
            raise ValueError("Recommendation limit must be greater than zero")
        if minimum_baskets < 1:
            raise ValueError("Minimum shared baskets must be greater than zero")
        if ranking not in {"count", "lift"}:
            raise ValueError("Ranking must be 'count' or 'lift'")
        neighbors = self.graph.get(normalized)
        if neighbors is None:
            return []
        candidates = [
            (related_item, co_baskets)
            for related_item, co_baskets in neighbors.items()
            if co_baskets >= minimum_baskets
        ]
        item_baskets = self.item_basket_counts[normalized]
        if ranking == "lift":
            def rank_key(candidate: tuple[str, int]) -> tuple[float, int, str]:
                related_item, co_baskets = candidate
                related_baskets = self.item_basket_counts[related_item]
                denominator = item_baskets * related_baskets
                lift = (
                    co_baskets * self.total_baskets / denominator
                    if denominator
                    else 0.0
                )
                return (-lift, -co_baskets, related_item)
        else:
            def rank_key(candidate: tuple[str, int]) -> tuple[int, int, str]:
                return (-candidate[1], -self.item_basket_counts[candidate[0]], candidate[0])

        ranked = heapq.nsmallest(
            limit,
            candidates,
            key=rank_key,
        )
        results: list[dict[str, object]] = []
        for related_item, co_baskets in ranked:
            related_baskets = self.item_basket_counts[related_item]
            denominator = item_baskets * related_baskets
            lift = (
                co_baskets * self.total_baskets / denominator
                if denominator
                else 0.0
            )
            results.append(
                {
                    "item": related_item,
                    "co_baskets": co_baskets,
                    "confidence": co_baskets / item_baskets if item_baskets else 0.0,
                    "lift": lift,
                }
            )
        return results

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

    def related_items(
        self,
        item_description: str,
        max_hops: int = 2,
        min_weight: int = 5,
        limit: int = 25,
    ) -> list[dict[str, object]]:
        """Return nearby items through edges meeting a minimum co-basket weight."""
        if max_hops < 1:
            raise ValueError("Maximum hops must be greater than zero")
        if min_weight < 1:
            raise ValueError("Minimum edge weight must be greater than zero")
        if limit < 1:
            raise ValueError("Result limit must be greater than zero")
        start = " ".join(item_description.split()).casefold()
        if start not in self.graph:
            return []

        distances = {start: 0}
        strongest_weights = {start: 0}
        pending = deque([start])
        while pending:
            current = pending.popleft()
            next_hop = distances[current] + 1
            if next_hop > max_hops:
                continue
            for neighbor, weight in self.graph[current].items():
                if weight < min_weight:
                    continue
                if neighbor not in distances:
                    distances[neighbor] = next_hop
                    strongest_weights[neighbor] = weight
                    pending.append(neighbor)
                elif weight > strongest_weights[neighbor]:
                    strongest_weights[neighbor] = weight

        candidates = [
            (item, hops, strongest_weights[item])
            for item, hops in distances.items()
            if item != start
        ]
        ranked = heapq.nsmallest(
            limit,
            candidates,
            key=lambda entry: (entry[1], -entry[2], entry[0]),
        )
        return [
            {"item": item, "hops": hops, "strongest_edge": weight}
            for item, hops, weight in ranked
        ]
