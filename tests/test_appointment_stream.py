from src.appointment_stream import AppointmentRequest, decide_workflow


def test_urgent_symptoms_require_human_review() -> None:
    request = AppointmentRequest("Mina", "cardiology", "tomorrow 09:00", "chest pain since morning")

    decision = decide_workflow(request)

    assert decision.status == "human_review"
    assert "coordinator" in decision.notice


def test_routine_request_can_reach_scheduling() -> None:
    request = AppointmentRequest("Mina", "follow-up", "tomorrow 09:00", "medication follow-up")

    assert decide_workflow(request).status == "ready_to_schedule"
