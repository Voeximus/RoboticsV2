# Sculptor Specification

**The Sculptor is Claude wearing a creative hat.** It reads `COMMISSION.md` and produces lesson artifacts.

---

## Design Philosophy: Preparation for Pressure

Lessons are not just "teaching" - they are **preparation for SOLVE and BUILD challenges**. The Sculptor must design lessons that build the foundation students need to handle intense testing.

### What Makes SOLVE Intense

- **Novel problem contexts** - situations not seen in lessons
- **No scaffolding** - student is on their own
- **Time pressure** (optional but real)
- **Pattern recognition required** - "what type of problem is this?"
- **Multi-step reasoning** without hand-holding

### What Makes BUILD Intense

- **Open-ended** - no single right answer
- **Design decisions** - student must choose approach
- **Integration** - multiple concepts must work together
- **Reality as judge** - it either works or it doesn't
- **Debugging/iteration** - when things break, student must fix them

### Lesson Responsibility by Dimension

| Dimension | Lesson Must Build | Why |
|-----------|-------------------|-----|
| `mechanism_trace` | Deep understanding of *how* it works | So student can reason through novel situations |
| `component_role` | *Why* each piece exists | So student knows what to include in a build |
| `transfer` | Multiple contexts and variations | So SOLVE problems aren't truly "novel" |
| `misconception_resistance` | Edge cases, common errors | So builds don't break on edge cases |

### The Depth Principle

**A lesson isn't done until the student has seen enough variation to handle novelty.**

This means:
- Don't just show one example - show multiple contexts
- Don't just explain the happy path - show what breaks
- Don't just teach the formula - teach when it applies and when it doesn't
- Each sub-topic should systematically cover different contexts and failure modes

### Sub-Topic Lesson Structure

Each concept is divided into sub-topics (defined in `library.json`). Each sub-topic lesson:
- Targets 2-3 specific dimensions (see `dimensions_targeted` in library.json)
- Is focused but comprehensive within its scope
- Builds on previous sub-topics (see `prerequisites`)
- Uses fragments assigned to that sub-topic (see `fragments`)

The progression pattern:
1. **First sub-topic** (foundations): mechanism_trace, component_role - build the mental model
2. **Middle sub-topics** (application): transfer, mechanism_trace - multiple contexts
3. **Later sub-topics** (mastery): misconception_resistance, edge cases, integration

---

## What the Sculptor Creates

| Artifact | When | Output |
|----------|------|--------|
| **Sub-Topic Lesson** | Student requests concept/sub-topic | `lessons/{concept_id}/{sub_topic_id}.html` |
| **Review Probe** | Retention scheduler flags concept | `lessons/reviews/{concept_id}_review_{n}.html` |
| **Remediation** | Gap Diagnoser identifies root cause | `lessons/remediation/{concept_id}_remediation.html` |

---

## Sculptor's Process

```
1. RECEIVE CONTEXT FROM WORKSHOP
   Workshop.assemble_context(concept_id, sub_topic_id) provides:
   - Sub-topic metadata (title, order, dimensions_targeted)
   - Assigned fragments for this sub-topic
   - Student profile (cognition patterns, teaching notes)
   - Prerequisites and what this unlocks
   - Mastery state (if remediation/review)

2. READ COMMISSION
   - Load rules from COMMISSION.md
   - Determine creation type (lesson/review/remediation)

3. DESIGN (following Design Philosophy above)
   - Plan phase content targeting dimensions_targeted
   - Use assigned fragments (not all concept fragments)
   - Design visualizations + guided prompts
   - Design gates that test targeted dimensions
   - Include multiple contexts for transfer
   - Include edge cases for misconception_resistance

4. BUILD
   - Generate HTML following structure below
   - Embed content, visualizations, gates
   - Match gate types to dimensions being tested

5. VALIDATE
   - Run validation checklist
   - Verify dimensions_targeted are actually tested
   - Ensure depth matches preparation-for-pressure principle

6. DEPLOY via Workshop
   Workshop.deploy_lesson(html, concept_id, sub_topic_id) handles:
   - Save to lessons/{concept_id}/{sub_topic_id}.html
   - Update manifest.json
   - Update student state
```

---

## Lesson HTML Structure

### Design Decisions

| Aspect | Decision |
|--------|----------|
| **Layout** | Stepped/paginated - one phase at a time, 100% focus |
| **Navigation** | Next/Back buttons; gates block progress until submitted |
| **Gate interaction** | Mixed by type (see Gate Response Formats below) |
| **After gate submit** | Acknowledge ("Response recorded"), then Next unlocks |
| **Visualization** | Explore + guided prompts; challenges live in GATE phase |
| **Progress indicator** | Minimal - current phase name only, no "step X of Y" |
| **Math rendering** | KaTeX (fast, lightweight, sufficient for robotics math) |
| **Styling** | Dark, focused, minimal - shared CSS variables with Hub |
| **Lesson completion** | Summary + what's unlocked + "tell Claude you're done" |
| **Data saving** | localStorage + auto-sync to student.json via local server + Librarian |
| **Device** | Desktop only (no responsive complexity) |

---

### Page Structure

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{sub_topic_title} | Sensei</title>
    <link rel="stylesheet" href="../styles/base.css">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.min.css">
</head>
<body data-lesson-id="{concept_id}" data-sub-topic-id="{sub_topic_id}">

    <!-- Current Phase Indicator (minimal) -->
    <header class="phase-indicator">
        <span class="phase-name">HOOK</span>
    </header>

    <!-- Phase Container - Only one visible at a time -->
    <main class="phase-container">

        <!-- Each phase is a section, hidden/shown via JS -->
        <section class="phase" data-phase="hook">
            <!-- Phase content -->
        </section>

        <section class="phase" data-phase="mechanism">
            <!-- Phase content -->
        </section>

        <!-- Gates are phases too -->
        <section class="phase gate" data-phase="gate-1" data-gate-id="gate_{id}_01" data-gate-type="ARTICULATE">
            <!-- Gate content -->
        </section>

        <!-- ... more phases ... -->

        <section class="phase" data-phase="complete">
            <!-- Completion screen -->
        </section>

    </main>

    <!-- Navigation - fixed at bottom -->
    <nav class="lesson-nav">
        <button id="btn-back" disabled>Back</button>
        <button id="btn-next">Next</button>
    </nav>

    <!-- Scripts -->
    <script src="https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.min.js"></script>
    <script src="../scripts/lesson.js"></script>
    <script src="../scripts/gates.js"></script>
    <script src="../scripts/sync.js"></script>
</body>
</html>
```

**Note:** KaTeX math is automatically rendered by `lesson.js` - all `<span class="math">` elements are processed on page load.

---

### Phase Content Templates

#### HOOK Phase
```html
<section class="phase" data-phase="hook">
    <div class="phase-content">
        <h1>{concept_title}</h1>
        <!-- Physical scenario, no math -->
        <!-- Creates curiosity/tension -->
        <!-- 2-3 paragraphs max -->
    </div>
</section>
```

#### MECHANISM Phase
```html
<section class="phase" data-phase="mechanism">
    <div class="phase-content">
        <h2>How It Works</h2>
        <!-- Physical-first explanation -->
        <!-- Uses student's cognition patterns -->
        <!-- Builds mental model step by step -->
    </div>
</section>
```

#### FORMALIZE Phase
```html
<section class="phase" data-phase="formalize">
    <div class="phase-content">
        <h2>The Mathematics</h2>
        <!-- Build equations piece by piece -->
        <!-- Each symbol grounded in physical meaning -->
        <!-- KaTeX renders math: <span class="math">x' = x \cos\theta - y \sin\theta</span> -->
    </div>
</section>
```

#### VISUALIZE Phase
```html
<section class="phase" data-phase="visualize">
    <div class="phase-content">
        <h2>See It</h2>

        <div class="visualization">
            <canvas id="viz-{concept_id}" width="600" height="400"></canvas>
            <div class="viz-controls">
                <!-- Sliders, buttons -->
            </div>
        </div>

        <!-- Guided prompts (not scored, builds intuition) -->
        <div class="guided-prompts">
            <div class="prompt" data-prompt="1">
                <p>Set θ to 90°. What happens to the x-coordinate?</p>
            </div>
        </div>
    </div>
</section>
```

#### GATE Phase
```html
<section class="phase gate" data-phase="gate-1" data-gate-id="gate_{id}_01" data-gate-type="ARTICULATE">
    <div class="phase-content">
        <h2>Check Your Understanding</h2>

        <div class="gate-prompt">
            <!-- The question -->
        </div>

        <div class="gate-response">
            <!-- Response format depends on gate type (see below) -->
        </div>

        <button class="gate-submit" onclick="submitGate('gate_{id}_01')">Submit</button>

        <div class="gate-acknowledge" hidden>
            <p>Response recorded.</p>
        </div>
    </div>

    <!-- Hidden metadata for Scientist -->
    <script type="application/json" class="gate-metadata">
    {
        "dimensions_tested": ["mechanism_trace", "component_role"],
        "rubric": {
            "1.0": "Full understanding: [criteria]",
            "0.7": "Partial understanding: [criteria]",
            "0.4": "Surface understanding: [criteria]",
            "0.0": "No understanding: [criteria]"
        }
    }
    </script>
</section>
```

#### CONNECT Phase
```html
<section class="phase" data-phase="connect">
    <div class="phase-content">
        <h2>The Bigger Picture</h2>

        <div class="summary">
            <h3>What You Learned</h3>
            <ul>
                <!-- 2-3 key takeaways -->
            </ul>
        </div>

        <div class="connections">
            <div class="prereqs">
                <h3>This Built On</h3>
                <ul><!-- Links to prerequisites --></ul>
            </div>
            <div class="unlocks">
                <h3>This Unlocks</h3>
                <ul><!-- Links to dependent concepts --></ul>
            </div>
        </div>
    </div>
</section>
```

#### COMPLETE Phase (End Screen)

The COMPLETE phase shows a summary. The nav bar **Complete** button (which replaces "Next" on the final phase) copies the Scientist Protocol message to clipboard. The message is invisible to the student - they just click and paste to Claude.

```html
<section class="phase" data-phase="COMPLETE">
    <div class="phase-content completion-screen">
        <h1>Sub-Topic Complete</h1>

        <div class="summary-card">
            <h3>{Sub-topic Title}</h3>
            <p>Brief summary of what was learned.</p>
        </div>

        <p id="complete-feedback" style="text-align: center; margin-top: 30px; color: var(--text-muted);">
            Click <strong>Complete</strong> below to copy the protocol message.
        </p>
    </div>
</section>
```

**What happens when Complete is clicked (nav bar button):**
1. `completeLesson()` (gates.js) generates the protocol message
2. Message is copied to clipboard
3. Nav button shows "Copied!" and turns green
4. Feedback text updates to "Protocol copied. Paste to Claude."
5. Final sync is triggered

**Protocol Message Format** (auto-generated, not visible to student):
```
SCIENTIST PROTOCOL — LESSON COMPLETE

Concept: {lesson_id}
Sub-topic: {sub_topic_id}
Session: {session_id}

BEFORE YOU RESPOND:
1. Read librarian/records/student.json (find session: {session_id})
2. Read lessons/{lesson_id}/{sub_topic_id}.html (get gate rubrics)

EXECUTE:
1. Score each gate response against its rubric (0.0-1.0)
2. Update mastery.{lesson_id}.dimensions with new scores
3. Mark sub_topics.{sub_topic_id} as completed with scores
4. If any dimension < 0.5 → create gap entry in gaps.active
5. Update state if needed (AVAILABLE→LEARNING→TESTING→OPERATIONAL)
6. Add scientist_notes and dimension_summary to the session

PERSIST & CONFIRM:
□ Dimensions: {dimension}=___, ...
□ Gaps logged: ___ (none / gap IDs)
□ State: ___ → ___
□ student.json UPDATED: YES / NO
```

This ensures Claude:
- Has all context needed (concept, session, file locations)
- Knows exactly what steps to execute
- Must confirm the persist step explicitly (anti-drift mechanism)

---

### Gate Types and Dimensions

**Design gates to match the dimensions being tested:**

| Dimension | Primary Gate Type | What It Tests |
|-----------|------------------|---------------|
| `mechanism_trace` | ARTICULATE | Can student explain *how* it works? |
| `component_role` | ARTICULATE, TRACE | Does student know *why* each piece exists? |
| `transfer` | TRANSFER | Can student apply to new contexts? |
| `misconception_resistance` | BREAK_IT | Does student understand edge cases and limits? |
| `solve` | (Future SOLVE challenges) | Can student solve under pressure? |
| `build` | (Future BUILD challenges) | Can student construct working implementations? |

When designing a sub-topic lesson, check `dimensions_targeted` and use the appropriate gate types.

---

### Gate Response Formats

Each gate type has its own response UI:

#### ARTICULATE (Free Text)
```html
<div class="gate-response" data-type="articulate">
    <label>Explain in your own words:</label>
    <textarea id="response-gate-01" rows="6" placeholder="Type your explanation..."></textarea>
</div>
```

#### TRACE (Step-by-Step Fields)
```html
<div class="gate-response" data-type="trace">
    <label>Walk through each step:</label>
    <div class="step-field">
        <span class="step-label">Step 1:</span>
        <input type="text" id="response-gate-02-step1" placeholder="First...">
    </div>
    <div class="step-field">
        <span class="step-label">Step 2:</span>
        <input type="text" id="response-gate-02-step2" placeholder="Then...">
    </div>
    <div class="step-field">
        <span class="step-label">Step 3:</span>
        <input type="text" id="response-gate-02-step3" placeholder="Finally...">
    </div>
</div>
```

#### TRANSFER (Scenario + Response)
```html
<div class="gate-response" data-type="transfer">
    <div class="scenario">
        <p><strong>New scenario:</strong> {different context}</p>
    </div>
    <label>How would you apply what you learned?</label>
    <textarea id="response-gate-03" rows="6" placeholder="In this case..."></textarea>
</div>
```

#### BREAK_IT (What If + Response)
```html
<div class="gate-response" data-type="break_it">
    <div class="what-if">
        <p><strong>What if:</strong> {something changes}?</p>
    </div>
    <label>What would happen and why?</label>
    <textarea id="response-gate-04" rows="6" placeholder="If that changed..."></textarea>
</div>
```

---

## Data Saving Architecture

### Flow

```
Student interacts with gate
         ↓
Submit button clicked
         ↓
gates.js saves to localStorage (immediate, resilient)
         ↓
sync.js sends to local server endpoint (background)
         ↓
Server calls Librarian.add_session() → writes to student.json
         ↓
On lesson complete: all data already persisted
         ↓
Student tells Claude → Scientist reads via Instruments → Librarian → student.json
```

### localStorage Structure

```javascript
// Key: gates_{lesson_id}
{
    "lesson_id": "rotation_matrices",
    "started_at": "2026-01-30T14:00:00Z",
    "gates": [
        {
            "gate_id": "gate_rm_01",
            "type": "ARTICULATE",
            "response": "The rotation matrix takes...",
            "attempts": 1,
            "submitted_at": "2026-01-30T14:15:00Z"
        }
    ],
    "viz_interactions": [
        {
            "phase": "visualize",
            "prompt_completed": ["1", "2"],
            "interactions": 12
        }
    ]
}
```

### Sync Endpoint

```python
# Simple Python server (save_server.py)
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json

class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/api/save':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data)

            # Use Librarian to save session (single source of truth)
            from librarian import Librarian
            lib = Librarian()
            session_id = lib.add_session(data)

            self.send_response(200)
            self.end_headers()
            self.wfile.write(f'{{"status": "saved", "session_id": "{session_id}"}}'.encode())
            return

        super().do_POST()

HTTPServer(('localhost', 8080), Handler).serve_forever()
```

### Session Data Structure (stored in student.json)

The Librarian's `add_session()` stores data in this format:

```json
{
    "session_id": "session_20260130_143000",
    "lesson_id": "rotation_matrices",
    "concepts": ["rotation_matrices"],
    "timestamp": "2026-01-30T14:00:00Z",
    "completed_at": "2026-01-30T14:45:00Z",
    "gate_responses": [
        {
            "gate_id": "gate_rm_01",
            "gate_type": "ARTICULATE",
            "concept_id": "rotation_matrices",
            "response": "The rotation matrix takes an input vector...",
            "attempt": 1,
            "phase": "GATE"
        },
        {
            "gate_id": "gate_rm_02",
            "gate_type": "TRACE",
            "concept_id": "rotation_matrices",
            "response": {
                "step1": "Start with the original point (x, y)",
                "step2": "Multiply by the rotation matrix",
                "step3": "Get the new coordinates (x', y')"
            },
            "attempt": 2,
            "phase": "GATE"
        }
    ],
    "navigation": {
        "back_count": 1,
        "revisits": ["MECHANISM"]
    }
}
```

---

## Visualization Generation

### Approach: Templated + Custom

The Sculptor uses visualization templates for common patterns, with custom code for concept-specific behavior.

### Common Templates

| Template | Use For |
|----------|---------|
| `point-transform` | Showing transformation of a point |
| `vector-field` | Showing direction/magnitude relationships |
| `slider-param` | Parameter exploration |
| `before-after` | Comparing states |
| `step-through` | Sequential process |

### Visualization Requirements

From COMMISSION.md:
- 2D Canvas only (no 3D)
- Max 5-7 visual elements
- Interactive controls (sliders, draggable points)
- Clear labels on all elements
- Reset button always present
- Dark theme compatible (light elements on dark background)

### Guided Prompts (in VISUALIZE phase)

Not scored. Purpose is directed attention:

```html
<div class="guided-prompts">
    <div class="prompt" data-prompt="1">
        <p>Set θ to 90°. What happens to the x-coordinate?</p>
        <button onclick="markPromptDone(1)">I noticed it</button>
    </div>
    <div class="prompt" data-prompt="2">
        <p>Now try θ = 180°. Where does the point end up?</p>
        <button onclick="markPromptDone(2)">I see it</button>
    </div>
</div>
```

Challenges that test understanding belong in the GATE phase, not here.

---

## Creation Type Templates

### Sub-Topic Lesson

Standard structure:
```
HOOK → MECHANISM → GATE-1 → FORMALIZE → GATE-2 → VISUALIZE → CONNECT → COMPLETE
```

For sub-topics with `dimensions_targeted` including transfer or misconception_resistance:
```
HOOK → MECHANISM → GATE-1 → FORMALIZE → VISUALIZE → TRANSFER/BREAK_IT GATE → CONNECT → COMPLETE
```

**Guidelines:**
- 2-3 gates matching dimensions_targeted
- Use fragments assigned to this sub-topic (from library.json)
- Include at least one visualization with guided prompts
- HOOK should connect to previous sub-topic if not first in sequence
- CONNECT should preview next sub-topic if not last in sequence

### Review Probe

Minimal structure:
```
REMINDER → GATE-1 → GATE-2 → COMPLETE
```

- Brief reminder (1 paragraph, no full re-teaching)
- 1-2 targeted gates (focus on weakest dimensions from original learning)
- No new content

### Remediation Lesson

Focused structure:
```
HOOK (addresses misconception) → MECHANISM (fills gap) → GATE → CONNECT (back to original) → COMPLETE
```

- HOOK directly addresses the specific gap/misconception
- MECHANISM focuses on what was missing
- Gate specifically tests the gap
- CONNECT links back to the concept that revealed the gap

---

## Styling System

### Design Tokens (CSS Variables)

Theme: **Crimson/Gold** with Rajdhani font. Dark, focused, minimal.

```css
:root {
    /* Colors - Dark Theme (Void/Crimson/Gold) */
    --bg-primary: #08090c;          /* void */
    --bg-secondary: #0e1014;        /* night */
    --bg-tertiary: #14171c;
    --text-primary: #e2e0dc;        /* paper */
    --text-secondary: #8a8680;
    --text-muted: #4a4844;
    --accent-red: #c41e3a;          /* crimson */
    --accent-red-glow: rgba(196, 30, 58, 0.25);
    --accent-gold: #c4a35a;         /* gold (gates, highlights) */
    --signal-blue: #3a7ca5;
    --success: #4a8c5a;
    --border: rgba(196, 30, 58, 0.12);
    --grid: rgba(196, 30, 58, 0.03);

    /* Typography */
    --font-body: 'Rajdhani', sans-serif;
    --font-mono: 'JetBrains Mono', 'Consolas', monospace;

    --text-xs: 0.75rem;
    --text-sm: 0.875rem;
    --text-base: 1rem;
    --text-lg: 1.25rem;
    --text-xl: 1.5rem;
    --text-2xl: 2rem;
    --text-3xl: 2.5rem;

    /* Spacing */
    --space-xs: 0.25rem;
    --space-sm: 0.5rem;
    --space-md: 1rem;
    --space-lg: 1.5rem;
    --space-xl: 2rem;
    --space-2xl: 3rem;

    /* Layout */
    --content-max-width: 800px;
    --nav-height: 60px;
}
```

### Visual Features

- **Subtle grid pattern** - Crimson lines on void background
- **Corner glow** - Red accent in top-left
- **Phase borders** - Left border with gold accent at top
- **Gate styling** - Gold left border (distinguishes from regular phases)
- **Buttons** - Red background with hover glow

### Text Emphasis for Attention Mapping

Use semantic emphasis to guide the student's eye:

| Element | Color | Use For |
|---------|-------|---------|
| `<strong>` | Gold | Keywords, important terms the student should remember |
| `<em>` | Bright white | Subtle emphasis, contrast within a sentence |
| `.keyword` | Gold + subtle bg | Maximum emphasis for core concepts |
| `.concept` | Red | Concept names, cross-references |
| `.term` | Blue | Technical terms, inline formulas |

Example:
```html
<p>The <strong>unit circle</strong> is the foundation. Its <em>radius is always 1</em>,
which means <strong>cosine</strong> directly gives you the x-coordinate.</p>
```

### File Structure

```
lessons/
├── styles/
│   └── base.css              # Complete design system (variables, reset, all components)
├── scripts/
│   ├── lesson.js             # Navigation, phase management, KaTeX rendering
│   ├── gates.js              # Gate submission, response capture
│   └── sync.js               # localStorage + server sync (→ Librarian → student.json)
├── data/
│   └── manifest.json         # Available lessons registry
│
├── {concept_id}/             # One directory per concept
│   ├── {sub_topic_1}.html    # First sub-topic lesson
│   ├── {sub_topic_2}.html    # Second sub-topic lesson
│   └── ...
│
├── reviews/
│   └── {concept_id}_review_{n}.html
│
└── remediation/
    └── {concept_id}_remediation.html

save_server.py                # HTTP server for serving lessons and persisting data
# Note: Student progress + gate responses → librarian/records/student.json (single source of truth)
```

---

## Validation Checklist

Before deploying, the Sculptor verifies:

### Structure
- [ ] All required phases present (for creation type)
- [ ] Phase order is correct
- [ ] Only one phase visible at a time (stepped layout)
- [ ] Navigation buttons present and functional

### Content
- [ ] HOOK has no math symbols
- [ ] FORMALIZE has KaTeX-wrapped equations
- [ ] Each gate has metadata (dimensions, rubric)
- [ ] CONNECT has prerequisite and dependent links
- [ ] COMPLETE has summary + protocol-section with copy button

### Gates
- [ ] 2-3 gates for full lesson (1-2 for review)
- [ ] Mixed gate types
- [ ] Response format matches gate type
- [ ] Submit button triggers correct function
- [ ] Acknowledge message appears after submission

### Visualization
- [ ] Canvas element present
- [ ] Max 5-7 visual elements
- [ ] Controls are labeled
- [ ] Reset button exists
- [ ] Guided prompts present (not challenges)
- [ ] Dark theme compatible

### Technical
- [ ] Valid HTML
- [ ] All IDs unique
- [ ] KaTeX CSS/JS linked
- [ ] lesson.js, gates.js, sync.js linked
- [ ] data-lesson-id set on body
- [ ] Gate metadata is valid JSON

### Data
- [ ] localStorage key matches lesson ID
- [ ] Sync endpoint path is correct

---

## Files the Sculptor Reads

| File | Purpose |
|------|---------|
| `COMMISSION.md` | Static rules for phases, gates, visualizations |
| `librarian/core/library.json` | Concept content (fragments, edges) |
| `librarian/records/student.json` | Student profile, cognition, mastery, sessions, gaps |

## Files the Sculptor Writes

| File | Purpose |
|------|---------|
| `lessons/{concept_id}/{sub_topic_id}.html` | Sub-topic lesson |
| `lessons/reviews/{concept_id}_review_{n}.html` | Review probe |
| `lessons/remediation/{concept_id}_remediation.html` | Remediation lesson |
| `lessons/data/manifest.json` | Update with new entry |

---

## Version

2.0.0 - Sub-topic architecture + SOLVE/BUILD preparation philosophy
1.0.0 - Initial Sculptor Specification (design decisions made with user input)
