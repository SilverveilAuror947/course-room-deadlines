from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from pydantic import BaseModel, Field, model_validator


class RoomClient(Protocol):
    def create_room(self, **kwargs: object) -> dict[str, object]:
        pass

    def issue_token(self, **kwargs: object) -> dict[str, object]:
        pass


class Learner(BaseModel):
    identity: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    join_deadline: datetime

    @model_validator(mode="after")
    def require_timezone(self) -> "Learner":
        if self.join_deadline.tzinfo is None:
            raise ValueError("join_deadline must include a timezone")
        return self


class CourseSessionRequest(BaseModel):
    course_id: str = Field(min_length=1)
    session_id: str = Field(min_length=1)
    educator_identity: str = Field(min_length=1)
    educator_name: str = Field(min_length=1)
    learners: list[Learner] = Field(min_length=1)
    region: str = "auto"
    token_ttl_s: int = Field(default=3600, ge=60, le=86400)


class ParticipantAccess(BaseModel):
    identity: str
    role: str
    token: str


class EducatorReport(BaseModel):
    eligible_learners: list[str]
    missed_deadline: list[str]


class CourseSessionResult(BaseModel):
    course_id: str
    session_id: str
    room: str
    access: list[ParticipantAccess]
    report: EducatorReport


class CourseRoomService:
    def __init__(self, client: RoomClient) -> None:
        self._client = client

    def open_session(
        self,
        request: CourseSessionRequest,
        *,
        now: datetime | None = None,
    ) -> CourseSessionResult:
        observed_at = now or datetime.now(timezone.utc)
        if observed_at.tzinfo is None:
            raise ValueError("now must include a timezone")

        room_name = f"course-{request.course_id}-{request.session_id}"
        room_data = self._client.create_room(
            channel=room_name,
            vendor=request.region,
        )
        room = str(room_data.get("channel", room_name))

        educator_data = self._client.issue_token(
            client_id=request.educator_identity,
            channels=[room],
            capabilities=["publish", "subscribe"],
            ttl_seconds=request.token_ttl_s,
        )
        access = [
            ParticipantAccess(
                identity=request.educator_identity,
                role="educator",
                token=str(educator_data["token"]),
            )
        ]
        eligible: list[str] = []
        missed: list[str] = []

        for learner in request.learners:
            if learner.join_deadline < observed_at:
                missed.append(learner.identity)
                continue
            token_data = self._client.issue_token(
                client_id=learner.identity,
                channels=[room],
                capabilities=["subscribe"],
                ttl_seconds=request.token_ttl_s,
            )
            eligible.append(learner.identity)
            access.append(
                ParticipantAccess(
                    identity=learner.identity,
                    role="learner",
                    token=str(token_data["token"]),
                )
            )

        return CourseSessionResult(
            course_id=request.course_id,
            session_id=request.session_id,
            room=room,
            access=access,
            report=EducatorReport(
                eligible_learners=eligible,
                missed_deadline=missed,
            ),
        )
