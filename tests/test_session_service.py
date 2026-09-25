from datetime import datetime, timezone

from course_room.session_service import CourseRoomService, CourseSessionRequest


class RecordingRoomClient:
    def __init__(self) -> None:
        self.room_requests: list[dict[str, object]] = []
        self.token_requests: list[dict[str, object]] = []

    def create_room(self, **kwargs: object) -> dict[str, object]:
        self.room_requests.append(kwargs)
        return {"channel": kwargs["channel"]}

    def issue_token(self, **kwargs: object) -> dict[str, object]:
        self.token_requests.append(kwargs)
        return {"token": f"token-for-{kwargs['client_id']}"}


def test_deadline_controls_learner_access_and_educator_report() -> None:
    client = RecordingRoomClient()
    service = CourseRoomService(client)
    request = CourseSessionRequest.model_validate(
        {
            "course_id": "physics-101",
            "session_id": "waves-03",
            "educator_identity": "teacher-7",
            "educator_name": "Dr. Lin",
            "learners": [
                {
                    "identity": "learner-on-time",
                    "display_name": "Mira",
                    "join_deadline": "2026-09-06T10:15:00+00:00",
                },
                {
                    "identity": "learner-late",
                    "display_name": "Noah",
                    "join_deadline": "2026-09-06T09:55:00+00:00",
                },
            ],
        }
    )

    result = service.open_session(
        request,
        now=datetime(2026, 9, 6, 10, 0, tzinfo=timezone.utc),
    )

    assert result.report.eligible_learners == ["learner-on-time"]
    assert result.report.missed_deadline == ["learner-late"]
    assert [item.identity for item in result.access] == ["teacher-7", "learner-on-time"]
    assert client.room_requests == [
        {"channel": "course-physics-101-waves-03", "vendor": "auto"}
    ]
    assert client.token_requests[0]["capabilities"] == ["publish", "subscribe"]
    assert client.token_requests[1]["capabilities"] == ["subscribe"]
