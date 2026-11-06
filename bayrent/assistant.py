"""Query parsing and cited answer generation."""

from __future__ import annotations

import os
import re
import logging
import json
from contextlib import nullcontext
from typing import Any

from dotenv import load_dotenv

from bayrent.store import search

load_dotenv()

CITY_NAMES = ("San Jose", "Fremont", "Milpitas", "Santa Clara")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
_logfire_configured = False


def _configure_logfire(client: Any) -> Any | None:
    """Configure optional Logfire export and instrument this OpenAI client."""
    global _logfire_configured
    try:
        import logfire

        if not _logfire_configured:
            # Exports traces when LOGFIRE_TOKEN is configured; otherwise the
            # standard Python logger below still makes the call visible locally.
            logfire.configure(send_to_logfire="if-token-present")
            _logfire_configured = True
        logfire.instrument_openai(client)
        return logfire
    except Exception:
        # Observability setup must not prevent the rental search from working.
        logger.exception("Could not configure Pydantic Logfire instrumentation")
        return None


def parse_query(query: str) -> dict[str, Any]:
    q = query.lower()
    filters: dict[str, Any] = {}
    for city in CITY_NAMES:
        if city.lower() in q:
            filters["city"] = city
            break
    rent = re.search(
        r"(?:under|below|less than|max(?:imum)?(?: of)?|budget(?: of)?|\$)\s*\$?([0-9,]+)",
        q,
    )
    if rent:
        filters["max_rent"] = int(rent.group(1).replace(",", ""))
    if "shared room" in q or "share a room" in q:
        filters["room_type"] = "shared room"
    elif "private room" in q or "roommate" in q or "room in" in q:
        filters["room_type"] = "private room"
    elif "studio" in q:
        filters["room_type"] = "studio"
    elif "adu" in q or "cottage" in q:
        filters["room_type"] = "ADU"
    elif "apartment" in q or "one-bedroom" in q or "two-bedroom" in q:
        filters["room_type"] = "apartment"
    if re.search(r"\b(one|1)[ -]bed(room)?\b", q):
        filters["bedrooms"] = 1
    if re.search(r"\b(two|2)[ -]bed(room)?\b", q):
        filters["bedrooms"] = 2
    if "no pets" in q or "pet-free" in q:
        filters["pet_policy"] = "no pets"
    elif "pet friendly" in q or "pet-friendly" in q or "pets allowed" in q:
        filters["pets_allowed"] = True
    elif "cat" in q:
        filters["pet_policy"] = "cats allowed"
    elif "dog" in q or "pet friendly" in q:
        filters["pet_policy"] = "dogs and cats allowed"
    if "no smoking" in q or "smoke-free" in q:
        filters["smoking_policy"] = "no smoking"
    elif "smoking allowed" in q or "smoke outside" in q:
        filters["smoking_policy"] = "outdoor smoking only"
    return filters


def answer(query: str, method: str = "vector", limit: int = 5) -> dict[str, Any]:
    filters = parse_query(query)
    results = search(query, filters, method=method, limit=limit)
    if not results:
        return {
            "answer": "I couldn’t find a listing that matches those preferences. Try widening the budget, changing a filter, or searching another South Bay city.",
            "listings": [],
            "filters": filters,
            "method": method,
        }
    lines = []
    for row in results:
        lines.append(
            f"- **{row['id']} — {row['title']}** in {row['city']} ({row['zip_code']}): ${row['rent']}/month, {row['room_type']}, {row['bedrooms']:g} bedroom(s). Pets: {row['pet_policy']}; smoking: {row['smoking_policy']}. Available {row['available_date']}. [Citation: {row['id']}]"
        )
    llm_note = ""
    if os.getenv("OPENAI_API_KEY"):
        try:
            from openai import OpenAI

            import logfire

            # Include structured metadata as well as the description. In
            # particular, rent is stored in SQLite and is not part of document_text.
            context = json.dumps(
                [
                    {
                        "id": r["id"],
                        "title": r["title"],
                        "city": r["city"],
                        "zip_code": r["zip_code"],
                        "monthly_rent_usd": r["rent"],
                        "room_type": r["room_type"],
                        "bedrooms": r["bedrooms"],
                        "bathrooms": r["bathrooms"],
                        "pet_policy": r["pet_policy"],
                        "smoking_policy": r["smoking_policy"],
                        "available_date": r["available_date"],
                        "description": r["description"],
                    }
                    for r in results
                ],
                ensure_ascii=False,
            )
            model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
            client = OpenAI()
            logfire_client = _configure_logfire(client)
            logger.info(
                "Calling OpenAI Responses API: model=%s listing_ids=%s",
                model,
                [r["id"] for r in results],
            )
            span = (
                logfire_client.span(
                    "BayRent LLM answer",
                    model=model,
                    listing_ids=[r["id"] for r in results],
                )
                if logfire_client
                else nullcontext()
            )
            with span:
                response = client.responses.create(
                    model=model,
                    input=[
                        {
                            "role": "system",
                            "content": "Use only the supplied JSON listing records. The monthly_rent_usd field is authoritative; never claim pricing is missing when that field is present. Do not invent or alter details. Give a concise introductory summary only; a verified listing table with rent, policies, availability, and citation IDs will be appended by the app.",
                        },
                        {
                            "role": "user",
                            "content": f"Question: {query}\nRetrieved listing records (JSON):\n{context}",
                        },
                    ],
                )
            text = response.output_text.strip()
            logger.info("OpenAI response received: %s", text)
            if logfire_client:
                try:
                    logfire_client.info("BayRent LLM response", response=text)
                except Exception:
                    logger.exception("Could not record the OpenAI response in Logfire")
            if text:
                lines = [text, "", "**Matching listings**", *lines]
        except (
            Exception
        ) as exc:  # local prototype should remain usable without a working API
            logger.exception("OpenAI request failed")
            llm_note = f"LLM unavailable; showing retrieval results directly ({type(exc).__name__})."
    return {
        "answer": "\n".join(lines),
        "listings": results,
        "filters": filters,
        "method": method,
        "note": llm_note,
    }
