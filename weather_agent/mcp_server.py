
import asyncio
import time

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather MCP Server")

# Cache configuration
WEATHER_CACHE_TTL = 300       # 5 minutes
GEOCODING_CACHE_TTL = 86400   # 24 hours
MAX_ATTEMPTS = 3

# In-memory caches
weather_cache = {}
geocoding_cache = {}


async def request_with_retry(client, url, params):
    """Make an HTTP request with retry handling."""

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = await client.get(url, params=params)

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")

                try:
                    delay = float(retry_after)
                except (TypeError, ValueError):
                    delay = 2 ** attempt

                if attempt == MAX_ATTEMPTS - 1:
                    response.raise_for_status()

                await asyncio.sleep(min(delay, 30))
                continue

            if 500 <= response.status_code < 600:
                if attempt == MAX_ATTEMPTS - 1:
                    response.raise_for_status()

                await asyncio.sleep(2 ** attempt)
                continue

            response.raise_for_status()
            return response

        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt == MAX_ATTEMPTS - 1:
                raise

            await asyncio.sleep(2 ** attempt)

    raise RuntimeError("HTTP request failed after retries")


@mcp.tool()
async def get_weather(city: str) -> dict:
    """Get current weather conditions for a city using Open-Meteo."""

    city_key = city.strip().casefold()

    if not city_key:
        return {"error": "City name cannot be empty"}

    # 1. Check weather cache
    cached = weather_cache.get(city_key)

    if cached and time.monotonic() - cached["time"] < WEATHER_CACHE_TTL:
        print(f"Weather cache hit: {city}")
        return dict(cached["data"])

    async with httpx.AsyncClient(timeout=25.0) as client:

        # 2. Check geocoding cache
        cached_geo = geocoding_cache.get(city_key)

        if (
            cached_geo
            and time.monotonic() - cached_geo["time"]
            < GEOCODING_CACHE_TTL
        ):
            location = cached_geo["data"]
            print(f"Geocoding cache hit: {city}")

        else:
            geo = await request_with_retry(
                client,
                "https://geocoding-api.open-meteo.com/v1/search",
                {
                    "name": city,
                    "count": 1,
                    "language": "en",
                    "format": "json",
                },
            )

            results = geo.json().get("results") or []

            if not results:
                return {"error": f"City not found: {city}"}

            location = results[0]

            geocoding_cache[city_key] = {
                "time": time.monotonic(),
                "data": location,
            }

        # 3. Fetch current weather
        response = await request_with_retry(
            client,
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "weather_code"
                ),
            },
        )

        current = response.json()["current"]

        # 4. Preserve the existing response structure
        result = {
            "city": location["name"],
            "country": location.get("country", ""),
            "temperature_celsius": current["temperature_2m"],
            "humidity": current["relative_humidity_2m"],
            "weather_code": current["weather_code"],
        }

        # 5. Save successful result in cache
        weather_cache[city_key] = {
            "time": time.monotonic(),
            "data": result,
        }

        return result


if __name__ == "__main__":
    mcp.run(transport="stdio")
