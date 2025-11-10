# HTTP Utilities for MCP Streamable HTTP Protocol
# Teaching example - demonstrates content negotiation and validation

from fastapi import Request, HTTPException
from typing import Optional, List
import logging
import re

logger = logging.getLogger(__name__)

class HTTPHeaders:
    """
    HTTP header utilities for MCP Streamable HTTP Protocol.

    This teaches proper HTTP header handling:
    1. Accept header validation for content negotiation
    2. Protocol version header validation
    3. Session header extraction
    4. Origin validation for security
    """

    # Required content types for MCP Streamable HTTP Protocol
    REQUIRED_ACCEPT_TYPES = ["application/json", "text/event-stream"]

    # Supported MCP protocol versions
    SUPPORTED_PROTOCOL_VERSIONS = ["2025-06-18", "2025-03-26"]

    @staticmethod
    def validate_accept_header(accept_header: str) -> bool:
        """
        Validate Accept header includes required content types.

        MCP clients MUST include both application/json and text/event-stream
        in their Accept header.

        Args:
            accept_header: Value of the Accept header

        Returns:
            True if valid, False otherwise
        """
        if not accept_header:
            logger.warning("Missing Accept header")
            return False

        # Parse Accept header and check for required types
        required_types = set(HTTPHeaders.REQUIRED_ACCEPT_TYPES)
        accepted_types = set()

        # Simple parsing - split by comma and extract media types
        for part in accept_header.split(","):
            media_type = part.split(";")[0].strip()
            if media_type:
                accepted_types.add(media_type)

        is_valid = required_types.issubset(accepted_types)

        if not is_valid:
            logger.warning(f"Invalid Accept header: {accept_header}")
        else:
            logger.info(f"Valid Accept header: {accept_header}")

        return is_valid

    @staticmethod
    def validate_protocol_version(protocol_version: str) -> bool:
        """
        Validate MCP protocol version header.

        Args:
            protocol_version: Value of MCP-Protocol-Version header

        Returns:
            True if supported, False otherwise
        """
        if not protocol_version:
            # Missing version header - assume latest for compatibility
            logger.info("Missing MCP-Protocol-Version header, assuming latest")
            return True

        is_supported = protocol_version in HTTPHeaders.SUPPORTED_PROTOCOL_VERSIONS

        if not is_supported:
            logger.warning(f"Unsupported MCP protocol version: {protocol_version}")
        else:
            logger.info(f"Supported MCP protocol version: {protocol_version}")

        return is_supported

    @staticmethod
    def extract_session_id(session_header: Optional[str]) -> Optional[str]:
        """
        Extract session ID from Mcp-Session-Id header.

        Args:
            session_header: Value of Mcp-Session-Id header

        Returns:
            Session ID if present, None otherwise
        """
        if not session_header:
            return None

        # Basic validation - session IDs should be non-empty
        session_id = session_header.strip()
        if not session_id:
            logger.warning("Empty Mcp-Session-Id header")
            return None

        logger.info(f"Session ID extracted: {session_id}")
        return session_id

    @staticmethod
    def validate_origin_header(origin_header: str, allowed_origins: List[str]) -> bool:
        """
        Validate Origin header for DNS rebinding protection.

        For production, always validate Origin headers.
        For local development, allow localhost origins.

        Args:
            origin_header: Value of Origin header
            allowed_origins: List of allowed origins

        Returns:
            True if allowed, False otherwise
        """
        if not origin_header:
            logger.info("No Origin header - allowing request")
            return True

        # Check if origin is in allowed list
        is_allowed = any(origin_header.startswith(allowed) for allowed in allowed_origins)

        if not is_allowed:
            logger.warning(f"Blocked origin: {origin_header}")
        else:
            logger.info(f"Allowed origin: {origin_header}")

        return is_allowed

    @staticmethod
    def extract_headers(request: Request) -> dict:
        """
        Extract and validate all relevant MCP headers from request.

        This method demonstrates the complete header validation process
        for MCP Streamable HTTP Protocol requests.

        Args:
            request: FastAPI Request object

        Returns:
            Dictionary containing extracted and validated headers

        Raises:
            HTTPException: If required headers are invalid
        """
        headers = {}

        # Extract and validate Accept header
        accept_header = request.headers.get("accept", "")
        if not HTTPHeaders.validate_accept_header(accept_header):
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Invalid Accept header",
                    "message": f"Must include: {', '.join(HTTPHeaders.REQUIRED_ACCEPT_TYPES)}",
                    "received": accept_header
                }
            )
        headers["accept"] = accept_header

        # Extract and validate protocol version
        protocol_version = request.headers.get("mcp-protocol-version", "")
        if not HTTPHeaders.validate_protocol_version(protocol_version):
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Unsupported protocol version",
                    "message": f"Supported versions: {', '.join(HTTPHeaders.SUPPORTED_PROTOCOL_VERSIONS)}",
                    "received": protocol_version
                }
            )
        headers["protocol_version"] = protocol_version

        # Extract session ID (optional)
        session_id = HTTPHeaders.extract_session_id(
            request.headers.get("mcp-session-id")
        )
        headers["session_id"] = session_id

        # Validate Origin header (security)
        origin = request.headers.get("origin", "")
        allowed_origins = ["http://localhost", "http://127.0.0.1", "null"]  # Local dev
        if not HTTPHeaders.validate_origin_header(origin, allowed_origins):
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Origin not allowed",
                    "message": "Origin validation failed for security",
                    "received": origin
                }
            )
        headers["origin"] = origin

        logger.info(f"Headers validated: {headers}")
        return headers