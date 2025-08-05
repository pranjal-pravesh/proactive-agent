"""
MCP Manager for handling Model Context Protocol servers
"""
import asyncio
import json
import logging
import subprocess
import time
from typing import Dict, List, Any, Optional
import httpx
from dataclasses import dataclass
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class MCPServer:
    """Configuration for an MCP server"""
    name: str
    command: str
    args: List[str]
    env: Dict[str, str]
    transport: str = "stdio"  # stdio, sse, or http
    host: Optional[str] = None
    port: Optional[int] = None
    url: Optional[str] = None

class MCPManager:
    """Manages MCP server connections and tool discovery"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.servers: Dict[str, MCPServer] = {}
        self.active_connections: Dict[str, Any] = {}
        self.available_tools: Dict[str, List[Dict]] = {}
        
    def add_server(self, server: MCPServer):
        """Add an MCP server configuration"""
        self.servers[server.name] = server
        self.logger.info(f"Added MCP server: {server.name}")
        
    def add_slack_server(self, name: str = "slack", use_docker: bool = True):
        """Add Slack MCP server with Docker or NPX"""
        # Get environment variables
        slack_bot_token = os.getenv("SLACK_BOT_TOKEN")
        slack_team_id = os.getenv("SLACK_TEAM_ID")
        slack_channel_ids = os.getenv("SLACK_CHANNEL_IDS", "")
        
        if not slack_bot_token or not slack_team_id:
            raise ValueError("SLACK_BOT_TOKEN and SLACK_TEAM_ID must be set in .env file")
        
        env_vars = {
            "SLACK_BOT_TOKEN": slack_bot_token,
            "SLACK_TEAM_ID": slack_team_id
        }
        
        if slack_channel_ids:
            env_vars["SLACK_CHANNEL_IDS"] = slack_channel_ids
        
        if use_docker:
            docker_args = [
                "run", "-i", "--rm",
                "-e", "SLACK_BOT_TOKEN",
                "-e", "SLACK_TEAM_ID"
            ]
            
            # Only add SLACK_CHANNEL_IDS if it's actually set
            if slack_channel_ids:
                docker_args.extend(["-e", "SLACK_CHANNEL_IDS"])
            
            docker_args.append("mcp/slack")
            
            server = MCPServer(
                name=name,
                command="docker",
                args=docker_args,
                env=env_vars,
                transport="stdio"
            )
        else:
            server = MCPServer(
                name=name,
                command="npx",
                args=["-y", "@modelcontextprotocol/server-slack"],
                env=env_vars,
                transport="stdio"
            )
        
        self.add_server(server)
        
    async def start_server(self, server_name: str) -> bool:
        """Start an MCP server"""
        if server_name not in self.servers:
            self.logger.error(f"Server {server_name} not found")
            return False
            
        server = self.servers[server_name]
        
        try:
            if server.transport == "stdio":
                return await self._start_stdio_server(server)
            elif server.transport == "sse":
                return await self._start_sse_server(server)
            else:
                self.logger.error(f"Unsupported transport: {server.transport}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to start server {server_name}: {e}")
            return False
    
    async def _start_stdio_server(self, server: MCPServer) -> bool:
        """Start an MCP server using stdio transport"""
        try:
            # Create environment for subprocess
            env = os.environ.copy()
            env.update(server.env)
            
            # Start the process
            process = await asyncio.create_subprocess_exec(
                server.command,
                *server.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            
            self.active_connections[server.name] = {
                "process": process,
                "transport": "stdio"
            }
            
            # Check if process started properly
            await asyncio.sleep(0.5)  # Give process time to start
            if process.returncode is not None:
                stderr_output = await process.stderr.read()
                self.logger.error(f"Process failed to start: {stderr_output.decode()}")
                return False
            
            # Initialize MCP protocol
            await self._initialize_mcp_connection(server.name)
            
            self.logger.info(f"Started MCP server: {server.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start stdio server {server.name}: {e}")
            return False
    
    async def _start_sse_server(self, server: MCPServer) -> bool:
        """Start an MCP server using SSE transport"""
        try:
            # For SSE, we assume the server is already running
            # We just need to connect to it
            if not server.url:
                server.url = f"http://{server.host or 'localhost'}:{server.port or 8080}/sse"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{server.url}/health")
                if response.status_code == 200:
                    self.active_connections[server.name] = {
                        "url": server.url,
                        "transport": "sse"
                    }
                    
                    await self._initialize_mcp_connection(server.name)
                    self.logger.info(f"Connected to SSE MCP server: {server.name}")
                    return True
                else:
                    self.logger.error(f"SSE server {server.name} health check failed")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Failed to connect to SSE server {server.name}: {e}")
            return False
    
    async def _initialize_mcp_connection(self, server_name: str):
        """Initialize MCP protocol connection and discover tools"""
        try:
            # Send initialize request
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "roots": {"listChanged": True},
                        "sampling": {}
                    },
                    "clientInfo": {
                        "name": "proactive-agent",
                        "version": "1.0.0"
                    }
                }
            }
            
            response = await self._send_request(server_name, init_request)
            
            if response and response.get("result"):
                # Send initialized notification
                initialized_notif = {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized"
                }
                await self._send_notification(server_name, initialized_notif)
                
                # Discover tools
                await self._discover_tools(server_name)
                
        except Exception as e:
            self.logger.error(f"Failed to initialize MCP connection for {server_name}: {e}")
    
    async def _discover_tools(self, server_name: str):
        """Discover available tools from the MCP server"""
        try:
            tools_request = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list"
            }
            
            response = await self._send_request(server_name, tools_request)
            
            if response and response.get("result"):
                tools = response["result"].get("tools", [])
                self.available_tools[server_name] = tools
                self.logger.info(f"Discovered {len(tools)} tools for {server_name}")
                
                # Log tool names
                for tool in tools:
                    self.logger.info(f"  - {tool.get('name', 'Unknown')}: {tool.get('description', 'No description')}")
                    
        except Exception as e:
            self.logger.error(f"Failed to discover tools for {server_name}: {e}")
    
    async def _send_request(self, server_name: str, request: Dict) -> Optional[Dict]:
        """Send a request to an MCP server"""
        connection = self.active_connections.get(server_name)
        if not connection:
            return None
            
        try:
            if connection["transport"] == "stdio":
                return await self._send_stdio_request(connection, request)
            elif connection["transport"] == "sse":
                return await self._send_sse_request(connection, request)
            else:
                self.logger.error(f"Unsupported transport for request")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to send request to {server_name}: {e}")
            return None
    
    async def _send_notification(self, server_name: str, notification: Dict):
        """Send a notification to an MCP server"""
        connection = self.active_connections.get(server_name)
        if not connection:
            return
            
        try:
            if connection["transport"] == "stdio":
                await self._send_stdio_notification(connection, notification)
            elif connection["transport"] == "sse":
                await self._send_sse_notification(connection, notification)
                
        except Exception as e:
            self.logger.error(f"Failed to send notification to {server_name}: {e}")
    
    async def _send_stdio_request(self, connection: Dict, request: Dict) -> Optional[Dict]:
        """Send request via stdio transport"""
        process = connection["process"]
        
        try:
            # Check if process is still alive
            if process.returncode is not None:
                self.logger.error(f"Process has terminated with code {process.returncode}")
                return None
            
            # Send request
            request_data = json.dumps(request) + "\n"
            self.logger.debug(f"Sending request: {request_data.strip()}")
            
            process.stdin.write(request_data.encode())
            await process.stdin.drain()
            
            # Read response with timeout
            try:
                response_line = await asyncio.wait_for(process.stdout.readline(), timeout=10.0)
            except asyncio.TimeoutError:
                self.logger.error("Timeout waiting for response")
                return None
            
            if response_line:
                response_text = response_line.decode().strip()
                self.logger.debug(f"Received response: {response_text}")
                
                try:
                    return json.loads(response_text)
                except json.JSONDecodeError as e:
                    self.logger.error(f"Failed to parse JSON response: {e}")
                    self.logger.error(f"Raw response: {response_text}")
                    return None
            else:
                self.logger.error("No response received")
                return None
                
        except Exception as e:
            self.logger.error(f"Error in stdio communication: {e}")
            return None
    
    async def _send_stdio_notification(self, connection: Dict, notification: Dict):
        """Send notification via stdio transport"""
        process = connection["process"]
        
        # Send notification
        notif_data = json.dumps(notification) + "\n"
        process.stdin.write(notif_data.encode())
        await process.stdin.drain()
    
    async def _send_sse_request(self, connection: Dict, request: Dict) -> Optional[Dict]:
        """Send request via SSE transport"""
        # For SSE, we would typically use HTTP POST to send requests
        # This is a simplified implementation
        url = connection["url"].replace("/sse", "/request")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=request)
            if response.status_code == 200:
                return response.json()
        
        return None
    
    async def _send_sse_notification(self, connection: Dict, notification: Dict):
        """Send notification via SSE transport"""
        # Similar to request but for notifications
        url = connection["url"].replace("/sse", "/notify")
        
        async with httpx.AsyncClient() as client:
            await client.post(url, json=notification)
    
    async def call_tool(self, server_name: str, tool_name: str, arguments: Dict) -> Optional[Dict]:
        """Call a tool on an MCP server"""
        if server_name not in self.active_connections:
            self.logger.error(f"Server {server_name} not connected")
            return None
        
        # Check if tool exists
        server_tools = self.available_tools.get(server_name, [])
        tool_exists = any(tool.get("name") == tool_name for tool in server_tools)
        
        if not tool_exists:
            self.logger.error(f"Tool {tool_name} not found on server {server_name}")
            return None
        
        # Prepare tool call request
        call_request = {
            "jsonrpc": "2.0",
            "id": int(time.time()),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        
        return await self._send_request(server_name, call_request)
    
    def get_all_tools(self) -> Dict[str, List[Dict]]:
        """Get all available tools from all servers"""
        return self.available_tools.copy()
    
    def get_server_tools(self, server_name: str) -> List[Dict]:
        """Get tools for a specific server"""
        return self.available_tools.get(server_name, [])
    
    async def stop_server(self, server_name: str):
        """Stop an MCP server"""
        connection = self.active_connections.get(server_name)
        if not connection:
            return
        
        try:
            if connection["transport"] == "stdio":
                process = connection["process"]
                process.terminate()
                await process.wait()
            
            del self.active_connections[server_name]
            if server_name in self.available_tools:
                del self.available_tools[server_name]
                
            self.logger.info(f"Stopped MCP server: {server_name}")
            
        except Exception as e:
            self.logger.error(f"Failed to stop server {server_name}: {e}")
    
    async def stop_all_servers(self):
        """Stop all MCP servers"""
        server_names = list(self.active_connections.keys())
        for server_name in server_names:
            await self.stop_server(server_name) 