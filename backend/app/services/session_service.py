from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4

import numpy as np

from app.config import settings
from app.models.session import SegmentationSession


class SessionCapacityError(Exception):
    pass


class SessionService:

    def __init__(self):
        self._sessions: dict[str, SegmentationSession] = {}
        self._lock = Lock()

    def _cleanup_expired_locked(self) -> None:

        now = datetime.now(timezone.utc)

        expired_ids = []

        for session_id, session in self._sessions.items():

            elapsed = (
                now - session.updated_at
            ).total_seconds()

            if elapsed > settings.SESSION_TTL:
                if not session.lock.locked():
                    expired_ids.append(session_id)

        for session_id in expired_ids:
            del self._sessions[session_id]

    def create(
        self,
        filename: str,
        image: np.ndarray,
        image_format: str,
        file_size: int
    ) -> SegmentationSession:

        with self._lock:

            self._cleanup_expired_locked()

            if len(self._sessions) >= settings.MAX_SESSIONS:
                raise SessionCapacityError(
                    "当前分割任务数量已达到上限"
                )

            session = SegmentationSession(
                session_id=str(uuid4()),
                filename=filename,
                image=image,
                image_format=image_format,
                file_size=file_size
            )

            self._sessions[session.session_id] = session

            return session

    def get(
        self,
        session_id: str
    ) -> SegmentationSession | None:

        with self._lock:

            self._cleanup_expired_locked()

            session = self._sessions.get(session_id)

            if session is not None:
                session.touch()

            return session

    def delete(self, session_id: str) -> bool:

        with self._lock:

            session = self._sessions.get(session_id)

            if session is None:
                return False

            if session.lock.locked():
                raise RuntimeError("当前任务正在处理中")

            del self._sessions[session_id]

            return True

    def count(self) -> int:

        with self._lock:

            self._cleanup_expired_locked()

            return len(self._sessions)


session_service = SessionService()
