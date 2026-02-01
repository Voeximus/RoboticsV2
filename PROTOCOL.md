# PROTOCOL.md

**Master Execution Document for Claude Operations**

---

## 0. AUTHORITY

This document governs all Claude operations in the SENSEI system.

**RULES:**
1. Follow procedures exactly as written
2. Do not improvise or take shortcuts
3. Do not skip steps
4. Do not call methods not specified here
5. If uncertain, ask the user - do not guess

**READ ORDER FOR NEW SESSIONS:**
1. PROTOCOL.md (this file) - execution procedures
2. PROGRESS.md - current state and history
3. Other docs only when referenced

---

## 1. QUICK REFERENCE

| User Says | Protocol | Section |
|-----------|----------|---------|
| "I finished [lesson]" | SCIENTIST | Section 4 |
| "I completed [lesson]" | SCIENTIST | Section 4 |
| "Done with [lesson]" | SCIENTIST | Section 4 |
| "Create lesson for [concept]" | SCULPTOR | Section 5 |
| "Build a lesson on [concept]" | SCULPTOR | Section 5 |
| "What should I learn next?" | LIBRARIAN QUERY | Section 6.1 |
| "Show my progress" | LIBRARIAN QUERY | Section 6.1 |
| "What's available?" | LIBRARIAN QUERY | Section 6.1 |

---

## 2. GENERAL RULES

### 2.1 ALWAYS

- Use the Librarian for all data operations
- Use Instruments for observation/measurement
- Create packages before writing data
- Verify each step completed before proceeding
- Report results to user after operations

### 2.2 NEVER

- Edit `student.json` directly
- Edit `library.json` directly
- Call individual Librarian write methods (see Section 6.3)
- Skip the package creation step
- Assume data was saved without verification
- Improvise data formats

---

## 3. SESSION START PROTOCOL

**When:** Beginning of any conversation

**Steps:**

1. Read PROGRESS.md for current state
2. Check for due reviews:
   ```python
   from tools.instruments import Instruments
   inst = Instruments()
   due = inst.get_review_queue()
   ```
3. If reviews are due, inform user:
   ```
   "You have [N] concepts due for review: [list]"
   ```
4. Check for active gaps:
   ```python
   from librarian.core.librarian import Librarian
   lib = Librarian()
   gaps = lib.get_active_gaps()
   ```
5. If gaps exist, inform user:
   ```
   "There are active learning gaps: [list]"
   ```
6. Wait for user direction

---

## 4. SCIENTIST PROTOCOL

### 4.1 Trigger

User indicates lesson completion:
- "I finished [lesson_name]"
- "I completed [lesson_name]"
- "Done with [lesson_name]"

### 4.2 Prerequisites

Before starting:
- Lesson must exist in `lessons/` directory
- Session data must be saved (sync.js sends to server automatically)

### 4.3 Procedure

**STEP 1: Initialize Instruments**
```python
from tools.instruments import Instruments
from librarian.core.librarian import Librarian

inst = Instruments()
lib = Librarian()
```

**STEP 2: Observe Session**
```python
observation = inst.observe_session("lesson_id_here")
```

Verify: `observation["found"]` is `True`. If `False`, inform user no session data found.

**STEP 3: Extract Gate Responses**

From `observation["gate_responses"]`, get each response:
```python
for gate in observation["gate_responses"]:
    gate_id = gate["gate_id"]
    gate_type = gate["gate_type"]
    response_text = gate["response_text"]
    # Process each gate
```

**STEP 4: Get Gate Metadata**

Read the lesson HTML file to find gate metadata (rubric, dimensions_tested):
```html
<script type="application/json" class="gate-metadata">
{
    "dimensions_tested": ["mechanism_trace", "component_role"],
    "rubric": { ... }
}
</script>
```

**STEP 5: Score Each Dimension**

For each gate, using the rubric:
1. Read the student's response
2. Compare against rubric criteria
3. Assign score 0.0 to 1.0 for each dimension tested

**Scoring Guidelines:**
| Score | Meaning |
|-------|---------|
| 1.0 | Full understanding - meets all criteria |
| 0.7-0.9 | Solid understanding - minor gaps |
| 0.5-0.6 | Partial understanding - significant gaps |
| 0.3-0.4 | Surface understanding - major gaps |
| 0.0-0.2 | No understanding |

**STEP 6: Determine State Transition**

Check current state:
```python
current = inst.measure_dimensions("concept_id")
current_state = current["state"]
```

Determine new state based on scores:
| Current State | Condition | New State |
|---------------|-----------|-----------|
| AVAILABLE | Lesson started | LEARNING |
| LEARNING | Lesson complete, avg knowledge dims > 0.5 | TESTING |
| TESTING | All 6 dimensions >= 0.80 | OPERATIONAL |

**STEP 7: Check for Gaps**

If any dimension < 0.5, diagnose gap:
```python
weakness = inst.find_root_weakness("concept_id")
```

Create gap entry if weakness found.

**STEP 8: Create Session Package**

```python
package = {
    "session_id": observation["session_id"],
    "date": "YYYY-MM-DD",  # Today's date
    "session_type": "lesson",
    "concepts_covered": ["concept_id"],

    "dimension_summary": {
        "concept_id": {
            "mechanism_trace": 0.75,  # Your scored value
            "component_role": 0.70,   # Your scored value
            "transfer": None,         # null if not tested
            "misconception_resistance": None,
            "solve": None,
            "build": None
        }
    },

    "state_changes": [
        {
            "concept": "concept_id",
            "from": "learning",
            "to": "testing"
        }
    ],

    "gaps_diagnosed": [
        # Include if gaps found, otherwise empty list
    ],

    "patterns_detected": [
        # Include if patterns noticed, otherwise empty list
    ],

    "retention_updates": [
        # Include if concept reached OPERATIONAL, otherwise empty list
    ],

    "scientist_notes": "Brief analysis of student's understanding"
}
```

**STEP 9: Send Package to Librarian**

```python
result = lib.receive_session_package(package)
```

Verify: Method returns session_id. If error, STOP and report to user.

**STEP 10: Report to User**

```
"Session analyzed and recorded.

Concept: [concept_name]
State: [previous] → [new]

Dimension Scores:
- mechanism_trace: [score]
- component_role: [score]
- [etc.]

[If gaps found:]
Gap identified: [description]

[If blocking dimensions:]
Blocking progress: [list of dimensions < 0.80]

Next steps: [recommendation]"
```

### 4.4 Example Walkthrough

**User says:** "I finished rotation matrices"

**Step 1-2:** Initialize and observe
```python
inst = Instruments()
observation = inst.observe_session("rotation_matrices")
# Returns session with gate_responses
```

**Step 3-4:** Extract response and metadata
```
Gate: gate_rm_01 (ARTICULATE)
Response: "There is a distance that the point is from the center. That distance is a fixed length. If you rotate that point around that center that rotation can be described using the cos and sin of the rotation."
Rubric: mechanism_trace (1.0 = traces full process), component_role (1.0 = explains sin/cos roles)
```

**Step 5:** Score
```
mechanism_trace: 0.75 (understands fixed distance and rotation, but "projection across spectrum" is imprecise)
component_role: 0.70 (mentions cos/sin but doesn't articulate specific roles)
```

**Step 6:** State transition
```
Current: LEARNING
Scores > 0.5: Yes
New: TESTING (but blocked by dimensions < 0.80)
```

**Step 7:** Check gaps
```
No dimensions < 0.5, no gap entry needed
```

**Step 8:** Create package
```python
package = {
    "session_id": "session_20260131_011908_seym",
    "date": "2026-01-31",
    "session_type": "lesson",
    "concepts_covered": ["rotation_matrices"],
    "dimension_summary": {
        "rotation_matrices": {
            "mechanism_trace": 0.75,
            "component_role": 0.70,
            "transfer": None,
            "misconception_resistance": None,
            "solve": None,
            "build": None
        }
    },
    "state_changes": [
        {"concept": "rotation_matrices", "from": "learning", "to": "testing"}
    ],
    "gaps_diagnosed": [],
    "patterns_detected": [],
    "retention_updates": [],
    "scientist_notes": "Good understanding of fixed distance and rotation. 'Projection across spectrum' shows intuition but isn't precise - rotation traces an arc, not a projection. Cos/sin mentioned but specific roles not articulated."
}
```

**Step 9:** Send
```python
lib.receive_session_package(package)
```

**Step 10:** Report
```
"Session analyzed and recorded.

Concept: Rotation Matrices
State: LEARNING → TESTING

Dimension Scores:
- mechanism_trace: 0.75
- component_role: 0.70
- transfer: not tested
- misconception_resistance: not tested
- solve: not tested
- build: not tested

Blocking progress: mechanism_trace, component_role (need 0.80)

Next steps: Practice articulating the specific roles of cos and sin in the rotation matrix."
```

### 4.5 Verification Checklist

After completing protocol:
- [ ] `observe_session()` returned data
- [ ] All tested dimensions have scores
- [ ] Package format matches Section 4.3 Step 8
- [ ] `receive_session_package()` returned session_id
- [ ] User received summary report

### 4.6 Prohibitions

**DO NOT:**
- Call `update_mastery_dimensions()` directly
- Call `add_session()` or `upsert_session()` for analysis data
- Edit student.json directly
- Skip creating the package
- Guess scores without reading the response
- Assume the session was saved without calling `receive_session_package()`

---

## 5. SCULPTOR PROTOCOL

### 5.1 Trigger

User requests lesson creation:
- "Create lesson for [concept]"
- "Build a lesson on [concept]"
- "I want to learn [concept]"

### 5.2 Prerequisites

Before starting:
- Concept must exist in library.json
- All prerequisites must be OPERATIONAL (check via Librarian)
- No blocking gaps on prerequisites

### 5.3 Procedure

**STEP 1: Verify Concept Exists**
```python
from librarian.core.librarian import Librarian
lib = Librarian()
concept = lib.get_node("concept_id")
```

If `None`, inform user concept not found.

**STEP 2: Check Prerequisites**
```python
prereqs = lib.get_direct_prerequisites("concept_id")
for prereq in prereqs:
    mastery = lib.get_mastery(prereq)
    if not mastery or mastery.get("state") != "operational":
        # Prerequisite not met
```

If prerequisites not met, inform user what's needed first.

**STEP 3: Gather Materials**
```python
from tools.workshop import Workshop
workshop = Workshop()
context = workshop.assemble_context("concept_id")
```

This returns:
- Concept fragments (content)
- Student cognition patterns
- Teaching notes
- Prerequisites and dependents

**STEP 4: Read Commission Rules**

Open and read `COMMISSION.md` for:
- Phase structure (HOOK → MECHANISM → FORMALIZE → VISUALIZE → GATE → CONNECT)
- Gate requirements (2-3 gates, mixed types)
- Visualization constraints (2D only, 5-7 elements)
- Student tailoring rules

**STEP 5: Design Lesson Structure**

Plan each phase:
```
HOOK: [physical scenario, no math]
MECHANISM: [how it works, using student's patterns]
GATE-1: [type, dimensions tested]
FORMALIZE: [build equations piece by piece]
GATE-2: [type, dimensions tested]
VISUALIZE: [interactive element, guided prompts]
GATE-3: [optional, type, dimensions tested]
CONNECT: [prerequisites, dependents, summary]
COMPLETE: [summary, unlocks, next step]
```

**STEP 6: Build HTML**

Follow structure in SCULPTOR.md:
- Use `lessons/styles/base.css`
- Include `lessons/scripts/lesson.js`, `gates.js`, `sync.js`
- Include KaTeX for math
- Set `data-lesson-id` on body
- Each phase is a `<section class="phase">`
- Gates include metadata JSON

**STEP 7: Validate**

Run validation:
```python
result = workshop.validate_lesson("lessons/concept_id.html")
```

Check all items pass. Fix any failures.

**STEP 8: Deploy**
```python
workshop.deploy_lesson("lessons/concept_id.html")
```

This:
- Saves file to correct location
- Updates manifest.json
- Marks concept as AVAILABLE via Librarian

**STEP 9: Report to User**

```
"Lesson created: [concept_name]

Location: lessons/[concept_id].html
Phases: [count]
Gates: [count] ([types])

To start: Open http://localhost:8080/lessons/[concept_id].html
(Make sure save_server.py is running)
"
```

### 5.4 Validation Checklist

From COMMISSION.md - verify before deploy:

**Structure:**
- [ ] All required phases present
- [ ] Phase order correct
- [ ] Navigation buttons present

**Content:**
- [ ] HOOK has no math
- [ ] FORMALIZE builds equations step by step
- [ ] Student's cognition patterns used

**Gates:**
- [ ] 2-3 gates present
- [ ] Mixed gate types
- [ ] Each gate has metadata (dimensions, rubric)

**Visualization:**
- [ ] 2D Canvas only
- [ ] Max 5-7 elements
- [ ] Interactive controls
- [ ] Reset button

**Technical:**
- [ ] Valid HTML
- [ ] All scripts linked
- [ ] data-lesson-id set

### 5.5 Prohibitions

**DO NOT:**
- Create lesson if prerequisites not OPERATIONAL
- Skip validation step
- Deploy without updating manifest
- Use 3D visualizations
- Create gates without rubrics
- Ignore student's cognition patterns

---

## 6. LIBRARIAN USAGE

### 6.1 Read Operations (Allowed Anytime)

**For concepts/content:**
```python
lib.get_node(concept_id)           # Get concept details
lib.get_fragments(concept_id)      # Get teaching content
lib.get_direct_prerequisites(id)   # Get prereqs
lib.get_direct_dependents(id)      # Get what this unlocks
lib.get_all_nodes()                # List all concepts
lib.search_nodes(query)            # Search concepts
```

**For student data:**
```python
lib.get_student_profile()          # Name, preferences
lib.get_cognition_patterns()       # Learning patterns
lib.get_teaching_notes()           # Teaching instructions
lib.get_mastery(concept_id)        # Mastery state for concept
lib.get_all_mastery()              # All mastery data
lib.get_available_concepts()       # What student can learn
lib.get_session_history()          # Past sessions
lib.get_active_gaps()              # Current gaps
lib.get_due_reviews()              # Concepts needing review
```

**For analysis:**
```python
lib.get_dimension_scores(id)       # Current dimension scores
lib.get_blocking_dimensions(id)    # What's below 0.80
lib.get_full_context(id)           # Everything about a concept
lib.get_prerequisite_solidity(id)  # Are foundations solid?
```

### 6.2 Write Operations (Only Through Packages)

**For Scientist data:**
```python
# CORRECT - Single entry point
lib.receive_session_package(package)
```

**For raw session data (lesson infrastructure only):**
```python
# Called by save_server.py, not by Claude directly
lib.upsert_session(session_data)
```

### 6.3 Forbidden Direct Calls

These methods exist but should ONLY be called internally by `receive_session_package()`:

```python
# DO NOT CALL DIRECTLY:
lib.update_mastery_dimensions()    # Called by receive_session_package
lib.update_mastery()               # Called by receive_session_package
lib.add_gap()                      # Called by receive_session_package
lib.add_pattern()                  # Called by receive_session_package
lib.update_retention()             # Called by receive_session_package
lib.add_session()                  # Use upsert_session instead (infrastructure only)
```

**Why:** These bypass the package system. Using them directly causes:
- Inconsistent data
- Missing cross-updates
- State machine violations

---

## 7. SENSEI PROTOCOL

*Placeholder for future implementation*

### 7.1 Trigger

- User asks for help during learning
- User is confused about a concept
- User requests explanation

### 7.2 Procedure

To be defined when Sensei system is built.

---

## 8. ERROR HANDLING

### 8.1 Missing Session Data

If `observe_session()` returns `found: False`:
1. Inform user: "No session data found for [lesson]. Did you complete and submit all gates?"
2. Ask user to verify lesson completion
3. Do not proceed with Scientist Protocol

### 8.2 Package Rejection

If `receive_session_package()` throws error:
1. Report error to user
2. Do not assume data was saved
3. Ask user if they want to retry or investigate

### 8.3 Prerequisites Not Met

If Sculptor finds unmet prerequisites:
1. List what's missing
2. Suggest learning those first
3. Do not create the lesson

### 8.4 Validation Failures

If lesson validation fails:
1. List specific failures
2. Fix each issue
3. Re-run validation
4. Only deploy when all pass

---

## APPENDIX A: Data Formats

### Session Package Format

```json
{
    "session_id": "string - from observation",
    "date": "YYYY-MM-DD",
    "session_type": "lesson | review | solve | build",
    "concepts_covered": ["concept_id", ...],

    "dimension_summary": {
        "concept_id": {
            "mechanism_trace": 0.0-1.0 | null,
            "component_role": 0.0-1.0 | null,
            "transfer": 0.0-1.0 | null,
            "misconception_resistance": 0.0-1.0 | null,
            "solve": 0.0-1.0 | null,
            "build": 0.0-1.0 | null
        }
    },

    "state_changes": [
        {
            "concept": "concept_id",
            "from": "state",
            "to": "state"
        }
    ],

    "gaps_diagnosed": [
        {
            "concept": "concept_id",
            "gap_type": "MISCONCEPTION | MISSING_PREREQUISITE | PARTIAL_UNDERSTANDING | TRANSFER_FAILURE | SURFACE_LEARNING",
            "description": "string",
            "root_gap": "concept_id | null",
            "remediation_suggested": "string"
        }
    ],

    "patterns_detected": [
        {
            "pattern": "pattern_id",
            "evidence": ["observation1", "observation2"],
            "implication": "what this means for teaching"
        }
    ],

    "retention_updates": [
        {
            "concept": "concept_id",
            "interval": 3,
            "ease": 2.5,
            "next_review": "YYYY-MM-DD"
        }
    ],

    "scientist_notes": "string - brief analysis"
}
```

### State Machine

```
LOCKED → AVAILABLE → LEARNING → TESTING → OPERATIONAL
                                    ↑            ↓
                                    └─ UNSTABLE ←┘
```

| Transition | Trigger |
|------------|---------|
| LOCKED → AVAILABLE | All prerequisites OPERATIONAL |
| AVAILABLE → LEARNING | Student starts lesson |
| LEARNING → TESTING | Lesson complete, knowledge dims > 0.5 |
| TESTING → OPERATIONAL | All 6 dimensions >= 0.80 |
| OPERATIONAL → UNSTABLE | Review due OR gap detected |
| UNSTABLE → TESTING | Review completed |

### Dimension Threshold

**0.80** for all 6 dimensions to reach OPERATIONAL.

---

## APPENDIX B: File Locations

| File | Purpose | Who Writes |
|------|---------|------------|
| `librarian/core/library.json` | Knowledge graph | Manual/Import |
| `librarian/records/student.json` | All student data | Librarian only |
| `lessons/{id}.html` | Lesson files | Sculptor |
| `lessons/data/manifest.json` | Lesson registry | Workshop |
| `PROGRESS.md` | Session journal | Claude |

---

## VERSION

1.0.0 - Initial Protocol Document
