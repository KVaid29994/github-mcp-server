import os
import json
import asyncio
from dotenv import load_dotenv
from openai import OpenAI
from mcp_server import app, call_tool, list_tools

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


async def get_available_tools():
    """Get tools from MCP server in OpenAI format."""
    mcp_tools = await list_tools()
    
    openai_tools = []
    for tool in mcp_tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema
            }
        })
    
    return openai_tools


async def execute_tool(tool_name: str, tool_args: dict):
    """Execute MCP tool and return result."""
    result = await call_tool(tool_name, tool_args)
    # Extract text from TextContent
    return result[0].text if result else "No result"


async def chat_with_github_assistant():
    """Main chat loop with OpenAI that can use GitHub tools."""
    
    print("🤖 GitHub Assistant (powered by OpenAI + MCP)")
    print("=" * 50)
    print("Ask me anything about GitHub repositories!")
    print("Type 'quit' to exit\n")
    
    # Get available tools
    tools = await get_available_tools()
    
    # Conversation history
    messages = [
        {
            "role": "system",
            "content": "You are a helpful GitHub assistant. You can search repositories, get repository information, list issues, create issues, and more. Use the available tools to help users with GitHub-related tasks."
        }
    ]
    
    while True:
        # Get user input
        user_input = input("You: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'bye']:
            print("\n👋 Goodbye!")
            break
        
        if not user_input:
            continue
        
        # Add user message to conversation
        messages.append({"role": "user", "content": user_input})
        
        # Initial API call
        response = client.chat.completions.create(
            model="gpt-4o",  # or "gpt-4-turbo", "gpt-3.5-turbo"
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        
        response_message = response.choices[0].message
        messages.append(response_message)
        
        # Handle tool calls
        while response_message.tool_calls:
            print("\n🔧 Using GitHub tools...\n")
            
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                print(f"   Calling: {function_name}")
                print(f"   Args: {function_args}")
                
                # Execute the tool
                function_response = await execute_tool(function_name, function_args)
                
                # Add tool response to messages
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": function_response
                })
            
            # Get next response from OpenAI
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
            
            response_message = response.choices[0].message
            messages.append(response_message)
        
        # Print assistant's final response
        if response_message.content:
            print(f"\n🤖 Assistant: {response_message.content}\n")


def main():
    """Entry point."""
    asyncio.run(chat_with_github_assistant())


if __name__ == "__main__":
    main()