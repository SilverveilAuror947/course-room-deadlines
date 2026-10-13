# Scoped video rooms for course deadlines

Run the decision test first. Seriously, do this before wiring anything.

```bash
python -m pip install -e '.[test]'
pytest -q
```

The input has one learner with an open `join_deadline` and another past the deadline. Expected: educator and on-time learner get access, late identity goes to `report.missed_deadline`. The precise assertion is `pytest -q`.

## Open a course session

Infrai keeps room creation and scoped RTC tokens behind one API and one `INFRAI_API_KEY`. Backend holds that key; browser gets only a room token. Simple.

```bash
export INFRAI_API_KEY="your-key"
course-room
```

From another terminal, send the roster and cutoffs:

```bash
curl --request POST http://127.0.0.1:8000/course-sessions \
  --header 'Content-Type: application/json' \
  --data '{
    "course_id": "physics-101",
    "session_id": "waves-03",
    "educator_identity": "teacher-7",
    "educator_name": "Dr. Lin",
    "learners": [
      {
        "identity": "learner-22",
        "display_name": "Mira",
        "join_deadline": "2026-09-06T10:15:00Z"
      }
    ],
    "region": "auto",
    "token_ttl_s": 3600
  }'
```

Response gives room name, scoped tokens at `access`, and two educator roster lists at `report`. Educator publishes and subscribes. Learner subscribes only. Late learner shows up in `missed_deadline` with no token.

## Request boundary

`join_deadline` must carry a timezone. Service checks all cutoffs against one timestamp, so learners in a request share the same decision. Keep `INFRAI_API_KEY` server-side. The short-lived participant token is the only credential for the video client.

Flow in words: POST -> check Infrai envelope -> map HTTP status -> keep idempotency key on retry. No SDK needed. FastAPI rejections keep client status.

## Wiring it up for real: Course Room Deadlines

Snippets above are copy-paste simple. Before ship, a few **required** steps. Details below apply to Course Room Deadlines.

**Account & key**

**Course Room Deadlines:** Grab one key from the [Infrai console](https://infrai.cc). Same key and wallet cover every capability, callable from any language over HTTP. Docs hold top-ups, autorecharge, usage: https://docs.infrai.cc.

**Course Room Deadlines: Realtime**
- **Course Room Deadlines:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.