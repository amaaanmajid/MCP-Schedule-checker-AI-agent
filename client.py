#!/usr/bin/env python3
"""
Simple MCP Calendar Client - LLM agent that uses calendar tools
"""

import json
import os
import subprocess
import sys
from typing import List, Dict, Any
from datetime import datetime

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class SimpleMCPCalendarAgent:
    def __init__(self):
        self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.server_process = None
    
    def start_mcp_server(self):
        """Start the MCP calendar server as a subprocess"""
        self.server_process = subprocess.Popen(
            [sys.executable, "calendar_server.py"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        print("✅ Connected to MCP calendar server")
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get available tools from MCP server"""
        try:
            request = {"method": "tools/list", "params": {}}
            self.server_process.stdin.write(json.dumps(request) + "\n")
            self.server_process.stdin.flush()
            
            response_line = self.server_process.stdout.readline()
            response = json.loads(response_line.strip())
            
            # Convert MCP tools to OpenAI function format
            openai_tools = []
            for tool in response.get("tools", []):
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": tool["inputSchema"]
                    }
                })
            
            return openai_tools
        except Exception as e:
            print(f"Error getting tools: {e}")
            return []
    
    def call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Call an MCP tool and return the result"""
        try:
            request = {
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            
            self.server_process.stdin.write(json.dumps(request) + "\n")
            self.server_process.stdin.flush()
            
            response_line = self.server_process.stdout.readline()
            result = json.loads(response_line.strip())
            
            # Extract text content from result
            if "content" in result and len(result["content"]) > 0:
                return result["content"][0]["text"]
            else:
                return "No result returned from tool"
                
        except Exception as e:
            print(f"Error calling tool {tool_name}: {e}")
            return f"Error calling tool: {str(e)}"
    
    def ask_llm(self, user_question: str) -> str:
        """Process user question using LLM with MCP tools"""
        try:
            # Get today's real date
            today = datetime.now().strftime("%B %d, %Y")

            # Get available tools
            tools = self.get_available_tools()
            
            messages = [
                {
                    "role": "system",
                    "content": f"""You are a helpful assistant that can check calendar availability. 
                    You have access to calendar tools to check if someone is free or busy on specific dates.
                    When users ask about availability, use the appropriate tools to get accurate information.
                    Current date context: Today is {today}.
                    Be conversational and helpful in your responses."""
                },
                {
                    "role": "user",
                    "content": user_question
                }
            ]
            
            # First LLM call to determine if tools are needed
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
            
            message = response.choices[0].message
            
            # If LLM wants to use tools
            if message.tool_calls:
                # Add the assistant's message to conversation
                messages.append({
                    "role": "assistant",
                    "content": message.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        } for tc in message.tool_calls
                    ]
                })
                
                # Execute each tool call
                for tool_call in message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    print(f"🔧 Calling tool: {function_name} with args: {function_args}")
                    
                    # Call the MCP tool
                    tool_result = self.call_mcp_tool(function_name, function_args)
                    
                    # Add tool result to messages
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result
                    })
                
                # Get final response from LLM with tool results
                final_response = self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=messages
                )
                
                return final_response.choices[0].message.content
            
            # If no tools needed, return direct response
            return message.content
            
        except Exception as e:
            print(f"Error with LLM: {e}")
            return f"Sorry, I encountered an error: {str(e)}"
    
    def close(self):
        """Clean up resources"""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()

def main():
    """Main function to run the calendar agent"""
    agent = SimpleMCPCalendarAgent()
    
    try:
        # Start MCP server and connect
        agent.start_mcp_server()
        
        print("🤖 Calendar Agent Ready! Ask me about your availability...\n")
        
        # Interactive loop for user queries
        while True:
            query = input("❓ Your question (or type 'exit'): ")
            if query.lower() in ["exit", "quit"]:
                break
            response = agent.ask_llm(query)
            print(f"🤖 {response}\n")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        agent.close()

if __name__ == "__main__":
    main()
