# Football Match Analysis from Two Fixed Cameras

Turns two fixed-camera recordings of an amateur football match into a top-down replay with player tracks, ball path, passes, shots and goals. Everything runs locally on a Mac; results are reviewed in a web interface or a small iPhone app.

Code comments and the interface are in Turkish.

## How it works

1. **Calibration and sync.** Camera pose and lens distortion are fitted to the pitch lines. The clock offset between the two recordings is estimated by matching player positions.
2. **Player detection.** People are detected with Apple's Vision framework (Swift). Foot points are projected onto the pitch and teams are separated by shirt colour.
3. **Tracking and identity.** Detections from both cameras are merged into tracks. A small re-identification network is trained on the match itself, and identities are assigned with Viterbi decoding over appearance and distance.
4. **Ball tracking.** A [WASB](https://github.com/nttcom/WASB-SBDT) ball detector, fine-tuned on self-labelled frames from this pitch, runs on both cameras. Detections are combined into 3D trajectories, and a second classifier removes shoes, heads and hands.
5. **Events.** Ball path, goal-mouth motion and player movement are scored to suggest goals, shots and passes. The user confirms or corrects the suggestions.
6. **Review.** The web interface shows the synced videos, the top-down and 3D views, player statistics and pass data, and exports highlight videos.

## Structure

| Folder | Contents |
|---|---|
| `analiz/` | Analysis pipeline; `yeni_mac.py` runs all steps and resumes where it stopped |
| `arayuz/` | Local web server (Python standard library), interface (plain JavaScript) and video export |
| `telefon/` | SwiftUI iPhone app that connects to the Mac over the home network |

Some scripts in `analiz/` are early experiments on the first match and are not part of the pipeline.

## Tech

Python, PyTorch, OpenCV, NumPy, SciPy, scikit-learn, JavaScript, Swift, SwiftUI, FFmpeg

## Setup

Requires macOS, Python 3.12, FFmpeg and the Xcode command line tools.

```bash
python3.12 -m venv venv
venv/bin/pip install -r requirements.txt
git clone https://github.com/nttcom/WASB-SBDT hazir/wasb
swiftc -O analiz/insan_bul3.swift -o analiz/insan_bul3
swiftc -O analiz/yuz_bul.swift -o analiz/yuz_bul
swiftc -O arayuz/qr.swift -o arayuz/qr
python3.12 arayuz/sunucu.py
```

The interface opens at http://localhost:8770.

Match videos, player photos, trained weights and the reference images of the pitch are not in this repository, so the full pipeline does not run from a fresh clone. Fine-tuned weights are expected in `modeller/`.

## Limitations

- Calibrated for one pitch with two corner cameras. A new pitch needs its own calibration.
- Teams are assumed to keep the same goal for the whole match.
- Event detection is a suggestion step and still needs a human check.
