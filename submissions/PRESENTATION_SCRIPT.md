# BayRent Chat — Project Presentation Script

**Purpose:** Short recorded presentation covering the project design and implementation. The live Streamlit demonstration follows as a separate part of the submission.  
**Target presentation length:** About 5 minutes, or shorter if required by the instructor.  
**Presenter:** [Your name]

> This script is for the project presentation only. It does not script the live app demo. The demo should show you chatting with Streamlit and observing its actual responses; prepare that separately.

## Slide 1 — Title and project goal (about 30 seconds)

“Hello, I’m [name], and this is BayRent Chat, my Advanced Database Systems Project 2. It is a conversational rental search prototype for San Jose, Fremont, Milpitas, and Santa Clara.

The goal is to turn everyday rental requests into useful, filterable search results and provide grounded responses with listing IDs as citations.”

## Slide 2 — Problem and objectives (about 35 seconds)

“Rental requests combine several kinds of information: city, rent, room type, bedrooms, and preferences such as pets or smoking. Some of those details are exact database filters, while descriptions and alternate wording can benefit from text search.

My objectives were to organize rental records, compare keyword and vector-style retrieval, provide a chat interface, expose search through MCP, and evaluate retrieval results. The corpus is sample data and does not represent live market availability.”

## Slide 3 — Data model and processing (about 45 seconds)

“The corpus is `data/listings.json` with 100 sample listings across four cities and several rental types. Each record has an ID, title, city, ZIP code, monthly rent, room type, bedroom and bathroom counts, pet and smoking policies, availability date, and description.

The loader normalizes text and keeps one listing as one document. SQLite stores the structured fields and searchable text. It supports exact filtering, with indexes on city and rent, and room type.”

## Slide 4 — Architecture and search design (about 60 seconds)

“The Streamlit chat calls the assistant, which parses common constraints and asks the shared store to retrieve listings. The store filters candidates in SQLite and ranks them using either keyword overlap or TF-IDF vector similarity. The assistant formats retrieved records with rent and citation IDs.

When configured, the OpenAI Responses API generates a concise summary from the query and retrieved listing data. Pydantic Logfire instruments those calls. The MCP server provides a separate interface to the same store; the Streamlit app currently calls the assistant/store directly rather than going through MCP.”

## Slide 5 — MCP tools and application features (about 40 seconds)

“The MCP server exposes two tools: `search_documents`, which supports listing search and filters, and `get_document`, which retrieves a listing by ID. The Streamlit application lets the user choose keyword or vector retrieval and displays cited listing details.

If no results are retrieved, the assistant returns a no-match message. Constraint parsing is rule-based, so ambiguous or unfamiliar wording can still produce missed filters or broad results.”

## Slide 6 — Evaluation (about 50 seconds)

“I ran a quick retrieval-only comparison on 12 questions with a top-five cutoff. Keyword search had mean precision at five of 0.467 and recall at five of 0.784. TF-IDF had precision at five of 0.433 and recall at five of 0.763. Mean measured search times were 0.264 and 0.940 milliseconds respectively.

These are single-run local results on this sample corpus, not statistically stable performance claims. The evaluation bypassed OpenAI to isolate retrieval, so it does not score generated-answer correctness or citation prose. It exposed two notable weaknesses: roommate-sharing paraphrases can be parsed as private rooms, and ‘cheapest’ is not implemented as rent sorting. Full per-question results are in `docs/evaluation_results.json`.”

## Slide 7 — Limitations and conclusion (about 45 seconds)

“The main improvements are to add a documented embedding-generation stage, improve constraint extraction and follow-up questions, add price ordering for requests like ‘cheapest,’ strengthen safe abstention, and evaluate generated answers and citations separately. MCP tools also need captured protocol-level test evidence before final submission.

BayRent Chat brings together a relational metadata store, local retrieval, a chat interface, MCP tools, and monitored LLM generation. I’ll now move to the separate live demonstration, where I’ll use the Streamlit app and show its actual responses.”

## Presentation preparation checklist

- [ ] Replace the presenter placeholder and add the title/team slide information required by the instructor.
- [ ] Prepare concise slides matching this script: title, problem/objectives, data model, architecture, features/tools, evaluation, limitations/future work, conclusion.
- [ ] Include readable architecture and schema visuals and cite any external material used in the slides.
- [ ] Keep this talk within the instructor’s presentation limit; it is designed to be about five minutes.
- [ ] Transition to the separate live app demo after the conclusion. The demo timing and detailed prompts will be prepared separately.
