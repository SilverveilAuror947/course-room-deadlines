# Scoped video rooms for course deadlines

Run the decision test first:

```bash
python -m pip install -e '.[test]'
pytest -q
```

The input contains one learner whose `join_deadline` is still open and one whose deadline has passed. The expected result issues access for the educator and the on-time learner, then places the other identity in `report.missed_deadline`. The exact check is `pytest -q`.

## Open a course session

Infrai keeps room creation and scoped RTC tokens behind one API and one `INFRAI_API_KEY`. This service holds that key on the backend; browser clients receive only their room token.

```bash
export INFRAI_API_KEY="your-key"
course-room
```

In another terminal, send the course roster and each learner's cutoff:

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

The response names the room, returns scoped tokens under `access`, and gives the educator two roster lists under `report`. Educator access can publish and subscribe. Learner access can subscribe but cannot publish. A learner past the supplied deadline appears in `missed_deadline` and receives no token.

## Request boundary

`join_deadline` must include a timezone. The service evaluates every cutoff against one timestamp, so all learners in a request get the same deadline decision. Keep `INFRAI_API_KEY` server-side; the short-lived participant token is the only credential intended for the video client.

The thin client uses explicit POST requests, checks the Infrai envelope before classifying the HTTP response, and preserves one idempotency key across a rate-limit retry. Ordinary request rejections retain their client status when FastAPI responds.

## Wiring it up for real: Course Room Deadlines

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Course Room Deadlines.

**Account & key**

**Course Room Deadlines:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Course Room Deadlines: Realtime**
- **Course Room Deadlines:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.

## FAQ

**Do I need anything besides `INFRAI_API_KEY`?**  
No — `python3` and the key. `src/course_room/infrai_rtc.py` wraps `realtime.channel.create` in an ordinary HTTPS request, so there is no SDK to install or keep in sync. For a edtech room access example that is the entire dependency story.
