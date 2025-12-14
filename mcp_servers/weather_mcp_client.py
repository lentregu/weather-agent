#!/usr/bin/env python3
"""Weather MCP Client following SOLID principles and Python best practices.

This module provides a client interface for connecting to the Weather MCP Server,
implementing proper error handling, type hints, resource management, and input validation.
"""

import json
from typing import Dict, Any, Optional, Final
from pathlib import Path
from contextlib import contextmanager
from dataclasses import dataclass
from mcp import stdio_client, StdioServerParameters
from strands.tools.mcp import MCPClient


# Constants following AGENTS.md best practices
MAX_CITY_NAME_LENGTH: Final[int] = 50
MINIMUM_RESPONSE_LENGTH: Final[int] = 5
DEFAULT_TIMEOUT: Final[int] = 30


@dataclass
class WeatherResult:
    """Structured weather result following dataclass best practices."""
    city: str
    temperature: Optional[float] = None
    description: str = ""
    raw_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class WeatherMCPError(Exception):
    """Base exception for Weather MCP client errors."""
    pass


class WeatherAPIError(WeatherMCPError):
    """Raised when the weather API request fails."""
    pass


class WeatherDataParseError(WeatherMCPError):
    """Raised when weather data cannot be parsed."""
    pass


class WeatherMCPClient:
    """Weather MCP Client for interacting with the weather server.
    
    This client provides a clean interface to weather data through the MCP protocol,
    following the Single Responsibility Principle for MCP communication.
    """
    
    def __init__(self, server_path: Optional[Path] = None, timeout: int = DEFAULT_TIMEOUT) -> None:
        """Initialize the Weather MCP Client with validation.
        
        Args:
            server_path: Path to the MCP server script. Defaults to weather_server.py
                        in the same directory as this client.
            timeout: Timeout for MCP operations in seconds
            
        Raises:
            FileNotFoundError: If server path doesn't exist
            ValueError: If timeout is invalid
        """
        if timeout <= 0:
            raise ValueError("Timeout must be positive")
            
        if server_path is None:
            server_path = Path(__file__).parent / "weather_server.py"
            
        if not server_path.exists():
            raise FileNotFoundError(f"MCP server not found: {server_path}")
            
        self._server_path = server_path
        self._timeout = timeout
        self._client: Optional[MCPClient] = None
    
    @contextmanager
    def _get_client(self):
        try:
            client = MCPClient(
                lambda: stdio_client(
                    StdioServerParameters(
                        command="python",
                        args=[str(self._server_path)]
                    )
                )
            )
            
            with client:
                yield client
                
        except Exception as e:
            raise WeatherMCPError(f"Failed to connect to MCP server: {e}")
    
    def get_weather_description(self, city_name: str) -> str:
        """Get weather description for a city with comprehensive validation.
        
        Args:
            city_name: Name of the city to get weather for
            
        Returns:
            Human-readable weather description
            
        Raises:
            WeatherAPIError: When weather data cannot be retrieved or is invalid
            WeatherMCPError: When MCP communication fails
            
        Examples:
            >>> client = WeatherMCPClient()
            >>> description = client.get_weather_description("Madrid")
            >>> assert len(description) >= MINIMUM_RESPONSE_LENGTH
            >>> assert "Madrid" in description or "madrid" in description.lower()
        """
        normalized_city = self._validate_city_name(city_name)
        
        try:
            with self._get_client() as client:
                result = client.call_tool_sync(
                    tool_use_id="weather-description",
                    name="get_weather_description",
                    arguments={"city": normalized_city}
                )
                
                self._validate_response(result, "weather description")
                description = result['content'][0]['text']
                
                # Additional validation for meaningful content
                if "error" in description.lower() or "failed" in description.lower():
                    raise WeatherAPIError(f"Weather service error: {description}")
                    
                return description
                
        except WeatherMCPError:
            raise
        except WeatherAPIError:
            raise
        except Exception as e:
            raise WeatherAPIError(f"Unexpected error getting weather for {normalized_city}: {e}")
    
    def get_weather_data(self, city_name: str) -> Dict[str, Any]:
        """Get structured weather data for a city with comprehensive validation.
        
        Args:
            city_name: Name of the city to get weather for
            
        Returns:
            Dictionary containing validated weather data
            
        Raises:
            WeatherAPIError: When weather data cannot be retrieved or is invalid
            WeatherDataParseError: When weather data cannot be parsed
            WeatherMCPError: When MCP communication fails
            
        Examples:
            >>> client = WeatherMCPClient()
            >>> data = client.get_weather_data("Madrid")
            >>> assert "temperature" in data
            >>> assert "city" in data
            >>> assert isinstance(data["temperature"], (int, float))
        """
        normalized_city = self._validate_city_name(city_name)
        
        try:
            with self._get_client() as client:
                result = client.call_tool_sync(
                    tool_use_id="weather-data",
                    name="get_current_weather", 
                    arguments={"city": normalized_city}
                )
                
                self._validate_response(result, "weather data")
                return self._parse_and_validate_weather_data(result['content'][0]['text'], normalized_city)
                
        except (WeatherMCPError, WeatherDataParseError, WeatherAPIError):
            raise
        except Exception as e:
            raise WeatherAPIError(f"Unexpected error getting weather data for {normalized_city}: {e}")
    
    def _parse_and_validate_weather_data(self, text_response: str, city_name: str) -> Dict[str, Any]:
        """Parse and validate weather data from text response.
        
        Args:
            text_response: Raw text response from MCP
            city_name: City name for error messages
            
        Returns:
            Validated weather data dictionary
            
        Raises:
            WeatherDataParseError: When data cannot be parsed or is invalid
        """
        try:
            weather_data = json.loads(text_response)
            
            # Validate required fields with better error reporting
            required_fields = ['temperature', 'city']
            missing_fields = [field for field in required_fields if field not in weather_data]
            
            if missing_fields:
                raise WeatherDataParseError(
                    f"Missing required fields for {city_name}: {missing_fields}"
                )
                
            # Validate data types
            if not isinstance(weather_data.get('temperature'), (int, float)):
                raise WeatherDataParseError(f"Invalid temperature data type for {city_name}")
                
            # Additional validation for reasonable values
            temp = weather_data['temperature']
            if temp < -100 or temp > 70:  # Reasonable temperature range in Celsius
                raise WeatherDataParseError(
                    f"Temperature {temp}°C seems unrealistic for {city_name}"
                )
                
            return weather_data
            
        except json.JSONDecodeError as e:
            raise WeatherDataParseError(f"Invalid JSON response for {city_name}: {e}")
        except Exception as e:
            if isinstance(e, WeatherDataParseError):
                raise
            raise WeatherDataParseError(f"Failed to parse weather data for {city_name}: {e}")
    
    def _extract_text_response(self, result: Dict[str, Any], city_name: str) -> str:
        if not result or 'content' not in result or not result['content']:
            raise WeatherAPIError(f"No weather data available for {city_name}")
        
        try:
            return result['content'][0]['text']
        except (IndexError, KeyError, TypeError) as e:
            raise WeatherAPIError(f"Invalid response format for {city_name}: {e}")
    
    def _parse_weather_data(self, result: Dict[str, Any], city_name: str) -> Dict[str, Any]:
        text_response = self._extract_text_response(result, city_name)
        
        try:
            weather_data = json.loads(text_response)
            
            # Validate required fields
            required_fields = ['temperature', 'city']
            missing_fields = [field for field in required_fields if field not in weather_data]
            
            if missing_fields:
                raise WeatherDataParseError(f"Missing required fields: {missing_fields}")
                
            return weather_data
            
        except json.JSONDecodeError as e:
            raise WeatherDataParseError(f"Invalid JSON response for {city_name}: {e}")
        except Exception as e:
            raise WeatherDataParseError(f"Failed to parse weather data for {city_name}: {e}")


# Backward compatibility functions for existing agent code
def get_weather_for_city(city_name: str) -> str:
    """Get weather description for a city using MCP.
    
    This function maintains backward compatibility with the existing agent code.
    
    Args:
        city_name: Name of the city to get weather for
        
    Returns:
        Weather description string
    """
    try:
        client = WeatherMCPClient()
        return client.get_weather_description(city_name)
    except WeatherMCPError as e:
        return f"Weather service error: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"


def get_weather_data(city_name: str) -> Dict[str, Any]:
    """Get weather data for a city using MCP.
    
    This function maintains backward compatibility with the existing agent code.
    
    Args:
        city_name: Name of the city to get weather for
        
    Returns:
        Weather data dictionary
        
    Raises:
        Exception: When weather data cannot be retrieved
    """
    try:
        client = WeatherMCPClient()
        return client.get_weather_data(city_name)
    except WeatherMCPError as e:
        raise Exception(f"Weather service error: {e}")
    except Exception as e:
        raise Exception(f"Unexpected error: {e}")


def test_weather_mcp_client() -> None:
    """Test the Weather MCP Client with multiple cities."""
    cities = ["Madrid", "Tokyo", "London"]
    client = WeatherMCPClient()
    
    for city in cities:
        try:
            print(f"\n--- Testing {city} ---")
            
            # Test description
            description = client.get_weather_description(city)
            print(f"Description: {description}")
            
            # Test data
            data = client.get_weather_data(city)
            print(f"Data: {json.dumps(data, indent=2)}")
            
        except WeatherMCPError as e:
            print(f"Weather MCP error for {city}: {e}")
        except Exception as e:
            print(f"Unexpected error for {city}: {e}")


if __name__ == "__main__":
    test_weather_mcp_client()