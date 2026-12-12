# Supermarket Basket Data Management and AI-Ready Analytics System

## Reflective report

**Student ID:**  
**Programme:**  
**Module code:** WM9QF-15  
**Submission date:** 12 December 2026  
**Word count:** 3,000, including references and appendices

<!-- pagebreak -->

# Contents

1. Project overview  
2. Requirements and design  
3. Data preparation and database  
4. Algorithms and analytics  
5. Testing and debugging  
6. External tools and AI use  
7. Critical reflection  
8. Conclusion  
9. References  
10. Appendices A–E

## List of Figures

Figure 1: End-to-end system architecture  
Figure 2: Normalized database schema  
Figure 3: Whole milk leads with 2,363 baskets  
Figure 4: Monthly activity peaked at 711 baskets in May 2014  
Figure 5: Two-item baskets account for 10,012 baskets (66.9%)  
Figure 6: Historical macOS run: 19 tests passed in 0.898 seconds  
Figure 7: CLI menu and system verification on macOS  
Figure 8: macOS environment showing Python 3.13.9
Figure 9: Dashboard tab
Figure 10: Basket records tab
Figure 11: Item insights tab
Figure 12: Reports and exports tab

## List of Tables

Table 1: Dataset profile and headline findings  
Table 2: Requirement traceability  
Table 3: Main component responsibilities  
Table 4: Verification results  
Table A1: AI-use declaration  
Table D1: Test coverage and run context

<!-- pagebreak -->

# 1. Project overview

This project turns a three-column supermarket export into cleaned basket records, SQL summaries, recommendations, charts and CSV reports. The command-line interface (CLI) is the core assessment interface: its menu supports importing, analysis, filtering, CRUD, recommendations, exports, SQL evidence and verification. The Tkinter desktop GUI is supplementary.

The source is Dedhia’s (2020) supermarket transaction dataset. It contains member number, date and item description, but no receipt identifier, quantity or time. Consequently, a basket is defined as one member/date pair. This limitation affects what the analysis can establish and is treated as a data assumption, not a fact about real-world visits.

**Table 1: Dataset profile and headline findings**

| Measure | Result | Interpretation |
|---|---:|---|
| Input and cleaned rows | 38,765; 38,006 | 759 exact repeated records were removed; no invalid or missing rows were reported. |
| Members, items and baskets | 3,898; 167; 14,963 | A compact relational dataset suitable for local analysis. |
| Leading item | Whole milk in 2,363 baskets | Frequency is a useful baseline, but popularity alone can dominate recommendations. |
| Two-item baskets | 10,012 (66.9%) | Pair-level analysis is relevant; the chart title rounds this share to 67%. |

The system separates loading, cleaning, storage, retrieval, analytics, graph processing and presentation. Figure 1 shows how those responsibilities connect.

![End-to-end architecture diagram](reports/end%20to%20end%20system%20architecture.png)

**Figure 1: End-to-end system architecture**

# 2. Requirements and design

Requirements cover CSV import, record inspection and maintenance, co-purchase analysis and exports. Reliability requires input validation, database integrity, actionable errors and testable calculations. ISO/IEC 25010 frames functional suitability, reliability and maintainability as quality concerns (ISO/IEC, 2023).

**Table 2: Requirement traceability**

| Requirement | Implementation | Evidence |
|---|---|---|
| Import and clean CSV rows | Header checks, normalized dates and names, duplicate and rejection counts | Full-dataset test and import history |
| Inspect records and summaries | Parameterized filters and SQL aggregates | CLI options 2, 3 and 11 |
| Maintain records safely | Transactional add, update and delete operations | CLI options 4–6 and CRUD tests |
| Explain related items | Co-occurrence graph, count/lift ranking and bounded traversal | CLI option 7 and graph tests |
| Present and export findings | Three SVG charts and CSV exports | CLI options 8–10 |
| Verify behavior | Standard-library unit and dataset smoke tests | CLI option 12 and Figure 6 |

The architecture uses `main.py` as the CLI entry point and divides the core work among loader/cleaner, database/repository, analytics, graph and presentation services. The GUI reuses these services rather than duplicating business rules. This layered arrangement keeps data preparation and calculations available to both interfaces.

![Normalized relational schema](reports/figure_2_database_schema.png)

**Figure 2: Normalized database schema**

**Table 3: Main component responsibilities**

| Component | Responsibility | Observable result |
|---|---|---|
| DataLoader / DataCleaner | Validate CSV columns and normalize source rows | Cleaning counts and canonical records |
| DatabaseManager | Create schema and manage SQLite connection | Five related tables and constraints |
| BasketRepository | Parameterized queries and transactional CRUD | Filtered rows and safe updates |
| BasketAnalytics | Aggregate baskets, items and activity in SQL | Counts, monthly totals and pairs |
| AlgorithmService | Build the co-occurrence graph and rank paths | Recommendations and bounded BFS |
| UserInterface / presentation | Run CLI workflows, export CSV and SVG | Menu actions, evidence and output files |

# 3. Data preparation and database

The loader requires `Member_number`, `Date` and `itemDescription`. The cleaner normalizes supported date formats, trims and case-folds item names, and reports missing, invalid and duplicate rows. CSV reading uses Python’s standard module (Python Software Foundation, 2022a); data-centric AI emphasizes the importance of data quality and documented preparation (Whang et al., 2023).

This order matters: trimming and case-folding happen before uniqueness checks, so cosmetic spelling variants do not inflate item counts. Import-history rows retain each source path and cleaning totals for later comparison.

The source has no transaction-line identifier. Exact repeated member/date/item rows are therefore treated as duplicate input, not separate purchases. This is a declared assumption: the source cannot distinguish duplicated records from repeated identical items within one visit. Likewise, grouping on member/date may merge multiple same-day visits. Better source data would include a receipt identifier, item quantity and timestamp.

The database stores members, items, transactions, basket_items and import_history. The normalized relationships use keys, checks, uniqueness and indexes. The unique member/date constraint already supports those lookups, so a redundant index was removed. Import history records source and cleaning counts. Python’s `sqlite3` interface connects to SQLite (Python Software Foundation, 2022d); the official release notes document the engine’s version history (SQLite, 2022).

The repository performs CRUD transactionally; a conflicting update fails without losing the original row. Bound SQL parameters protect queries, and `%`/`_` are literal in item searches. File paths use Python’s path utilities (Python Software Foundation, 2022c).

The composite key on transaction/item also prevents a repeated item row in the same basket; foreign-key cascades remove its links when a parent is deleted. This trades the source’s lack of quantity for a simple binary item-presence model.

# 4. Algorithms and analytics

Each basket contributes an undirected edge for every distinct item pair, weighted by shared-basket count. Recommendations rank by count or lift:

`lift(A, B) = baskets(A and B) × total baskets / (baskets(A) × baskets(B))`

Lift compares co-occurrence with independent frequency; values above one indicate positive association, not causation. This follows association-rule methods (Amolochitis, 2022; Kaushik et al., 2023), applied to retail baskets (Idris et al., 2022).

The graph is rebuilt after import and each successful CLI mutation. A bounded `heapq` selects top recommendations (Python Software Foundation, 2022b). Breadth-first search (BFS) observes hop and edge-weight limits. For basket sizes `kᵢ`, construction is `O(Σkᵢ²)`; storage and worst-case traversal are `O(V + E)`.

Recommendation confidence is shared baskets divided by baskets containing the queried item, formatted to one decimal place. It describes conditional co-purchase frequency; it is not the probability that a shopper will buy the suggested product.

CLI options 2 and 7 show summaries and related items; options 8–10 generate SVG charts and CSV exports. Whole milk leads with 2,363 baskets, monthly activity peaks at 711 in May 2014, and 10,012 baskets contain two items. Figure 5 rounds 66.9% to 67%. These are descriptive, not predictive, findings.

Visual analytics is task-dependent; a survey of image/video analytics offers broader context for matching representation to task (Afzal et al., 2023). Design can affect viewer responses (Lan et al., 2022). Here, titles state findings, bars compare counts and a line shows monthly change.

![Most frequently purchased items](reports/figure3_top_item_frequency.png)

**Figure 3: Whole milk leads with 2,363 baskets**

![Monthly basket activity](reports/figure4_monthly_activity.png)

**Figure 4: Monthly activity peaked at 711 baskets in May 2014**

![Basket-size distribution](reports/figure5_basket_sizes.png)

**Figure 5: Two-item baskets account for 10,012 baskets (66.9%)**

# 5. Testing and debugging

Tests cover normalization, duplicate handling, rejected input, SQL filters, atomic updates, recommendations, minimum support, BFS bounds, import audit, charts and a full-dataset smoke test. The standard-library `unittest` framework runs the suite (Python Software Foundation, 2022f). The current Windows run used Python 3.12.10: 21 tests passed in 4.361 seconds. This is separate from the historical Mac capture in Figure 6, which shows 19 tests passing in 0.898 seconds. The Mac capture predates two additional tests; it is not presented as the current suite result.

Tests use separate temporary databases for isolation.

The first schema test exposed a duplicated `NOT` token that prevented table creation. I reproduced the failure against an in-memory SQLite database, corrected `schema.sql`, and reran the suite. A lift-ranking fixture initially gave two candidates equal lift; replacing it with a discriminating fixture made the intended behavior testable. Later, a manual CLI check showed recommendations could become stale after CRUD because the graph was built only at load time. Rebuilding it after each successful mutation fixed the root cause. These failures led to targeted regression tests rather than relying only on a successful launch.

The test module protects the GUI import: when Tkinter is unavailable, the two GUI-specific cases skip while data, SQL and CLI tests still run.

**Table 4: Verification results**

| Area | Verification | Result |
|---|---|---|
| Cleaning | Mixed date formats, case, duplicates and invalid input | Pass |
| Database | Constraints, filters and atomic conflict handling | Pass |
| Algorithms | Lift ranking, minimum shared baskets and bounded BFS | Pass |
| Interface state | Graph refresh after successful CLI mutations | Pass |
| Visual output | Three SVG charts and expected labels | Pass |
| Full source | Clean and summarize all 38,765 input rows | Pass |

![Historical Mac test and CLI verification capture](screenshots/mac-test-run-19.png)

**Figure 6: Historical macOS run: 19 tests passed in 0.898 seconds**

# 6. External tools and AI use

The application uses Python’s standard library: `csv`, `heapq`, `pathlib`, `sqlite3`, `tkinter` and `unittest` (Python Software Foundation, 2022a–f). The CLI is the core interface; Tkinter is supplementary and requires a Tk-enabled Python installation (Python Software Foundation, 2022e). No external charting or graph packages are required. The dated Python documentation cited here is for the 3.11 standard library, released in 2022; the captured Mac environment used Python 3.13.9.

The Copilot SDK assistant supported code edits, test suggestions and report drafting. I reviewed suggestions against the source, database output and tests; I remain responsible for the selected requirements, interpretation and final text. Appendix A records this use. The tool did not replace testing or serve as evidence for the numerical findings.

# 7. Critical reflection

At the start, I treated the task mainly as importing a CSV and producing charts. The most difficult decision was defining a basket from only member, date and item fields. I initially wanted to describe each member/date group as a visit, but the file has no receipt identifier or time. I learned to separate what the data can show from what I would like it to show. I now state the grouping and duplicate rules as assumptions and would request receipt-level data before making claims about individual visits or quantities.

I learned that SQL design shapes later analysis. Normalized members and items reduced repetition; transaction and basket-item keys enabled co-occurrence queries, while constraints protected edits. I checked query plans before indexing: the unique member/date key supported lookups, so extra indexing was redundant. Import history made counts auditable.

Graph analysis changed how I interpret recommendations. Raw counts favored whole milk, while lift compared each pair with its item frequencies. Bounded BFS taught me to limit traversal. CLI CRUD exposed a derived-data lifecycle: mutations must rebuild the in-memory graph. A check found stale recommendations; a regression test made the fix durable.

I would test earlier and keep small, discriminating fixtures from the beginning. The equal-lift fixture taught me that a test can pass while failing to distinguish the intended algorithms. I would also choose and document the CLI as the primary assessed interface earlier, then treat the GUI as optional enhancement. This would focus evidence on the menu and make the test workflow less dependent on Tkinter availability. Finally, I would add source-data validation for receipt identifiers and quantity, and evaluate recommendations on a later time period before describing them as useful to shoppers. Debugging shifted my approach from polishing visible features to checking assumptions, reproducing failures and verifying each fix.

# 8. Conclusion

The project delivers a usable CLI-led basket system with a supplementary GUI, normalized SQLite storage, transparent cleaning, transactional maintenance, co-occurrence analysis and repeatable exports. Testing found and corrected defects in schema creation, fixture design and graph refresh. Its main limitation is source-data ambiguity. The work is a foundation for future AI analysis, not a trained or validated predictive model.

# 9. References

The list contains 15 sources: 14 published or issued in 2022–2023 and the 2020 dataset attribution. Access dates are consistent with the submission date.

Afzal, S., Ghani, S., Hittawe, M.M., Rashid, S.F., Knio, O., Hadwiger, M. and Hoteit, I. (2023) ‘Visualization and visual analytics approaches for image and video datasets: A survey’, *ACM Transactions on Interactive Intelligent Systems*, 13(1), pp. 1–41. Available at: https://doi.org/10.1145/3576935 [Accessed 12 December 2026].

Amolochitis, E. (2022) ‘Quantitative association rules mining’, in *Algorithms and applications for academic search, recommendation and quantitative association rule mining*. New York: River Publishers, pp. 77–100. Available at: https://doi.org/10.1201/9781003337140-4 [Accessed 12 December 2026].

Dedhia, H. (2020) *Groceries dataset* [Dataset]. Kaggle. Available at: https://www.kaggle.com/datasets/heeraldedhia/groceries-dataset [Accessed 12 December 2026].

Idris, A.I., Sampetoding, E.A.M., Ardhana, V.Y.P., Maritsa, I., Sakri, A., Ruslan, H. and Manapa, E.S. (2022) ‘Comparison of Apriori, Apriori-TID and FP-Growth algorithms in market basket analysis at grocery stores’, *The IJICS (International Journal of Informatics and Computer Science)*, 6(2), pp. 107–112. Available at: https://doi.org/10.30865/ijics.v6i2.4535 [Accessed 12 December 2026].

ISO/IEC (2023) *ISO/IEC 25010:2023 Systems and software quality models*. Available at: https://www.iso.org/standard/78176.html [Accessed 12 December 2026].

Kaushik, M., Sharma, R., Fister, I. and Draheim, D. (2023) ‘Numerical association rule mining: A systematic literature review’, *arXiv*, arXiv:2307.00662. Available at: https://arxiv.org/abs/2307.00662 [Accessed 12 December 2026].

Lan, X., Wu, Y., Chen, Q. and Cao, N. (2022) ‘The chart excites me! Exploring how data visualization design influences affective arousal’, *arXiv*, arXiv:2211.03296. Available at: https://arxiv.org/abs/2211.03296 [Accessed 12 December 2026].

Python Software Foundation (2022a) ‘csv — CSV file reading and writing’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/csv.html [Accessed 12 December 2026].

Python Software Foundation (2022b) ‘heapq — Heap queue algorithm’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/heapq.html [Accessed 12 December 2026].

Python Software Foundation (2022c) ‘pathlib — Object-oriented filesystem paths’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/pathlib.html [Accessed 12 December 2026].

Python Software Foundation (2022d) ‘sqlite3 — DB-API 2.0 interface for SQLite databases’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/sqlite3.html [Accessed 12 December 2026].

Python Software Foundation (2022e) ‘tkinter — Python interface to Tcl/Tk’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/tkinter.html [Accessed 12 December 2026].

Python Software Foundation (2022f) ‘unittest — Unit testing framework’, *Python 3.11.0 documentation*. Available at: https://docs.python.org/3.11/library/unittest.html [Accessed 12 December 2026].

SQLite (2022) *SQLite 3.40.0 release notes*. Available at: https://www.sqlite.org/releaselog/3_40_0.html [Accessed 12 December 2026].

Whang, S.E., Roh, Y., Song, H. and Lee, J.-G. (2023) ‘Data collection and quality challenges in deep learning: A data-centric AI perspective’, *The VLDB Journal*, 32(4), pp. 791–813. Available at: https://doi.org/10.1007/s00778-022-00775-9 [Accessed 12 December 2026].

<!-- pagebreak -->

# Appendix A: AI-use declaration

The declaration records how assistance was used and how the work was checked.

**Table A1: AI-use declaration**

| Date | Tool and task | Verification and responsibility |
|---|---|---|
| 12 December 2026 | Copilot SDK in VS Code: coding assistance, test suggestions and report drafting | I checked changes against source, tests and database results; I selected and edited the final content. |

# Appendix B: Repository and Mac run instructions

The project repository is `https://github.com/9STEVE/Basket-Analysis`. Its runtime files include `main.py`, `Start_Supermarket_App.command`, `Supermarket_dataset_PAI.csv`, `basket_system/schema.sql`, the service modules, tests and the `data/`, `logs/`, `reports/` and `screenshots/` folders. The database schema is a tracked source file; the five tables are members, items, transactions, basket_items and import_history.

On macOS, use Terminal in the project folder. Check the Python version and required modules, then start the assessed CLI and run tests:

```text
python3 --version
python3 -c "import sqlite3; print(sqlite3.sqlite_version)"
python3 main.py --cli
python3 -m unittest discover -s tests -v
```

The captured Mac environment showed Python 3.13.9 (Figure 8). Tkinter is only needed for the supplementary GUI; the CLI and database workflow do not require a Tk window.

# Appendix C: macOS CLI evidence

Figure 7 is a genuine macOS capture showing the full CLI menu and system-verification output.

![macOS CLI menu and verification output](screenshots/mac-cli-verification.png)

**Figure 7: CLI menu and system verification on macOS**

Figure 8 records the Python version used in the separate Mac terminal session.

![macOS Python version](screenshots/mac-python-version.png)

**Figure 8: macOS environment showing Python 3.13.9**

# Appendix D: Test coverage

The historical Mac screenshot reports 19 tests, no failures or errors, and a runtime of 0.898 seconds. The current source adds two focused tests. On this Windows workspace, the current 21-test suite passed in 4.361 seconds under Python 3.12.10. These are separate runs and are labelled separately.

**Table D1: Test coverage and run context**

| Test group | Behaviors covered | Current result |
|---|---|---|
| Cleaning and import | Date/name normalization, duplicate policy, missing columns and full CSV | Pass |
| SQL and CRUD | Search filters, safe update conflicts, import-history counts | Pass |
| Graph and analytics | Count/lift ranking, minimum support, BFS limits and graph refresh | Pass |
| Presentation | Confidence formatting, chart output and singular “1 item” label | Pass |
| Suite summary | Current Windows run; 21 tests, 4.361 seconds | Pass |
| Historical Mac capture | Earlier run; 19 tests, 0.898 seconds | Pass |

<!-- pagebreak -->

# Appendix E: GUI screenshots

These screenshots show the supplementary GUI views; the CLI remains the primary interface.

![Dashboard tab](screenshots/dashboard.png)

**Figure 9: Dashboard tab**

![Basket records tab](screenshots/Basket%20Records.png)

**Figure 10: Basket records tab**

![Item insights tab](screenshots/item%20insights.png)

**Figure 11: Item insights tab**

![Reports and exports tab](screenshots/reports%20and%20exports.png)

**Figure 12: Reports and exports tab**
