"""Stream a patient-safe appointment update over a tiny SSE service."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Iterator

from openai import OpenAI


@dataclass(frozen=True)
class AppointmentRequest:
    patient_name: str
    appointment_kind: str
    requested_time: str
    symptoms: str


@dataclass(frozen=True)
class AppointmentDecision:
    status: str
    notice: str


def decide_workflow(request: AppointmentRequest) -> AppointmentDecision:
    """Keep urgent symptoms out of an automated booking path."""
    urgent_terms = ("chest pain", "trouble breathing", "fainted")
    if any(term in request.symptoms.lower() for term in urgent_terms):
        return AppointmentDecision("human_review", "A care coordinator should review this request before booking.")
    return AppointmentDecision("ready_to_schedule", "The request can continue to scheduling review.")


def stream_notice(request: AppointmentRequest, decision: AppointmentDecision) -> Iterator[str]:
    client = OpenAI(
        api_key=os.environ["INFRAI_API_KEY"],
        base_url="https://api.infrai.cc/v1",
    )
    prompt = {
        "request": asdict(request),
        "decision": asdict(decision),
        "instruction": "Write a short operational notice. Do not diagnose, promise care, or expose private details.",
    }
    completion = client.chat.completions.create(
        model="auto",
        messages=[
            {"role": "system", "content": "You write patient-safe appointment operations notices."},
            {"role": "user", "content": json.dumps(prompt)},
        ],
        stream=True,
    )
    for chunk in completion:
        if not chunk.choices:
            continue
        text = chunk.choices[0].delta.content
        if text:
            yield text


class AppointmentHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/appointments/stream":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length))
        request = AppointmentRequest(**payload)
        decision = decide_workflow(request)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(("event: decision\ndata: " + json.dumps(asdict(decision)) + "\n\n").encode())
        for text in stream_notice(request, decision):
            self.wfile.write(("data: " + json.dumps(text) + "\n\n").encode())
        self.wfile.write(b"event: done\ndata: true\n\n")


def serve() -> None:
    HTTPServer(("127.0.0.1", 8000), AppointmentHandler).serve_forever()


if __name__ == "__main__":
    serve()
