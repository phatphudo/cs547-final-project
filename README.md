# BayRent Chat

BayRent Chat is a course-project prototype for finding rental listings in San Jose, Fremont, Milpitas, and Santa Clara.

## Project scope

The prototype demonstrates a conversational rental search over a compact, single-topic corpus. SQLite stores structured metadata and applies exact constraints (city, rent range, room type, bedroom count, pet policy, and smoking policy). Search compares a simple keyword baseline with a local TF-IDF vector-space retrieval index. Retrieved records are sent to the OpenAI Responses API for a concise grounded summary, then formatted with listing IDs and verified details. Pydantic Logfire instruments and monitors the LLM request and response. These are core project integrations; configure `OPENAI_API_KEY` and `LOGFIRE_TOKEN` locally. A deterministic local answer remains available as a development fallback if credentials or external services are unavailable. This is a retrieval and prototype exercise, not a real-estate service.

## Start locally

```bash
uv sync
uv run streamlit run app.py
```

The app initializes the database and index on first launch. They are generated under `data/` and ignored by git. Copy `.env.example` to `.env` and add your OpenAI key and Logfire project write token locally. OpenAI request and response summaries appear in the Streamlit terminal; Logfire's OpenAI instrumentation records the exchange in the project's Live view. These traces contain the user prompt and retrieved listing text. Never commit `.env` or share credentials in chat.

## Search and MCP

Run the MCP server over stdio with `uv run bayrent-mcp` (or `uv run python -m bayrent.mcp_server`). It provides two tools:

- `search_documents(query, city?, max_rent?, room_type?, method?, limit?)` searches listings. Each result includes `rent` (monthly USD), city, room type, bedrooms, pet/smoking policies, availability, description, and score. `method` is `vector` or `keyword`; exact fields are filtered in SQLite first.
- `get_document(listing_id)` returns all metadata, including `rent`, and the source text for one listing ID.

Example requests:

```json
{"query":"furnished room near transit", "city":"Milpitas", "max_rent":1000, "room_type":"shared room", "method":"vector", "limit":5}
{"listing_id":"BR007"}
```

## Corpus and pipeline

`data/listings.json` is the source corpus: 100 authored records, one record per listing/document, covering four cities, studios, apartments, shared and private rooms, and ADUs. Each record has a stable ID, title, city, ZIP code, monthly rent, room type, bedroom/bathroom counts, pet and smoking policies, availability date, and description. The records were composed as a balanced demonstration sample with price, policy, neighborhood, and amenity variation. The loader normalizes whitespace and combines listing fields into one searchable document. The chunking policy is one listing per document, so no listing is split across chunks. Scikit-learn's TF-IDF n-gram representation is persisted as a local vector index (`data/vector_index.npz`); no external embedding service is needed.

SQLite schema: `listings` has a text primary key (`id`), required metadata and `document_text`, plus a `fictional` marker. Indexes support city/rent and room-type filtering. Seed insertion is idempotent. Configure alternate local paths with `BAYRENT_DB_PATH` and `BAYRENT_INDEX_PATH`.

See [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) for the editable system architecture diagram and component responsibilities.

## Evaluation plan

Use the same 12 questions and SQLite constraints for keyword and vector modes. Record top-k relevant listing IDs (retrieval relevance), answer correctness (`correct`, `partially correct`, `incorrect`), citation ID correctness/completeness, and elapsed time. Suggested cases: direct city and budget match; multiple simultaneous constraints; alternate wording such as “place to split with a roommate”; studio by transit; pet-friendly request; smoke-free request; two-bedroom apartment; low-budget match; unavailable combination; unknown city; vague “find me a place”; and a city with no suitable budget match. Keep a CSV with question, expected IDs, method, retrieved IDs, relevance, correctness, citation quality, and latency. This repository starts the application and retrieval; the measured evaluation, answer-quality rubric, report, slides, and demo rehearsal remain project milestones.

## Safety and known prototype limits

- No-match queries return a safe, explicit no-match response.
- Exact filters are conservative and only apply when recognized in the query. Search phrasing is still a simple baseline; follow-up dialogue and robust constraint extraction are next implementation steps.
- TF-IDF is a local vector-search approach, not a neural embedding model. This keeps first-run setup lightweight and repeatable; compare it against keyword ranking in the report.
- The OpenAI integration receives the query and retrieved listing data. It must not invent details or remove citations; verified listing facts and citations are appended by the app.
- No recommendation should be taken as legal, housing, or availability advice.

## Deliverables / schedule

See `docs/PROJECT_PLAN.md` for the proposal outline, milestone schedule through Dec 3, 2026, demo outline, and report/presentation checklist. The final presentation and live demo are planned for no more than 15 minutes.
