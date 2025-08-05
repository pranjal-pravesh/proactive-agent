#!/usr/bin/env python3
"""
Standalone MCP Setup and Test Script
Run this to set up and test MCP servers without affecting the main pipeline
"""
import os
import asyncio
from src.mcps.mcp_cli import MCPCLIInterface

def check_environment():
    """Check if the environment is properly configured"""
    print("🔍 Checking environment configuration...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ No .env file found!")
        print("\n📝 Creating .env template...")
        
        env_template = """# Slack MCP Server Configuration
# Get these values from your Slack app configuration

# Bot User OAuth Token (starts with xoxb-)
SLACK_BOT_TOKEN=xoxb-your-bot-token-here

# Team ID (starts with T)
SLACK_TEAM_ID=T01234567

# Optional: Comma-separated list of channel IDs to limit access
# If not set, all public channels will be accessible
SLACK_CHANNEL_IDS=C01234567,C76543210

# Other MCP server configurations can be added here
# WEATHER_API_KEY=your-weather-api-key
# GITHUB_TOKEN=your-github-token
"""
        
        with open('.env', 'w') as f:
            f.write(env_template)
        
        print("✅ Created .env file template")
        print("📋 Please edit .env file with your actual Slack tokens:")
        print("   1. SLACK_BOT_TOKEN - Your bot token from Slack app")
        print("   2. SLACK_TEAM_ID - Your team/workspace ID")
        print("   3. SLACK_CHANNEL_IDS - (Optional) Specific channel IDs")
        print("\n🔗 For setup instructions, see: https://playbooks.com/mcp/slack")
        return False
    
    # Check if Docker is available
    import subprocess
    try:
        result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Docker is available")
        else:
            print("⚠️  Docker not found - will use NPX instead")
    except FileNotFoundError:
        print("⚠️  Docker not found - will use NPX instead")
    
    # Check if required environment variables are set
    from dotenv import load_dotenv
    load_dotenv()
    
    slack_token = os.getenv('SLACK_BOT_TOKEN')
    slack_team = os.getenv('SLACK_TEAM_ID')
    
    if not slack_token or slack_token == 'xoxb-your-bot-token-here':
        print("❌ SLACK_BOT_TOKEN not configured in .env")
        return False
    
    if not slack_team or slack_team == 'T01234567':
        print("❌ SLACK_TEAM_ID not configured in .env")
        return False
    
    print("✅ Environment configuration looks good!")
    return True

async def quick_test():
    """Quick test of MCP Slack integration"""
    print("\n🧪 Running quick MCP test...")
    
    cli = MCPCLIInterface()
    
    try:
        # Add Slack server
        await cli.add_slack_server(use_docker=True)
        
        # Start server
        success = await cli.start_server("slack")
        
        if success:
            print("✅ Slack MCP server started successfully!")
            
            # List tools
            await cli.list_tools("slack")
            
            print("\n🎉 MCP integration is working!")
            print("💡 You can now use the interactive CLI with: python -m src.mcps.mcp_cli --interactive")
            
        else:
            print("❌ Failed to start Slack MCP server")
            print("💡 Try using NPX instead: --use-npx flag")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    finally:
        await cli.manager.stop_all_servers()

def main():
    """Main setup function"""
    print("🚀 MCP Setup and Test Tool")
    print("=" * 40)
    
    # Check environment
    if not check_environment():
        print("\n❌ Environment not ready. Please configure .env file and try again.")
        return
    
    print("\n🔧 Environment ready! Running test...")
    
    # Run test
    try:
        asyncio.run(quick_test())
    except KeyboardInterrupt:
        print("\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
    
    print("\n📚 Next steps:")
    print("1. If test passed, you can use: python -m src.mcps.mcp_cli --interactive")
    print("2. To list all tools: python -m src.mcps.mcp_cli --list-tools")
    print("3. To start a server: python -m src.mcps.mcp_cli --start slack")

if __name__ == "__main__":
    main() 