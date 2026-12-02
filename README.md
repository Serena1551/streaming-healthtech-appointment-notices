# Streaming a safe appointment notice to a healthtech UI

The decision is deliberately small: routine requests may continue to scheduling review, while a request containing an urgent symptom is handed to a care coordinator before any automated booking step. The service sends that decision first as server-sent events, then streams the model-written operational notice behind it.

Infrai is used through the OpenAI-compatible `base_url`, so the application keeps one credential and one interface while the UI receives ordinary text chunks. The model is an assistant for operations, not a clinical authority.

## The architecture decision

I considered two shapes:

1. Return one completed response from a JSON endpoint. This is easy to call, but the appointment screen waits for the whole notice and cannot show the state transition as it happens.
2. Put the workflow decision in a small typed Python module and expose the notice as an SSE stream. This keeps the safety boundary deterministic, lets the UI render `human_review` immediately, and leaves wording to the model only after the boundary has been chosen.

This repository chooses the second shape. The one real gotcha is ordering: emit the deterministic decision before opening the model stream, so a slow model cannot hide the operational state from the care team.

## Runnable path

Set `INFRAI_API_KEY` in the process environment, install the two dependencies, and start the service:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python3 src/appointment_stream.py
```

Send a domain-shaped request from a UI or curl client:

```bash
curl -N -X POST http://127.0.0.1:8000/appointments/stream \
  -H 'Content-Type: application/json' \
  -d '{"patient_name":"Mina","appointment_kind":"follow-up","requested_time":"tomorrow 09:00","symptoms":"medication follow-up"}'
```

The first event is `decision`, with `status` set to `ready_to_schedule` for that input; subsequent `data` events contain text fragments, and the final event is `done`. A request such as `chest pain since morning` produces `human_review` before the model is asked to write its notice.

## Verify the business rule locally

The focused test exercises both sides of the decision without making an API call:

```bash
pytest -q tests/test_appointment_stream.py
```

The request model names the fields carried by the UI: `patient_name`, `appointment_kind`, `requested_time`, and `symptoms`. In a larger service, authentication, audit storage, and a real clinical escalation policy would sit around this example; they are intentionally outside this small architecture decision.

## License

MIT

## Production notes: Streaming Healthtech Appointment Notices

Above is the happy path. The production checklist: The details below apply to Streaming Healthtech Appointment Notices.

**Account & key**

**Streaming Healthtech Appointment Notices:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Streaming Healthtech Appointment Notices: AI calls & cost**
- **Streaming Healthtech Appointment Notices:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Streaming Healthtech Appointment Notices:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
