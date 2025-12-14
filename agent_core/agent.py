"""Weather Agent implementation following SOLID principles and Python best practices."""

import json
import re
from dataclasses import dataclass
from typing import Optional, Union, Dict, Any, Final
from pathlib import Path
from strands import Agent
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters
from memory.short_term_memory import ShortTermMemory
from agent_core.strands_config import (
    AWS_BEDROCK_MODEL_ID, 
    AGENT_FALLBACK,
    DEFAULT_TEMPERATURE,
    MAX_TOKENS,
    TOP_P_VALUE,
    AWS_DEFAULT_REGION
)


# Named constants following Python best practices
TOOL_CALL_PATTERN: Final[str] = r'TOOL_CALL:\s*(\w+)\("?([^"\)]*)"?\)'
MINIMUM_RESPONSE_LENGTH: Final[int] = 10
MAX_CITY_NAME_LENGTH: Final[int] = 50
WEATHER_TOOL_NAME: Final[str] = "get_weather_description"
CURRENT_WEATHER_TOOL_NAME: Final[str] = "get_current_weather"


@dataclass
class WeatherData:
    """Structured weather data following best practices."""
    temperature: float
    windspeed: float
    weathercode: int
    description: str
    city: str
    latitude: float
    longitude: float


class WeatherAPIError(Exception):
    """Raised when the weather API request fails."""
    pass


class LLMOrchestrationError(Exception):
    """Raised when LLM orchestration fails."""
    pass


class WeatherAgent(Agent):
    """Weather Agent with LLM-orchestrated tool usage for contextual responses.
    
    This agent uses AWS Bedrock LLM as the primary orchestrator that decides when and how 
    to use weather tools based on user intent. The LLM can access weather data through 
    registered MCP tools and provide contextual activity suggestions.
    
    Architecture:
    - User intent is passed directly to LLM
    - LLM decides which tools to call based on context  
    - LLM integrates tool results into natural responses
    - Follows SOLID principles and modern Python practices
    
    Attributes:
        memory: Short-term memory for storing recent city queries
        _server_path: Path to MCP weather server
    """
    
    def __init__(self, max_cities: int = 5) -> None:
        """Initialize the Weather Agent following dependency injection principles.
        
        Args:
            max_cities: Maximum number of cities to store in memory
            
        Raises:
            ValueError: If max_cities is less than 1
        """
        if max_cities < 1:
            raise ValueError("max_cities must be at least 1")
            
        super().__init__(name="WeatherAgent")
        self.memory = ShortTermMemory(max_cities=max_cities)
        
        # Initialize MCP server path for tool calls
        self._server_path: Path = Path(__file__).parent.parent / "mcp_servers" / "weather_server.py"
        if not self._server_path.exists():
            raise FileNotFoundError(f"MCP server not found at {self._server_path}")
    
    def _get_mcp_client(self):
        """Get MCP client for weather server."""
        return MCPClient(
            lambda: stdio_client(
                StdioServerParameters(
                    command="python",
                    args=[str(self._server_path)]
                )
            )
        )

    def handle_message(self, message: Union[str, Dict[str, Any], Any]) -> str:
        """Process user message and let LLM orchestrate tool usage.
        
        Args:
            message: User input as string, dict with 'text' key, or object with 'text' attribute
            
        Returns:
            LLM-generated response with tool usage as needed
            
        Raises:
            ValueError: If message is None or empty
            
        Examples:
            >>> agent = WeatherAgent()
            >>> response = agent.handle_message("What's the weather in Madrid?")
            >>> assert len(response) > MINIMUM_RESPONSE_LENGTH
        """
        if message is None:
            raise ValueError("Message cannot be None")
            
        user_text = self._extract_user_text(message)
        if user_text is None or not user_text.strip():
            return "I couldn't understand your message. Please ask about weather in a specific city."
        
        # Input validation
        if len(user_text) > 1000:  # Prevent extremely long inputs
            return "Your message is too long. Please ask about weather more briefly."
        
        # Let LLM orchestrate the entire conversation and tool usage
        return self._process_with_llm_orchestration(user_text)
    
    def _extract_user_text(self, message: Union[str, Dict[str, Any], Any]) -> Optional[str]:
        match message:
            case dict():
                return message.get('text', '').lower()
            case str():
                return message.lower()
            case _ if hasattr(message, 'text'):
                return message.text.lower()
            case _:
                return None
                
    def _get_target_city(self, user_text: str) -> Optional[str]:
        city = self.extract_city(user_text)
        if not city:
            city = self.memory.get_last_city()
        return city
        
    def _process_with_llm_orchestration(self, user_text: str) -> str:
        """Let LLM orchestrate tool usage based on user intent.
        
        Args:
            user_text: User's input text
            
        Returns:
            LLM response with appropriate tool usage
        """
        try:
            response = self._query_bedrock_with_tools(user_text)
            
            # Check if LLM used tools - if not, force tool usage for weather queries
            if "TOOL_CALL:" not in response and self._is_weather_query(user_text):
                return self._force_weather_tool_usage(user_text)
            
            return response
        except Exception as e:
            return self._handle_llm_error(user_text, e)
    
    def _is_weather_query(self, text: str) -> bool:
        """Check if user text is asking about weather."""
        weather_keywords = ['weather', 'temperature', 'clima', 'tiempo', 'rain', 'sunny', 'cloudy', 'wind']
        return any(keyword in text.lower() for keyword in weather_keywords)
    
    def _force_weather_tool_usage(self, user_text: str) -> str:
        """Force weather tool usage when LLM doesn't use tools automatically."""
        city = self.extract_city(user_text)
        if not city:
            return "I'd be happy to help with weather information! Could you please specify which city you're asking about?"
        
        try:
            # Force tool usage and return weather data
            weather_description = self._get_weather_description_via_mcp(city)
            self.memory.add_city(city)
            return f"Here's the current weather information for {city.title()}: {weather_description}"
        except Exception as e:
            return f"I'm sorry, I couldn't get weather information for {city.title()}. Please try again or check the city name."
    
    def _query_bedrock_with_tools(self, user_text: str) -> str:
        """Query Bedrock LLM with access to MCP tools.
        
        Args:
            user_text: User's input text
            
        Returns:
            LLM response with tool usage
        """
        import boto3
        import os
        import json
        from botocore.exceptions import BotoCoreError, ClientError
        
        # Build system prompt that explains available tools
        system_prompt = self._build_system_prompt_with_tools()
        
        # Initialize AWS Bedrock runtime client
        bedrock_client = boto3.client(
            "bedrock-runtime", 
            region_name=os.getenv("AWS_REGION", AWS_DEFAULT_REGION)
        )
        
        # Create conversation with system context and user message
        conversation_prompt = f"{system_prompt}\n\nUser: {user_text}\nAssistant:"
        
        request_body = {
            "inputText": conversation_prompt,
            "textGenerationConfig": {
                "maxTokenCount": MAX_TOKENS * 2,  # More tokens for tool usage
                "temperature": DEFAULT_TEMPERATURE,
                "topP": TOP_P_VALUE
            }
        }
        
        # Invoke Bedrock model to orchestrate tool usage
        response = bedrock_client.invoke_model(
            modelId=os.getenv("BEDROCK_MODEL_ID", AWS_BEDROCK_MODEL_ID),
            contentType="application/json",
            accept="application/json",
            body=json.dumps(request_body)
        )
        
        result = json.loads(response["body"].read())
        llm_response = result.get("results", [{}])[0].get("outputText", "")
        
        # Process any tool calls in the LLM response
        return self._process_tool_calls_in_response(llm_response, user_text)
    
    def _build_system_prompt_with_tools(self) -> str:
        return """You are a weather assistant with access to real-time weather tools. You MUST use these tools to get accurate weather data.

AVAILABLE TOOLS:
- get_weather_description(city) -> Natural language weather description
- get_current_weather(city) -> Structured weather data (temperature, wind, conditions)

IMPORTANT RULES:
1. ALWAYS use tools to get real weather data - never make up weather information
2. When user asks about weather for a city, immediately use: TOOL_CALL: get_weather_description(city_name)
3. For activity suggestions, first get weather data, then suggest activities based on real conditions
4. Extract city names from complex queries (e.g., "activities in Barcelona" -> use "Barcelona")
5. If you can't find a city name clearly, ask for clarification

TOOL USAGE FORMAT (use EXACTLY this format):
TOOL_CALL: get_weather_description(Gijon)
TOOL_CALL: get_current_weather(Madrid)

Examples:
User: "Weather in Madrid?" 
You: "TOOL_CALL: get_weather_description(Madrid)"

User: "What's it like in Gijon, Spain?"
You: "TOOL_CALL: get_weather_description(Gijon)"

User: "What activities can I do in Barcelona today?"
You: "TOOL_CALL: get_weather_description(Barcelona)"

User: "Should I bring a jacket to London?"
You: "TOOL_CALL: get_weather_description(London)"

ALWAYS use tools first to get real weather data, then provide helpful responses based on that real data."""
    
    def _process_tool_calls_in_response(self, llm_response: str, user_text: str) -> str:
        """Process any tool calls found in LLM response.
        
        Args:
            llm_response: Response from LLM that may contain tool calls
            user_text: Original user input for context
            
        Returns:
            Final response with tool results integrated
            
        Raises:
            WeatherAPIError: When tool execution fails
        """
        if not llm_response or not llm_response.strip():
            return "I couldn't generate a proper response. Please try again."
        
        # Look for tool calls using named constant
        matches = re.findall(TOOL_CALL_PATTERN, llm_response)
        
        # If no tool calls found but user is asking about weather, force tool usage
        if not matches:
            city = self.extract_city(user_text)
            if city and self._is_weather_related_query(user_text):
                print(f"DEBUG: No tool calls detected, forcing weather tool for city: {city}")
                try:
                    weather_desc = self._get_weather_description_via_mcp(city)
                    self.memory.add_city(city)
                    return f"Here's the weather information for {city.title()}: {weather_desc}"
                except Exception as e:
                    return f"I had trouble getting weather data for {city.title()}: {e}"
        
        processed_response = llm_response
        
        for tool_name, city_arg in matches:
            try:
                # Validate city argument
                if not city_arg or len(city_arg) > MAX_CITY_NAME_LENGTH:
                    result = f"Invalid city name: {city_arg}"
                else:
                    result = self._execute_tool_call(tool_name, city_arg)
                    
                # Find the exact tool call text in the response to replace it
                # Try different formats that the LLM might use
                possible_formats = [
                    f"TOOL_CALL: {tool_name}({city_arg})",
                    f"TOOL_CALL: {tool_name}(\"{city_arg}\")",
                    f'TOOL_CALL: {tool_name}("{city_arg}")',
                ]
                
                tool_call_replaced = False
                for tool_call_text in possible_formats:
                    if tool_call_text in processed_response:
                        processed_response = processed_response.replace(tool_call_text, result)
                        tool_call_replaced = True
                        break
                
                if not tool_call_replaced:
                    # Fallback: append result to response
                    processed_response += f"\n\n{result}"
                
                # Store valid city in memory
                if city_arg and len(city_arg) <= MAX_CITY_NAME_LENGTH:
                    self.memory.add_city(city_arg)
                
            except Exception as e:
                error_text = f"Error calling {tool_name}: {e}"
                # Try to replace any of the possible formats
                error_replaced = False
                possible_formats = [
                    f"TOOL_CALL: {tool_name}({city_arg})",
                    f"TOOL_CALL: {tool_name}(\"{city_arg}\")",
                    f'TOOL_CALL: {tool_name}("{city_arg}")',
                ]
                for tool_call_text in possible_formats:
                    if tool_call_text in processed_response:
                        processed_response = processed_response.replace(tool_call_text, error_text)
                        error_replaced = True
                        break
                
                if not error_replaced:
                    processed_response += f"\n\n{error_text}"
        
        return processed_response
    
    def _is_weather_related_query(self, user_text: str) -> bool:
        """Check if user query is weather-related.
        
        Args:
            user_text: User input text
            
        Returns:
            True if query appears to be weather-related
        """
        weather_keywords = [
            'weather', 'temperatura', 'tiempo', 'lluvia', 'viento', 
            'cloud', 'sunny', 'rain', 'temperature', 'wind', 'jacket',
            'activities', 'activity', 'actividades', 'cold', 'hot',
            'umbrella', 'coat', 'warm', 'cool'
        ]
        user_lower = user_text.lower()
        return any(keyword in user_lower for keyword in weather_keywords)
    
    def _execute_tool_call(self, tool_name: str, city_arg: str) -> str:
        """Execute a specific tool call.
        
        Args:
            tool_name: Name of the tool to execute
            city_arg: City argument for the tool
            
        Returns:
            Tool execution result
            
        Raises:
            WeatherAPIError: When tool execution fails
        """
        match tool_name:
            case tool_name if tool_name == WEATHER_TOOL_NAME:
                return self._get_weather_description_via_mcp(city_arg)
            case tool_name if tool_name == CURRENT_WEATHER_TOOL_NAME:
                result = self._get_weather_data_via_mcp(city_arg)
                return json.dumps(result, indent=2)
            case _:
                return f"Unknown tool: {tool_name}"
    
    def _handle_llm_error(self, user_text: str, error: Exception) -> str:
        """Handle LLM orchestration errors.
        
        Args:
            user_text: Original user input
            error: Exception that occurred
            
        Returns:
            Fallback response
        """
        print(f"DEBUG: LLM Orchestration Error: {type(error).__name__}: {error}")
        
        if not AGENT_FALLBACK:
            return f"Unable to process your request. Error: {error}"
        
        # Simple fallback - try to extract city and provide basic weather
        city = self.extract_city(user_text)
        if city:
            try:
                weather_desc = self._get_weather_description_via_mcp(city)
                return f"I had trouble processing your full request, but here's the weather in {city.title()}: {weather_desc}"
            except:
                pass
        
        return "I'm having trouble processing your request right now. Please try asking about weather in a specific city."
    
    def _get_mcp_client(self):
        """Get MCP client for weather server."""
        return MCPClient(
            lambda: stdio_client(
                StdioServerParameters(
                    command="python",
                    args=[str(self._server_path)]
                )
            )
        )
    
    def _get_weather_description_via_mcp(self, city: str) -> str:
        """Get weather description via MCP client.
        
        Args:
            city: Name of the city
            
        Returns:
            Weather description string
            
        Raises:
            WeatherAPIError: When MCP call fails
        """
        if not city or not city.strip():
            raise WeatherAPIError("City name cannot be empty")
            
        try:
            with self._get_mcp_client() as client:
                result = client.call_tool_sync(
                    tool_use_id="weather-description",
                    name=WEATHER_TOOL_NAME,
                    arguments={"city": city.strip()}
                )
                
                if not result or 'content' not in result or not result['content']:
                    raise WeatherAPIError(f"No weather data available for {city}")
                    
                return result['content'][0]['text']
                
        except Exception as e:
            if isinstance(e, WeatherAPIError):
                raise
            raise WeatherAPIError(f"Weather service error for {city}: {e}")
    
    def _get_weather_data_via_mcp(self, city: str) -> Dict[str, Any]:
        """Get structured weather data via MCP client.
        
        Args:
            city: Name of the city
            
        Returns:
            Weather data dictionary
            
        Raises:
            WeatherAPIError: When MCP call fails or data is invalid
        """
        if not city or not city.strip():
            raise WeatherAPIError("City name cannot be empty")
            
        try:
            with self._get_mcp_client() as client:
                result = client.call_tool_sync(
                    tool_use_id="weather-data",
                    name=CURRENT_WEATHER_TOOL_NAME,
                    arguments={"city": city.strip()}
                )
                
                if not result or 'content' not in result or not result['content']:
                    raise WeatherAPIError(f"No weather data available for {city}")
                    
                data = json.loads(result['content'][0]['text'])
                
                # Validate required fields
                required_fields = ['temperature', 'city']
                missing_fields = [field for field in required_fields if field not in data]
                if missing_fields:
                    raise WeatherAPIError(f"Missing required fields: {missing_fields}")
                    
                return data
                
        except json.JSONDecodeError as e:
            raise WeatherAPIError(f"Invalid weather data format for {city}: {e}")
        except Exception as e:
            if isinstance(e, WeatherAPIError):
                raise
            raise WeatherAPIError(f"Weather service error for {city}: {e}")



    def extract_city(self, text: str) -> Optional[str]:
        """Extract city name from user input text using regex patterns.
        
        Supports both English and Spanish patterns following best practices:
        - English: "weather in Madrid", "in London" 
        - Spanish: "tiempo en Barcelona", "clima de Sevilla"
        
        Args:
            text: User input text to parse
            
        Returns:
            City name if found, None otherwise
            
        Raises:
            ValueError: If text is None or empty
            
        Examples:
            >>> agent = WeatherAgent()
            >>> agent.extract_city("Weather in Madrid")
            'madrid'
            >>> agent.extract_city("Dame el tiempo en Barcelona")
            'barcelona'
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        # Named constants for regex patterns following AGENTS.md
        ENGLISH_PATTERNS: Final[tuple] = (
            r'(?:weather\s+in|in|for)\s+([a-záéíóúüñ]+(?:\s+[a-záéíóúüñ]+)*?)(?:\s+(?:in|from)\s+[a-záéíóúüñ]+)?(?:\s+(?:today|tomorrow|yesterday|now)|\s*[?.!]|$)',
            r'(?:what.*weather|temperature|clima).*?(?:in|for)\s+([a-záéíóúüñ]+(?:\s+[a-záéíóúüñ]+)*?)(?:\s+(?:in|from)\s+[a-záéíóúüñ]+)?(?:\s*[?.!]|$)',
        )
        
        SPANISH_PATTERNS: Final[tuple] = (
            r'(?:tiempo\s+en|clima\s+(?:de|en)|en)\s+([a-záéíóúüñ]+(?:\s+[a-záéíóúüñ]+)*?)(?:\s+(?:hoy|mañana|ayer|ahora)|\s*[?.!]|$)',
            r'(?:dame.*tiempo.*en|el\s+tiempo.*en)\s+([a-záéíóúüñ]+(?:\s+[a-záéíóúüñ]+)*?)(?:\s+(?:hoy|mañana|ayer)|\s*[?.!]|$)'
        )
        
        # Combine all patterns
        city_patterns = ENGLISH_PATTERNS + SPANISH_PATTERNS
        
        normalized_text = text.lower().strip()
        
        for pattern in city_patterns:
            match = re.search(pattern, normalized_text, re.IGNORECASE)
            if match:
                city_name = match.group(1).strip().lower()
                if len(city_name) <= MAX_CITY_NAME_LENGTH:
                    return city_name

        return None

    def run(self) -> None:
        """Start the console interface for the weather agent."""
        from interface.console import run_console_interface
        run_console_interface(self)
