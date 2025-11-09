#!/usr/bin/env python3
"""
TechSolutions AI Chat - Command Line Interface
Interactive chat interface for testing the AI customer support system
"""

import asyncio
import aiohttp
import json
import sys
import os
from typing import Dict, Any
import readline  # For command history and editing

class TechSolutionsCLI:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.conversation_id = "cli_session"
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def send_query(self, query: str) -> Dict[str, Any]:
        """Send a query to the AI system"""
        url = f"{self.base_url}/api/query"
        payload = {
            "query": query,
            "conversation_id": self.conversation_id
        }
        
        try:
            async with self.session.post(url, json=payload) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    return {
                        "error": f"HTTP {response.status}: {error_text}",
                        "response": "Sorry, there was a server error. Please try again.",
                        "agent": "error"
                    }
        except aiohttp.ClientError as e:
            return {
                "error": f"Connection error: {e}",
                "response": "Could not connect to the AI server. Make sure it's running on http://localhost:8000",
                "agent": "error"
            }
    
    def format_response(self, response_data: Dict[str, Any]) -> str:
        """Format the response for display"""
        if "error" in response_data:
            return f"\n❌ Error: {response_data['error']}\n"
        
        agent = response_data.get("agent", "unknown").title()
        response_text = response_data.get("response", "No response received")
        
        # Color coding for different agents
        agent_colors = {
            "router": "🔀",
            "product": "📦", 
            "technical": "🔧",
            "billing": "💰",
            "account": "👤",
            "general": "💬"
        }
        
        agent_icon = agent_colors.get(agent.lower(), "🤖")
        
        formatted = f"\n{agent_icon} {agent} Agent:\n"
        formatted += "─" * 50 + "\n"
        formatted += response_text + "\n"
        formatted += "─" * 50 + "\n"
        
        return formatted
    
    def print_welcome(self):
        """Print welcome message"""
        print("\n" + "=" * 60)
        print("🤖 TechSolutions AI Customer Support Chat")
        print("=" * 60)
        print("💬 Type your questions and get real AI responses!")
        print("🔧 Powered by Google Gemini 2.0 Flash")
        print("📊 Vector database with 90 knowledge documents")
        print("\nCommands:")
        print("  • Type any question naturally")
        print("  • 'help' - Show available commands") 
        print("  • 'examples' - Show example queries")
        print("  • 'status' - Check server status")
        print("  • 'clear' - Clear conversation")
        print("  • 'exit' or 'quit' - Exit the chat")
        print("=" * 60 + "\n")
    
    def print_examples(self):
        """Print example queries"""
        print("\n📋 Example Queries:")
        print("─" * 30)
        print("📦 Product Questions:")
        print("  • What are the features of Cloud Manager Pro?")
        print("  • Compare Pro vs Enterprise plans")
        print("  • How much does Container Sentinel cost?")
        print()
        print("🔧 Technical Support:")
        print("  • I'm getting error E5678 when deploying")
        print("  • How do I troubleshoot login issues?")
        print("  • My backup failed with error code 404")
        print()
        print("💰 Billing & Orders:")
        print("  • Help with invoice ORD-12345")
        print("  • How do I upgrade my subscription?")
        print("  • Cancel my order")
        print()
        print("👤 Account Management:")
        print("  • Reset my password")
        print("  • Add users to my team")
        print("  • Change email address")
        print("─" * 30 + "\n")
    
    async def check_status(self):
        """Check if the AI server is running"""
        try:
            url = f"{self.base_url}/health"
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"\n✅ Server Status: {data.get('status', 'OK')}")
                    print(f"📊 Documents loaded: {data.get('documents', 'Unknown')}")
                    print(f"🤖 AI Model: {data.get('model', 'Gemini 2.0 Flash')}")
                else:
                    print(f"\n⚠️  Server responded with status {response.status}")
        except Exception as e:
            print(f"\n❌ Cannot connect to server: {e}")
    
    async def run(self):
        """Main chat loop"""
        self.print_welcome()
        
        # Check server status on startup
        await self.check_status()
        
        while True:
            try:
                # Get user input with prompt
                user_input = input("\n💬 You: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\n👋 Thanks for using TechSolutions AI! Goodbye!")
                    break
                elif user_input.lower() == 'help':
                    self.print_welcome()
                    continue
                elif user_input.lower() == 'examples':
                    self.print_examples()
                    continue
                elif user_input.lower() == 'status':
                    await self.check_status()
                    continue
                elif user_input.lower() == 'clear':
                    self.conversation_id = f"cli_session_{asyncio.get_event_loop().time()}"
                    print("\n🔄 Conversation cleared!")
                    continue
                
                # Send query to AI
                print("\n🤔 Thinking...")
                response_data = await self.send_query(user_input)
                
                # Display response
                formatted_response = self.format_response(response_data)
                print(formatted_response)
                
            except KeyboardInterrupt:
                print("\n\n👋 Interrupted. Thanks for using TechSolutions AI!")
                break
            except EOFError:
                print("\n\n👋 Thanks for using TechSolutions AI! Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {e}")

async def main():
    """Main function"""
    try:
        async with TechSolutionsCLI() as cli:
            await cli.run()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Error starting CLI: {e}")
        print("💡 Make sure the AI server is running: python3 main.py")
        sys.exit(1)

if __name__ == "__main__":
    # Check if server is running before starting
    import requests
    try:
        requests.get("http://localhost:8000", timeout=2)
    except requests.exceptions.RequestException:
        print("❌ AI server not running!")
        print("💡 Start the server first: python3 main.py")
        print("💡 Then run this chat: python3 chat_cli.py")
        sys.exit(1)
    
    asyncio.run(main())