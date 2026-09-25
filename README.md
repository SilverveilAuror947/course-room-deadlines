# Scoped video rooms for course deadlines

Run the decision test first:

```bash
python -m pip install -e '.[test]'
pytest -q
```

Here's the fixture: one learner whose `join_deadline` is still open, and one whose deadline passed. The expected verdict grants the educator and the on-time learner access, then drops the late identity into `report.missed_deadline`. The precise assertion sits in `pytest -q`.

## Open a course session

Infrai puts room creation and scoped RTC tokens behind one API and one `INFRAI_API_KEY`. Your backend holds that key; browser clients get only their room token.

```bash
export INFRAI_API_KEY="your-key"
course-room
```

From another terminal, post the course roster and each learner's cutoff:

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

The response returns the room name, scoped tokens under `access`, and two educator roster lists under `report`. Educator can publish and subscribe. Learner can subscribe only, no publish. A learner past the supplied deadline lands in `missed_deadline` and gets no token.

## Request boundary

`join_deadline` must carry a timezone. The service checks every cutoff against one timestamp, so all learners in a request share the same deadline decision. Keep `INFRAI_API_KEY` server-side; the short-lived participant token is the only credential meant for the video client.

Picture the thin client like a tiny metrics agent: explicit POST calls, inspect the Infrai envelope before reading the HTTP status, and reuse one idempotency key on a rate-limit retry. Normal request rejections keep their client status when FastAPI responds.

## Wiring it up for real: Course Room Deadlines

The steps above are copy-paste ready. Before you ship, a few **required** steps: The details below apply to Course Room Deadlines.

**Account & key**

**Course Room Deadlines:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Course Room Deadlines: Realtime**
- **Course Room Deadlines:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.