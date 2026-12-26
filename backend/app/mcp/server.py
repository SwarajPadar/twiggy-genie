
import os
import httpx

from mcp.server.fastmcp import FastMCP

API_BASE_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8000"
)

mcp = FastMCP("Twiggy Genie")


async def api_request(method: str, path: str, **kwargs):
    """Send a request to the Twiggy Genie commerce API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method,
            f"{API_BASE_URL}{path}",
            **kwargs
        )

        response.raise_for_status()
        return response.json()




@mcp.tool()
async def search_restaurants(
    city: str = "",
    cuisine: str = "",
    veg_only: bool = False,
    exclusive_veg: bool = False,
    nonveg_available: bool = False
) -> dict:
    """Search restaurants with dietary filters."""

    params = {}

    if city:
        params["city"] = city

    if cuisine:
        params["cuisine"] = cuisine

    if veg_only:
        params["veg_only"] = "true"

    if exclusive_veg:
        params["exclusive_veg"] = "true"

    if nonveg_available:
        params["nonveg_available"] = "true"

    return await api_request(
        "GET",
        "/api/restaurants",
        params=params
    )


@mcp.tool()
async def get_menu(
    restaurant_id: str,
    veg_type: str = "",
    jain_only: bool = False,
    exclude_allergens: list[str] = None,
    max_price: int = 0,
    max_prep_minutes: int = 0
) -> dict:
    """Get a restaurant menu with dietary, allergen and price filters."""

    params = {}

    if veg_type:
        params["veg_type"] = veg_type

    if jain_only:
        params["jain_only"] = "true"

    if exclude_allergens:
        params["exclude_allergens"] = ",".join(exclude_allergens)

    if max_price > 0:
        params["max_price"] = max_price

    if max_prep_minutes > 0:
        params["max_prep_minutes"] = max_prep_minutes

    return await api_request(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu",
        params=params
    )


@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish to the customer's cart."""
    return await api_request(
        "POST",
        "/api/cart/items",
        json={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@mcp.tool()
async def view_cart() -> dict:
    """View the customer's current cart."""
    return await api_request("GET", "/api/cart")


@mcp.tool()
async def preview_order(
    customer_name: str,
    delivery_address: str,
    city: str
) -> dict:
    """Preview the order before placing it."""
    return await api_request(
        "POST",
        "/api/orders/preview",
        json={
            "customer_name": customer_name,
            "delivery_address": delivery_address,
            "city": city
        }
    )


@mcp.tool()
async def place_order(
    customer_name: str,
    delivery_address: str,
    city: str,
    confirmed: bool = False
) -> dict:
    """Place an order after explicit customer confirmation."""

    return await api_request(
        "POST",
        "/api/orders",
        json={
            "customer_name": customer_name,
            "delivery_address": delivery_address,
            "city": city,
            "confirmed": confirmed
        }
    )

@mcp.tool()
async def track_order(order_id: str) -> dict:
    """Get the current status of an order."""
    return await api_request(
        "GET",
        f"/api/orders/{order_id}"
    )


@mcp.tool()
async def cancel_order(
    order_id: str,
    reason: str = "Customer requested cancellation"
) -> dict:
    """Cancel an order."""
    return await api_request(
        "POST",
        f"/api/orders/{order_id}/cancel",
        json={"reason": reason}
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
