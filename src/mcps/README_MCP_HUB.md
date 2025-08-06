# MCP Hub Server

A centralized hub server that provides a unified HTTP API for all MCP (Model Context Protocol) tools. This allows external clients to discover and call tools from multiple MCP servers through a single interface.

## 🚀 Features

- **Unified API**: Single HTTP endpoint for all MCP tools
- **Multi-Protocol Support**: Handles stdio, HTTP, and SSE MCP protocols
- **Tool Discovery**: Automatic discovery of tools from all connected servers
- **Server Management**: Start/stop individual servers or all at once
- **Interactive Documentation**: Auto-generated API docs with Swagger UI
- **CORS Support**: Cross-origin requests enabled for web clients
- **Timeout Handling**: Configurable timeouts for tool execution
- **Error Handling**: Comprehensive error reporting and logging

## 📋 Prerequisites

- Python 3.8+
- Docker (for some MCP servers)
- Node.js/NPM (for NPX-based servers)
- Required API keys in `.env` file

## 🛠️ Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up your `.env` file with required API keys:
```bash
# Slack
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_TEAM_ID=T01234567
SLACK_CHANNEL_IDS=C01234567,C76543210

# Brave Search
BRAVE_API_KEY=your-brave-api-key

# Wolfram Alpha
WOLFRAM_API_KEY=your-wolfram-api-key
```

## 🚀 Quick Start

### Start the Hub Server

```bash
# Basic start
python run_mcp_hub.py

# Start with all servers pre-configured
python run_mcp_hub.py --add-all-servers

# Start in development mode (localhost only)
python run_mcp_hub.py --dev

# Custom host and port
python run_mcp_hub.py --host 127.0.0.1 --port 9000
```

### Using the CLI

```bash
# Start with specific servers
python run_mcp_hub.py --add-slack --add-brave

# Use NPX instead of Docker
python run_mcp_hub.py --add-all-servers --use-npx
```

## 📚 API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔌 API Endpoints

### Server Status
- `GET /` - Get hub server status and statistics

### Server Management
- `GET /servers` - List all MCP servers and their status
- `POST /servers/{name}/start` - Start a specific server
- `POST /servers/{name}/stop` - Stop a specific server
- `POST /servers/start-all` - Start all configured servers
- `POST /servers/stop-all` - Stop all servers

### Tool Discovery
- `GET /tools` - List all available tools from all servers
- `GET /tools/{server_name}` - List tools from a specific server
- `GET /tools/info/{tool_name}` - Get detailed information about a tool

### Tool Execution
- `POST /tools/call` - Call a tool with arguments

## 💻 Client Examples

### Python Client

```python
import asyncio
import aiohttp

async def call_slack_tool():
    async with aiohttp.ClientSession() as session:
        # Call a Slack tool
        payload = {
            "tool_name": "send_message",
            "arguments": {
                "channel": "general",
                "text": "Hello from MCP Hub!"
            }
        }
        
        async with session.post("http://localhost:8000/tools/call", json=payload) as response:
            result = await response.json()
            print(f"Result: {result}")

# Run the example
asyncio.run(call_slack_tool())
```

### Using the Example Client

```bash
# Run the demo
python examples/mcp_hub_client.py --demo

# Interactive mode
python examples/mcp_hub_client.py --interactive
```

### cURL Examples

```bash
# Get server status
curl http://localhost:8000/

# List all tools
curl http://localhost:8000/tools

# Call a tool
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "search",
    "arguments": {"query": "python programming"}
  }'

# Start all servers
curl -X POST http://localhost:8000/servers/start-all
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Slack Configuration
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_TEAM_ID=T01234567
SLACK_CHANNEL_IDS=C01234567,C76543210

# Brave Search Configuration
BRAVE_API_KEY=your-brave-api-key

# Wolfram Alpha Configuration
WOLFRAM_API_KEY=your-wolfram-api-key
```

### Server Configuration

The hub server supports different transport protocols:

- **stdio**: Direct process communication (default for NPX servers)
- **http**: HTTP API endpoints (default for Docker servers)
- **sse**: Server-Sent Events (for real-time communication)

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   External      │    │   MCP Hub       │    │   MCP Servers   │
│   Clients       │◄──►│   Server        │◄──►│   (Slack,       │
│                 │    │   (FastAPI)     │    │    Brave, etc.) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Tool Hub      │
                       │   (Unified      │
                       │    Interface)   │
                       └─────────────────┘
```

## 🔍 Supported MCP Servers

### Slack
- **Description**: Send messages and interact with Slack channels
- **Setup**: Requires Slack bot token and team ID
- **Transport**: stdio (NPX) or HTTP (Docker)

### Brave Search
- **Description**: Web search functionality
- **Setup**: Requires Brave API key
- **Transport**: stdio (NPX) or HTTP (Docker)

### Wolfram Alpha
- **Description**: Computational knowledge engine
- **Setup**: Requires Wolfram Alpha API key
- **Transport**: stdio (NPX) or HTTP (Docker)

## 🚨 Troubleshooting

### Common Issues

1. **Server won't start**
   - Check if required API keys are in `.env` file
   - Verify Docker is running (if using Docker servers)
   - Check if ports are available

2. **Tools not discovered**
   - Ensure servers are started before calling tools
   - Check server logs for connection issues
   - Verify API keys are valid

3. **Tool calls failing**
   - Check tool input schema requirements
   - Verify arguments match expected format
   - Check server-specific error messages

### Debug Mode

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Health Checks

```bash
# Check if hub server is running
curl http://localhost:8000/

# Check server status
curl http://localhost:8000/servers

# Check available tools
curl http://localhost:8000/tools
```

## 🔄 Development

### Adding New MCP Servers

1. Add server configuration to `MCPManager`:
```python
def add_custom_server(self, name: str, command: str, args: List[str], env: Dict[str, str]):
    server = MCPServer(
        name=name,
        command=command,
        args=args,
        env=env,
        transport="stdio"  # or "http"
    )
    self.add_server(server)
```

2. Add API endpoint in `MCPHubServer`:
```python
@self.app.post("/servers/add-custom")
async def add_custom_server():
    try:
        self.mcp_manager.add_custom_server(...)
        return {"message": "Custom server added"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### Testing

```bash
# Test the hub server
python -m pytest tests/test_mcp_hub.py

# Run client demo
python examples/mcp_hub_client.py --demo
```

## 📄 License

This project is part of the proactive-agent system.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📞 Support

For issues and questions:
- Check the troubleshooting section
- Review API documentation at `/docs`
- Check server logs for detailed error messages 