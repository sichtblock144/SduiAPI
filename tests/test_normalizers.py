"""Unit tests for the normaliser helpers used by the automation CLI."""

from __future__ import annotations

import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _StubSession:
    def __init__(self):
        self.headers = {}


sys.modules.setdefault("requests", types.SimpleNamespace(Session=_StubSession))

from sdui_automation.normalizers import extract_absence_records, extract_course_participants


def test_extract_course_participants_handles_multiple_shapes():
    payload = {
        "data": {
            "courses": [
                {
                    "id": "COURSE-1",
                    "name": "Mathematik",
                    "participants": [
                        {"id": "student-1", "full_name": "Max Mustermann"},
                        {"user": {"id": "student-2", "first_name": "Erika", "last_name": "Muster"}},
                    ],
                },
                {
                    "uuid": "COURSE-2",
                    "title": "Deutsch",
                    "students": [
                        {"user_id": "student-3", "name": "Paul Beispiel"},
                    ],
                },
            ]
        }
    }

    participants = extract_course_participants(payload)

    assert [p.course_name for p in participants] == ["Mathematik", "Mathematik", "Deutsch"]
    assert participants[1].participant_name == "Erika Muster"
    assert participants[2].participant_id == "student-3"


def test_extract_absence_records_classifies_status_and_names():
    payload = {
        "absences": [
            {
                "student": {"id": "student-1", "full_name": "Max Mustermann"},
                "from": "2024-01-01",
                "to": "2024-01-02",
                "status": "Excused",
            },
            {
                "student_name": "Erika Muster",
                "period": {"from": "2024-01-03", "to": "2024-01-03"},
                "approval": {"approved": False},
            },
            {
                "first_name": "Paul",
                "last_name": "Beispiel",
                "state": {"approved": True},
            },
        ]
    }

    records = extract_absence_records(payload)
    statuses = [record.status for record in records]

    assert statuses == ["excused", "unexcused", "excused"]
    assert records[0].student_name == "Max Mustermann"
    assert records[2].student_name == "Paul Beispiel"
