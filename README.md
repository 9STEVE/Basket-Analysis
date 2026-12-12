# Supermarket Basket Data Management and AI-Ready Analytics System

A Python desktop application and command-line interface for importing,
validating, querying, maintaining, analysing, and visualising the supermarket
basket dataset. It uses Python's standard library, Tkinter, and SQLite; no
third-party packages are required.

## Application screenshots

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Basket records

![Basket records](screenshots/Basket%20Records.png)

### Item insights

![Item insights](screenshots/item%20insights.png)

### Reports and exports

![Reports and exports](screenshots/reports%20and%20exports.png)

## macOS CLI and verification evidence

These are genuine captures from the macOS Terminal/VS Code session. The test
capture is an earlier 19-test run; the current source has 21 tests.

### CLI menu and verification

![macOS CLI menu and system verification](screenshots/mac-cli-verification.png)

### Test run

![Run with 19 passing tests](screenshots/mac-test-run-19.png)

### Python environment

![Terminal capture showing Python 3.13.9](screenshots/mac-python-version.png)

### Workspace capture

![VS Code workspace and terminal capture](screenshots/mac-workspace-environment-historical.png)

This capture includes an earlier README view and is retained as historical
context; the current tested Python version is 3.11.3.

## Project structure

```text
FINAL PROJECT/
├── main.py
├── README.md
├── Start_Supermarket_App.command
├── Supermarket_dataset_PAI.csv
├── basket_system/
│   ├── __init__.py
│   ├── core.py
│   ├── analytics.py
│   ├── gui.py
│   ├── presentation.py
│   └── schema.sql
├── tests/
│   └── test_basket_system.py
├── data/
│   └── supermarket_baskets.sqlite3
├── reports/
├── logs/
└── screenshots/
```

Generated reports and charts are saved in `reports/`; the database and activity
log are in `data/` and `logs/`. `screenshots/` is reserved for project screenshots.

## Prerequisites

- Python 3.10 or later. Tested on macOS with Python 3.11.3; the macOS
  release is not recorded.
- Tkinter/Tcl-Tk enabled for the desktop GUI. Python distributions from
  python.org include Tkinter on macOS.
- No additional Python packages are needed.

On macOS, open Terminal in the project folder and verify the Python version and
required modules:

```bash
python3 --version
python3 -c "import sqlite3, tkinter; print('SQLite and Tkinter are available')"
```

If Python 3.11 was installed with Homebrew, install the matching Tkinter
package and verify it:

```bash
brew install python-tk@3.11
python3 -c "import tkinter; print(tkinter.TkVersion)"
```

If Tkinter is still unavailable, install Python 3.11 from python.org, which
includes a Tk-capable installation for macOS.

The CLI and unit tests require only Python and SQLite.

## Run the application

On macOS, double-click `Start_Supermarket_App.command` in Finder to start the
GUI. You can also launch it from Terminal:

```bash
python3 main.py
```

To run the command-line interface instead:

```bash
python3 main.py --cli
```

On Windows, run `python main.py`.

Import the dataset from the GUI's **Dashboard** using **Import / refresh
dataset**, or choose option **1** in the CLI. The default CSV is
`Supermarket_dataset_PAI.csv` beside `main.py`; both interfaces allow choosing
another CSV. Importing replaces the database contents with the cleaned source
records.

## Tests

Run the unit and dataset smoke tests from the project folder:

```bash
python3 -m unittest discover -s tests -v
```

## Generated charts and reports

The GUI's **Reports & exports** tab can export an analytics CSV and create three
SVG charts. The **Basket records** tab exports filtered records to CSV. Outputs
are saved in `reports/` by default (or to the path selected in a save dialog).
The CLI offers the same operations in its menu. Activity is logged to
`logs/activity.log`.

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
- `UserInterface`: input validation, menu workflows, and user-facing output.

SQLite tables are `members`, `items`, `transactions`, `basket_items`, and
`import_history`. Transactions have one row per member/date; basket items have a
composite primary key; and `import_history` records source and cleaning counts
for each import. Foreign keys and indexes support data integrity and common
lookups. Search accepts member, item substring, and inclusive date-range
filters.

## Analytics and algorithm

The summary reports total item records, members, items, and baskets; most/least
frequent items; active members; daily/monthly baskets; basket-size distribution;
and common item pairs. Recommendations can be ranked by co-basket count or by
lift, and require a configurable minimum number of shared baskets. Lift is
`baskets(A and B) * total_baskets / (baskets(A) * baskets(B))`; values above 1
indicate a positive association relative to independent frequency.

The algorithm stores an undirected adjacency map for the item co-occurrence
graph. Each edge weight is the number of baskets containing both items. Building
the graph takes `O(sum(k_i^2))` time for basket sizes `k_i` and `O(V + E)` graph
space. Top-k recommendations from a node with degree `d` take
`O(d log k)` using a bounded-size heap (`k` is the requested result count);
breadth-first connected-component traversal takes `O(V + E)`. The GUI and CLI
also expose bounded BFS with maximum-hop and minimum-edge-weight controls.

The GUI provides Dashboard, Basket records, Item insights, and Reports & exports
areas. Recommendations display confidence as a percentage; the underlying
confidence calculation remains the number of baskets containing both items
divided by the number of baskets containing the queried item.

In the CLI, option **8** produces three dependency-free SVG visuals: top-item
frequency, monthly basket activity, and basket-size distribution. Options **9**
and **10** export filtered records and analytics reports as CSV. Option **2**
shows additional member, daily activity, least-popular item, and pair summaries.
