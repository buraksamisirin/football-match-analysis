# Football Match Analysis from Two Fixed Cameras

Turns two fixed-camera recordings of an amateur 7-a-side match into player tracks, a 3D ball path, passes, shots and goals. Results are reviewed in a web interface with synced video, tactical views and a 3D replay of every goal. Everything runs locally on a Mac.

![3D replay of a goal, rebuilt from the tracked positions](docs/goal-replay.webp)

*A goal rebuilt from tracked positions. Red labels mark unmarked attackers and the distance to the nearest defender. Player positions come from the video; body movement is illustrative.*

## From two cameras to one pitch

Each camera sits in a corner and sees the far side poorly. Lens distortion and camera pose are fitted to the pitch lines, so a point in either image maps to metres on the pitch and both views can be merged.

![The same moment seen by both cameras and on the merged pitch](docs/two-cameras.png)

*The same moment in both views, drawn from the real calibration and tracking data. Player 4 is highlighted.*

## Pipeline

```mermaid
flowchart TD
    A[Camera 1 and camera 2 video] --> B[Calibration and clock sync]
    B --> C[Player detection]
    B --> D[Ball detection]
    C --> E[Tracking across both cameras]
    E --> F[Player identity]
    D --> G[3D ball path]
    F --> H[Goals, shots and passes]
    G --> H
    H --> I[Review in the web interface or iPhone app]
```

| Step | Method |
|---|---|
| Calibration | Least-squares fit of focal length, distortion and pose to the pitch lines |
| Clock sync | Offset between recordings estimated by matching player positions |
| Player detection | Apple Vision framework (Swift); teams separated by shirt colour |
| Player identity | Re-identification network trained on the match itself, then Viterbi decoding over appearance and distance |
| Ball detection | [WASB](https://github.com/nttcom/WASB-SBDT) fine-tuned on self-labelled frames from this pitch |
| Ball path | Detections from both cameras combined in 3D; a second classifier removes shoes, heads and hands |
| Events | Ball path, goal-mouth motion and player movement scored together; the user confirms the suggestions |

## What it shows

| Shots that missed | Pass network |
|---|---|
| ![Shot map](docs/shots.png) | ![Pass network](docs/passes.png) |
| Solid lines were saved, dotted lines went wide or were blocked. | Thicker lines mean more passes between two players. |

| Team shape | Space control |
|---|---|
| ![Average team shape](docs/shape.png) | ![Space control](docs/space.png) |
| Average positions when the white team has the ball. | Light areas are reached first by the white team, dark areas by the dark team. |

**Player statistics.** Goals, assists, distance, top speed, sprints and a heat map for every player.

![Player statistics and heat map](docs/player.png)

**Match flow.** Pressure near each goal, goals and score difference over time, and possession.

![Match flow and possession](docs/momentum.png)

The interface also exports goal highlights and player clips as video, with tactical drawings on top. It is in Turkish, as are the code comments.

## Results on the first match

- 57 minutes, 14 players, two cameras
- 25 goals confirmed by the user and 276 passes detected
- In a held-out test on this match, shot detection found about 70% of the missed shots, and about half of its suggestions were real shots. For this reason new shots are shown to the user for confirmation.

## Project structure

| Folder | Contents |
|---|---|
| `analiz/` | Analysis pipeline; `yeni_mac.py` runs all steps and resumes where it stopped |
| `arayuz/` | Local web server (Python standard library), interface (plain JavaScript, WebGL 2) and video export |
| `telefon/` | SwiftUI iPhone app that connects to the Mac over the home network |

Some scripts in `analiz/` are early experiments on the first match and are not part of the pipeline.

**Built with** Python, PyTorch, OpenCV, NumPy, SciPy, scikit-learn, JavaScript, WebGL, Swift, SwiftUI and FFmpeg.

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

Match videos, player photos, trained weights and reference images of the pitch are private and not included, so the full pipeline does not run from a fresh clone. Fine-tuned weights are expected in `modeller/`.

## Limitations

- Calibrated for one pitch with two corner cameras. A new pitch needs its own calibration.
- Teams are assumed to defend the same goal for the whole match.
- Event detection makes suggestions and still needs a human check.
