from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException

from .infrai_rtc import InfraiError, InfraiRtcClient, InfraiTransportError
from .session_service import CourseRoomService, CourseSessionRequest, CourseSessionResult

app = FastAPI(title="Course room deadlines")


def room_service() -> CourseRoomService:
    return CourseRoomService(InfraiRtcClient.from_env())


@app.post("/course-sessions", response_model=CourseSessionResult)
def create_course_session(
    request: CourseSessionRequest,
    service: CourseRoomService = Depends(room_service),
) -> CourseSessionResult:
    try:
        return service.open_session(request)
    except InfraiError as exc:
        status_code = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except InfraiTransportError as exc:
        raise HTTPException(status_code=502, detail={"message": str(exc)}) from exc


def run() -> None:
    import uvicorn

    uvicorn.run("course_room.main:app", host="127.0.0.1", port=8000)
