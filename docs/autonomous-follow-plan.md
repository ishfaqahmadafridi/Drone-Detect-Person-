# Plan: Automatic Wall-Camera → Drone Person Follow

**Status:** built (2026-11-24); not yet flight-tested, and the match limit is not calibrated.
Turn it on in **Settings → Drone mode → Auto**. Code: `backend/app/services/autopilot/`,
API `/api/autopilot/*`, settings `FOLLOW_*` in `backend/.env.example`.
This document describes which technique runs at each step and how **Auto** and **Manual** differ.

**Goal:** the wall camera (CCTV) detects a person, the drone takes off by itself, searches
the area, checks that it has found the **same person**, and then follows them: the person
moves left, the drone moves left; the person walks away, the drone moves forward.

---

## 1. The whole system at a glance

```mermaid
flowchart LR
    subgraph WALL["Wall camera (Ground CCTV)"]
        A["Video frames"] --> B["Detect people<br/>YOLO26n"]
        B --> C["Keep IDs<br/>ByteTrack"]
    end

    C --> D{"Who is the target?"}
    D -- "Auto mode:<br/>system picks" --> E["Target chosen"]
    D -- "Manual mode:<br/>operator clicks" --> E

    E --> F["Appearance fingerprint<br/>X-TFCLIP (8 crops)"]
    F --> G["Mission sent to drone"]

    subgraph DRONE["Drone (Tello)"]
        G --> H["Auto take-off<br/>climb to search height"]
        H --> I["Search: turn slowly 360°"]
        I --> J["Detect people<br/>YOLO11n VisDrone + BoT-SORT"]
        J --> K{"Same person?<br/>X-TFCLIP similarity"}
        K -- "No / not sure" --> I
        K -- "Yes, score above limit" --> L["Follow controller"]
        L --> M["SDK rc commands<br/>left/right · forward/back"]
    end

    M --> N(["Tello moves"])
    N -. "new frames" .-> J
```

Everything runs **in Python on the laptop** (the backend). The drone itself only receives
`rc` stick commands over Wi-Fi; it does no AI.

---

## 2. Which technique is used where

| Step | What happens | Technique | Where in the code | Status |
| --- | --- | --- | --- | --- |
| 1 | Find people on the wall camera | **YOLO26n** (COCO person) + **OpenVINO** | `backend/app/services/detector/` | Built |
| 2 | Give each person a stable number | **ByteTrack** (Kalman filter + box matching) | `model.track(...)` in `detector.py`; unique IDs in `services/tracking/track_ids.py` | Built |
| 3 | Choose the target | **Auto:** rule in code. **Manual:** operator click | Existing Auto/Manual mode (`tracking_mode`) | Built (Manual), new rule (Auto) |
| 4 | Make the person's "fingerprint" | **X-TFCLIP** video ReID, 8 crops → 2048-number vector | `backend/app/services/reid/` | Built |
| 5 | Start the drone mission | **State machine** (one state at a time, see §5) | new `backend/app/services/mission/` | **New** |
| 6 | Take off and climb | Tello SDK `takeoff`, then `rc` up | `services/drone_control/` | Built (commands), **new** (automatic use) |
| 7 | Search the area | Slow **yaw scan** (turn in place); Tello has no GPS | new `mission/search.py` | **New** |
| 8 | Find people in the drone view | **YOLO11n VisDrone** + **BoT-SORT** (corrects for drone motion) + OpenVINO | `detector.py` | Built |
| 9 | "Is it the right person?" | **Cosine similarity** of X-TFCLIP vectors + **calibrated limit** + **2-of-3 confirmations** | `reid/service.py` + new check in `mission/` | Built (scores), **new** (decision) |
| 10 | Follow the person | **Proportional controller** on the box position and size (see §6) | new `mission/follow_controller.py` | **New** |
| 11 | Move the drone | Tello SDK **`rc a b c d`** at 20 Hz, capped by `TELLO_MAX_RC_POWER` | `drone_control/controller.py` | Built |
| 12 | Stay safe | Lost-target hover/land, battery land, limits, manual override, EMERGENCY | `mission/` + `drone_control/` | **New** + Built |

Measured speeds on the project laptop (Intel CPU, OpenVINO):
wall camera detection **~33 ms/frame (~31 FPS)**, drone detection **~55 ms/frame (~18 FPS)**,
X-TFCLIP **~4 s per person** (so identity checks run in the background, not every frame).

---

## 3. Auto mode vs Manual mode

Both modes use **the same automatic drone mission**. The only difference is **who chooses the
person on the wall camera**.

| | **Auto mode** | **Manual mode** |
| --- | --- | --- |
| Who picks the target | The system | The operator clicks the person |
| Rule used | Testing: **first person detected**. Later: person who enters the restricted zone | The clicked person |
| When it starts | As soon as the rule fires | As soon as the operator clicks |
| After that | Take-off → search → verify → follow, all automatic | Same |
| Best for | Unattended demo, perimeter guarding | Choosing a specific suspect in a crowd |
| Risk | May pick the wrong person in a crowd | Needs a person watching the screen |

### Auto mode, step by step

```mermaid
sequenceDiagram
    autonumber
    participant W as Wall camera (YOLO26n + ByteTrack)
    participant S as System rule
    participant R as X-TFCLIP
    participant M as Mission controller
    participant D as Drone (Tello)
    W->>S: Person #12 detected
    S->>S: Rule: first person / enters zone
    S->>R: Collect 8 crops of #12
    R-->>M: Fingerprint ready
    M->>D: takeoff, climb
    loop Search
        M->>D: rc yaw (turn slowly)
        D-->>M: Video frames → drone detections
        M->>R: Compare drone people with fingerprint
    end
    R-->>M: Drone person #4 matches (2 of 3 checks)
    loop Follow (20 times per second)
        M->>D: rc left/right, forward/back
    end
```

### Manual mode, step by step

```mermaid
sequenceDiagram
    autonumber
    actor O as Operator
    participant W as Wall camera (YOLO26n + ByteTrack)
    participant R as X-TFCLIP
    participant M as Mission controller
    participant D as Drone (Tello)
    W-->>O: Boxes with IDs on screen
    O->>W: Click person #12
    W->>R: Collect 8 crops of #12
    R-->>M: Fingerprint ready
    M->>D: takeoff, climb, search (same as Auto)
    R-->>M: Drone person #4 matches
    M->>D: Follow
    O->>M: Presses any move button → mission stops, operator flies
```

---

## 4. "Is it the right person?" (verification)

The drone must not chase the wrong person, so a match needs **all three** of these:

1. **Score above the limit:** cosine similarity ≥ `FOLLOW_MIN_SIMILARITY`.
2. **Clear winner:** the best score is higher than the second-best by `FOLLOW_MIN_MARGIN`.
3. **Repeated:** the same drone track wins **2 of the last 3** checks.

```mermaid
flowchart TD
    A["Drone track has 8 crops"] --> B["X-TFCLIP vector"]
    B --> C["Cosine similarity with wall-camera fingerprint"]
    C --> D{"Score ≥ limit?"}
    D -- No --> X["Not the person → keep searching"]
    D -- Yes --> E{"Clear winner over 2nd best?"}
    E -- No --> X
    E -- Yes --> F{"Won 2 of last 3 checks?"}
    F -- No --> G["Wait for next check"]
    F -- Yes --> H["LOCK: start following"]
```

**The limit must be measured, not guessed.** Today `REID_MIN_SIMILARITY=-1` (no limit) because
the scores have not been calibrated on our cameras. Calibration:

1. Record **10–20 volunteers** (with consent) on both the wall camera and the drone.
2. Compute scores for **same person** pairs and **different person** pairs.
3. Choose the limit where wrong matches are rare (for example ≤ 1 % of different-person pairs).
4. Save it in `.env`. Re-check if cameras, height or the model change.

Fine-tuning X-TFCLIP on our own footage is **optional and later**; calibration is required.

---

## 5. Mission states

Only one state is active at a time. Every state can jump to **Manual control** (any button
press) or **Emergency** (motors off).

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> TargetReady: Auto rule fires / operator clicks
    TargetReady --> TakingOff: fingerprint ready + pre-flight OK
    TakingOff --> Searching: reached search height
    Searching --> Verifying: drone sees people
    Verifying --> Searching: no match
    Verifying --> Following: match confirmed
    Following --> Reacquiring: person lost
    Reacquiring --> Following: found again (same track or re-verified)
    Reacquiring --> Landing: lost longer than limit
    Searching --> Landing: search time limit / low battery
    Following --> Landing: low battery / operator ends mission
    Landing --> Idle: landed

    Idle --> Manual: any move button
    TargetReady --> Manual
    Searching --> Manual
    Following --> Manual
    Manual --> Idle: operator lands
```

**Pre-flight checks before automatic take-off:** drone connected in Tello mode, landed,
battery ≥ `TELLO_MIN_TAKEOFF_BATTERY_PERCENT`, live video arriving, fingerprint ready.

---

## 6. Follow controller (how the drone copies the person's movement)

Each drone frame gives the locked person's box. The controller compares it with the centre
of the image and with the wanted size, then sends one `rc` command.

```mermaid
flowchart LR
    A["Box of locked person"] --> B["Horizontal error<br/>box centre − image centre"]
    A --> C["Distance error<br/>wanted height − box height"]
    B --> D["left_right = Kp_x × error<br/>(person left → drone left)"]
    C --> E["forward_back = Kp_z × error<br/>(person smaller → move forward)"]
    D --> F["Dead-band + limit<br/>to TELLO_MAX_RC_POWER"]
    E --> F
    F --> G["rc left_right forward_back 0 yaw"]
```

| Person does | Box changes | Drone does |
| --- | --- | --- |
| Moves left | Box moves left of centre | `left_right` negative → **moves left** |
| Moves right | Box moves right of centre | **Moves right** |
| Walks away | Box gets smaller | `forward_back` positive → **moves forward** |
| Walks closer | Box gets bigger | **Moves back** |
| Turns a corner fast | Box near the image edge | Adds **yaw** to turn toward them |
| Stands still | Errors inside the dead-band | **Hovers** (no jitter) |

Height stays fixed in the first version. All gains, dead-bands and limits will live in
`backend/app/core/config.py` and `.env` (no hard-coded values).

---

## 7. Safety rules

| Situation | Automatic response |
| --- | --- |
| Any move button / key pressed | Mission stops at once; operator has full control |
| EMERGENCY button | Motors stop immediately (already built) |
| Person lost | Hover; try to find again for `FOLLOW_LOST_HOVER_SECONDS`, then land |
| Search finds nobody | Land after `FOLLOW_SEARCH_TIMEOUT_SECONDS` |
| Battery low | Land at `FOLLOW_LAND_BATTERY_PERCENT` |
| Too close to the person | Never moves forward when the box is larger than `FOLLOW_MAX_BOX_HEIGHT` |
| Video stops | Hover, then land |
| Backend or browser closes | Tello lands by itself after its own command timeout |

The project rules require a **human approval step** before automated actions. The plan meets
this with an **"Auto chase ON" switch** that the operator turns on before a session; after that
the mission runs automatically in both modes.

---

## 8. New settings (planned)

| Setting | Meaning |
| --- | --- |
| `FOLLOW_ENABLED` | Allow automatic missions at all |
| `FOLLOW_SEARCH_HEIGHT_CM` | Height to climb to before searching |
| `FOLLOW_SEARCH_YAW_POWER` | How fast the drone turns while searching |
| `FOLLOW_SEARCH_TIMEOUT_SECONDS` | Give up and land after this long |
| `FOLLOW_MIN_SIMILARITY`, `FOLLOW_MIN_MARGIN` | Match decision (from calibration) |
| `FOLLOW_GAIN_X`, `FOLLOW_GAIN_DISTANCE`, `FOLLOW_DEADBAND` | Follow controller tuning |
| `FOLLOW_TARGET_BOX_HEIGHT`, `FOLLOW_MAX_BOX_HEIGHT` | Wanted and closest allowed distance |
| `FOLLOW_LOST_HOVER_SECONDS`, `FOLLOW_LAND_BATTERY_PERCENT` | Safety limits |

---

## 9. Important limits and risks

- **Network:** when the laptop joins the drone's `TELLO-xxxx` Wi-Fi it leaves the normal network.
  A wall camera on the normal network (IP/RTSP camera, phone camera) then becomes unreachable.
  **Use a USB webcam as the wall camera**, or add a second Wi-Fi adapter, for this feature.
- **Detection height:** the drone model (VisDrone) works when looking **down from about 3 m or
  higher**. Close, eye-level views miss people.
- **Identity check speed:** X-TFCLIP takes about **4 s per person** on this CPU, so confirming a
  match takes **10–30 s**. Following itself runs at ~18 FPS once locked.
- **No GPS:** the Tello cannot fly to a map position. Search is "turn and look"; the person must
  be visible from where the drone takes off.
- **Wrong match:** possible in crowds or with similar clothes. The calibration and the
  3-condition check (§4) reduce it; the operator can always take over.
- **Test outdoors**, open space, few people, drone at about 3 m.

---

## 10. Work plan

| # | Task | Estimate |
| --- | --- | --- |
| 1 | Mission state machine + API (start, stop, status) | 0.5 day |
| 2 | Auto target rule + Manual click → mission | 0.25 day |
| 3 | Auto take-off, climb, yaw search | 0.5 day |
| 4 | Verification (limit, margin, 2-of-3) | 0.25 day |
| 5 | Follow controller + safety rules | 0.75 day |
| 6 | Frontend: "Auto chase" switch, mission status, stop button | 0.25 day |
| 7 | Unit tests (simulated drone) | 0.5 day |
| 8 | Calibration session with volunteers | 0.5 day |
| 9 | Outdoor test flights and tuning | 0.5–1 day |
| | **Total** | **about 4 days** (3 days build + calibration and flights) |

## 11. Decisions still open

1. **Auto mode rule:** "first person detected" for testing; switch to "enters restricted zone" for the demo?
2. **Wall camera:** USB webcam, or a second Wi-Fi adapter for an IP camera?
3. **"Auto chase ON" switch:** confirm it as the human-approval step.
