#!/usr/bin/env python3
"""Weather Agent Application Entry Point.

This module provides the main entry point for the Weather Agent application,
following Python best practices for application structure and error handling.
"""

import sys
import os
from pathlib import Path

# Add project root to path for proper imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from agent_core.agent import WeatherAgent


def main() -> None:
    """Main application entry point.
    
    Initializes and starts the Weather Agent with proper error handling
    and environment validation.
    """
    try:
        # Validate environment
        validate_environment()
        
        # Initialize and run the agent
        agent = WeatherAgent(max_cities=5)
        agent.run()
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user.")
        sys.exit(0)
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure all dependencies are installed:")
        print("pip install -r requirements.uv")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


def validate_environment() -> None:
    """Validate the environment and dependencies.
    
    Raises:
        ImportError: When required dependencies are missing
        ValueError: When required environment variables are missing
    """
    # Check for required environment variables (optional for development)
    aws_region = os.getenv("AWS_REGION")
    if not aws_region:
        print("⚠️  Warning: AWS_REGION not set, using default region")
    
    # Test critical imports
    try:
        from strands import Agent
        from mcp import stdio_client
    except ImportError as e:
        raise ImportError(f"Required dependency missing: {e}")


def print_app_info() -> None:
    """Print application information."""
    print("🌤️  Weather Agent v1.0")
    print("Built with StrandsAgents and AWS Bedrock")
    print("Powered by Open-Meteo Weather API")
    print("-" * 40)


if __name__ == "__main__":
    print_app_info()
    main()
