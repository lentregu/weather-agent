"""Configuration module for StrandsAgents and AWS Bedrock integration.

This module contains all configuration constants following Python best practices
with named constants, environment variable integration, and proper validation.
"""

import os
from typing import Final

# Agent Configuration
AGENT_NAME: Final[str] = "WeatherAgent"
AGENT_DESCRIPTION: Final[str] = "Conversational agent to check current weather in cities using Open-Meteo."
AGENT_VERSION: Final[str] = "1.0.0"

# AWS Bedrock Configuration
AWS_BEDROCK_MODEL_ID: Final[str] = os.getenv("AWS_BEDROCK_MODEL_ID", "amazon.titan-text-express-v1")
AWS_DEFAULT_REGION: Final[str] = os.getenv("AWS_REGION", "us-east-1")

# LLM Parameters with environment variable fallbacks
DEFAULT_TEMPERATURE: Final[float] = float(os.getenv("LLM_TEMPERATURE", "0.7"))
MAX_TOKENS: Final[int] = int(os.getenv("LLM_MAX_TOKENS", "512"))
TOP_P_VALUE: Final[float] = float(os.getenv("LLM_TOP_P", "0.9"))

# Agent Behavior Configuration
AGENT_FALLBACK: Final[bool] = os.getenv("AGENT_FALLBACK", "true").lower() == "true"

# Weather Service Configuration
WEATHER_API_TIMEOUT: Final[int] = int(os.getenv("WEATHER_API_TIMEOUT", "10"))
WEATHER_API_BASE_URL: Final[str] = "https://api.open-meteo.com/v1/forecast"
MAX_CITIES_IN_MEMORY: Final[int] = int(os.getenv("MAX_CITIES_IN_MEMORY", "5"))

# Network and Performance Settings
DEFAULT_REQUEST_TIMEOUT: Final[int] = 30
MAX_INPUT_LENGTH: Final[int] = 1000
MAX_RESPONSE_LENGTH: Final[int] = 2000
