"""Utility functions to normalise Sdui API responses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional


@dataclass(slots=True)
class CourseParticipant:
    course_id: str
    course_name: str
    participant_id: Optional[str]
    participant_name: str


@dataclass(slots=True)
class AbsenceRecord:
    student_id: Optional[str]
    student_name: str
    from_date: Optional[str]
    to_date: Optional[str]
    status: str
    raw: Dict[str, Any]


def extract_course_participants(payload: Dict[str, Any]) -> List[CourseParticipant]:
    courses = _find_list(payload, ["data", "courses"], ["courses"], default=[])
    participants: List[CourseParticipant] = []
    for course in courses:
        course_id = _string_or_none(course, ["id", "course_id", "uuid"])
        course_name = _string_or_none(
            course,
            ["name", "title", "displayName", ("meta", "displayname")],
        ) or "Unnamed Course"
        raw_students = _find_list(course, ["participants"], ["students"], ["members"], default=[])
        for student in raw_students:
            participant_id = _string_or_none(student, ["id", "user_id", ("user", "id")])
            name = _string_or_none(
                student,
                [
                    "full_name",
                    "name",
                    ("user", "full_name"),
                    ("user", "display_name"),
                    ("user", "name"),
                ],
            )
            if not name:
                first = _string_or_none(student, ["first_name", ("user", "first_name"), ("user", "firstname")])
                last = _string_or_none(student, ["last_name", ("user", "last_name"), ("user", "lastname")])
                name = " ".join(filter(None, [first, last]))
            if not name:
                name = "Unbekannt"

            participants.append(
                CourseParticipant(
                    course_id=course_id or "",
                    course_name=course_name,
                    participant_id=participant_id,
                    participant_name=name,
                )
            )
    return participants


def extract_absence_records(payload: Dict[str, Any]) -> List[AbsenceRecord]:
    absences = _find_list(payload, ["data", "absences"], ["absences"], ["items"], default=[])
    results: List[AbsenceRecord] = []
    for record in absences:
        student_id = _string_or_none(record, ["student_id", ("student", "id"), ("user", "id")])
        student_name = _string_or_none(
            record,
            [
                "student_name",
                "name",
                ("student", "full_name"),
                ("student", "name"),
                ("user", "full_name"),
            ],
        )
        if not student_name:
            first = _string_or_none(record, ["first_name", ("student", "first_name")])
            last = _string_or_none(record, ["last_name", ("student", "last_name")])
            student_name = " ".join(filter(None, [first, last])) or "Unbekannt"

        from_date = _string_or_none(record, ["from", "start", "from_date", ("period", "from")])
        to_date = _string_or_none(record, ["to", "end", "to_date", ("period", "to")])
        status = _classify_status(record)
        results.append(
            AbsenceRecord(
                student_id=student_id,
                student_name=student_name,
                from_date=from_date,
                to_date=to_date,
                status=status,
                raw=record,
            )
        )
    return results


def _classify_status(record: Dict[str, Any]) -> str:
    status_value = _string_or_none(record, ["status", "state", ("approval", "status")])
    if status_value:
        status_lower = status_value.lower()
        if any(keyword in status_lower for keyword in ("excused", "entschuldigt")):
            return "excused"
        if any(keyword in status_lower for keyword in ("unexcused", "unentschuldigt")):
            return "unexcused"

    approved = _value_or_none(record, ["approved", ("approval", "approved"), ("state", "approved")])
    if isinstance(approved, bool):
        return "excused" if approved else "unexcused"

    return "unknown"


def _find_list(payload: Dict[str, Any], *paths: Iterable[Any], default: Optional[List[Any]] = None) -> List[Any]:
    for path in paths:
        result = _value_from_path(payload, path)
        if isinstance(result, list):
            return result
    return list(default or [])


def _string_or_none(payload: Dict[str, Any], paths: Iterable[Any]) -> Optional[str]:
    if isinstance(paths, tuple):
        paths = [paths]
    for path in paths:
        value = _value_from_path(payload, path)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _value_or_none(payload: Dict[str, Any], paths: Iterable[Any]) -> Any:
    if isinstance(paths, tuple):
        paths = [paths]
    for path in paths:
        value = _value_from_path(payload, path)
        if value is not None:
            return value
    return None


def _value_from_path(payload: Dict[str, Any], path: Iterable[Any]) -> Any:
    if isinstance(path, str):
        path = (path,)
    value: Any = payload
    for key in path:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return None
    return value
