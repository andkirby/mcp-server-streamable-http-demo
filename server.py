# MCP Streamable HTTP Protocol Server
# Teaching implementation of the complete MCP Streamable HTTP Protocol (2025-06-18)

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse, Response
import asyncio
import json
from typing import Dict, Any, Optional
import logging

# Import our modular components
from sessions import session_manager, Session
from responses import MCPResponse, MCPStatusCodes
from http_utils import HTTPHeaders
from sse_utils import sse_streamer

app = FastAPI(
    title="MCP Streamable HTTP Protocol Server",
    description="Teaching implementation of MCP Streamable HTTP Protocol (2025-06-18)",
    version="1.0.0"
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Server state and configuration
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

class MCPHandler:
    """
    Core MCP protocol handler.

    This class demonstrates the complete JSON-RPC protocol handling
    for MCP, including initialization, tool calls, and logging.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    async def handle_request(
        self,
        request_data: Dict[str, Any],
        session: Optional[Session] = None
    ) -> Dict[str, Any]:
        """
        Handle JSON-RPC request.

        Args:
            request_data: JSON-RPC request data
            session: Optional session object

        Returns:
            JSON-RPC response data
        """
        method = request_data.get("method")
        params = request_data.get("params", {})
        request_id = request_data.get("id")

        self.logger.info(f"Handling request: {method}, session: {session.id if session else 'none'}")

        # Handle different JSON-RPC methods
        if method == "initialize":
            return await self._handle_initialize(request_id, params, session)

        elif method == "notifications/initialized":
            return await self._handle_initialized(params, session)

        elif method == "tools/list":
            return await self._handle_tools_list(request_id, params, session)

        elif method == "tools/call":
            return await self._handle_tools_call(request_id, params, session)

        elif method == "logging/setLevel":
            return await self._handle_logging_set_level(request_id, params, session)

        elif method == "notifications/tools/list_changed":
            return await self._handle_tools_list_changed(params, session)

        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            }

    async def _handle_initialize(
        self,
        request_id: str,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle initialize request."""
        client_info = params.get("clientInfo", {})
        client_capabilities = params.get("capabilities", {})
        requested_protocol_version = params.get("protocolVersion")

        self.logger.info(f"Initialize request from {client_info.get('name', 'Unknown')}")

        # Protocol version negotiation
        supported_versions = HTTPHeaders.SUPPORTED_PROTOCOL_VERSIONS
        if requested_protocol_version and requested_protocol_version not in supported_versions:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": "Unsupported protocol version",
                    "data": {
                        "supported": supported_versions,
                        "requested": requested_protocol_version
                    }
                }
            }

        protocol_version = requested_protocol_version or supported_versions[0]

        # Create or update session
        if not session:
            session = session_manager.create_session()

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {
                    "tools": {"listChanged": True},
                    "logging": {}
                },
                "serverInfo": {
                    "name": "MCP Streamable HTTP Server",
                    "version": "1.0.0"
                },
                "instructions": "Teaching implementation of MCP Streamable HTTP Protocol"
            }
        }

    async def _handle_initialized(
        self,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle initialized notification."""
        if session:
            session_manager.initialize_session(session.id)
            self.logger.info(f"Session {session.id} initialized")
        return {}

    async def _handle_tools_list(
        self,
        request_id: str,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle tools/list request."""
        cursor = params.get("cursor")
        if cursor:
            self.logger.info(f"Tools list with cursor: {cursor}")

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": TOOLS,
                "nextCursor": None
            }
        }

    async def _handle_tools_call(
        self,
        request_id: str,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle tools/call request."""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if tool_name == "hello":
            name = arguments.get("name", "World")

            # Validate input
            if not isinstance(name, str) or not name.strip():
                return {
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
                }

            return {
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
            }
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": f"Unknown tool: {tool_name}"
                }
            }

    async def _handle_logging_set_level(
        self,
        request_id: str,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle logging/setLevel request."""
        level = params.get("level", "info")
        valid_levels = ["debug", "info", "notice", "warning", "error", "critical", "alert", "emergency"]

        if level not in valid_levels:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": f"Invalid log level: {level}. Valid levels: {', '.join(valid_levels)}"
                }
            }

        self.logger.info(f"Log level set to: {level}")
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}

    async def _handle_tools_list_changed(
        self,
        params: Dict[str, Any],
        session: Optional[Session]
    ) -> Dict[str, Any]:
        """Handle tools/list_changed notification."""
        self.logger.info("Received tools/list_changed notification")
        return {}

# Global handler instance
mcp_handler = MCPHandler()

@app.post("/mcp")
async def handle_post(request: Request):
    """
    Handle POST requests to MCP endpoint.

    This demonstrates the complete POST handling for MCP Streamable HTTP Protocol:
    1. Header validation
    2. Session management
    3. JSON-RPC processing
    4. Proper HTTP status codes
    """
    try:
        # Validate headers first
        headers = HTTPHeaders.extract_headers(request)
        session_id = headers.get("session_id")
        session = session_manager.get_session(session_id) if session_id else None

        # Parse JSON-RPC request
        request_data = await request.json()
        method = request_data.get("method")
        request_id = request_data.get("id")

        logger.info(f"POST request: {method}, session: {session_id}")

        # Check if this is a notification (no id)
        is_notification = request_id is None

        # Process the request
        response_data = await mcp_handler.handle_request(request_data, session)

        # Handle response based on request type
        if is_notification or method in ["notifications/initialized", "notifications/tools/list_changed"]:
            # Notifications get 202 Accepted
            return MCPResponse.accepted_response(session_id)
        else:
            # Regular requests get JSON response
            return MCPResponse.json_response(response_data, session_id=session_id)

    except HTTPException:
        # Re-raise HTTP exceptions (header validation failures)
        raise
    except Exception as e:
        logger.error(f"Error handling POST request: {e}")
        return MCPResponse.error_response(
            {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32603,
                    "message": "Internal server error"
                }
            },
            session_id=headers.get("session_id") if 'headers' in locals() else None
        )

@app.get("/mcp")
async def handle_get(request: Request):
    """
    Handle GET requests to MCP endpoint.

    This demonstrates SSE streaming for server-initiated communication:
    1. Validate Accept header for text/event-stream
    2. Session validation
    3. SSE stream creation
    """
    try:
        # Validate headers for SSE
        accept_header = request.headers.get("accept", "")
        if "text/event-stream" not in accept_header:
            raise HTTPException(
                status_code=405,
                detail="GET requests require Accept: text/event-stream header"
            )

        # For GET requests, we only need basic validation, not full header validation
        session_id = HTTPHeaders.extract_session_id(
            request.headers.get("mcp-session-id")
        )
        protocol_version = request.headers.get("mcp-protocol-version", "")

        if not HTTPHeaders.validate_protocol_version(protocol_version):
            raise HTTPException(
                status_code=400,
                detail="Unsupported protocol version"
            )

        logger.info(f"GET request for SSE stream: session={session_id}")

        # Create SSE stream
        if session_id and session:
            # Server-initiated stream for existing session
            return MCPResponse.sse_response(
                sse_streamer.create_server_initiated_stream(session_id),
                session_id
            )
        else:
            # Create new session for SSE stream
            new_session = session_manager.create_session()
            return MCPResponse.sse_response(
                sse_streamer.create_server_initiated_stream(new_session.id),
                new_session.id
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error handling GET request: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.delete("/mcp")
async def handle_delete(request: Request):
    """
    Handle DELETE requests to MCP endpoint.

    This demonstrates session termination:
    1. Session validation
    2. Session cleanup
    3. Proper HTTP status codes
    """
    try:
        # For DELETE requests, we only need basic validation
        session_id = HTTPHeaders.extract_session_id(
            request.headers.get("mcp-session-id")
        )
        protocol_version = request.headers.get("mcp-protocol-version", "")

        if not HTTPHeaders.validate_protocol_version(protocol_version):
            raise HTTPException(
                status_code=400,
                detail="Unsupported protocol version"
            )

        if not session_id:
            raise HTTPException(
                status_code=400,
                detail="DELETE requests require Mcp-Session-Id header"
            )

        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=404,
                detail="Session not found"
            )

        # Clean up the session
        session_manager.cleanup_session(session_id)
        logger.info(f"Session terminated: {session_id}")

        return Response(status_code=200)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error handling DELETE request: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "protocol": "mcp-streamable-http"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="info")