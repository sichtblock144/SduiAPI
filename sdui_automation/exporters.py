"""Export helpers that persist course and absence data to disk."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from .normalizers import AbsenceRecord, CourseParticipant


@dataclass(slots=True)
class CourseExportResult:
    written_rows: int
    file_path: Path


@dataclass(slots=True)
class AbsenceExportResult:
    excused_rows: int
    unexcused_rows: int
    excused_path: Path
    unexcused_path: Path
    raw_path: Path


def export_courses(participants: Iterable[CourseParticipant], target: Path) -> CourseExportResult:
    rows: List[CourseParticipant] = list(participants)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["course_id", "course_name", "participant_id", "participant_name"])
        for entry in rows:
            writer.writerow([
                entry.course_id,
                entry.course_name,
                entry.participant_id or "",
                entry.participant_name,
            ])
    return CourseExportResult(written_rows=len(rows), file_path=target)


def export_absences(records: Iterable[AbsenceRecord], output_dir: Path) -> AbsenceExportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    excused_path = output_dir / "absences_excused.csv"
    unexcused_path = output_dir / "absences_unexcused.csv"
    raw_path = output_dir / "absences_raw.json"

    excused: List[AbsenceRecord] = []
    unexcused: List[AbsenceRecord] = []

    for record in records:
        if record.status == "excused":
            excused.append(record)
        elif record.status == "unexcused":
            unexcused.append(record)
        else:
            # Unknown status is written into the raw JSON for manual inspection
            unexcused.append(record)

    _write_absence_csv(excused_path, excused)
    _write_absence_csv(unexcused_path, unexcused)

    with raw_path.open("w", encoding="utf-8") as handle:
        json.dump([rec.raw for rec in excused + unexcused], handle, indent=2, ensure_ascii=False)

    return AbsenceExportResult(
        excused_rows=len(excused),
        unexcused_rows=len(unexcused),
        excused_path=excused_path,
        unexcused_path=unexcused_path,
        raw_path=raw_path,
    )


def _write_absence_csv(path: Path, rows: List[AbsenceRecord]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["student_id", "student_name", "from", "to", "status"])
        for record in rows:
            writer.writerow([
                record.student_id or "",
                record.student_name,
                record.from_date or "",
                record.to_date or "",
                record.status,
            ])
