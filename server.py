# Requires: Python 3.8+, FastAPI, uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
import asyncio
import json
from typing import Dict, Any
import logging

app = FastAPI()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Server state
server_initialized = False
current_log_level = "info"

# Supported protocol versions (current: 2025-03-26)
SUPPORTED_PROTOCOL_VERSIONS = ["2025-03-26"]

# Example tool: say hello
async def hello_world(name: str):
    for part in [f"Hello, {name}!", "(streamed in two parts)"]:
        yield f"data: {json.dumps({'result': part})}\n\n"
        await asyncio.sleep(1)

# Tools list
TOOLS = [
    {
        "name": "hello",
        "description": "Say hello to someone",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name to greet"
                }
            },
            "required": ["name"]
        }
    }
]

def check_server_initialized(method: str) -> bool:
    """Check if the server is initialized for the given method."""
    # Some methods are allowed before initialization
    pre_init_methods = ["initialize", "notifications/initialized", "ping"]
    return method in pre_init_methods or server_initialized

@app.post("/mcp")
async def mcp_handler(request: Request):
    data = await request.json()
    request_id = data.get("id")
    method = data.get("method")
    params = data.get("params", {})

    # Check if server is initialized (except for init methods)
    if not check_server_initialized(method):
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32000,
                "message": "Server not initialized. Please send initialize request first."
            }
        })

    # Handle JSON-RPC 2.0 requests
    if method == "initialize":
        # Extract client information
        client_info = params.get("clientInfo", {})
        client_capabilities = params.get("capabilities", {})
        requested_protocol_version = params.get("protocolVersion")

        logger.info(f"Initialize request from {client_info.get('name', 'Unknown')} v{client_info.get('version', 'Unknown')}")

        # Protocol version negotiation
        if requested_protocol_version not in SUPPORTED_PROTOCOL_VERSIONS:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": "Unsupported protocol version",
                    "data": {
                        "supported": SUPPORTED_PROTOCOL_VERSIONS,
                        "requested": requested_protocol_version
                    }
                }
            })

        # Use the latest supported version (or requested if supported)
        protocol_version = requested_protocol_version if requested_protocol_version in SUPPORTED_PROTOCOL_VERSIONS else SUPPORTED_PROTOCOL_VERSIONS[0]

        return JSONResponse({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {
                    "tools": {
                        "listChanged": True
                    },
                    "logging": {}
                },
                "serverInfo": {
                    "name": "MCP HTTP Server",
                    "version": "1.0.0"
                },
                "instructions": "A simple MCP HTTP server example with tools and logging support"
            }
        })

    elif method == "notifications/initialized":
        # Handle initialized notification
        global server_initialized
        server_initialized = True
        logger.info("Server initialized - ready for normal operations")

        # For notifications, no response is required
        return JSONResponse({"jsonrpc": "2.0", "result": {}})

    elif method == "notifications/tools/list_changed":
        # Handle tools list changed notification
        # This is a notification from client, but our server doesn't send these yet
        logger.info("Received tools/list_changed notification")
        return JSONResponse({"jsonrpc": "2.0", "result": {}})

    elif method == "tools/list":
        # Support pagination with cursor
        cursor = params.get("cursor")

        # For this simple example, we'll ignore pagination but accept the parameter
        # In a real implementation, you would use cursor to paginate through tools
        if cursor is not None:
            logger.info(f"Tools list request with cursor: {cursor}")

        return JSONResponse({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": TOOLS,
                "nextCursor": None  # No more tools in this simple example
            }
        })

    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if tool_name == "hello":
            name = arguments.get("name", "World")

            # Validate input
            if not isinstance(name, str) or not name.strip():
                return JSONResponse({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": "Error: 'name' parameter must be a non-empty string"
                            }
                        ],
                        "isError": True
                    }
                })

            # Tool execution successful
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Hello, {name}!"
                        }
                    ],
                    "isError": False
                }
            })
        else:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": f"Unknown tool: {tool_name}"
                }
            })

    elif method == "logging/setLevel":
        # Handle logging level setting
        level = params.get("level", "info")

        # Validate log level against RFC 5424
        valid_levels = ["debug", "info", "notice", "warning", "error", "critical", "alert", "emergency"]
        if level not in valid_levels:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": f"Invalid log level: {level}. Valid levels: {', '.join(valid_levels)}"
                }
            })

        current_log_level = level
        logger.info(f"Log level set to: {level}")

        return JSONResponse({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {}
        })

    else:
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}"
            }
        })

@app.get("/health")
async def health_check():
    return JSONResponse({"status": "healthy"})

# Run: uvicorn server:app --port 8000
