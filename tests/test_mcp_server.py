#!/usr/bin/env python3
"""MCP Server Test Suite following Python best practices.

This module provides comprehensive testing capabilities for the Weather MCP Server,
including protocol validation, tool testing, and error handling verification.
"""

import json
import subprocess
import sys
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum


class TestResult(Enum):
    """Enumeration for test results."""
    SUCCESS = "success"
    FAILURE = "failure"
    ERROR = "error"


@dataclass
class MCPTestCase:
    """Test case for MCP server functionality."""
    name: str
    request: Dict[str, Any]
    expected_fields: List[str]
    description: str


class MCPServerTester:
    """MCP Server testing utility with comprehensive validation.
    
    This class provides methods to test MCP server functionality including
    tool listing, tool calls, and error handling scenarios.
    """
    
    def __init__(self, server_path: Path) -> None:
        """Initialize the MCP server tester.
        
        Args:
            server_path: Path to the MCP server script
            
        Raises:
            FileNotFoundError: If server path doesn't exist
        """
        if not server_path.exists():
            raise FileNotFoundError(f"MCP server not found: {server_path}")
        
        self._server_path = server_path
        self._timeout = 30
    
    def send_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send a JSON-RPC request to the MCP server.
        
        Args:
            request: JSON-RPC request dictionary
            
        Returns:
            Response dictionary from the server
        """
        try:
            process = subprocess.Popen(
                [sys.executable, str(self._server_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            request_json = json.dumps(request)
            stdout, stderr = process.communicate(
                input=request_json + '\n', 
                timeout=self._timeout
            )
            
            if stderr:
                print(f"⚠️  Server stderr: {stderr}", file=sys.stderr)
            
            if stdout.strip():
                return json.loads(stdout.strip())
            else:
                return {"error": "No response from server"}
                
        except subprocess.TimeoutExpired:
            process.kill()
            return {"error": f"Server timeout after {self._timeout}s"}
        except json.JSONDecodeError as e:
            return {"error": f"Invalid JSON response: {e}"}
        except Exception as e:
            return {"error": f"Request failed: {e}"}
    
    def test_list_tools(self) -> TestResult:
        """Test the MCP server's tool listing capability.
        
        Returns:
            Test result indicating success or failure
        """
        print("🔧 Testing list_tools...")
        
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list"
        }
        
        response = self.send_request(request)
        
        if "error" in response:
            print(f"❌ List tools failed: {response['error']}")
            return TestResult.ERROR
        
        if not self._validate_tools_response(response):
            return TestResult.FAILURE
        
        print("✅ List tools passed")
        return TestResult.SUCCESS
    
    def test_weather_tool(self, tool_name: str, city: str) -> TestResult:
        """Test a specific weather tool.
        
        Args:
            tool_name: Name of the tool to test
            city: City name for the weather query
            
        Returns:
            Test result indicating success or failure
        """
        print(f"🌤️  Testing {tool_name} for {city}...")
        
        request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": {"city": city}
            }
        }
        
        response = self.send_request(request)
        
        if "error" in response:
            print(f"❌ {tool_name} failed: {response['error']}")
            return TestResult.ERROR
        
        if not self._validate_tool_response(response, tool_name):
            return TestResult.FAILURE
        
        print(f"✅ {tool_name} passed")
        return TestResult.SUCCESS
    
    def run_comprehensive_test(self, city: str, tools: List[str]) -> bool:
        """Run comprehensive test suite for the MCP server.
        
        Args:
            city: City name for weather testing
            tools: List of tools to test
            
        Returns:
            True if all tests pass, False otherwise
        """
        print(f"🚀 Starting comprehensive MCP server test")
        print(f"🏙️  Testing with city: {city}")
        print(f"🔧 Testing tools: {', '.join(tools)}")
        print("-" * 60)
        
        results = []
        
        # Test tool listing
        results.append(self.test_list_tools())
        print()
        
        # Test each weather tool
        for tool in tools:
            results.append(self.test_weather_tool(tool, city))
            print()
        
        # Summary
        success_count = sum(1 for result in results if result == TestResult.SUCCESS)
        total_count = len(results)
        
        print("-" * 60)
        print(f"📊 Test Summary: {success_count}/{total_count} tests passed")
        
        if success_count == total_count:
            print("🎉 All tests passed!")
            return True
        else:
            print("❌ Some tests failed")
            return False
    
    def _validate_tools_response(self, response: Dict[str, Any]) -> bool:
        required_fields = ["jsonrpc", "id", "result"]
        
        for field in required_fields:
            if field not in response:
                print(f"❌ Missing field in tools response: {field}")
                return False
        
        if "tools" not in response["result"]:
            print("❌ Missing 'tools' in result")
            return False
        
        tools = response["result"]["tools"]
        if not isinstance(tools, list):
            print("❌ Tools should be a list")
            return False
        
        print(f"Found {len(tools)} tools:")
        for tool in tools:
            if "name" in tool:
                print(f"  • {tool['name']}")
        
        return True
    
    def _validate_tool_response(self, response: Dict[str, Any], tool_name: str) -> bool:
        if "result" not in response:
            print(f"❌ Missing 'result' in {tool_name} response")
            return False
        
        result = response["result"]
        if "content" not in result:
            print(f"❌ Missing 'content' in {tool_name} result")
            return False
        
        content = result["content"]
        if not isinstance(content, list) or not content:
            print(f"❌ Content should be non-empty list in {tool_name}")
            return False
        
        if "text" not in content[0]:
            print(f"❌ Missing 'text' in {tool_name} content")
            return False
        
        text_content = content[0]["text"]
        if not text_content or not text_content.strip():
            print(f"❌ Empty text content in {tool_name}")
            return False
        
        print(f"✅ {tool_name} returned valid content")
        return True


def create_argument_parser() -> argparse.ArgumentParser:
    """Create command line argument parser.
    
    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        description="Test Weather MCP Server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_mcp_server.py --city Madrid
  python test_mcp_server.py --tool get_current_weather --city Tokyo
  python test_mcp_server.py --server ../mcp_servers/weather_server.py
        """
    )
    
    parser.add_argument(
        "--server", 
        default="../mcp_servers/weather_server.py",
        help="Path to the MCP server script"
    )
    
    parser.add_argument(
        "--city", 
        default="Madrid",
        help="City to test weather for"
    )
    
    parser.add_argument(
        "--tool",
        choices=["get_current_weather", "get_weather_description", "both"],
        default="both",
        help="Which tool to test"
    )
    
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds"
    )
    
    return parser


def main() -> int:
    """Main entry point for the MCP server test.
    
    Returns:
        Exit code: 0 for success, 1 for failure
    """
    try:
        parser = create_argument_parser()
        args = parser.parse_args()
        
        # Resolve server path
        server_path = Path(args.server).resolve()
        
        # Determine tools to test
        if args.tool == "both":
            tools = ["get_current_weather", "get_weather_description"]
        else:
            tools = [args.tool]
        
        # Create tester and run tests
        tester = MCPServerTester(server_path)
        tester._timeout = args.timeout
        
        success = tester.run_comprehensive_test(args.city, tools)
        
        return 0 if success else 1
        
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return 1
    except KeyboardInterrupt:
        print("\n⚠️  Testing interrupted by user")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())