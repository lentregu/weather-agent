"""Console interface for the Weather Agent following Python best practices."""

from typing import Protocol, Any
import sys


class AgentInterface(Protocol):
    """Protocol defining the interface for agents that can handle messages."""
    
    def handle_message(self, message: Any) -> str:
        """Handle a user message and return a response."""
        ...


class ConsoleInterface:
    """Console interface for interacting with weather agent.
    
    Provides a clean, user-friendly console interface with proper error handling
    and graceful shutdown capabilities.
    """
    
    def __init__(self, agent: AgentInterface) -> None:
        """Initialize the console interface.
        
        Args:
            agent: Agent instance that implements handle_message method
        """
        self._agent = agent
        self._running = False
    
    def start(self) -> None:
        """Start the interactive console session.
        
        Runs an interactive loop allowing users to input weather queries
        and receive responses from the agent.
        """
        self._running = True
        self._print_welcome_message()
        
        try:
            self._run_interaction_loop()
        except KeyboardInterrupt:
            self._handle_shutdown()
        except Exception as e:
            self._handle_unexpected_error(e)
    
    def _print_welcome_message(self) -> None:
        print("🌤️  Weather Agent Ready")
        print("=" * 50)
        print("Ask me about the weather in any city!")
        print("Examples:")
        print("  • 'Weather in Madrid'")
        print("  • 'What's the temperature in Tokyo?'")
        print("  • 'Dame el tiempo en Barcelona'")
        print("Press Ctrl+C to exit")
        print("=" * 50)
    
    def _run_interaction_loop(self) -> None:
        while self._running:
            try:
                user_input = self._get_user_input()
                
                if not user_input.strip():
                    continue
                    
                response = self._process_user_message(user_input)
                self._display_response(response)
                
            except EOFError:
                # Handle Ctrl+D gracefully
                self._handle_shutdown()
                break
            except Exception as e:
                self._handle_interaction_error(e)
    
    def _get_user_input(self) -> str:
        return input("\n👤 You: ")
    
    def _process_user_message(self, user_input: str) -> str:
        # Create a simple message object with text attribute
        message = type('Message', (), {'text': user_input})()
        return self._agent.handle_message(message)
    
    def _display_response(self, response: str) -> None:
        print(f"🤖 Agent: {response}")
    
    def _handle_shutdown(self) -> None:
        self._running = False
        print("\n")
        print("👋 Thanks for using the Weather Agent!")
        print("Stay safe and have a great day! ☀️")
    
    def _handle_interaction_error(self, error: Exception) -> None:
        print(f"⚠️  Error processing your request: {error}")
        print("Please try again with a different query.")
    
    def _handle_unexpected_error(self, error: Exception) -> None:
        print(f"\n❌ Unexpected error occurred: {error}")
        print("The application will now exit.")
        sys.exit(1)
    
    def stop(self) -> None:
        """Stop the console interface programmatically."""
        self._running = False


def run_console_interface(agent: AgentInterface) -> None:
    """Run the console interface for a weather agent.
    
    This function maintains backward compatibility while providing
    a clean interface implementation.
    
    Args:
        agent: Agent instance that can handle messages
        
    Examples:
        >>> from agent_core.agent import WeatherAgent
        >>> agent = WeatherAgent()
        >>> run_console_interface(agent)
    """
    interface = ConsoleInterface(agent)
    interface.start()
