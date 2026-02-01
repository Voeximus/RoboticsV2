# The Scientist

**Observation and Measurement System for Learning Assessment**

---

## What is the Scientist?

The Scientist observes student interactions during lessons, measures understanding across multiple dimensions, diagnoses learning gaps, tracks mastery progression, and schedules spaced retention reviews.

**Key insight:** The Scientist is not a separate AI service. It's Claude wearing a different hat - using the same intelligence but focused on measurement rather than teaching.

```
SCIENTIST = Observer + Dimension Scorer + Gap Diagnoser + Mastery Tracker + Retention Scheduler
```

---

## Data Flow

```
LESSON / SOLVE / BUILD
        │
        ▼
   ┌─────────┐
   │ OBSERVER │ ──► Captures raw responses, attempts, navigation, flags
   └────┬────┘
        │
        ▼
   ┌─────────────────┐
   │ DIMENSION SCORER │ ──► Scores each response across relevant dimensions
   └────────┬────────┘
            │
            ▼
   ┌──────────────┐
   │ GAP DIAGNOSER │ ──► Identifies gaps, traces to root cause
   └───────┬──────┘
           │
           ▼
   ┌────────────────┐
   │ MASTERY TRACKER │ ──► Updates state machine, checks thresholds
   └───────┬────────┘
           │
           ▼
   ┌─────────────────────┐
   │ RETENTION SCHEDULER │ ──► Schedules reviews for operational concepts
   └──────────┬──────────┘
              │
              ▼
        SESSION PACKAGE ──► Librarian Records
```

---

## Tool 1: Observer

### Purpose
Captures raw data from lesson interactions. Does NOT interpret - just records.

### What It Captures

| Data | Description |
|------|-------------|
| **Gate Responses** | Exact student answers at each gate |
| **Attempt Counts** | How many tries per gate |
| **Navigation Path** | Which phases visited, in what order |
| **Flags** | Back-tracks, hint requests, skipped visualizations |
| **Source Context** | Where the response came from (lesson/solve/build) |

### What It Does NOT Capture

**Time.** Time is a noisy metric that introduces false data. A slow response could mean deep thinking or a phone call. We measure quality of response, not speed.

### Output Format

```json
{
  "session_id": "ses_20260130_001",
  "concept": "rotation_matrices",
  "source": "lesson",
  "responses": [
    {
      "gate_id": "gate_rm_01",
      "response": "The rotation matrix preserves the length of vectors...",
      "attempts": 1,
      "dimensions_tested": ["mechanism_trace", "component_role"]
    }
  ],
  "navigation": ["hook", "mechanism", "formalize", "visualize", "gate_1", "back_to_visualize", "gate_1"],
  "flags": ["backtrack_after_gate"]
}
```

---

## Tool 2: Dimension Scorer

### Purpose
Scores responses across the 6 dimensions of understanding.

### The 6 Dimensions

| Type | Dimension | What It Measures |
|------|-----------|------------------|
| Knowledge | `mechanism_trace` | Can trace HOW it works step by step |
| Knowledge | `component_role` | Knows what each part contributes |
| Knowledge | `transfer` | Can apply to new contexts |
| Knowledge | `misconception_resistance` | Avoids common traps |
| Performance | `solve` | Can work through problems correctly |
| Performance | `build` | Can construct from scratch |

### The Prism Metaphor

A student response is like white light. The Scorer is a prism that separates it into component colors - each dimension scored independently (0.0 to 1.0).

### Separating Lesson vs Solve/Build Responses

The 6 dimensions split by source:

| Source | Primary Dimensions Tested |
|--------|---------------------------|
| **Lesson Gates** | mechanism_trace, component_role, transfer, misconception_resistance |
| **Solve Phase** | solve (+ may reveal knowledge gaps) |
| **Build Phase** | build (+ may reveal knowledge gaps) |

**How it works:**

1. Observer tags every response with its source context
2. Each gate declares which dimensions it tests (in metadata)
3. Scorer knows which dimensions to score based on context
4. `solve` and `build` stay `null` until those phases are attempted

A concept can reach TESTING with good knowledge scores, but needs solve/build phases to reach OPERATIONAL.

### Gate Metadata

Each gate includes scoring guidance:

```json
{
  "gate_id": "gate_rm_01",
  "type": "ARTICULATE",
  "dimensions_tested": ["mechanism_trace", "component_role"],
  "rubric": {
    "mechanism_trace": {
      "1.0": "Traces full rotation process: input vector → matrix multiply → output vector",
      "0.7": "Understands matrix multiply but misses geometric interpretation",
      "0.4": "Knows rotation happens but can't trace mechanism",
      "0.0": "No understanding of how rotation matrix operates"
    },
    "component_role": {
      "1.0": "Explains role of each matrix element (cos/sin positions)",
      "0.7": "Knows elements matter but imprecise about which does what",
      "0.4": "Vague about component roles",
      "0.0": "Cannot identify component purposes"
    }
  }
}
```

### Scoring Output

```json
{
  "concept": "rotation_matrices",
  "gate_id": "gate_rm_01",
  "scores": {
    "mechanism_trace": 0.85,
    "component_role": 0.70,
    "transfer": null,
    "misconception_resistance": null,
    "solve": null,
    "build": null
  },
  "evidence": "Student traced the matrix multiplication correctly but was imprecise about sin/cos positions"
}
```

---

## Tool 3: Gap Diagnoser

### Purpose
Finds the ROOT CAUSE of understanding failures, not just surface symptoms.

### Gap Types

| Type | Description | Example |
|------|-------------|---------|
| `MISCONCEPTION` | Wrong mental model | "Rotation matrices add angles" |
| `MISSING_PREREQUISITE` | Foundation not learned | Never learned trig functions |
| `PARTIAL_UNDERSTANDING` | Incomplete grasp | Knows formula but not why |
| `TRANSFER_FAILURE` | Can't apply to new context | Works on 2D, fails on 3D |
| `SURFACE_LEARNING` | Memorized without understanding | Can recite but can't explain |

### Root Cause vs Graph Traversal

**Critical distinction:** Graph traversal tells us WHERE to look. Mastery data tells us WHAT we find.

The Diagnoser doesn't blindly trace prerequisites. It checks mastery scores at each level.

### The Algorithm

```
1. Failure detected at concept X
2. Get all prerequisites of X from graph
3. For each prerequisite, check mastery scores in Records
4. Find the DEEPEST WEAK LINK (score < 0.80)
5. If no weak prerequisites found → problem is at X itself (classify gap type)
6. If prerequisites untested → flag as MISSING_PREREQUISITE
```

### Example: Failure at rotation_matrices

Graph path:
```
trigonometry → euler_angles → rotation_matrices
```

**Scenario A: Trig is the root**
```
trigonometry:      { mechanism_trace: 0.60 }  ← WEAK
euler_angles:      { mechanism_trace: 0.85 }  ← SOLID
rotation_matrices: FAILED gate
```
Diagnosis: Root gap is `trigonometry` (trace_depth: 2)

**Scenario B: Euler angles is the root**
```
trigonometry:      { mechanism_trace: 0.90 }  ← SOLID
euler_angles:      { mechanism_trace: 0.55 }  ← WEAK
rotation_matrices: FAILED gate
```
Diagnosis: Root gap is `euler_angles` (trace_depth: 1)

**Scenario C: Problem is AT rotation_matrices**
```
trigonometry:      { mechanism_trace: 0.90 }  ← SOLID
euler_angles:      { mechanism_trace: 0.88 }  ← SOLID
rotation_matrices: FAILED gate
```
Diagnosis: Gap type is `TRANSFER_FAILURE` at `rotation_matrices` itself. Prerequisites are solid but application isn't connecting.

**Scenario D: Prerequisites never tested**
```
trigonometry:      { state: "available", dimensions: null }  ← NEVER TESTED
euler_angles:      { state: "available", dimensions: null }  ← NEVER TESTED
rotation_matrices: FAILED gate
```
Diagnosis: `MISSING_PREREQUISITE` - recommend diagnostic probing before continuing.

### Remediation Suggestions

The Diagnoser suggests remediation tailored to:
1. The gap type
2. The student's cognition patterns (from Records)

For Gino:
- Use physical-first explanations
- Building metaphors
- Music analogies for mathematical concepts

### Output Format

```json
{
  "id": "gap_001",
  "concept": "rotation_matrices",
  "gap_type": "MISSING_PREREQUISITE",
  "description": "Failed to trace rotation mechanism",
  "root_gap": "trigonometry",
  "trace_depth": 2,
  "trace_path": ["rotation_matrices", "euler_angles", "trigonometry"],
  "evidence": "Could not explain sin/cos relationship to rotation",
  "remediation_suggested": "Review trig with physical-first approach: unit circle as rotating point"
}
```

---

## Tool 4: Mastery Tracker

### Purpose
Manages concept state transitions based on dimension scores.

### State Machine

```
LOCKED → AVAILABLE → LEARNING → TESTING → OPERATIONAL → UNSTABLE
                                    ↑                        │
                                    └────────────────────────┘
                                         (review or gap)
```

### Transitions

| From | To | Trigger |
|------|----|---------|
| LOCKED | AVAILABLE | All prerequisites reach OPERATIONAL |
| AVAILABLE | LEARNING | Student starts lesson |
| LEARNING | TESTING | Lesson complete, knowledge dimensions > 0.5 |
| TESTING | OPERATIONAL | All 6 dimensions ≥ 0.80 |
| OPERATIONAL | UNSTABLE | Failed review OR new gap detected |
| UNSTABLE | TESTING | Remediation complete |

### Operational Threshold

**0.80** across **ALL 6 dimensions**. No shortcuts.

```
mechanism_trace:        ≥ 0.80  ✓
component_role:         ≥ 0.80  ✓
transfer:               ≥ 0.80  ✓
misconception_resistance: ≥ 0.80  ✓
solve:                  ≥ 0.80  ✓
build:                  ≥ 0.80  ✓
─────────────────────────────────
Result: OPERATIONAL
```

If even ONE dimension is below 0.80, concept stays in TESTING.

### Blocking Dimensions

The Tracker maintains a list of which dimensions are blocking operational status:

```json
{
  "concept": "rotation_matrices",
  "state": "testing",
  "dimensions": {
    "mechanism_trace": 0.85,
    "component_role": 0.90,
    "transfer": 0.75,
    "misconception_resistance": 0.82,
    "solve": 0.68,
    "build": null
  },
  "blocking": ["transfer", "solve", "build"]
}
```

This tells the Architect exactly what to focus on next.

---

## Tool 5: Retention Scheduler

### Purpose
Schedules spaced repetition reviews to prevent knowledge decay.

### When is a Review Scheduled?

A concept gets a retention entry when it reaches **OPERATIONAL** status.

Initial values:
```json
{
  "rotation_matrices": {
    "interval": 3,
    "ease": 2.5,
    "next_review": "2026-02-02",
    "review_count": 0,
    "streak": 0,
    "history": []
  }
}
```

### Core Formula (SM-2 Inspired)

```
new_interval = old_interval × ease
```

- **ease**: Multiplier ranging 1.3 to 3.0 (default 2.5)
- **interval**: Days until next review
- **Starting interval**: 3 days (cement learning early)

### What Triggers a Review?

The Architect queries `librarian.get_due_reviews()` at session start. Returns concepts where `next_review <= today`.

### What IS a Review?

A mini-assessment, not a full lesson:

| Review Type | What It Tests | When Used |
|-------------|---------------|-----------|
| **Quick probe** | 1-2 targeted gates | Default |
| **Solve check** | One problem | If solve was weakest |
| **Articulation** | "Explain in your words" | If mechanism_trace was weakest |

The Architect chooses based on:
- Which dimensions were historically weakest
- How long since last review
- Whether concept is foundational

### Recording Results

**SUCCESS** (all dimensions still ≥ 0.80):
```python
ease = min(ease * 1.1, 3.0)    # cap at 3.0
interval = interval * ease
streak += 1
next_review = today + interval
state = OPERATIONAL
```

**PARTIAL** (some dimensions 0.60-0.79):
```python
ease = ease                     # unchanged
interval = interval * 0.8       # shorter interval
streak = 0
next_review = today + interval
state = OPERATIONAL             # flagged for attention
```

**FAIL** (any dimension < 0.60):
```python
ease = max(ease * 0.85, 1.3)   # floor at 1.3
interval = 3                    # reset to 3 days
streak = 0
next_review = today + 3
state = UNSTABLE               # drops from operational
```

### Interval Progression (All Successes)

| Review # | Interval | Ease | Next Review |
|----------|----------|------|-------------|
| 0 (initial) | 3 days | 2.5 | Day 3 |
| 1 | 8 days | 2.75 | Day 11 |
| 2 | 22 days | 3.0 | Day 33 |
| 3 | 66 days | 3.0 | Day 99 |
| 4 | 198 days | 3.0 | Day 297 |

### Unified Decay Model

All 6 dimensions decay together. When a review is due, we test a sample of dimensions (not all 6 every time).

**Assumption:** If mechanism_trace decays, the others likely did too.

**Future:** If evidence shows dimensions decay independently, we can add per-dimension intervals.

---

## Session Package

After a session, the Scientist packages all findings for the Librarian:

```json
{
  "session_id": "session_20260130_143000_a1b2",
  "date": "2026-01-30",
  "session_type": "lesson",
  "concepts_covered": ["rotation_matrices"],

  "dimension_summary": {
    "rotation_matrices": {
      "mechanism_trace": 0.85,
      "component_role": 0.70,
      "transfer": 0.75,
      "misconception_resistance": 0.80,
      "solve": null,
      "build": null
    }
  },

  "gaps_diagnosed": [
    {
      "concept": "rotation_matrices",
      "gap_type": "PARTIAL_UNDERSTANDING",
      "root_gap": null,
      "description": "Weak on component roles",
      "remediation_suggested": "Focus on explaining what each matrix element does"
    }
  ],

  "state_changes": [
    { "concept": "rotation_matrices", "from": "learning", "to": "testing" }
  ],

  "patterns_detected": [],

  "retention_updates": [],

  "scientist_notes": "Good mechanism understanding but component roles need work"
}
```

**Field Names (must match exactly):**
- `session_id` - From the observed session (same ID as raw session)
- `session_type` - "lesson" | "review" | "solve" | "build"
- `concepts_covered` - List of concept IDs
- `dimension_summary` - Nested dict of concept → dimension → score
- `gaps_diagnosed` - List of gap objects
- `state_changes` - List of {concept, from, to}
- `patterns_detected` - List of pattern objects
- `retention_updates` - List of retention objects
- `scientist_notes` - Brief analysis text

The Librarian receives this via `receive_session_package()` and updates Records.

---

## Integration with Other Systems

### Librarian Methods Used

**Receiving data:**
- `receive_session_package(pkg)` - Main entry point
- `update_mastery_dimensions(id, dims)` - Update scores
- `add_gap(data)` - Log new gap
- `resolve_gap(id)` - Mark gap resolved
- `update_retention(id, data)` - Update schedule
- `record_review_result(id, result)` - Record review outcome

**Querying (for diagnosis):**
- `get_full_context(id)` - Everything about a concept
- `get_dimension_scores(id)` - Current scores
- `get_active_gaps(id)` - Current gaps
- `get_prerequisite_solidity(id)` - Are foundations solid?

### Gates System

The Scientist uses the Gates System as its primary measurement tool. Gates are embedded in lessons and provide structured moments for assessment.

Gate types:
- **ARTICULATE** - Explain in your own words
- **TRANSFER** - Apply to new context
- **BREAK IT** - What happens if X changes?
- **TRACE** - Walk through the mechanism

---

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| No time-based measurements | Time is noisy and unreliable |
| 0.0-1.0 scoring scale | More granular than 3-level (weak/moderate/strong) |
| All 6 dimensions for operational | No shortcuts to mastery |
| 0.80 threshold | High bar ensures solid understanding |
| 3-day starting interval | Cement learning early |
| Unified decay model | Start simple, add complexity if needed |
| Deep prerequisite tracing | Find root cause, not surface symptoms |
| Scientist = Claude with different hat | No separate AI service needed |

---

## Version

1.0.0 - Initial specification
