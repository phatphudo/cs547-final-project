# BayRent Chat project plan

## Proposal

South Bay renters often express a bundle of needs in everyday language: price, location, room arrangement, pets, and house rules. BayRent Chat demonstrates how an AI-powered knowledge assistant can retrieve relevant records from a small, structured corpus and explain its evidence. The project targets San Jose, Fremont, Milpitas, and Santa Clara. It covers apartments, studios, shared/private rooms, and accessory dwelling units (ADUs).

The goal is to compare keyword retrieval with local vector-space retrieval, enforce exact metadata constraints in a relational database, and present cited, grounded results through a chat interface and MCP tools. The sample corpus is for demonstration and evaluation.

## System sketch

```text
100 authored listing records
   ├── SQLite listings table ── exact structured filters
   └── clean + one listing/document ── TF-IDF index
                                      ├── keyword baseline
                                      └── vector ranking
                                              ↓
                                  cited response / Streamlit
                                  MCP: search_documents, get_document
```

## Milestones

| Dates (2026) | Work |
|---|---|
| Nov 6–9 | Confirm scope and proposal; refine sample fields and question set |
| Nov 10–13 | Finalize 100 sample listings, SQLite schema, corpus provenance note |
| Nov 14–18 | Implement cleaning, one-record chunking, vector index, keyword/vector retrieval |
| Nov 19–22 | MCP tools, documentation, sample-request checks |
| Nov 23–26 | Chat UX, constraint parsing/follow-ups, cited answers and no-match behavior |
| Nov 27–29 | Run 12-case evaluation, compare approaches, finish report draft |
| Nov 30–Dec 2 | Slides, demo rehearsal, final fixes |
| Dec 3 | Submit and present |

## Evaluation protocol

Run 12 fixed questions against both retrieval methods with identical filters and corpus. Label whether expected relevant IDs appear in the top results; grade answer correctness as correct, partially correct, or incorrect; check citation IDs against the retrieved records; and measure response time. Include exact matches, combined filters, paraphrases, ambiguous queries, and deliberately unsupported requests. Report the prompt set, expected results, top-k choice, rubric, and a per-question results table. Avoid claiming statistical significance from this small illustrative test set.

## Report outline

1. Problem and project goals
2. Scope and sample corpus construction/provenance
3. Relational schema and data model
4. Architecture and document pipeline
5. Keyword baseline and vector retrieval; exact filtering
6. MCP server and tool contracts
7. Chat interface, citation design, and safe no-answer behavior
8. Evaluation method, results, and comparison
9. Limitations, ethics, privacy, and future improvements
10. Conclusion and reproducibility instructions

## 15-minute presentation/demo outline

- 2 min: problem, scope, and corpus
- 3 min: architecture, SQLite, document/index pipeline
- 2 min: MCP tools and retrieval comparison
- 5 min: live demo — direct match, multiple listings, alternate wording, no-answer, ambiguous query
- 2 min: evaluation results and limitations
- 1 min: conclusion/questions buffer

Create slides to support this outline and rehearse with the OpenAI and Logfire integrations configured. Keep the deterministic local answer available as a development fallback if external credentials or services are unavailable.
