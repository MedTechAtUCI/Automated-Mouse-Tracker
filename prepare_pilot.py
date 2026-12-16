"""Prepare one candidate video and human-score pair from the dataset archive."""

import argparse
import csv
import io
import json
import math
import shutil
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import cv2


INNER_ARCHIVE = "Mouse Tracking/Mouse_Tracking_Videos.zip"
SESSION = "FIRE PUB VIDEOS 11-2026/C2 04-2025"
VIDEO = f"{SESSION}/042025 48HRTEST PUB RESCORE/T4 1-2 48HRTEST 042025.avi"
SCORES = f"{SESSION}/AG C2 Raw Scores CSVs TXTs/042025 48 HRTEST Scores AG/T4B2 042025.csv"
EVENT_COLUMNS = ("event_id", "object_id", "timestamp_ms", "duration_s")


def read_events(source):
    events = []
    for line_number, row in enumerate(csv.reader(source), start=1):
        if not row:
            continue
        try:
            event_id, object_id, timestamp, duration = row
            event_id = int(event_id)
            timestamp = int(timestamp)
            duration = Decimal(duration)
            if event_id < 1 or timestamp < 0 or not object_id.strip():
                raise ValueError("invalid event ID, timestamp, or object ID")
            if not duration.is_finite() or duration < 0:
                raise ValueError("invalid duration")
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"Invalid score CSV row {line_number}: {row!r}") from exc
        events.append((event_id, object_id, timestamp, duration))
    if not events:
        raise ValueError("The score CSV has no events")
    return events


def probe_video(path):
    capture = cv2.VideoCapture(str(path))
    try:
        decoded, frame = capture.read()
        if not decoded:
            raise ValueError(f"Cannot decode the first frame of {path.name}")
        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
    finally:
        capture.release()
    if not all(math.isfinite(value) and value > 0 for value in (fps, frame_count)):
        raise ValueError(f"Missing video timing metadata for {path.name}")
    height, width = frame.shape[:2]
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "frame_count": int(frame_count),
        "estimated_duration_s": frame_count / fps,
    }


def prepare(archive, output):
    if output.exists():
        raise ValueError(f"Choose a new output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile() as nested:
        with ZipFile(archive) as outer, outer.open(INNER_ARCHIVE) as source:
            shutil.copyfileobj(source, nested, length=4 * 1024 * 1024)
        with ZipFile(nested) as dataset, tempfile.TemporaryDirectory(dir=output.parent) as staging:
            stage = Path(staging) / "pilot"
            stage.mkdir()
            video_path = stage / Path(VIDEO).name
            with dataset.open(VIDEO) as source, video_path.open("wb") as target:
                shutil.copyfileobj(source, target)
            with dataset.open(SCORES) as source:
                events = read_events(io.TextIOWrapper(source, encoding="utf-8-sig", newline=""))

            metadata = probe_video(video_path)
            duration_ms = metadata["estimated_duration_s"] * 1000
            with (stage / "human_events.csv").open("w", encoding="utf-8", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(EVENT_COLUMNS)
                writer.writerows(events)

            manifest = {
                "archive": archive.name,
                "video_member": VIDEO,
                "score_member": SCORES,
                "video_file": video_path.name,
                "score_file": "human_events.csv",
                "pairing_status": "candidate",
                "arena_orientation": {
                    "rotation_degrees_counterclockwise": 90,
                    "box_order_after_rotation": {"upper": 2, "lower": 1},
                    "object_ids_by_box": {
                        "1": {
                            "Top-Left": "A1",
                            "Top-Right": "A2",
                            "Bottom-Left": "A4",
                            "Bottom-Right": "A3",
                        },
                    },
                },
                "event_count": len(events),
                "events_at_or_after_estimated_video_end": [
                    event_id for event_id, _, timestamp, _ in events
                    if timestamp >= duration_ms
                ],
                "video": metadata,
            }
            (stage / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            stage.rename(output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("Mouse Tracking.zip"))
    parser.add_argument("--output", type=Path, required=True, help="New directory for pilot files")
    args = parser.parse_args()
    try:
        manifest = prepare(args.archive, args.output)
    except (OSError, ValueError, BadZipFile, KeyError, cv2.error) as exc:
        parser.exit(1, f"Could not prepare pilot: {exc}\n")
    print(f"Wrote candidate pilot with {manifest['event_count']} events to {args.output}")


if __name__ == "__main__":
    main()
