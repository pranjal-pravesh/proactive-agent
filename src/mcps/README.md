# MCP (Model Context Protocol) Integration

This directory contains the MCP server integration for the proactive agent. It allows you to connect to various MCP servers like Slack, GitHub, and others to extend the agent's capabilities.

## 🚀 Quick Start

1. **Setup Environment**:
   ```bash
   python setup_mcp.py
   ```
   This will create a `.env` file template if it doesn't exist.

2. **Configure Slack (if using Slack MCP)**:
   - Edit the `.env` file with your Slack bot token and team ID
   - Get these from your Slack app configuration

3. **Test the Integration**:
   ```bash
   python setup_mcp.py
   ```
   This will test the MCP connection and list available tools.

## 🛠️ Usage

### Interactive CLI Mode
```bash
python -m src.mcps.mcp_cli --interactive
```

Commands available in interactive mode:
- `add-slack` - Add Slack MCP server (Docker or NPX)
- `list-servers` - Show all configured servers
- `start <server>` - Start a specific server
- `stop <server>` - Stop a specific server
- `list-tools [server]` - List available tools
- `call-tool <server> <tool>` - Interactively call a tool
- `quit` - Exit

### Command Line Usage
```bash
# Add Slack server
python -m src.mcps.mcp_cli --add-slack

# Start a server
python -m src.mcps.mcp_cli --start slack

# List all tools
python -m src.mcps.mcp_cli --list-tools

# List tools for specific server
python -m src.mcps.mcp_cli --list-tools slack
```

## 📋 Available Tools (Slack MCP)

Once connected to Slack MCP server, you'll have access to these tools:

- **slack_list_channels** - List public channels in workspace
- **slack_post_message** - Send messages to channels
- **slack_reply_to_thread** - Reply to message threads
- **slack_add_reaction** - Add emoji reactions to messages
- **slack_get_channel_history** - Retrieve channel message history
- **slack_get_thread_replies** - Get all replies in a thread
- **slack_get_users** - List workspace users
- **slack_get_user_profile** - Get detailed user profile

## 🐳 Docker vs NPX

The Slack MCP server can run using either:

- **Docker** (default): `mcp/slack` container
- **NPX**: `@modelcontextprotocol/server-slack` package

Use Docker for production, NPX for development/testing.

## 🔧 Configuration

### Environment Variables (.env file)
```bash
# Required for Slack MCP
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_TEAM_ID=T01234567

# Optional
SLACK_CHANNEL_IDS=C01234567,C76543210
```

### Slack App Setup
1. Create a Slack app at https://api.slack.com/apps
2. Add these Bot Token Scopes:
   - `channels:history`
   - `channels:read`
   - `chat:write`
   - `reactions:write`
   - `users:read`
   - `users.profile:read`
3. Install app to workspace
4. Copy Bot User OAuth Token to `.env`

## 🔌 Adding New MCP Servers

To add support for other MCP servers:

1. Extend `MCPManager.add_server()` method
2. Add configuration in `mcp_cli.py`
3. Update environment template in `setup_mcp.py`

Example:
```python
manager.add_server(MCPServer(
    name="github",
    command="npx",
    args=["-y", "@modelcontextprotocol/server-github"],
    env={"GITHUB_TOKEN": os.getenv("GITHUB_TOKEN")},
    transport="stdio"
))
```

## 🧪 Testing

Run the test script to verify everything works:
```bash
python test_mcp.py
```

## 🔍 Troubleshooting

### Common Issues

1. **"SLACK_BOT_TOKEN not configured"**
   - Check your `.env` file has the correct token
   - Ensure token starts with `xoxb-`

2. **"Failed to start server"**
   - Check Docker is running (for Docker mode)
   - Try NPX mode: `python -m src.mcps.mcp_cli --add-slack --use-npx`

3. **"Permission denied" errors**
   - Verify Slack app has required scopes
   - Check app is installed to workspace

4. **"No tools available"**
   - Server may not have started properly
   - Check logs for connection errors

### Debug Mode
Set logging level to DEBUG in your scripts:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📚 Resources

- [MCP Specification](https://modelcontextprotocol.io/)
- [Slack MCP Server](https://playbooks.com/mcp/slack)
- [Docker MCP Servers](https://github.com/modelcontextprotocol/servers) 