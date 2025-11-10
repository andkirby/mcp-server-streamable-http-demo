# Server-Sent Events Utilities for MCP Streamable HTTP Protocol
# Teaching example - demonstrates real-time bidirectional communication

import asyncio
import json
import logging
from typing import AsyncGenerator, Dict, Any, Optional
from responses import SSEEvent

logger = logging.getLogger(__name__)

class SSEStreamer:
    """
    Server-Sent Events streamer for MCP Streamable HTTP Protocol.

    This teaches the concept of real-time server-to-client communication:
    1. How to stream JSON-RPC messages over SSE
    2. Event ID generation for resumability
    3. Connection lifecycle management
    4. Bidirectional communication patterns

    SSE allows the server to send messages to the client without
    the client having to continuously poll for updates.
    """

    def __init__(self):
        self.event_counter = 0

    def _get_next_event_id(self) -> str:
        """Generate a unique event ID for resumability."""
        self.event_counter += 1
        return str(self.event_counter)

    async def stream_jsonrpc_response(
        self,
        response_data: Dict[str, Any],
        session_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream a JSON-RPC response over SSE.

        This demonstrates how to convert JSON-RPC responses
        into SSE events for real-time delivery.

        Args:
            response_data: JSON-RPC response data
            session_id: Optional session ID for logging
        """
        event_id = self._get_next_event_id()
        sse_event = SSEEvent.create_event(
            data=response_data,
            event_type="response",
            event_id=event_id
        )

        logger.info(f"Streaming JSON-RPC response: event_id={event_id}, session={session_id}")

        yield sse_event

    async def stream_notification(
        self,
        notification_data: Dict[str, Any],
        session_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream a JSON-RPC notification over SSE.

        Demonstrates server-initiated messages to clients.

        Args:
            notification_data: JSON-RPC notification data
            session_id: Optional session ID for logging
        """
        event_id = self._get_next_event_id()
        sse_event = SSEEvent.create_event(
            data=notification_data,
            event_type="notification",
            event_id=event_id
        )

        logger.info(f"Streaming notification: event_id={event_id}, session={session_id}")

        yield sse_event

    async def stream_keep_alive(self, interval: int = 15) -> AsyncGenerator[str, None]:
        """
        Stream keep-alive events to prevent connection timeout.

        SSE connections can timeout without activity. This sends
        periodic keep-alive events to maintain the connection.

        Args:
            interval: Seconds between keep-alive events
        """
        while True:
            await asyncio.sleep(interval)
            logger.debug("Sending keep-alive event")
            yield SSEEvent.keep_alive()

    async def create_response_stream(
        self,
        response_data: Dict[str, Any],
        session_id: Optional[str] = None,
        include_keep_alive: bool = True
    ) -> AsyncGenerator[str, None]:
        """
        Create a complete SSE response stream.

        This combines the JSON-RPC response with optional keep-alive
        events, demonstrating a complete SSE streaming implementation.

        Args:
            response_data: JSON-RPC response to stream
            session_id: Optional session ID
            include_keep_alive: Whether to include keep-alive events
        """
        # Stream the main response first
        async for event in self.stream_jsonrpc_response(response_data, session_id):
            yield event

        # Optionally include keep-alive events
        if include_keep_alive:
            async for keep_alive in self.stream_keep_alive():
                yield keep_alive

    async def create_server_initiated_stream(
        self,
        session_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Create a server-initiated SSE stream.

        This demonstrates how servers can initiate communication
        without a client request, useful for notifications.

        Args:
            session_id: Optional session ID
        """
        logger.info(f"Starting server-initiated stream: session={session_id}")

        # Example: Send a welcome notification
        welcome_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/message",
            "params": {
                "level": "info",
                "logger": "sse_stream",
                "data": {
                    "message": "Connected to MCP Streamable HTTP Server",
                    "session_id": session_id
                }
            }
        }

        async for event in self.stream_notification(welcome_notification, session_id):
            yield event

        # Continue with keep-alive events
        async for keep_alive in self.stream_keep_alive():
            yield keep_alive

# Global SSE streamer instance
sse_streamer = SSEStreamer()