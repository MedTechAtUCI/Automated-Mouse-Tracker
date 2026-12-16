# Automated-Mouse-Tracker
A multi-framework (DeepLabCut &amp; SLEAP) markerless pose-estimation platform paired with an automated data-logging engine for quantifying mouse exploratory behavior and object interactions in MP4 video assays.

## Prepare a local pilot

With Python 3 and the Git LFS copy of `Mouse Tracking.zip` in the repo root, run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python prepare_pilot.py --output /tmp/mouse-tracker-pilot
```

Choose an output directory that does not already exist. The script needs about 2.1 GB of temporary disk space for the nested archive. It reads a candidate C2 April 2025 48-hour pairing: the T4 video labeled `1-2` and the `T4B2` scores from the matching session and test. Confirm the animal mapping and timestamp alignment before using this pairing for evaluation.

The output contains the AVI, `human_events.csv`, and `manifest.json`. The manifest records the source paths, decoded frame size, estimated video duration, and IDs of any events at or beyond that duration.

For this recording, rotate the frame 90° counterclockwise to match the lab's
reference image. Box 2 is above Box 1 in that view. Use the black stripe as
the lab's orientation reference. For Box 1, the lab labeled top left A1,
top right A2, bottom left A4, and bottom right A3. These labels are recorded
in the manifest for Box 1. The annotations leave Box 2 object IDs, score
clock alignment, and physical floor dimensions open.

## Interaction event format

Human scores and future predictions use the same CSV columns. Each row represents one interaction.

| Column | Meaning |
| --- | --- |
| `event_id` | Positive integer identifying the event within the file |
| `object_id` | Arena object label, such as `Top-Left` |
| `timestamp_ms` | Event timestamp in milliseconds. Human rows preserve the source clock. |
| `duration_s` | Duration in seconds |

Use the same object labels and time origin when comparing predictions with scores. The pilot runs locally without AWS access.

## Researcher dashboard

Open [dashboard/index.html](dashboard/index.html) in a browser and select the pilot's
`human_events.csv`. Add a model CSV for the same trial to see per-object count
differences. Load a browser-playable MP4 of that trial to seek from the event log.
The archive pilot is AVI. Use an MP4 of the same recording with its time origin
preserved for browser playback. The page processes files locally.

## OLM baseline

Start with 5–10 clean videos and keep complete videos out of training for evaluation.
Label representative frames, including approaches, climbs and occlusion. Compare
one SLEAP or DeepLabCut run with the human data before adding a second framework.
Evaluate absolute count error per object and use timestamp matching to distinguish
missed events from extra calls. Treat duration as a secondary measure.

### OLM scoring criteria

The Wood Lab's *Guide for Scoring OLM and introduction to new chambers* (pp. 2–3)
defines positive exploration using both conditions below.

- The nose is within 1 cm of the object.
- The head points directly at the object, so a line through the eyes and nose
  extended forward would intersect it.

Exclude incidental proximity during reorientation, attempts to access the gap
between an object and the wall, time on top of the object, rearing or looking
over the object, and repetitive behaviors such as digging or biting. The
initial approach before climbing or rearing can qualify. The guide also allows
the initial approach before repetitive behavior when oriented toward the object.
Count the qualifying approach once and exclude sustained occupancy.

For video-based scoring, measuring 1 cm requires a calibrated view of the
arena. The guide gives frame-level criteria and examples. A count-based
implementation still needs a lab-confirmed rule for when a bout ends and when
a brief interruption starts a new bout.
