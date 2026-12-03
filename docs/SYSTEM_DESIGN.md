# BayRent Chat system design

This editable Mermaid diagram shows the current runtime and data-loading paths. Edit the Mermaid source below to update the diagram.

For a higher-level view of the project layers, see [OVERALL_ARCHITECTURE.mermaid](OVERALL_ARCHITECTURE.mermaid).

```mermaid
flowchart LR
    subgraph Corpus[Corpus and indexing]
        JSON["data/listings.json<br/>100 rental records"]
        Loader["bayrent.data + store.initialize()<br/>load, clean, one listing per document"]
        SQLite[("SQLite<br/>listings metadata + descriptions")]
        Build["store.build_index()<br/>TF-IDF vectors"]
        Index[("Local vector index<br/>data/vector_index.npz")]
        JSON --> Loader
        Loader --> SQLite
        SQLite --> Build
        Build --> Index
    end

    subgraph Chat[Chat application]
        User(["Renter"])
        UI["Streamlit chat UI<br/>app.py"]
        Assistant["Query parsing + answer orchestration<br/>bayrent.assistant"]
        Search["Structured filtering + ranking<br/>bayrent.store.search"]
        Format["Grounded answer assembly<br/>metadata, prices + citations"]
        User --> UI
        UI --> Assistant
        Assistant --> Search
        Search --> Format
        Format --> UI
    end

    subgraph MCP[MCP tool service]
        MCPHost["MCP-compatible host/client"]
        Server["FastMCP server<br/>bayrent.mcp_server"]
        Tools["search_documents<br/>get_document"]
        MCPHost <-->|"MCP protocol"| Server
        Server --> Tools
    end

    Search -->|"metadata candidates"| SQLite
    Search -->|"vector ranking when selected"| Index
    Tools -->|"search + exact filters"| SQLite
    Tools -->|"vector ranking when selected"| Index

    subgraph LLM[LLM and observability]
        OpenAI["OpenAI Responses API<br/>OPENAI_API_KEY"]
        Logfire["Pydantic Logfire<br/>request/response traces"]
    end
    Assistant -->|"query + retrieved structured listing JSON"| OpenAI
    OpenAI -->|"short grounded summary"| Assistant
    Assistant -.->|"instrumented call and response"| Logfire
    Env["Local .env<br/>OPENAI_API_KEY, LOGFIRE_TOKEN"] -.-> OpenAI
    Env -.-> Logfire

    Note["Current wiring: Streamlit calls the assistant/store directly.<br/>The MCP server is a separate interface over the same store and index."]
    Chat --- Note
    MCP --- Note
```

## Component responsibilities

- **Corpus:** `data/listings.json` is the editable source of rental listing records.
- **Loader and indexes:** `bayrent.data` loads the JSON; `bayrent.store` normalizes searchable text, seeds SQLite, builds the local TF-IDF index, and performs keyword/vector ranking.
- **SQLite:** stores exact listing fields such as rent, city, room type, bedroom count, and pet/smoking policies. These fields are used for filters and answer details.
- **Streamlit:** presents the chat interface and retrieval-method selector.
- **Assistant:** parses common constraints, retrieves records, asks OpenAI for a short summary, and appends deterministic listing details with rent and citation IDs.
- **MCP server:** exposes `search_documents` and `get_document` for an MCP-compatible client. It is currently a separate interface; Streamlit does not call it.
- **Logfire:** instruments OpenAI calls so requests, responses, duration, and errors can be inspected in the Logfire project. Traces include prompt and retrieved listing content.

The database and vector index are generated locally under `data/` and are ignored by Git. The JSON corpus and this diagram source are committed as editable project files.
