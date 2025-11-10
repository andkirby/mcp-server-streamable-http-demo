# HTTP Response Utilities for MCP Streamable HTTP Protocol
# Teaching example - demonstrates proper HTTP semantics

from fastapi import Response
from fastapi.responses import JSONResponse, StreamingResponse
from typing import Dict, Any, Optional, Union
import json
import logging

logger = logging.getLogger(__name__)

class MCPStatusCodes:
    """
    HTTP status codes for MCP Streamable HTTP Protocol.

    This demonstrates the proper use of HTTP status codes in MCP:
    - 200: Successful JSON-RPC response
    - 202: Accepted (for notifications/responses that don't need immediate response)
    - 400: Bad Request (validation errors, invalid protocol version)
    - 404: Not Found (missing sessions)
    - 405: Method Not Allowed (unsupported HTTP methods)
    """

    OK = 200
    ACCEPTED = 202
    BAD_REQUEST = 400
    NOT_FOUND = 404
    METHOD_NOT_ALLOWED = 405

class MCPResponse:
    """
    Utility class for creating proper MCP HTTP responses.

    This teaches the correct HTTP response patterns for MCP:
    1. When to use different status codes
    2. How to handle content types
    3. Proper session header handling
    """

    @staticmethod
    def json_response(
        data: Dict[str, Any],
        status_code: int = MCPStatusCodes.OK,
        session_id: Optional[str] = None
    ) -> JSONResponse:
        """
        Create a JSON response with proper headers.

        Args:
            data: JSON-RPC response data
            status_code: HTTP status code
            session_id: Optional session ID for Mcp-Session-Id header
        """
        headers = {"Content-Type": "application/json"}

        if session_id:
            headers["Mcp-Session-Id"] = session_id

        logger.info(f"JSON response: status={status_code}, session={session_id}")

        return JSONResponse(
            content=data,
            status_code=status_code,
            headers=headers
        )

    @staticmethod
    def accepted_response(session_id: Optional[str] = None) -> Response:
        """
        Create a 202 Accepted response for notifications.

        Used for JSON-RPC notifications and responses that don't need
        an immediate response body.
        """
        headers = {}
        if session_id:
            headers["Mcp-Session-Id"] = session_id

        logger.info(f"Accepted response: session={session_id}")
        return Response(
            content=None,
            status_code=MCPStatusCodes.ACCEPTED,
            headers=headers
        )

    @staticmethod
    def error_response(
        error_data: Dict[str, Any],
        status_code: int = MCPStatusCodes.BAD_REQUEST,
        session_id: Optional[str] = None
    ) -> JSONResponse:
        """
        Create an error response.

        Args:
            error_data: Error details (JSON-RPC error format)
            status_code: HTTP status code
            session_id: Optional session ID
        """
        headers = {"Content-Type": "application/json"}

        if session_id:
            headers["Mcp-Session-Id"] = session_id

        logger.warning(f"Error response: status={status_code}, error={error_data}")

        return JSONResponse(
            content=error_data,
            status_code=status_code,
            headers=headers
        )

    @staticmethod
    def sse_response(
        event_generator,
        session_id: Optional[str] = None
    ) -> StreamingResponse:
        """
        Create a Server-Sent Events response.

        Args:
            event_generator: Generator yielding SSE events
            session_id: Optional session ID
        """
        headers = {
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }

        if session_id:
            headers["Mcp-Session-Id"] = session_id

        logger.info(f"SSE response started: session={session_id}")

        return StreamingResponse(
            content=event_generator,
            status_code=MCPStatusCodes.OK,
            headers=headers,
            media_type="text/event-stream"
        )

class SSEEvent:
    """
    Utility class for creating SSE events.

    Server-Sent Events format:
    event: event-type
    id: event-id
    data: json-data

    This demonstrates how to properly format JSON-RPC messages
    as SSE events for the MCP Streamable HTTP Protocol.
    """

    @staticmethod
    def create_event(
        data: Dict[str, Any],
        event_type: str = "message",
        event_id: Optional[str] = None
    ) -> str:
        """
        Create a properly formatted SSE event.

        Args:
            data: JSON-RPC message data
            event_type: SSE event type
            event_id: Optional event ID for resumability
        """
        lines = []

        if event_type:
            lines.append(f"event: {event_type}")

        if event_id:
            lines.append(f"id: {event_id}")

        # JSON-RPC data must be stringified for SSE
        json_data = json.dumps(data)
        lines.append(f"data: {json_data}")
        lines.append("")  # Empty line to end the event

        return "\n".join(lines)

    @staticmethod
    def keep_alive() -> str:
        """
        Create a keep-alive event for SSE connections.

        This prevents connections from timing out.
        """
        return ": keep-alive\n\n"