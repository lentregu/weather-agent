# Weather Agent - Development Guide

## Table of Contents
- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Python Best Practices](#python-best-practices)
- [SOLID Principles Implementation](#solid-principles-implementation)
- [MCP Server Guidelines](#mcp-server-guidelines)
- [Testing Strategy](#testing-strategy)
- [Development Workflow](#development-workflow)
- [Code Quality Standards](#code-quality-standards)

## Project Overview

This is a conversational AI weather agent built with Python 3.10+ using the StrandsAgents framework. The agent provides weather information for cities worldwide and suggests contextual activities using AWS Bedrock LLM, following industry best practices and SOLID principles.

### Key Components
- **WeatherAgent**: Main agent class with conversation handling
- **MCP Server**: Real Model Context Protocol server for weather data
- **Memory System**: Short-term memory for city history
- **AWS Integration**: Bedrock LLM for activity suggestions

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   User Input    │───▶│  WeatherAgent    │───▶│   Memory        │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │   MCP Client     │
                       └──────────────────┘
                                │
                                ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │   MCP Server     │───▶│  Open-Meteo API │
                       └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │  AWS Bedrock LLM │
                       └──────────────────┘
```

## Python Best Practices

### 1. **Code Organization**
```python
# ✅ Good: Clear module structure
from agent_core.agent import WeatherAgent
from mcp_servers.weather_mcp_client import get_weather_for_city
from memory.short_term_memory import ShortTermMemory

# ❌ Bad: Relative imports
from ..agent import WeatherAgent
```

### 2. **Type Hints**
```python
# ✅ Good: Use type hints everywhere
def get_weather_data(city_name: str) -> WeatherData:
    """Get weather data for a specific city."""
    return WeatherData(...)

# ❌ Bad: No type information
def get_weather_data(city_name):
    return some_data
```

### 3. **Docstrings**
```python
# ✅ Good: Clear docstring with Google style
def extract_city(self, text: str) -> Optional[str]:
    """Extract city name from user input text.
    
    Args:
        text: User input text to parse
        
    Returns:
        City name if found, None otherwise
        
    Examples:
        >>> extract_city("Weather in Madrid")
        'madrid'
    """
```

### 4. **Error Handling**
```python
# ✅ Good: Specific exceptions with context
class WeatherAPIError(Exception):
    """Raised when the weather API request fails."""
    pass

try:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
except requests.RequestException as e:
    raise WeatherAPIError(f"Failed to fetch weather data: {e}")

# ❌ Bad: Bare except
try:
    response = requests.get(url)
except:
    pass
```

### 5. **Data Classes**
```python
# ✅ Good: Use dataclasses for structured data
@dataclass
class WeatherData:
    temperature: float
    windspeed: float
    weathercode: int
    description: str
    city: str
    latitude: float
    longitude: float

# ❌ Bad: Dictionary with magic keys
weather_data = {
    'temp': 15.5,
    'wind': 10.2,
    'code': 3
}
```

### 6. **Constants**
```python
# ✅ Good: Named constants
DEFAULT_TIMEOUT = 10
MAX_CITIES_IN_MEMORY = 5
WEATHER_API_BASE_URL = "https://api.open-meteo.com/v1/forecast"

# ❌ Bad: Magic numbers
response = requests.get(url, timeout=10)
if len(self.cities) > 5:
    self.cities.pop()
```

### 7. **Pattern Matching (Python 3.10+)**
```python
# ✅ Good: Modern pattern matching
match message:
    case dict():
        user_text = message.get('text', '').lower()
    case str():
        user_text = message.lower()
    case _ if hasattr(message, 'text'):
        user_text = message.text.lower()
    case _:
        return "Message format not supported."

# ❌ Bad: Multiple isinstance checks
if isinstance(message, dict):
    user_text = message.get('text', '').lower()
elif isinstance(message, str):
    user_text = message.lower()
elif hasattr(message, 'text'):
    user_text = message.text.lower()
```

### 8. **Context Managers**
```python
# ✅ Good: Proper resource management
async def __aenter__(self):
    await self.connect()
    return self

async def __aexit__(self, exc_type, exc_val, exc_tb):
    await self.disconnect()

# Usage
async with WeatherMCPClient() as client:
    data = await client.get_weather_description("Madrid")
```

## SOLID Principles Implementation

### **S - Single Responsibility Principle**

Each class has one reason to change:

```python
# ✅ Good: Each class has one responsibility
class WeatherAgent:
    """Handles conversation and coordinates weather requests."""
    
class ShortTermMemory:
    """Manages city history storage."""
    
class WeatherMCPClient:
    """Handles MCP communication."""

# ❌ Bad: God object doing everything
class WeatherSystem:
    def handle_conversation(self): ...
    def store_memory(self): ...
    def fetch_weather(self): ...
    def generate_suggestions(self): ...
```

### **O - Open/Closed Principle**

Open for extension, closed for modification:

```python
# ✅ Good: Extensible through inheritance/composition
class WeatherService:
    """Abstract base for weather services."""
    def get_weather(self, city: str) -> WeatherData:
        raise NotImplementedError

class OpenMeteoService(WeatherService):
    def get_weather(self, city: str) -> WeatherData:
        # Implementation specific to Open-Meteo API
        
class AccuWeatherService(WeatherService):
    def get_weather(self, city: str) -> WeatherData:
        # Implementation specific to AccuWeather API
```

### **L - Liskov Substitution Principle**

Subclasses must be substitutable for their base classes:

```python
# ✅ Good: Proper inheritance
class Agent:
    def handle_message(self, message: str) -> str:
        raise NotImplementedError

class WeatherAgent(Agent):
    def handle_message(self, message: str) -> str:
        # Returns string as expected by base class
        return self._process_weather_request(message)

# ❌ Bad: Violates contract
class BrokenAgent(Agent):
    def handle_message(self, message: str) -> dict:  # Wrong return type!
        return {"error": "Not implemented"}
```

### **I - Interface Segregation Principle**

No client should depend on methods it doesn't use:

```python
# ✅ Good: Specific interfaces
class WeatherReader:
    def get_current_weather(self, city: str) -> WeatherData: ...

class WeatherWriter:
    def cache_weather_data(self, city: str, data: WeatherData) -> None: ...

class ActivitySuggester:
    def suggest_activities(self, city: str, weather: WeatherData) -> str: ...

# ❌ Bad: Fat interface
class WeatherInterface:
    def get_current_weather(self, city: str) -> WeatherData: ...
    def get_forecast(self, city: str) -> List[WeatherData]: ...
    def cache_weather_data(self, city: str, data: WeatherData) -> None: ...
    def suggest_activities(self, city: str, weather: WeatherData) -> str: ...
    def send_notifications(self, city: str) -> None: ...
```

### **D - Dependency Inversion Principle**

Depend on abstractions, not concretions:

```python
# ✅ Good: Dependency injection with abstractions
class WeatherAgent:
    def __init__(
        self, 
        weather_service: WeatherService,  # Abstract
        memory: MemoryInterface,          # Abstract
        llm_service: LLMInterface         # Abstract
    ):
        self.weather_service = weather_service
        self.memory = memory
        self.llm_service = llm_service

# ❌ Bad: Hard dependencies on concrete classes
class WeatherAgent:
    def __init__(self):
        self.weather_service = OpenMeteoAPI()  # Concrete
        self.memory = ShortTermMemory()        # Concrete
        self.llm_service = BedrockLLM()        # Concrete
```

## MCP Server Guidelines

### **1. Tool Definition**
```python
@server.tool(description="Get current weather data for a specific city")
def get_current_weather(
    city: Annotated[str, Field(description="Name of the city to get weather for")]
) -> str:
    """Tool implementation with clear typing and documentation."""
```

### **2. Error Handling**
```python
def get_weather_description(city: str) -> str:
    try:
        # Implementation
        return weather_description
    except (CityNotFoundError, WeatherAPIError) as e:
        return f"Weather Error: {e}"
    except Exception as e:
        return f"Unexpected error: {e}"
```

### **3. Validation**
```python
@dataclass
class WeatherResponse:
    temperature: float
    windspeed: float
    weathercode: int
    description: str
    city: str
    latitude: float
    longitude: float
```

## Testing Strategy

### **1. Test Organization**
```
tests/
├── __init__.py
├── demo_workflow.py      # End-to-end demonstration
├── quick_mcp_test.py     # Functional testing
└── test_mcp_server.py    # Protocol testing
```

### **2. Test Categories**

**Unit Tests**: Individual component testing
```python
def test_city_extraction():
    agent = WeatherAgent()
    assert agent.extract_city("Weather in Madrid") == "madrid"
    assert agent.extract_city("Dame el tiempo en Barcelona") == "barcelona"
```

**Integration Tests**: Component interaction testing
```python
def test_mcp_weather_flow():
    with WeatherMCPClient() as client:
        result = client.get_weather_description("Madrid")
        assert "madrid" in result.lower()
        assert "°C" in result
```

**Protocol Tests**: MCP JSON-RPC validation
```python
def test_mcp_protocol():
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    response = send_mcp_request(server_path, request)
    assert response.get("jsonrpc") == "2.0"
    assert "result" in response
```

## Development Workflow

### **1. Environment Setup**
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\\Scripts\\activate on Windows

# Install dependencies
pip install -r requirements.uv

# Configure environment variables
export AWS_REGION=us-east-1
export AWS_BEDROCK_MODEL_ID=amazon.titan-text-express-v1
```

### **2. Development Process**
1. **Feature Development**: Implement in feature branch
2. **Testing**: Run all test suites
3. **Code Review**: Follow checklist below
4. **Integration**: Merge to main branch

### **3. Testing Commands**
```bash
# Quick functional test
python tests/quick_mcp_test.py Madrid Tokyo

# Full workflow demonstration  
python tests/demo_workflow.py

# Protocol validation
python tests/test_mcp_server.py --city Berlin --tool both

# Run the agent
python main.py
```

## Code Quality Standards

### **1. Code Review Checklist**
- [ ] Type hints on all functions
- [ ] Docstrings with Google format
- [ ] Error handling with specific exceptions
- [ ] No magic numbers or strings
- [ ] SOLID principles followed
- [ ] Tests cover new functionality
- [ ] No code duplication
- [ ] Proper resource management (context managers)

### **2. Performance Guidelines**
- Use async/await for I/O operations
- Implement proper timeout handling
- Cache expensive operations when appropriate
- Use dataclasses for structured data
- Follow memory management best practices

### **3. Security Considerations**
- Validate all external inputs
- Use environment variables for secrets
- Implement proper error messages (don't leak internals)
- Handle timeouts and resource limits
- Follow AWS security best practices

### **4. Documentation Standards**
- Keep README.md updated
- Document API changes
- Include usage examples
- Maintain architecture diagrams
- Document configuration options

## Contributing

When contributing to this project:

1. **Follow Python PEP 8** style guidelines
2. **Implement SOLID principles** in all new code
3. **Add comprehensive tests** for new features
4. **Update documentation** when needed
5. **Use meaningful commit messages**
6. **Consider backward compatibility**

## Resources

- [Python PEP 8](https://pep8.org/)
- [SOLID Principles](https://en.wikipedia.org/wiki/SOLID)
- [StrandsAgents Documentation](https://strandsagents.com)
- [Model Context Protocol](https://modelcontextprotocol.io)
- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)

---

*This guide ensures maintainable, scalable, and professional Python development following industry best practices.*