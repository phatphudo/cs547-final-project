# BayRent Chat: An AI-Powered Rental Knowledge Assistant

**Advanced Database Systems — Project 2**  
**Author:** [Your name]  
**Course / instructor:** [Course and instructor]  
**Submission date:** December 3, 2026  
**Report status:** Draft; fill the marked author/course fields and complete the verification items in Section 11 before submission.

## Abstract

BayRent Chat is a prototype conversational search system for rental listings in San Jose, Fremont, Milpitas, and Santa Clara. The project combines a JSON source corpus, SQLite metadata filtering, two retrieval approaches (keyword overlap and TF-IDF vector ranking), a Streamlit chat interface, an MCP server, and an OpenAI Responses API integration monitored with Pydantic Logfire. The current corpus contains 100 authored sample listings. Search results include structured facts such as rent, location, room type, pet/smoking policy, and availability, with listing IDs used as citations.

A quick retrieval-only evaluation compared the keyword and TF-IDF approaches on 12 prompts with a top-5 cutoff. Keyword search achieved mean precision@5 of 0.467 and mean recall@5 of 0.784; TF-IDF achieved 0.433 and 0.763 respectively. Both returned no results for both no-match cases. These are preliminary single-run measurements, not a statistically robust benchmark. The evaluation also exposed constraint-parsing and ranking limitations. In particular, alternate roommate wording can be parsed as a private room, and “cheapest” is not implemented as rent ordering.

## 1. Problem and objectives

Renters often state several requirements in ordinary language: city, budget, room arrangement, pets, and house rules. The project objective is to demonstrate a small knowledge assistant that organizes a single-topic collection, filters structured metadata, retrieves relevant listing records, generates a grounded answer, and exposes search through MCP tools.

The prototype’s goals are:

1. Store listing metadata in a relational database and apply exact filters.
2. Compare keyword retrieval with a vector-search-library baseline.
3. Provide a chat interface that returns relevant records and listing citations.
4. Expose search and document lookup through two documented MCP tools.
5. Evaluate retrieval quality, response correctness, citations, and latency on a fixed prompt set.

The corpus is a demonstration dataset and must not be interpreted as live market availability.

## 2. Scope and corpus

The source file is `data/listings.json`, containing 100 records across four cities: San Jose, Fremont, Milpitas, and Santa Clara. The records cover apartments, studios, accessory dwelling units (ADUs), shared rooms, and private rooms. Fields include ID, title, city, ZIP code, monthly rent, room type, bedroom and bathroom counts, pet policy, smoking policy, availability date, and a description.

Each listing is treated as one document unit. `bayrent.data` loads the JSON; `bayrent.store.initialize()` normalizes whitespace, combines selected fields into searchable text, seeds the SQLite table, and builds the local TF-IDF index. There is no external scraping or source collection in this prototype. The corpus is intentionally small and manually authored for a controlled demonstration.

## 3. Architecture

The architecture has four paths:

- **Data setup:** `listings.json` → JSON loader and cleaning → SQLite metadata table → TF-IDF vector index.
- **Streamlit path:** renter → `app.py` → query parsing in `assistant.py` → SQLite exact filtering and keyword/vector ranking in `store.py` → optional OpenAI summary → deterministic listing facts and citations → chat UI.
- **MCP path:** MCP-compatible client → FastMCP server → the same store/search functions and local database/index. The Streamlit app currently calls the assistant/store directly; it does not call the MCP server.
- **Observability:** Logfire instruments OpenAI calls. The request contains the query and retrieved listing fields; the trace can include prompt and response content.

Editable architecture sources are in `docs/OVERALL_ARCHITECTURE.mermaid` and `docs/SYSTEM_DESIGN.md`.

## 4. Relational metadata schema

SQLite stores the searchable metadata and a prepared text field for each listing.

| Column | Type | Purpose / constraints |
|---|---|---|
| `id` | TEXT | Primary key, e.g. `BR007` |
| `title` | TEXT | Required listing title |
| `city` | TEXT | Required city name |
| `zip_code` | TEXT | Required ZIP code |
| `rent` | INTEGER | Required nonnegative monthly rent in USD |
| `room_type` | TEXT | Apartment, studio, ADU, shared room, private room |
| `bedrooms` | REAL | Bedroom count; studios use zero |
| `bathrooms` | REAL | Bathroom count |
| `smoking_policy` | TEXT | Normalized policy label |
| `pet_policy` | TEXT | Normalized policy label |
| `available_date` | TEXT | ISO date string |
| `description` | TEXT | Listing description |
| `document_text` | TEXT | Cleaned concatenated searchable content |
| `fictional` | INTEGER | Default marker in the current schema |

The implementation creates indexes on `(city, rent)` and `room_type`. City, rent bounds, room type, bedroom count, pet policy, and smoking policy can be applied as SQLite filters. Search currently fetches candidate rows and ranks in Python. The database is created locally at `data/bayrent.sqlite3` by default.

## 5. Document processing and retrieval

### 5.1 Processing pipeline

1. Load listing objects from `data/listings.json`.
2. Combine title, description, city, room type, and policy fields into one text unit.
3. Normalize repeated whitespace.
4. Keep one listing as one document; no record is split into smaller chunks.
5. Store all structured and text fields in SQLite.
6. Fit a scikit-learn `TfidfVectorizer` with unigram/bigram features, English stop-word removal, and sublinear term frequency.
7. Save IDs, vocabulary terms, and the dense matrix to `data/vector_index.npz`.

### 5.2 Search methods

- **Keyword baseline:** counts term occurrences from the query in each candidate listing’s `document_text`, normalized by unique query term count.
- **TF-IDF vector ranking:** vectorizes the query over the saved vocabulary and scores each listing vector by dot product with the normalized query vector.
- **Shared filtering:** both methods search the same SQLite-filtered candidate set. Returned records include a score and structured listing metadata.

TF-IDF is a vector-space retrieval method. The current implementation does **not** generate neural text embeddings. Because the assignment explicitly names embedding generation as a required AI feature, this remains a material project gap unless the instructor confirms TF-IDF satisfies that requirement.

## 6. Answer generation, citations, and no-answer behavior

The assistant parses common constraints with rule-based patterns, calls the selected retrieval method, and constructs a deterministic listing block. Each listed result includes the listing ID, title, city, ZIP, rent, room type, bedrooms, policies, availability date, and an explicit citation ID. If `OPENAI_API_KEY` is available, the assistant sends the query and retrieved structured listing JSON to the OpenAI Responses API for a short summary. The app appends the deterministic facts and IDs after that summary.

If retrieval returns no results, the assistant returns a no-match message. This is a basic safe fallback. It does not yet apply a calibrated relevance threshold, and parser omissions can cause both false no-matches and overly broad matches. Low-score/ambiguous retrieval and unsupported-city behavior need further validation. The “answer correctness” and citation prose quality of generated answers were not measured in the evaluation run documented here.

## 7. MCP server and tools

The FastMCP server in `bayrent/mcp_server.py` currently exposes:

| Tool | Parameters | Behavior |
|---|---|---|
| `search_documents` | `query`, optional `city`, `max_rent`, `room_type`, `method`, `limit` | Returns ranked listing records with metadata and relevance score. Method is `keyword` or `vector`. |
| `get_document` | `listing_id` | Returns one listing’s metadata and source text, or no record for an unknown ID. |

The tools call the shared store directly. The README contains example arguments. **Before submission, capture successful tool invocations from an MCP client** and record the request/result for each; the retrieval evaluation JSON is not an MCP protocol test.

## 8. Evaluation design and results

### 8.1 Protocol

The evaluation in `docs/evaluation_results.json` contains 12 questions covering direct matches, combined constraints, alternate wording, a broad multi-result request, ranking language, two no-match cases, and an ambiguous request. Each question was run through the production parser and both retrieval methods with top-k set to five. The test used the 100-record corpus and local SQLite/vector index.

The evaluation intentionally bypassed OpenAI to isolate retrieval and avoid API cost. Latency is a single local wall-clock measurement per query and is not a stable performance estimate. Precision@5 divides relevant returned IDs by five; recall@5 divides relevant returned IDs by the gold relevant set size. For no-match prompts, the no-match flag records whether search returned no results.

### 8.2 Aggregate retrieval metrics

| Approach | Mean precision@5 | Mean recall@5 | Mean search latency | No-match cases returned empty |
|---|---:|---:|---:|---:|
| Keyword overlap | 0.467 | 0.784 | 0.264 ms | 2 / 2 |
| TF-IDF vector | 0.433 | 0.763 | 0.940 ms | 2 / 2 |

In this small run, keyword ranking was slightly ahead on both aggregate retrieval metrics and faster. Do not generalize this outcome beyond the present corpus, queries, implementation, and machine. The zero-result cases were correctly empty, but one used an unsupported city combined with a low budget; the parser does not explicitly validate supported cities.

### 8.3 Representative cases

| Case | Prompt / intent | Observed result |
|---|---|---|
| Q01 | Shared room in Milpitas for $800 | Both returned BR007, BR038, BR079; all three match expected structured constraints. |
| Q02 | Pet-friendly Santa Clara apartments under $3,200 | Both retrieved relevant apartments; top five omitted two of seven expected matches. |
| Q03 | “A cheap place to split with a roommate” | Parser selected `private room`; the intended shared-room filter would have matches, but both methods returned none. Constraint interpretation failure dominates retrieval here. |
| Q05 | Smoke-free, dog-friendly two-bedroom Fremont apartments | Both returned BR046 and BR083. |
| Q08 | Cheapest no-pets option in San Jose | “No-pets” was not parsed as the `no pets` filter, and ranking is not rent-ascending; neither method returned the expected cheapest listing BR022 in top five. |
| Q09–Q10 | Deliberately unsupported budget/location requests | Both methods returned no results in this run. Q10 does not prove explicit unsupported-city detection. |
| Q11 | “I’m looking for a place in San Jose” | Both returned five San Jose records; the system did not ask a follow-up. This run assesses retrieval coverage, not conversational clarification. |
| Q12 | Dog-friendly listing in Santa Clara under $2,200 | Both returned the four matching dog-allowing listings (BR017, BR053, BR058, BR100). |

Per-question scores, parsed filters, result metadata, and timings are in the JSON evaluation artifact.

## 9. Limitations, ethics, and future work

- **Embedding requirement:** add a documented embedding-generation step and compare it with keyword search and TF-IDF, or obtain instructor approval for TF-IDF as the vector-search approach.
- **Constraint parsing:** handle paraphrases (“split with a roommate”), hyphenation (“no-pets”), price intent (“cheapest”), bedroom quantities, date ranges, and unsupported cities. Ask follow-ups when key preferences are missing.
- **Ranking and safe abstention:** implement explicit price sorting when requested; define a relevance/abstention threshold and test ambiguous or low-relevance queries.
- **Evaluation:** evaluate generated answer correctness and citation completeness, repeat latency measurements, and report a rubric with examples. Expand tests for filter boundaries and no-answer behavior.
- **MCP evidence:** run both tools through an actual MCP client and preserve results.
- **Data validity:** the sample corpus is manually authored, not live inventory. Listing dates and prices are for demonstration only and should not be represented as actual availability.
- **Privacy:** `.env` contains local secrets and must never be committed. Logfire traces can include prompts and retrieved listing text; do not place personal data in prompts, and consider scrubbing content if the app is adapted to real user data.
- **Scale:** a 100-record local corpus is suitable for a class prototype, not a production housing marketplace.

## 10. Reproducibility

Install dependencies and start the app:

```bash
uv sync
uv run streamlit run app.py
```

The app seeds SQLite and rebuilds the local index from `data/listings.json`. To start the MCP server:

```bash
uv run bayrent-mcp
```

Set `OPENAI_API_KEY` and `LOGFIRE_TOKEN` locally to enable the external LLM and trace export. Do not put credentials in the report or source control.

## 11. Submission verification checklist

- [ ] Replace author/course placeholders on the title page.
- [ ] Add an embedding-generation implementation or instructor-approved justification for TF-IDF.
- [ ] Test `search_documents` and `get_document` with an MCP client; include evidence.
- [ ] Run end-to-end answer/citation checks with OpenAI and record correct/partial/incorrect labels.
- [ ] Verify ambiguous/low-relevance no-answer behavior and update limitations/results.
- [ ] Prepare and submit presentation slides.
- [ ] Record the presentation/demo and submit both the recording and its shareable link as required.
- [ ] Check the final recording duration against the instructor’s time limit (project plan target: 15 minutes).
