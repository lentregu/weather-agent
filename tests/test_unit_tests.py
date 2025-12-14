"""Unit tests for Weather Agent following Python best practices and SOLID principles."""

import unittest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any
import json

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent_core.agent import WeatherAgent, WeatherData, WeatherAPIError
from memory.short_term_memory import ShortTermMemory, MemoryInterface


class TestWeatherAgent(unittest.TestCase):
    """Test suite for WeatherAgent following SOLID principles."""
    
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.agent = WeatherAgent(max_cities=3)
        self.sample_weather_data = {
            "temperature": 22.5,
            "windspeed": 10.2,
            "weathercode": 1,
            "description": "mainly clear",
            "city": "madrid",
            "latitude": 40.4168,
            "longitude": -3.7038
        }
    
    def test_agent_initialization(self) -> None:
        """Test agent initialization with proper validation."""
        # Test normal initialization
        agent = WeatherAgent()
        self.assertIsInstance(agent.memory, MemoryInterface)
        self.assertEqual(agent.memory.size(), 0)
        
        # Test custom max_cities
        agent_custom = WeatherAgent(max_cities=10)
        self.assertEqual(agent_custom.memory._max_cities, 10)
        
        # Test invalid max_cities
        with self.assertRaises(ValueError):
            WeatherAgent(max_cities=0)
        
        with self.assertRaises(ValueError):
            WeatherAgent(max_cities=-1)
    
    def test_extract_city_english_patterns(self) -> None:
        """Test city extraction with English patterns."""
        test_cases = [
            ("Weather in Madrid", "madrid"),
            ("What's the weather in London today?", "london"),
            ("Tell me about weather in New York", "new york"),
            ("in Paris", "paris"),
            ("How's the weather in Tokyo now?", "tokyo")
        ]
        
        for input_text, expected_city in test_cases:
            with self.subTest(input_text=input_text):
                result = self.agent.extract_city(input_text)
                self.assertEqual(result, expected_city)
    
    def test_extract_city_spanish_patterns(self) -> None:
        """Test city extraction with Spanish patterns."""
        test_cases = [
            ("¿Qué tiempo hace en Barcelona?", "barcelona"),
            ("Dame el tiempo en Sevilla", "sevilla"),
            ("Clima en Valencia", "valencia"),
            ("El tiempo en Bilbao hoy", "bilbao"),
            ("¿Cómo está el clima de Granada?", "granada")
        ]
        
        for input_text, expected_city in test_cases:
            with self.subTest(input_text=input_text):
                result = self.agent.extract_city(input_text)
                self.assertEqual(result, expected_city)
    
    def test_extract_city_no_match(self) -> None:
        """Test city extraction when no city is found."""
        test_cases = [
            "Hello there",
            "How are you?",
            "What's the temperature?",
            "Tell me about the weather",
            ""
        ]
        
        for input_text in test_cases:
            with self.subTest(input_text=input_text):
                if input_text:  # Skip empty string for this test
                    result = self.agent.extract_city(input_text)
                    self.assertIsNone(result)
    
    def test_extract_city_validation(self) -> None:
        """Test city extraction input validation."""
        # Test None input
        with self.assertRaises(ValueError):
            self.agent.extract_city(None)
        
        # Test empty string
        with self.assertRaises(ValueError):
            self.agent.extract_city("")
        
        # Test only whitespace
        with self.assertRaises(ValueError):
            self.agent.extract_city("   ")
    
    def test_handle_message_validation(self) -> None:
        """Test message handling input validation."""
        # Test None message
        with self.assertRaises(ValueError):
            self.agent.handle_message(None)
        
        # Test empty string message
        result = self.agent.handle_message("")
        self.assertIn("understand", result.lower())
        
        # Test very long message
        long_message = "a" * 1001
        result = self.agent.handle_message(long_message)
        self.assertIn("too long", result.lower())
    
    def test_handle_message_different_formats(self) -> None:
        """Test message handling with different input formats."""
        # String input
        with patch.object(self.agent, '_process_with_llm_orchestration', return_value="test response"):
            result = self.agent.handle_message("weather in madrid")
            self.assertEqual(result, "test response")
        
        # Dictionary input
        with patch.object(self.agent, '_process_with_llm_orchestration', return_value="test response"):
            result = self.agent.handle_message({"text": "weather in madrid"})
            self.assertEqual(result, "test response")
        
        # Object with text attribute
        class MessageObj:
            def __init__(self, text: str):
                self.text = text
        
        with patch.object(self.agent, '_process_with_llm_orchestration', return_value="test response"):
            result = self.agent.handle_message(MessageObj("weather in madrid"))
            self.assertEqual(result, "test response")
    
    @patch('boto3.client')
    def test_llm_orchestration_success(self, mock_boto_client: Mock) -> None:
        """Test successful LLM orchestration."""
        # Mock AWS Bedrock response
        mock_bedrock = MagicMock()
        mock_boto_client.return_value = mock_bedrock
        
        mock_response = {
            "body": MagicMock()
        }
        mock_response["body"].read.return_value = json.dumps({
            "results": [{
                "outputText": "The weather in Madrid is sunny with 22°C."
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        # Mock MCP client to avoid actual tool calls
        with patch.object(self.agent, '_get_mcp_client'):
            result = self.agent.handle_message("Weather in Madrid")
            self.assertIsInstance(result, str)
            self.assertGreater(len(result), 10)
    
    @patch('boto3.client')
    def test_llm_orchestration_with_tool_calls(self, mock_boto_client: Mock) -> None:
        """Test LLM orchestration with tool calls."""
        # Mock AWS Bedrock response with tool call
        mock_bedrock = MagicMock()
        mock_boto_client.return_value = mock_bedrock
        
        mock_response = {
            "body": MagicMock()
        }
        mock_response["body"].read.return_value = json.dumps({
            "results": [{
                "outputText": "Let me check the weather. TOOL_CALL: get_weather_description(Madrid)"
            }]
        }).encode()
        
        mock_bedrock.invoke_model.return_value = mock_response
        
        # Mock MCP client to return weather data
        with patch.object(self.agent, '_get_weather_description_via_mcp', return_value="Sunny, 22°C"):
            result = self.agent.handle_message("Weather in Madrid")
            self.assertIn("Sunny", result)
            self.assertIn("22°C", result)
            
            # Check that city was added to memory
            self.assertIn("madrid", self.agent.memory.get_all_cities())
    
    def test_error_handling_llm_failure(self) -> None:
        """Test error handling when LLM orchestration fails."""
        # Mock LLM to raise an exception
        with patch.object(self.agent, '_query_bedrock_with_tools', side_effect=Exception("LLM Error")):
            # Mock fallback weather call
            with patch.object(self.agent, '_get_weather_description_via_mcp', return_value="Fallback weather"):
                result = self.agent.handle_message("Weather in Madrid")
                self.assertIn("trouble", result.lower())
                self.assertIn("madrid", result.lower())


class TestWeatherData(unittest.TestCase):
    """Test suite for WeatherData dataclass."""
    
    def test_weather_data_creation(self) -> None:
        """Test WeatherData dataclass creation."""
        data = WeatherData(
            temperature=22.5,
            windspeed=10.2,
            weathercode=1,
            description="mainly clear",
            city="Madrid",
            latitude=40.4168,
            longitude=-3.7038
        )
        
        self.assertEqual(data.temperature, 22.5)
        self.assertEqual(data.city, "Madrid")
        self.assertEqual(data.description, "mainly clear")
    
    def test_weather_data_types(self) -> None:
        """Test WeatherData maintains proper types."""
        data = WeatherData(
            temperature=22.5,
            windspeed=10.2,
            weathercode=1,
            description="mainly clear",
            city="Madrid",
            latitude=40.4168,
            longitude=-3.7038
        )
        
        self.assertIsInstance(data.temperature, float)
        self.assertIsInstance(data.windspeed, float)
        self.assertIsInstance(data.weathercode, int)
        self.assertIsInstance(data.description, str)
        self.assertIsInstance(data.city, str)


class TestShortTermMemory(unittest.TestCase):
    """Test suite for ShortTermMemory following Interface Segregation Principle."""
    
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.memory = ShortTermMemory(max_cities=3)
    
    def test_memory_initialization(self) -> None:
        """Test memory initialization with validation."""
        # Normal initialization
        memory = ShortTermMemory()
        self.assertEqual(memory.size(), 0)
        self.assertTrue(memory.is_empty())
        
        # Custom max_cities
        memory_custom = ShortTermMemory(max_cities=10)
        self.assertEqual(memory_custom._max_cities, 10)
        
        # Invalid max_cities
        with self.assertRaises(ValueError):
            ShortTermMemory(max_cities=0)
    
    def test_add_city_basic(self) -> None:
        """Test basic city addition functionality."""
        self.memory.add_city("Madrid")
        self.assertEqual(self.memory.size(), 1)
        self.assertEqual(self.memory.get_last_city(), "madrid")
        self.assertFalse(self.memory.is_empty())
    
    def test_add_city_fifo_behavior(self) -> None:
        """Test FIFO behavior when exceeding capacity."""
        cities = ["Madrid", "Barcelona", "Valencia", "Sevilla"]
        
        for city in cities:
            self.memory.add_city(city)
        
        # Should only keep last 3 cities
        self.assertEqual(self.memory.size(), 3)
        cities_in_memory = self.memory.get_all_cities()
        self.assertEqual(cities_in_memory, ["sevilla", "valencia", "barcelona"])
    
    def test_add_duplicate_city(self) -> None:
        """Test adding duplicate city moves it to front."""
        self.memory.add_city("Madrid")
        self.memory.add_city("Barcelona")
        self.memory.add_city("Madrid")  # Duplicate
        
        cities = self.memory.get_all_cities()
        self.assertEqual(cities, ["madrid", "barcelona"])
        self.assertEqual(self.memory.size(), 2)
    
    def test_add_empty_city(self) -> None:
        """Test adding empty or invalid city names."""
        initial_size = self.memory.size()
        
        # Empty string
        self.memory.add_city("")
        self.assertEqual(self.memory.size(), initial_size)
        
        # Only whitespace
        self.memory.add_city("   ")
        self.assertEqual(self.memory.size(), initial_size)
        
        # None (should not crash)
        self.memory.add_city(None)
        self.assertEqual(self.memory.size(), initial_size)
    
    def test_memory_interface_compliance(self) -> None:
        """Test that ShortTermMemory implements MemoryInterface correctly."""
        # Test interface compliance
        self.assertIsInstance(self.memory, MemoryInterface)
        
        # Test all interface methods are implemented
        self.assertTrue(hasattr(self.memory, 'add_city'))
        self.assertTrue(hasattr(self.memory, 'get_last_city'))
        self.assertTrue(hasattr(self.memory, 'get_all_cities'))


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)