#!/usr/bin/env python3
"""
Weather MCP Server
A real Model Context Protocol server for weather data using FastMCP.
"""
import asyncio
from typing import Annotated
from pydantic import BaseModel, Field
from mcp.server import FastMCP
import requests
from geopy.geocoders import Nominatim
import json

# Initialize the MCP server
server = FastMCP("Weather MCP Server")

# Weather data models
class WeatherResponse(BaseModel):
    temperature: float
    windspeed: float
    weathercode: int
    description: str
    city: str
    latitude: float
    longitude: float

class WeatherError(Exception):
    """Base exception for weather-related errors."""
    pass

class CityNotFoundError(WeatherError):
    """Raised when the specified city cannot be found."""
    pass

class WeatherAPIError(WeatherError):
    """Raised when the weather API request fails."""
    pass

# Weather utility functions
def weather_code_to_text(code: int) -> str:
    """Convert WMO weather code to human-readable description."""
    weather_codes = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast",
        45: "fog",
        48: "depositing rime fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "dense drizzle",
        56: "light freezing drizzle",
        57: "dense freezing drizzle",
        61: "slight rain",
        63: "moderate rain",
        65: "heavy rain",
        66: "light freezing rain",
        67: "heavy freezing rain",
        71: "slight snow fall",
        73: "moderate snow fall",
        75: "heavy snow fall",
        77: "snow grains",
        80: "slight rain showers",
        81: "moderate rain showers",
        82: "violent rain showers",
        85: "slight snow showers",
        86: "heavy snow showers",
        95: "thunderstorm",
        96: "thunderstorm with slight hail",
        99: "thunderstorm with heavy hail"
    }
    return weather_codes.get(code, f"unknown weather (code: {code})")

def get_coordinates(city_name: str) -> tuple[float, float]:
    """Get latitude and longitude for a city using geocoding."""
    try:
        geolocator = Nominatim(user_agent="weather_mcp_server")
        location = geolocator.geocode(city_name)
        if location is None:
            raise CityNotFoundError(f"City '{city_name}' not found")
        return location.latitude, location.longitude
    except Exception as e:
        if isinstance(e, CityNotFoundError):
            raise
        raise CityNotFoundError(f"Geocoding error for '{city_name}': {e}")

def fetch_weather_data(latitude: float, longitude: float) -> dict:
    """Fetch weather data from Open-Meteo API."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,wind_speed_10m,weather_code",
        "timezone": "auto"
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise WeatherAPIError(f"Failed to fetch weather data: {e}")

# MCP Tools
@server.tool(description="Get current weather data for a specific city")
def get_current_weather(
    city: Annotated[str, Field(description="Name of the city to get weather for")]
) -> str:
    """Get complete weather data for a city."""
    try:
        # Get coordinates
        latitude, longitude = get_coordinates(city)
        
        # Fetch weather data
        weather_json = fetch_weather_data(latitude, longitude)
        
        # Extract current weather
        current = weather_json.get("current", {})
        if not current:
            return f"No current weather data available for {city}"
        
        temperature = current.get("temperature_2m")
        windspeed = current.get("wind_speed_10m")
        weathercode = current.get("weather_code")
        
        if temperature is None or windspeed is None or weathercode is None:
            return f"Incomplete weather data for {city}"
        
        description = weather_code_to_text(weathercode)
        
        # Return formatted weather data
        weather_response = WeatherResponse(
            temperature=temperature,
            windspeed=windspeed,
            weathercode=weathercode,
            description=description,
            city=city,
            latitude=latitude,
            longitude=longitude
        )
        
        return json.dumps(weather_response.model_dump(), indent=2)
    
    except (CityNotFoundError, WeatherAPIError) as e:
        return f"Weather Error: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"

@server.tool(description="Get a formatted weather description for a city")
def get_weather_description(
    city: Annotated[str, Field(description="Name of the city to get weather description for")]
) -> str:
    """Get a human-readable weather description for a city."""
    try:
        # Get coordinates
        latitude, longitude = get_coordinates(city)
        
        # Fetch weather data
        weather_json = fetch_weather_data(latitude, longitude)
        
        # Extract current weather
        current = weather_json.get("current", {})
        if not current:
            return f"No current weather data available for {city}"
        
        temperature = current.get("temperature_2m")
        windspeed = current.get("wind_speed_10m")
        weathercode = current.get("weather_code")
        
        if temperature is None or windspeed is None or weathercode is None:
            return f"Incomplete weather data for {city}"
        
        description = weather_code_to_text(weathercode)
        
        return (
            f"The weather in {city} is {description}, "
            f"with {temperature}°C and wind at {windspeed} km/h."
        )
    
    except (CityNotFoundError, WeatherAPIError) as e:
        return f"Weather Error: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"

if __name__ == "__main__":
    # Run the server with stdio transport (for StrandsAgents integration)
    server.run(transport="stdio")