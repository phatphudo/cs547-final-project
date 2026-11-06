"""MCP server exposing listing search and detail lookup."""

from fastmcp import FastMCP

from bayrent.store import get_listing, initialize, search

mcp = FastMCP("BayRent Chat rental search")


@mcp.tool
def search_documents(
    query: str,
    city: str | None = None,
    max_rent: int | None = None,
    room_type: str | None = None,
    method: str = "vector",
    limit: int = 5,
) -> list[dict]:
    """Search rental listings. Each result includes rent (monthly USD), city, room type, bedrooms, pet and smoking policies, availability, description, and relevance score. Supports vector or keyword ranking and exact city, max-rent, and room-type filters."""
    filters = {
        k: v
        for k, v in {"city": city, "max_rent": max_rent, "room_type": room_type}.items()
        if v is not None
    }
    return search(query, filters, method=method, limit=limit)


@mcp.tool
def get_document(listing_id: str) -> dict | None:
    """Fetch one listing by ID (for example BR007), including rent and all listing metadata."""
    return get_listing(listing_id)


def main() -> None:
    initialize()
    mcp.run()


if __name__ == "__main__":
    main()
