"""Simple test for the new LLM orchestration architecture."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent_core.agent import WeatherAgent


def test_simple_llm_orchestration():
    """Test the LLM orchestration with simple queries."""
    print("🤖 Simple LLM Orchestration Test")
    print("=" * 35)
    
    agent = WeatherAgent()
    
    test_queries = [
        "What's the weather in Madrid?",
        "What activities can I do in Barcelona today?",
        "Should I bring a jacket to London?",
        "Tell me about the weather in Tokyo and suggest some activities"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Query: '{query}'")
        print("-" * 40)
        
        try:
            response = agent.handle_message(query)
            print(f"Response: {response[:300]}...")
            
            # Check if the response seems to contain real weather info
            weather_indicators = ['temperature', '°C', '°F', 'wind', 'sunny', 'cloudy', 'rain', 'weather']
            has_weather_info = any(indicator.lower() in response.lower() for indicator in weather_indicators)
            
            if has_weather_info:
                print("✅ Response appears to contain weather information")
            else:
                print("⚠️  Response may not contain real weather data")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n✅ Simple orchestration test completed!")


if __name__ == "__main__":
    test_simple_llm_orchestration()