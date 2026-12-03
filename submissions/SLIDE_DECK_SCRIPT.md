# BayRent Chat — Slide Deck Generation Script

Use this brief to create the **presentation slides only**. It is not a live-demo script. Keep the actual Streamlit walkthrough separate. Aim for 10 clear slides, concise text, readable diagrams, and source notes on slides that show implementation or evaluation evidence. Add the presenter’s name and any required course/team information before export.

## Deck-wide design direction

- **Audience:** Advanced Database Systems instructor and classmates.
- **Tone:** Technical, clear, evidence-based; explain what the prototype does and its limits.
- **Layout:** 16:9 widescreen. Use one main idea per slide, large headings, short bullets, and generous whitespace.
- **Visual style:** Rental/search theme with a restrained navy/teal palette. Use simple icons only when they clarify a component. Avoid decorative listing photos that could look like real inventory.
- **Diagrams:** Recreate the current project flow from `docs/OVERALL_ARCHITECTURE.mermaid` or `docs/SYSTEM_DESIGN.md`. Keep arrows faithful: Streamlit calls the assistant/store directly; the MCP server is a separate interface over the same store.
- **Citations:** Add small source footers where claims or measurements appear. Prefer project artifacts for implementation facts. List any external sources used in a final references note or slide.
- **Accuracy guardrails:** Call the records sample data, not live listings. Describe TF-IDF as vector-space retrieval; do not call it neural embedding generation. The evaluation is retrieval-only and does not measure OpenAI answer quality.

## Slide 1 — Project title and team members

**Title:** BayRent Chat  
**Subtitle:** An AI-Powered Rental Knowledge Assistant  
**Include:** Advanced Database Systems · Project 2 · [Presenter name] · [Team members, or “Individual project”] · December 3, 2026

**Visual:** Simple map-pin/search motif or a clean South Bay city-name treatment (San Jose, Fremont, Milpitas, Santa Clara). Do not use fabricated property photos.

**Source footer:** None required, unless using an external image or map asset.

## Slide 2 — Problem statement and objectives

**Headline:** Rental requests combine conversational needs with structured constraints.

**On-slide points:**

- Users describe location, budget, room type, bedrooms, pets, and house rules in varied wording.
- Exact constraints belong in relational filters; descriptions need text retrieval.
- Goal: retrieve relevant records, generate grounded answers, and cite listing IDs.
- Scope: a local prototype over a South Bay sample corpus.

**Visual:** A short example query connected to extracted fields: “Pet-friendly one-bedroom in Santa Clara under $2,500” → city, pet preference, bedrooms, maximum rent.

**Source footer:** Project scope and requirements: `README.md`; assignment brief, Project 2 section.

## Slide 3 — System architecture

**Headline:** One shared data/search layer serves the chat app and MCP tools.

**Diagram content:**

1. `data/listings.json` → loader/cleaning → SQLite metadata table.
2. SQLite documents → local TF-IDF index.
3. Renter → Streamlit `app.py` → assistant/parser → store/search → SQLite + keyword or TF-IDF ranking.
4. Assistant → OpenAI Responses API → concise summary; deterministic listing facts and IDs are appended by the app.
5. Logfire instruments OpenAI calls.
6. Separate MCP client → FastMCP server → same store/search layer.

**Important annotation:** Streamlit currently calls the assistant/store directly; it does not call the MCP server.

**Visual:** Use the editable Mermaid source, simplifying labels to remain legible. Distinguish local components from external services with a boundary or color key.

**Source footer:** `docs/OVERALL_ARCHITECTURE.mermaid`; `docs/SYSTEM_DESIGN.md`.

## Slide 4 — Database and data-model design

**Headline:** SQLite stores exact listing metadata and one searchable text unit per record.

**On-slide schema summary:**

`listings(id PK, title, city, zip_code, rent, room_type, bedrooms, bathrooms, pet_policy, smoking_policy, available_date, description, document_text, fictional)`

**Callouts:**

- Primary key: stable listing ID (`BR001` … `BR100`).
- Rent is a nonnegative integer; required columns are `NOT NULL`.
- Indexes: `(city, rent)` and `room_type`.
- JSON is the editable source; SQLite and vector index are generated locally.

**Visual:** Simplified table/ER-style box with key fields grouped as identity, constraints, and text.

**Source footer:** `bayrent/store.py`; `data/listings.json`.

## Slide 5 — Key features and implementation

**Headline:** Metadata filtering, two retrieval baselines, cited answers, and MCP access.

**On-slide feature groups:**

- **Processing:** JSON loading, whitespace cleaning, one listing per document, local TF-IDF index.
- **Search:** SQLite exact filters + keyword overlap or TF-IDF ranking.
- **Answers:** OpenAI summary when configured; deterministic listing details with rent and citation IDs.
- **MCP:** `search_documents` and `get_document`.
- **Observability:** Pydantic Logfire instruments OpenAI request/response traces.

**Visual:** Four compact cards: Process · Search · Answer · Integrate/Monitor.

**Accuracy note:** TF-IDF is the implemented vector representation. Neural embedding generation is not currently implemented.

**Source footer:** `bayrent/data.py`; `bayrent/store.py`; `bayrent/assistant.py`; `bayrent/mcp_server.py`.

## Slide 6 — Demonstration results (results snapshot, not the live demo)

**Headline:** Representative cases show both successful retrieval and current failure modes.

**Use a compact two-column table:**

| Prompt type | Observed result |
|---|---|
| Direct shared-room match: Milpitas, max $800 | Both methods retrieve BR007, BR038, BR079. |
| Multi-constraint: pet-friendly Santa Clara apartments under $3,200 | Both retrieve relevant matches; top five omit some of the seven expected matches. |
| Alternate roommate wording (“split with a roommate”) | Parser chooses private room; no results, despite shared-room matches in the corpus. |
| No match: 3-bedroom Milpitas apartment under $1,000 | Both methods return no results. |

**Footer note:** Search-only outputs; no OpenAI-generated answer was evaluated in this run. The real app walkthrough follows separately.

**Source footer:** `docs/evaluation_results.json` (Q01, Q02, Q03, Q09).

## Slide 7 — Testing and evaluation

**Headline:** Quick retrieval comparison across 12 questions, top 5 results.

**Chart/table values:**

| Method | Mean precision@5 | Mean recall@5 | Mean search latency* |
|---|---:|---:|---:|
| Keyword | 0.467 | 0.784 | 0.264 ms |
| TF-IDF vector | 0.433 | 0.763 | 0.940 ms |

**Callouts:**

- Both approaches returned empty results for both no-match cases (2/2).
- On this run, keyword retrieval was slightly higher on both retrieval metrics and lower latency.
- These are single-run exploratory measurements, not statistically robust estimates.
- The run did not score generated answer correctness, citation prose quality, or end-to-end latency.

**Visual:** Grouped bars for precision and recall plus small latency labels, or a clean table if it reads better.

**Source footer:** `docs/evaluation_results.json`.  
**Latency note:** One local wall-clock search measurement per question; hardware/runtime conditions are not controlled.

## Slide 8 — Challenges and limitations

**Headline:** The prototype works, but language interpretation and evidence evaluation need more work.

**On-slide points:**

- Rule-based parser misses paraphrases and hyphenated constraints; “cheapest” is not a rent sort.
- Ambiguous requests return broad results rather than follow-up questions.
- Basic no-match handling is not a calibrated low-relevance abstention system.
- TF-IDF is implemented; neural embedding generation is not.
- MCP tools exist, but protocol-level client test evidence still needs to be captured.
- Sample listings are not real inventory; Logfire traces can contain prompts and retrieved text.

**Visual:** Risk/limitation list with three groups: Parsing · Retrieval/evaluation · Data/privacy.

**Source footer:** `bayrent/assistant.py`; `bayrent/store.py`; `docs/evaluation_results.json`.

## Slide 9 — Future improvements

**Headline:** Next steps focus on stronger retrieval, clearer interaction, and measured answer quality.

**Prioritized roadmap:**

1. Add an embedding-generation pipeline and compare it with keyword and TF-IDF retrieval.
2. Improve constraint parsing; support price sorting and ask follow-up questions when intent is underspecified.
3. Add low-relevance abstention and test unsupported cities/queries explicitly.
4. Evaluate OpenAI answer correctness and citation completeness with a repeatable rubric.
5. Capture MCP-client tests and repeat latency measurements under controlled conditions.

**Visual:** Five short roadmap steps; use no dates unless they are still accurate and agreed.

**Source footer:** Derived from observed gaps in `docs/evaluation_results.json` and current implementation.

## Slide 10 — Conclusion

**Headline:** BayRent Chat connects relational filters, text retrieval, cited answers, and MCP.

**On-slide summary:**

- Built a working local listing-search prototype with SQLite, keyword and TF-IDF retrieval, Streamlit, MCP, OpenAI, and Logfire instrumentation.
- The quick comparison favored keyword search on this test set; the result is preliminary.
- The clearest next improvements are embeddings, robust intent handling, and end-to-end answer/citation evaluation.

**Closing line:** “Thank you. I’ll now show the separate live Streamlit demo.”

**Source footer:** `README.md`; `docs/evaluation_results.json`.

## Final slide QA checklist

- [ ] All 10 required topics are represented.
- [ ] Add presenter/team information; identify this as an individual project if applicable.
- [ ] Keep each slide focused and readable from a classroom screen.
- [ ] Check architecture arrows against the actual implementation.
- [ ] Preserve the exact evaluation metrics and limitations from the JSON results.
- [ ] Cite implementation/evaluation evidence in slide footers; add full external references for any outside assets or claims.
- [ ] Keep the live demo out of this deck-generation script; present it separately after the slide presentation.
