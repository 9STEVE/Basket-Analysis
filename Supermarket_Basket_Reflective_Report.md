**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Supermarket Basket Data Management and AI-Ready Analytics System** 

Student: ____________________ 

Programme: ____________________ 

Submission date: 10 December 2026 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 1 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Table of Contents** 

|Table of Contents.................................................................................................................1|
|---|
|List of Figures......................................................................................................................2|
|List of Tables....................................................................................................................... 2|
|Project Overview.................................................................................................................2|
|Requirement Analysis..........................................................................................................3|
|Software Design and Implementation.................................................................................4|
|Architecture and responsibilities......................................................................................4|
|Dataset Preparation and Database Design........................................................................5|
|Data Structures and Algorithms...........................................................................................6|
|Analytics, Visualisation and AI Relevance.........................................................................6|
|Testing and Debugging........................................................................................................8|
|External Tools, Libraries and AI Use................................................................................10|
|Critical Reflection and Future Improvements...................................................................10|
|Conclusion......................................................................................................................... 10|
|References..........................................................................................................................11|
|Appendix A: AI Declaration..............................................................................................11|
|Appendix B: GitHub Repository and Mac Run Instructions.............................................12|
|Appendix C: Visual Evidence...........................................................................................12|
|Appendix K: Test Evidence...............................................................................................18|



|**List of Figures**|
|---|
|Figure 1: End-to-end system architecture............................................................................3|
|Figure 2: Normalized database schema...............................................................................5|
|Figure 3: Whole milk leads with 2,363 baskets...................................................................7|
|Figure 4: Monthly activity peaked at 711 baskets in May 2014..........................................7|
|Figure 5: Two-item baskets account for 66.9% of baskets..................................................8|
|Figure 6: Automated test run showing 19 passing tests......................................................9|
|Figure 7: Corrected entity relationship diagram................................................................13|
|Figure 8: Dashboard tab.....................................................................................................13|
|Figure 9: Basket records tab..............................................................................................14|
|Figure 10: Item insights tab...............................................................................................14|
|Figure 11: Reports & exports tab.......................................................................................15|
|Figure 12: Most purchased items.......................................................................................15|
|Figure 13: Monthly basket activity....................................................................................16|
|Figure 14: Basket size distribution....................................................................................16|



Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 2 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

|Figure 15: unittest output...................................................................................................17|
|---|
|Figure 16: Activity log excerpt..........................................................................................17|
|Figure 17: CLI menu.........................................................................................................18|
|Figure 15: unittest output...................................................................................................18|



#### **List of Tables** 

|Table 1: Three headline findings.........................................................................................2|
|---|
|Table 2: Requirement traceability.......................................................................................3|
|Table 4: Main component responsibilities...........................................................................4|
|Table 5: Algorithm comparison...........................................................................................6|
|Table 6: Selected verification cases.....................................................................................8|



Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 3 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Project Overview** 

This report evaluates a Python application that converts a three-column supermarket transaction export into cleaned, queryable basket data. It provides relational summaries, item co-occurrence analysis, customer activity exploration, CRUD operations, visualisations and exports. The application supports both operational basket review and AI-ready preparation through consistent item names, stable member/date basket keys and explicit analytical measures. 

The application runs on macOS and Windows; relative paths and Tkinter keep it portable. 

The project addresses a supermarket scenario in which staff need to understand transactions and purchasing patterns. It connects a simple source to totals, customer activity, item relationships and exportable records. 

**Table 1: Three headline findings** 

|**Finding**|**Evidence**|**Interpretation**|
|---|---|---|
|Whole milk is the leading<br>item|2,363 baskets|Frequency alone makes it a<br>useful baseline, but it can<br>dominate<br>count-ranked<br>recommendations.|
|Two-item<br>baskets<br>dominate|10,012 of 14,963 baskets<br>(66.9%)|The data is mostly pair-<br>like, which supports a<br>compact basket model.|
|Lift changes sausage<br>recommendations|Count: whole milk; lift:<br>rum, meat spreads, spices|Lift reduces popularity bias<br>and surfaces rarer, more<br>specific associations.|



The architecture separates ingestion, cleaning, persistence, retrieval, analytics and presentation. Figure 1 shows the flow from CSV to user-facing outputs. 

## Figure 1: End-to-end system architecture 



<!-- Start of picture text -->
CSV dataset SQLite database Python services Graph algorithm User output<br>DataLoader / Cleaner 4 relational tables Repository/Analytics Co-occurrence / ranks GUI/CSV/SVG<br><!-- End of picture text -->

**Figure 1: End-to-end system architecture** 

The central design decision is to preserve the basket as a member/date group rather than treating each row independently. This is consistent with the use of a transaction key and a basket-item junction table. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 4 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Requirement Analysis** 

Requirements became observable acceptance conditions. Importing must report retained and rejected rows, filtering must preserve date limits, CRUD operations must maintain consistency, and the algorithm must return supported relationships. Usability, maintainability, efficiency, reliability, scalability, error handling and readability were therefore tested through clear interfaces, modular code, constraints and repeatable tests. 

Functional requirements include loading, cleaning, SQL querying, filtering, CRUD, visualisation, analysis and exporting. Validation, parameterised queries, transaction-safe updates and clear errors support reliability and usability. 

**Table 2: Requirement traceability** 

|**Brief area**|**Requirement**|**Acceptance evidence**|
|---|---|---|
|Data import|Load the named CSV,<br>validate headers and clean<br>invalid, missing and<br>duplicate rows (Albert and<br>Rizzo,2024).|38,765 source rows; 38,006<br>retained; 759 duplicates; 0<br>invalid; 0 missing.|
|Database|Store normalized basket<br>data<br>with<br>integrity<br>constraints.|Four core tables, foreign<br>keys, unique member/date<br>and item constraints.|
|CRUD|Add, edit, delete and<br>confirm destructive actions<br>(Srivastava and Guided,<br>2023).|Atomic update test and<br>delete confirmation in the<br>GUI.|
|Analytics|Provide summaries, ranked<br>pairs, recommendations<br>and traversal.|CLI option 2 and Item<br>insights tab; lift and<br>bounded BFS outputs.|
|Visualisation|Produce readable charts<br>and exports.|Three regenerated SVG<br>charts; CSV exports.|
|Testing|Provide<br>repeatable<br>automated checks.|19 passing unittest cases,<br>including<br>full-dataset<br>smoke coverage.|
|Mac usability|Run from Terminal with<br>standard Python tooling.|README<br>macOS<br>instructions<br>and<br>TkDefaultFont styling.|



MoSCoW prioritisation treated import, persistence, CRUD, search and analysis as Must-have features; charts, logging and exports as Should-have features; and forecasting or live inventory integration as future Could-have work. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 5 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Software Design and Implementation** 

#### **Architecture and responsibilities Table 3: Main component responsibilities** 

The components follow a clear flow: the loader reads the CSV, the cleaner creates validated records, and DatabaseManager applies the schema before BasketRepository writes them. Analytics and AlgorithmService query the stored data, while the GUI and CLI present results (Gupta and Sharma, 2023). This separation permits calculation testing without a window and allows a future interface to reuse the same services. 

|**Component**|**Responsibility**||**Key evidence**||
|---|---|---|---|---|
|main.py|CLI entry point<br>verification table.|and|Options 1–12.||
|DataLoader / DataCleaner|CSV validation, date<br>normalization<br>deduplication(Bi et<br>2023).|/item<br>and<br>al.,|Cleaning report.||
|DatabaseManager|Schema,<br>constr<br>import<br>history<br>transactions (Malakar,<br>and Kumar,2025).|aints,<br>and<br>Roy|schema.sql and<br>tables.|SQLite|
|BasketRepository|Parameterized search<br>transactional CRUD.|and|Escaped LIKE and<br>update.|atomic|
|BasketAnalytics|SQL summaries and<br>pairs.|top|Heap-based top-<br>selection.|k pair|
|AlgorithmService|Weighted graph,<br>rankingand bounded B|lift<br>FS.|Sausage<br>and<br>outputs.|yogurt|
|BasketDesktopApp|Tkinter GUI and g<br>reuse.|raph|Four tabs and impo|rt audit.|
|VisualisationService<br>/<br>ReportExporter|SVG/CSV outputs<br>finding-led titles.|and|Three regenerated c|harts.|



The classes apply object-oriented separation of concerns. DataLoader and DataCleaner handle input; DatabaseManager and BasketRepository manage persistence and CRUD; BasketAnalytics produces summaries; AlgorithmService owns graph analysis; and presentation classes manage charts, exports and interfaces (Ylitalo, 2025). Each class has a focused responsibility and communicates through explicit objects and methods. This organisation supports reuse, focused testing, maintenance and extension, while a stable repository interface would allow a future AI module to use the same cleaned data without depending on Tkinter. 

#### **Dataset Preparation and Database Design** 

The loader requires Member_number, Date and itemDescription. The cleaner accepts DD-MMYYYY, YYYY-MM-DD and DD/MM/YYYY, stores canonical ISO dates, collapses whitespace and case-folds item descriptions. Missing values, invalid dates and exact duplicates are counted separately. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 6 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

The duplicate rule is explicit because the source has no receipt identifier or quantity: repeated member/date/item rows are treated as duplicate records rather than separate purchases. 

The normalized schema has members, items, transactions and basket_items, plus import_history. transactions uses a unique (member_number, transaction_date) key, so a separate member index is redundant. SQLite's query planner uses the covering unique index for member searches, and the redundant idx_transactions_member index was removed. 

The normalized schema stores members and items once, uses transactions for member/date baskets, and connects them through basket_items. Import history records source counts and distinguishes loaded data from rejected rows. 

CRUD is implemented through BasketRepository. Add and delete operations update basket-item rows transactionally, while update removes the original row and inserts the replacement in the same SQLite transaction. Duplicate targets raise an error and leave the original data unchanged. Searches combine member, item and inclusive date filters with parameterised SQL. 

CHECK constraints enforce positive member numbers, trimmed non-empty item names, ISO-valid dates and non-negative import counts. Foreign keys use ON DELETE CASCADE for basket items. The schema is kept in basket_system/schema.sql for readability and repeatability. 

# Figure 2: Normalized database schema 



<!-- Start of picture text -->
transactions<br>members PK transaction_id items<br>FK member_number<br>PK member_number PK item_id<br>transaction_date<br>description<br>UNIQUE(member, date)<br>UNIQUE(item_id)<br>basket_items<br>PK(transaction_id,item_id)<br>FK transaction_id<br>FK item_id<br><!-- End of picture text -->

**Figure 2: Normalized database schema** 

#### **Data Structures and Algorithms** 

The selected structure is an undirected weighted adjacency map. Each item is a vertex and each edge records the number of distinct baskets containing both items. This representation is appropriate because basket relationships are sparse, pairwise and unordered; adjacency lookup supports immediate 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 7 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

neighbour inspection without scanning every item pair. Building the graph takes O(sum(k_i^2)) time for basket sizes k_i and O(V + E) storage. 

The graph preserves relationships rather than reducing data to item frequencies. Its adjacency map provides direct neighbour lookup, and edge weights support explainable ranking. Larger data may require partitioning or an external graph store. 

Recommendation ranking uses lift: 

<mark>lift(A, B) = co_baskets(A, B) × total_baskets / (baskets(A) × baskets(B))</mark> 

Lift ranking evaluates each neighbour using co_baskets(A,B) x total_baskets / (baskets(A) x baskets(B)). A value above one indicates a positive association relative to item popularity. The implementation first applies a minimum shared-basket threshold, then uses a bounded heap to select the top k candidates in O(d log k), where d is the queried item's degree. Count ranking is retained as a simpler comparison. 

The bounded breadth-first search uses a queue, records distances and visits only edges above the configured weight (Biju et al., 2025). It produces nearby items ordered by hops and edge strength. Its worst-case traversal is O(V + E), but the hop limit and result cap make the practical search bounded. The default two-hop search returns 25 items rather than the full 167-item component. 

#### **Analytics, Visualisation and AI Relevance** 

The analytics layer produces totals, frequent and least-frequent items, active members, daily/monthly activity, basket-size distribution and top pairs. The 10,012 two-item baskets are 66.9% of all baskets. Whole milk appears in 2,363 baskets, and the top pair is other vegetables with whole milk at 222 baskets. 

Chart titles state findings rather than generic labels (Li et al., 2026). The top-item chart explains that whole milk leads, the monthly chart names the peak month, and the basket-size chart states the twoitem share. This makes the visual evidence self-contained for a reader. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 8 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 



<!-- Start of picture text -->
Whole Milk leads with 2,363 baskets<br>2,363<br>whole milk 2,363<br>1,772<br>other vegetables 1,827<br>rolls/buns 1,646<br>1,182<br>soda 1,453<br>591<br>yogurt 1,285<br><!-- End of picture text -->

**Figure 3: Whole milk leads with 2,363 baskets** 

**Figure 4: Monthly activity peaked at 711 baskets in May 2014** 



<!-- Start of picture text -->
Monthly activity peaked at 711 baskets (2014-05)<br>711<br>533<br>356<br>178<br>2014-01 2014-04 2014-07 2014-10 2015-01 2015-04 2015-07 2015-10 2015-12<br><!-- End of picture text -->

**Figure 5: Two-item baskets account for 66.9% of baskets** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 9 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

The findings are descriptive rather than causal. High lift shows stronger-than-expected co-occurrence without proving causation. The monthly peak may reflect coverage or seasonality, and absent demographics and timestamps limit interpretation. 

The cleaned entities and stable basket keys could support association-rule mining, customer segmentation, recommendation systems, intelligent dashboards and automated retail decision support. A recommendation model should be evaluated on held-out baskets against a popularity baseline using precision@k, recall@k and coverage. Segmentation would require additional customer attributes, while production decision support would also need confidence intervals, business constraints and privacy controls. 

#### **Testing and Debugging** 

Testing used unit, integration and full-dataset checks. Temporary databases protected live data. Tests covered cleaning, wildcard searches, constraints, CRUD, failed updates, empty datasets, lift, support thresholds and bounded traversal. The full smoke test processed all 38,765 source rows and confirmed the expected totals, giving confidence in both normal and failure behaviour. 

#### **Table 4: Selected verification cases** 

ataCleaningTests.test_non_positive_member_numbers_are_rejected) ok 

test_normalizes_dates_and_item_names_and_removes_exact_duplicates( test_basket_system.DataCleaningTests.test_normalizes_dates_and_item _names_and_removes_exact_duplicates) ... ok test_full_csv_smoke (test_basket_system.FullDatasetSmokeTests.test_ full_csv_smoke) ... ok 

Ran 19 tests in 9.069s 

OK 

#### **Figure 6: Automated test run showing 19 passing tests** 

AI assistance was a productivity aid, not an authority. Proposed changes were reviewed against source code, compiled, tested and checked in the application. Numerical claims came from SQL or assertions, and generated text was verified before inclusion. This keeps the author responsible for decisions and preserves academic integrity. 

|**Area**|**Test**|**Observed result**|
|---|---|---|
|Cleaning|Mixed<br>dates,<br>case,<br>duplicates, invalid and<br>missingrows|PASS|
|Search|Literal % and_characters|PASS|
|Database|Redundant member index<br>absent|PASS|
|Algorithms|Lift differs from count and<br>minimum support filters|<sup>PASS</sup>|



Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 10 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

|**Area**|**Test**|**Observed result**|
|---|---|---|
||results||
|Traversal|max_hops and min_weight<br>limit output|PASS|
|GUI|Import records history|PASS|
|Full dataset|38,765 → 38,006; 14,963<br>baskets;167 items|PASS|



The strengths are the end-to-end workflow, clear responsibilities and transparent calculations. Limitations include the source fields and desktop-only deployment. Future work should add receipt identifiers, quantities and timestamps, then evaluate recommendations with time-based validation, access controls and backup policies. 

A debugging issue was found in the initial schema script: a duplicated NOT token prevented table creation. The error was reproduced in an in-memory SQLite database, corrected in schema.sql and verified by the full test suite. A second issue was an incorrect test fixture: the initial lift data produced equal lift values, so it was replaced with a fixture that demonstrably distinguishes lift from count. 

The project demonstrates that Programming for AI begins with reliable data engineering. Cleaning, identifiers, database integrity and interpretable analytics provide prerequisites for trustworthy models. It creates a reproducible pipeline for future prediction, segmentation and recommendation without claiming to implement those models. 

#### **External Tools, Libraries and AI Use** 

The implementation deliberately uses the Python standard library: csv, sqlite3, dataclasses, pathlib, logging, heapq, collections, tkinter and unittest. This avoids package installation and keeps the core workflow portable. pandas would simplify exploratory transformation but adds a dependency; SQLAlchemy would abstract database access but would not improve this small schema; matplotlib offers richer plotting but is unnecessary for the three dependency-free SVG charts; Streamlit would simplify web deployment but would change the desktop design; NetworkX would provide more graph features but add overhead; and pytest would offer richer fixtures while unittest already meets the project's needs. 

SQLite supported storage and query-plan inspection, and Tkinter provided the GUI (TkDocs, 2025). A Copilot SDK assistant proposed changes and tests, but source inspection, compilation, automated tests, database queries and interface checks verified every result. 

#### **Critical Reflection and Future Improvements** 

The strongest result is an end-to-end workflow that connects cleaning, relational storage, maintenance, analysis and exports. The most important improvement is lift: it moves sausage recommendations away from whole milk and toward rarer, more specific items. The bounded BFS also makes graph traversal useful instead of returning all 167 items. 

The principal limitation is the source's lack of a transaction identifier, quantity and timestamp. Member/date grouping can merge multiple visits and duplicate rows cannot be distinguished from 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 11 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

repeated purchases. The system states these assumptions explicitly rather than pretending the data has more information than it does. 

Future scalability work should add receipt identifiers, quantities, timestamps and import batches. For larger datasets, indexes should be reviewed with query plans, while a server database would support concurrent users and backups. Dask or Spark could process larger-than-memory imports, parallel workers could build graph partitions, and GPU acceleration could help matrix-based modelling. These options are not currently necessary for 38,765 rows, but they provide a clear growth path. 

#### **Conclusion** 

The project delivers a portable, tested basket analytics system. It demonstrates data preparation, relational modelling, SQL, object-oriented design, graph algorithms, GUI development, visualisation, testing and critical evaluation. It also supports Programming for AI by converting raw transactions into validated entities, reproducible features and interpretable associations that could underpin future models. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 12 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### **Reference list** 

- Albert, J. and Rizzo, M. (2024). Importing data. _Use R!_ , pp.173–201. doi:10.1007/978-3-031-760747_6. 

- Bi, F., Han, F., Zhao, S., Li, J., Zhang, Y. and Wang, W. (2023). _OpenPerf: A benchmarking framework for the sustainable development of the open-source ecosystem_ . arXiv. Available at: https://arxiv.org/abs/2311.15212v1 [Accessed 11 Dec. 2026]. 

- Biju, A., Mp, G., N, J., Chris, A. and Thaleeparambil, N.R. (2025). Efficient pathfinding in a maze to overcome challenges in robotics and AI using breadth-first search. In: _2025 IEEE 14th International Conference on Communication Systems and Network Technologies (CSNT)_ . [online] IEEE, pp.727–732. Available at: https://ieeexplore.ieee.org/document/10968383 [Accessed 11 Dec. 2026]. 

- Gupta, U. and Sharma, R. (2023). A study of cloud-based solution for data analytics. _Internet of things_ , [online] pp.145–161. doi:10.1007/978-3-031-33808-3_9. 

- Li, L., Rossi, R., Kim, S., Choudhary, S., Franck, D., Mathur, P., Tu, Z. and Yue, Z. (2026). Charts are not images: On the challenges of scientific chart editing. _International Conference on Learning Representations_ , [online] 2026, pp.11937–11966. Available at: https://proceedings.iclr.cc/paper_files/paper/2026/hash/141ad4ee52ba0b1db87483cb8f173c4eAbstract-Conference.html [Accessed 11 Dec. 2026]. 

- Malakar, K. Das, Roy, S. and Kumar, M. (2025). Database Management System: Foundations and Practices. _Advances in Geographic Information Science_ , pp.191–255. doi:10.1007/978-3-03192017-2_7. 

- Srivastava, A. and Guided, M. (2023). CRUD API. _Juit.ac.in_ . [online] doi:http://ir.juit.ac.in:8080/jspui/jspui/handle/123456789/9864. 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 13 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

Ylitalo, V. (2025). Graph database recommendation system framework implementation for enhancing service configuration. _Lutpub.lut.fi_ . [online] doi:https://lutpub.lut.fi/handle/10024/170133. 

#### **Appendix A: AI Declaration** 

The declaration below is honest about AI assistance and does not transfer responsibility for the submitted work. 

Table A1: AI use declaration 

|**Date**|**Tool**|**Task**|**Check**|**Change**|
|---|---|---|---|---|
|10 Dec 2026|Copilot SDK in<br>VS Code|Implement lift,<br>bounded BFS,<br>bulk insert and<br>search<br>escaping.|Compilation,<br>19 tests, live<br>SQL and full-<br>dataset smoke<br>test.|Reviewed and<br>accepted only<br>after<br>verification.|
|10 Dec 2026|Copilot SDK in<br>VS Code|Improve GUI<br>and import-<br>history<br>handling.|GUI inspection<br>and focused<br>import-history<br>test.|Modified and<br>checked graph<br>rebuild<br>behavior.|
|10 Dec 2026|Copilot SDK in<br>VS Code|Rebuild report<br>and<br>appendices.|Cross-checked<br>figures, metrics<br>and source<br>paths.|Rephrased,<br>structured and<br>corrected<br>generated text.|



No AI output was copied as a claim without source or test evidence. I selected the requirements, interpreted the results, checked the code and remained responsible for the final submission. 

#### **Appendix B: GitHub Repository and Mac Run Instructions** 

Repository: https://github.com/9STEVE/Basket-Analysis 

- Basket-Analysis/ ├── main.py 

- ├── README.md 

- ├── Supermarket_dataset_PAI.csv 

- ├── basket_system/ 

- │   ├── core.py 

- │   ├── analytics.py 

- │   ├── gui.py 

- │   ├── presentation.py 

- │   └── schema.sql 

- ├── tests/test_basket_system.py 

- ├── data/supermarket_baskets.sqlite3 

- ├── reports/ 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 14 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

├── logs/activity.log └── screenshots/ 

On macOS: 

1. Open Terminal and change to the project folder. 

2. Confirm Python 3 and Tkinter: python3 -c "import sqlite3, tkinter; print('ready')". 

3. Start the GUI: python3 main.py. 

4. Start the CLI: python3 main.py --cli. 

5. Run tests: python3 -m unittest discover -s tests -v. 

6. Create a GitHub repository, add the project files, commit and push from Terminal. 

#### **Appendix C: Visual Evidence** 

The labelled figures support database, interface, analytics, testing, logging and command-line evidence. 

## Figure 2: Normalized database schema 



<!-- Start of picture text -->
transactions<br>members PK transaction_id items<br>FK member_number<br>PK member_number transaction_date PK item_id<br>UNIQUE(member,date) description UNIQUE<br>basket_items<br>PK(transaction_id,item_d)<br>FK transaction_id<br>FK item_id<br><!-- End of picture text -->

**Figure 7: Corrected entity relationship diagram** 

**Figure 8: Dashboard tab** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 15 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

### Supermarket Basket Analytics 

Explore purchases, manage records, and discover item relationships 



<!-- Start of picture text -->
Dashboard Basket records Item insights Reports & exports<br>Import / refresh dataset Refresh dashboard Dataset loac<br>ITEM RECORDS MEMBERS UNIQUE ITEMS BASKETS<br>38,006 3,898 167 14,963<br>Most purchased items Baskets by month<br>whole mik 2363<br>other vegetables 1827<br>rolls/buns 1646<br>soda 1453<br>yoãu 1285<br>root vegetables 1041<br>tropical fruit 1014<br>bottled water 908<br>sausage 903 2014-01 2014-04 2014-07 2014-10 2015-01 2015-04 2015-07 2015-1Q015-12<br>citrus fruit 795<br>Figure 9: Basket records tab<br>Supermarket Basket Analytics □<br>Supermarket Basket Analytics<br>Explore purchases, manage records, and discover item relationships<br>Dashboard Basket records Item insights Reports & exports<br>Filter records<br>Member number Item contains<br>Date from Date to Dates: YYYY-MM-DD or DD-MM-YYYY<br>Member Date Item<br>1249 2014-01-01 coffee<br>1381 2014-01-01 cund<br>1381 2014-01-01 soda<br>1440 2014-01-01 other vegetables<br>1440 2014-01-01 yogurt<br>1659 2014-01-01 frozen vegetables<br>1659 2014-01-01 specialty chocolate<br>1789 2014-01-01 candles<br>1789 2014-01-01 hamburger meat<br>1922 2014-01-01 other vegetables<br>1922 2014-01-01 tropical fruit<br>2226 2014-01-01 bottled water<br>2226 2014-01-01 sausage<br><!-- End of picture text -->

**Figure 10: Item insights tab** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 16 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 



<!-- Start of picture text -->
Supermarket Basket Analytics □<br>Supermarket Basket Analytics<br>Explore purchases, manage records, and discover item relationships<br>Dashboard Basket records Item insights Reports & exports<br>Find items that are often purchased in the same basket.<br>Item descriptionsausage Show related items<br>Lift compares co-purchase strength with each item's independent popularity.<br>Rank by lift Min shared baskets Max hops 2 Min edge weight<br>Related item Baskets together Confidence<br>rum 5 1% 2.59<br>meat spreads 5 1% 2.37<br>spices 5 1% 2.07<br>house keeping products 5 1% 1.84<br>cake bar 10 1% 1.80<br>Nearby items (bounded breadth-first search)<br>Nearby item Hops Strongest edge<br>canned beer 1 90<br>Figure 11: Reports & exports tab<br>Supermarket Basket Analytics<br>Supermarket Basket Analytics<br>Explore purchases, manage records, and discover item relationships<br>Dashboard Basket records Item insights Reports & exports<br>Save shareable data and analytics outputs.<br>Create analytics report (CSV)<br>Create three charts (SVG)<br><!-- End of picture text -->

**Figure 12: Most purchased items** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 17 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 



<!-- Start of picture text -->
Whole Milk leads with 2,363 baskets<br>whole mik 2363<br>olher vegelables 1827<br>rolls/buns 1646<br>soda 1453<br>yogurt 1285<br>rool vegelables 1041<br>tropical fruil 1014<br>bollled waler 908<br>sausage 903<br>cilrus fruil 795<br><!-- End of picture text -->

**Figure 13: Monthly basket activity** 



<!-- Start of picture text -->
Monthly activity peaked at 711 baskets (2014-05)<br>711<br>533<br>356<br>178<br>2014-01 2014-04 2014-07 2014-10 2015-01 2015-04 2015-07 2015-10 2015-12<br><!-- End of picture text -->

**Figure 14: Basket size distribution** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 18 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

#### Two-item baskets: 10,012 (67%) 



<!-- Start of picture text -->
1 ilems 205<br>2 ilems 10012<br>3 ilems 2727<br>4 ilems 1273<br>5 ilems 338<br>6 ilems 179<br>7 ilems 113<br>8 ilems 96<br>9 ilems 19<br>10 ilems<br><!-- End of picture text -->

#### **Figure 15: unittest output** 

#### **Figure 16: CLI menu** 

**Appendix K: Test Evidence** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 19 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 



<!-- Start of picture text -->
● ● python3 -m unittest discover -s tests -v<br>test_bounded_breadth_first_search ...okk<br>test_lift_ranking_respects_minimum_baskets .. ok<br>test_percent_and_underscore_are_literal_search_characters ... ok<br>test_gui_import_records_history .ok<br>Ran 19 tests in 15.746s<br>OK<br><!-- End of picture text -->

**Figure 17: unittest output** 

Table K1: Tests and coverage 

|**Test**|**What it checks**|
|---|---|
|test_normalizes_dates...|Date/item normalization and<br>duplicate/missing/invalid counts.|
|test_percent_and_underscore...|Percent and underscore are literal search<br>characters.|
|test_lift_ranking...|Lift differs from count and minimum<br>support filters results.|
|test_bounded_breadth_first_search|Maximum hops and minimum edge<br>weight constrain traversal.|
|test_gui_import_records_history|GUI import writes import_history.|
|test_schema_omits_redundant_member_inde<br>x|The redundant index is absent.|
|test_crud_and_sql_filters|Add,edit,delete and filters.|
|test_update_is_atomic...|Failed duplicate update leaves original<br>rows.|
|test_full_csv_smoke|Full dataset totals, analytics,<br>recommendations and charts.|



Command: python3 -m unittest discover -s tests -v 

Result: Ran 19 tests in 15.746s — OK. 

End of report 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 20 

**SUPERMARKET BASKET ANALYTICS  |  REFLECTIVE REPORT** 

**\** 

Supermarket Basket Data Management and AI-Ready Analytics System  |  Page 21 

