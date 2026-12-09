# Supermarket Basket Data Management and AI-Ready Analytics System

A Python desktop application for importing, validating, querying, maintaining,
analysing, and visualising the basket dataset in `Supermarket_dataset_PAI.csv`.
It uses Python's standard library and SQLite; no external packages are required.

## Run the desktop app

Open PowerShell or the VS Code terminal in the folder containing `main.py` and
the CSV, then run:

```powershell
python main.py
```

This opens a window with Dashboard, Basket records, Item insights, and Reports &
exports tabs. On the Dashboard, select **Import / refresh dataset** and choose
`Supermarket_dataset_PAI.csv`. The database is created at
`data\supermarket_baskets.sqlite3`; logs and generated reports go in `logs\` and
`reports\`. Importing replaces the database contents with the newly cleaned
source data.

On Windows, you can also double-click `Start_Supermarket_App.bat` to open the
desktop window without using the terminal.

The app uses Python's built-in Tkinter and SQLite; no extra packages are
required. If Tkinter is unavailable in your Python installation, use a standard
Windows Python installation that includes Tcl/Tk.

The original text menu is still available with:

```powershell
python main.py --cli
```

Run the unit tests with:

```powershell
python -m unittest discover -s tests -v
```

## Data preparation and duplicate policy

The loader requires `Member_number`, `Date`, and `itemDescription`. The cleaner
accepts `DD-MM-YYYY`, ISO `YYYY-MM-DD`, and `DD/MM/YYYY` dates; stores dates as
ISO strings; trims and collapses item whitespace; and case-folds item names so
variants such as `Whole Milk` and `whole milk` share one item. Missing or
malformed records are counted and skipped.

The source has no transaction-line identifier. Therefore, exact repeated
`Member_number + Date + itemDescription` rows are treated as duplicate input
records and deduplicated. This is an explicit assumption: if repeated identical
rows represent separate physical purchases, that multiplicity cannot be
recovered from these three source fields. A basket is the unique
`Member_number + Date` pair, so separate visits by the same member on one date
are not distinguishable in this dataset.

## Design and database

Responsibilities are separated into:

- `DataLoader` and `DataCleaner`: CSV schema validation and preparation.
- `DatabaseManager` and `BasketRepository`: schema, indexes, parameterized SQL
  retrieval, and transactional basket-item CRUD.
- `BasketAnalytics`: SQL summaries, activity trends, basket sizes, and frequent
  pairs.
- `AlgorithmService`: item co-occurrence graph, recommendations, and traversal.
- `VisualisationService`, `ReportExporter`, and `ActivityLogger`: SVG/CSV
  outputs and activity audit logging.
- `UserInterface` and `BasketDesktopApp`: CLI and graphical user workflows.

SQLite tables are `members`, `items`, `transactions`, and `basket_items`.
Transactions have one row per member/date; basket items have a composite primary
key, and foreign keys and indexes support data integrity and common lookups.
Search accepts member, item substring, and inclusive date-range filters.

## Analytics and algorithm

The summary reports total item records, members, items, and baskets; most/least
frequent items; active members; daily/monthly baskets; basket-size distribution;
and common item pairs. The recommendation uses baskets as the unit of support:
for an item A it ranks neighboring items B by the number of baskets containing
both and reports confidence `baskets(A and B) / baskets(A)`.

The algorithm stores an undirected adjacency map for the item co-occurrence
graph. Each edge weight is the number of baskets containing both items. Building
the graph takes `O(sum(k_i^2))` time for basket sizes `k_i` and `O(V + E)` graph
space. Top-k recommendations from a node with degree `d` take
`O(d log k)` using a bounded-size heap (`k` is the requested result count);
breadth-first connected-component traversal takes `O(V + E)`.

The desktop Dashboard shows dataset totals and item/monthly charts. The Basket
records tab supports filtered search and add/edit/delete; Item insights provides
co-purchase recommendations; Reports & exports creates CSV reports and three
dependency-free SVG visuals.
