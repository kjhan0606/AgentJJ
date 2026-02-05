"""Session management service."""

import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from ..config import Config
from ..models.messages import Session, Message, ExecutionLog


class SessionService:
    """Service for managing sessions."""

    def __init__(self, config: Config):
        """Initialize the session service."""
        self.config = config
        self.sessions_dir = config.sessions_dir
        self.logs_dir = config.logs_dir

    def create_session(self, name: Optional[str] = None) -> Session:
        """Create a new session."""
        session_id = str(uuid.uuid4())[:8]
        if name is None:
            name = f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        return Session(
            id=session_id,
            name=name,
            gemini_model=self.config.gemini_model,
            working_directory=self.config.working_directory,
        )

    def save_session(self, session: Session) -> Path:
        """Save a session to file."""
        path = self.sessions_dir / f"{session.id}.json"
        session.save(path)
        return path

    def load_session(self, session_id: str) -> Optional[Session]:
        """Load a session by ID."""
        path = self.sessions_dir / f"{session_id}.json"
        if path.exists():
            return Session.load(path)
        return None

    def list_sessions(self) -> List[Session]:
        """List all saved sessions."""
        sessions = []
        for path in self.sessions_dir.glob("*.json"):
            try:
                session = Session.load(path)
                sessions.append(session)
            except Exception:
                continue
        # Sort by updated_at descending
        sessions.sort(key=lambda s: s.updated_at, reverse=True)
        return sessions

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        path = self.sessions_dir / f"{session_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def save_execution_log(self, log: ExecutionLog, session_id: str) -> Path:
        """Save an execution log to file."""
        timestamp = log.timestamp.strftime("%Y%m%d_%H%M%S")
        filename = f"{session_id}_{timestamp}.log"
        path = self.logs_dir / filename

        with open(path, "w", encoding="utf-8") as f:
            f.write(f"Session: {session_id}\n")
            f.write(f"Timestamp: {log.timestamp.isoformat()}\n")
            f.write(f"Working Directory: {log.working_directory}\n")
            f.write(f"Success: {log.success}\n")
            f.write(f"\n{'='*50}\n")
            f.write(f"INSTRUCTION:\n{'='*50}\n")
            f.write(f"{log.instruction}\n")
            f.write(f"\n{'='*50}\n")
            f.write(f"OUTPUT:\n{'='*50}\n")
            f.write(f"{log.output}\n")

        return path

    def export_session_log(self, session: Session) -> Path:
        """Export entire session as a log file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"session_{session.id}_{timestamp}.log"
        path = self.logs_dir / filename

        with open(path, "w", encoding="utf-8") as f:
            f.write(f"Session Export: {session.name}\n")
            f.write(f"Session ID: {session.id}\n")
            f.write(f"Created: {session.created_at.isoformat()}\n")
            f.write(f"Model: {session.gemini_model}\n")
            f.write(f"Working Directory: {session.working_directory}\n")
            f.write(f"\n{'='*60}\n")
            f.write(f"CONVERSATION HISTORY\n{'='*60}\n\n")

            for msg in session.messages:
                role_label = msg.role.value.upper()
                f.write(f"[{msg.timestamp.strftime('%H:%M:%S')}] {role_label}:\n")
                f.write(f"{msg.content}\n\n")

            if session.execution_logs:
                f.write(f"\n{'='*60}\n")
                f.write(f"EXECUTION LOGS\n{'='*60}\n\n")

                for i, log in enumerate(session.execution_logs, 1):
                    f.write(f"--- Execution {i} ---\n")
                    f.write(f"Time: {log.timestamp.isoformat()}\n")
                    f.write(f"Success: {log.success}\n")
                    f.write(f"Instruction: {log.instruction[:100]}...\n")
                    f.write(f"Output length: {len(log.output)} chars\n\n")

        return path
