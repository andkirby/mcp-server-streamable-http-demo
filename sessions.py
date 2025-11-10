# Session Management for MCP Streamable HTTP Protocol
# Teaching example - simple in-memory session storage

import uuid
import time
import logging
from typing import Dict, Optional
from dataclasses import dataclass

@dataclass
class Session:
    """MCP Session data structure for teaching purposes"""
    id: str
    created_at: float
    last_activity: float
    initialized: bool = False

    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = time.time()

    def is_expired(self, timeout_minutes: int = 30) -> bool:
        """Check if session is expired"""
        return (time.time() - self.last_activity) > (timeout_minutes * 60)

class SessionManager:
    """
    Simple session manager for MCP Streamable HTTP Protocol.

    This is a teaching implementation that shows:
    1. Why sessions are needed in stateless HTTP
    2. How to generate and manage session IDs
    3. Session lifecycle and cleanup concepts

    For production, use Redis or database storage.
    """

    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self.logger = logging.getLogger(__name__)

    def create_session(self) -> Session:
        """
        Create a new session with a unique ID.

        For teaching purposes, we use simple UUIDs.
        In production, use cryptographically secure session IDs.
        """
        session_id = str(uuid.uuid4())
        session = Session(
            id=session_id,
            created_at=time.time(),
            last_activity=time.time()
        )

        self.sessions[session_id] = session
        self.logger.info(f"Created new session: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """
        Retrieve a session by ID.

        Returns None if session doesn't exist or is expired.
        """
        session = self.sessions.get(session_id)

        if session is None:
            return None

        if session.is_expired():
            self.cleanup_session(session_id)
            return None

        session.update_activity()
        return session

    def cleanup_session(self, session_id: str) -> bool:
        """
        Remove a session from storage.

        Returns True if session was removed, False if it didn't exist.
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            self.logger.info(f"Cleaned up session: {session_id}")
            return True
        return False

    def initialize_session(self, session_id: str) -> bool:
        """
        Mark a session as initialized.

        Returns True if session was found and marked as initialized.
        """
        session = self.get_session(session_id)
        if session:
            session.initialized = True
            self.logger.info(f"Session initialized: {session_id}")
            return True
        return False

    def cleanup_expired_sessions(self, timeout_minutes: int = 30):
        """
        Remove all expired sessions.

        This method should be called periodically to clean up memory.
        """
        expired_sessions = [
            session_id for session_id, session in self.sessions.items()
            if session.is_expired(timeout_minutes)
        ]

        for session_id in expired_sessions:
            self.cleanup_session(session_id)

        if expired_sessions:
            self.logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")

# Global session manager instance
session_manager = SessionManager()