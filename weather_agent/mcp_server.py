import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather MCP Server")


@mcp.tool()
async def get_weather(city: str) -> dict:
    """Get current weather conditions for a city using Open-Meteo."""
    async with httpx.AsyncClient(timeout=25.0) as client:
        geo = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
        )
        geo.raise_for_status()
        results = geo.json().get("results") or []
        if not results:
            return {"error": f"City not found: {city}"}
        location = results[0]
        response = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": "temperature_2m,relative_humidity_2m,weather_code",
            },
        )
        response.raise_for_status()
        current = response.json()["current"]
        return {
            "city": location["name"],
            "country": location.get("country", ""),
            "temperature_celsius": current["temperature_2m"],
            "humidity": current["relative_humidity_2m"],
            "weather_code": current["weather_code"],
        }


if __name__ == "__main__":
    mcp.run(transport="stdio")
