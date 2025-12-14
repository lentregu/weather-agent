# Weather Agent 🌤️

## About This Project

This project was created as a practical exercise to explore and master the development of conversational AI agents using **AWS Strands SDK** and **AWS Bedrock models**. The implementation demonstrates LLM orchestration capabilities through a custom **Model Context Protocol (MCP)** server, where the Large Language Model autonomously decides when and how to use weather tools.

Throughout development, multiple refactoring iterations were performed to ensure adherence to Python best practices, SOLID principles, and modern software architecture patterns. The comprehensive development guidelines documented in [AGENTS.md](AGENTS.md) served as our north star for maintaining code quality and professional standards.

### AI-Assisted Development

This codebase was developed leveraging AI assistance through AWS MCP servers integrated into VS Code:

1. **strands-agents-mcp-server** - Providing direct access to StrandsAgents framework functionalities, templates, and development tools without manual coding overhead
2. **awslabs.aws-documentation-mcp-server** - Offering real-time access to updated AWS documentation, code snippets, best practices, and service references

This AI-assisted approach enabled rapid iteration, comprehensive error handling, and adherence to AWS and Python best practices throughout the development lifecycle.

---

A modern conversational AI weather agent built with Python 3.10+ using StrandsAgents framework and AWS Bedrock. Features LLM orchestration, real-time weather data via Open-Meteo API, and follows industry-standard SOLID principles.

## 🚀 Features

- **LLM Orchestration**: AWS Bedrock LLM intelligently decides when and how to use weather tools with fallback mechanisms
- **Real-time Weather**: Live weather data from Open-Meteo API with geocoding support
- **Multi-language Support**: English and Spanish query processing with improved city extraction
- **Short-term Memory**: Context-aware conversations with city history
- **Modern Python**: Python 3.10+ with type hints, dataclasses, and pattern matching
- **SOLID Principles**: Professional architecture with dependency injection and clean interfaces
- **Comprehensive Testing**: Unit tests, integration tests, and protocol validation
- **Docker Support**: Full containerization for development and deployment

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   User Input    │───▶│  WeatherAgent    │───▶│   Memory        │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │   LLM (Bedrock)  │
                       └──────────────────┘
                                │
                                ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │   MCP Client     │───▶│  Open-Meteo API │
                       └──────────────────┘    └─────────────────┘
```

## 🛠️ Technical Stack

- **Language**: Python 3.10+
- **Framework**: StrandsAgents
- **LLM**: AWS Bedrock (Titan Text Express)
- **Weather API**: Open-Meteo
- **Protocol**: MCP (Model Context Protocol)
- **Container**: Docker
- **Testing**: pytest, unittest
- **Type Checking**: mypy

## 📦 Installation

### Prerequisites

- Python 3.10+
- Docker (for containerized deployment)
- AWS Account (for Bedrock access)

### Local Development

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd weather-agent
   ```

2. **Set up virtual environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   # or
   .venv\\Scripts\\activate  # Windows
   ```

3. **Install dependencies**:
   ```bash
   pip install uv
   uv pip install -r requirements.uv
   ```

4. **Configure environment variables**:
   ```bash
   export AWS_REGION=us-east-1
   export AWS_BEDROCK_MODEL_ID=amazon.titan-text-express-v1
   ```

### Docker Deployment

1. **Build the image**:
   ```bash
   docker build -t weather-agent -f docker/Dockerfile .
   ```

2. **Run the container**:
   ```bash
   docker run --rm -it \
     -e AWS_REGION=us-east-1 \
     -e AWS_ACCESS_KEY_ID=your-key \
     -e AWS_SECRET_ACCESS_KEY=your-secret \
     weather-agent
   ```

## 🎯 Usage

### Interactive Console

Start the agent in interactive mode:

```bash
python main.py
```

### Example Interactions

```
🌤️  Weather Agent Ready
================================
Ask me about the weather in any city!

👤 You: What's the weather like in Madrid?
🤖 Agent: The weather in Madrid is mainly clear, with 22°C and wind at 8 km/h.

👤 You: ¿Y en Barcelona?
🤖 Agent: En Barcelona está parcialmente nublado, con 19°C y viento suave.

👤 You: What activities would you recommend for Tokyo today?
🤖 Agent: Based on the current weather in Tokyo (sunny, 25°C), I'd recommend:
- Visit Ueno Park for cherry blossoms
- Explore outdoor markets in Harajuku
- Take a walk along the Sumida River
```

## 🧪 Testing

### Run All Tests

```bash
# Unit tests
python -m pytest tests/test_unit_tests.py -v

# Integration tests
python tests/test_simple_orchestration.py

# MCP protocol tests
python tests/test_mcp_server.py --city Madrid
```

### Test Coverage

```bash
pytest --cov=agent_core --cov=memory --cov=mcp_servers tests/
```

## 🏛️ Architecture Details

### SOLID Principles Implementation

- **Single Responsibility**: Each class has one clear purpose
- **Open/Closed**: Extensible through interfaces without modification
- **Liskov Substitution**: All implementations honor their contracts
- **Interface Segregation**: Focused interfaces without fat dependencies
- **Dependency Inversion**: Depends on abstractions, not concretions

### Key Components

#### WeatherAgent
- Main orchestrator using LLM-driven decision making
- Handles user input and coordinates tool usage
- Manages conversation state and memory

#### MCP Server/Client
- Real Model Context Protocol implementation
- Provides weather tools to the LLM
- Handles Open-Meteo API integration with geocoding

#### ShortTermMemory
- Context-aware memory following Interface Segregation
- FIFO queue for recent cities
- Thread-safe operations

#### LLM Orchestration
- AWS Bedrock integration with proper error handling
- Tool calling with regex-based parsing and multiple format support
- Intelligent fallback mechanisms when LLM doesn't automatically use tools
- Enhanced city extraction patterns for complex queries

### Error Handling Strategy

```python
# Custom exception hierarchy
class WeatherAPIError(Exception):
    """Weather service errors"""

class LLMOrchestrationError(Exception): 
    """LLM processing errors"""

class WeatherDataParseError(Exception):
    """Data validation errors"""
```

## 📁 Project Structure

```
weather-agent/
├── agent_core/
│   ├── agent.py              # Main agent with LLM orchestration
│   └── strands_config.py     # Configuration with environment variables
├── mcp_servers/
│   ├── weather_server.py     # FastMCP weather server
│   └── weather_mcp_client.py # MCP client with validation
├── memory/
│   └── short_term_memory.py  # Context memory implementation
├── interface/
│   └── console.py            # User interface with error handling
├── tests/
│   ├── test_unit_tests.py         # Comprehensive unit tests
│   ├── test_simple_orchestration.py # LLM orchestration tests
│   └── test_mcp_server.py          # MCP protocol validation
├── docker/
│   ├── Dockerfile            # Multi-stage production build
│   └── README.md             # Docker-specific instructions
├── main.py                   # Application entry point
└── requirements.uv           # Dependency specification
```

## 🔧 Configuration

Environment variables for customization:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_BEDROCK_MODEL_ID=amazon.titan-text-express-v1

# LLM Parameters
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=512
LLM_TOP_P=0.9

# Agent Behavior
AGENT_FALLBACK=true
MAX_CITIES_IN_MEMORY=5

# Performance Settings
WEATHER_API_TIMEOUT=10
```

## 🌐 API Integration

### Open-Meteo Weather API

The agent uses Open-Meteo's free weather API:

```python
# Example API call
https://api.open-meteo.com/v1/forecast?latitude=40.4168&longitude=-3.7038&current=temperature_2m,wind_speed_10m,weather_code&timezone=auto
```

### AWS Bedrock Integration

```python
# Model configuration
{
    "modelId": "amazon.titan-text-express-v1",
    "textGenerationConfig": {
        "maxTokenCount": 512,
        "temperature": 0.7,
        "topP": 0.9
    }
}
```

## 🔒 Security Considerations

- Input validation and sanitization
- Environment variable usage for secrets
- Request timeout and rate limiting
- Error message sanitization
- Proper resource cleanup

## 📊 Performance Features

- Efficient memory management with FIFO queues
- Context managers for proper resource cleanup
- Async-ready architecture (where applicable)
- Connection pooling and timeout handling
- Caching for expensive operations

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Follow Python best practices and SOLID principles
4. Add comprehensive tests for new functionality
5. Update documentation as needed
6. Commit changes (`git commit -m 'Add amazing feature'`)
7. Push to branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guide
- Use type hints on all functions
- Add docstrings with Google format
- Implement proper error handling
- Write tests for new features
- Maintain SOLID principles

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [StrandsAgents](https://strandsagents.com) for the conversational framework
- [Open-Meteo](https://open-meteo.com) for free weather data
- [AWS Bedrock](https://aws.amazon.com/bedrock/) for LLM services
- [Model Context Protocol](https://modelcontextprotocol.io) for tool integration

## 📞 Support

- Create an issue for bug reports
- Use discussions for feature requests
- Check the [AGENTS.md](AGENTS.md) guide for development details

---

Built with ❤️ using modern Python practices and SOLID principles.