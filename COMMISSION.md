# Commission Contract

**The static rules governing lesson creation. The Sculptor reads this before creating any artifact.**

---

## Deployment

### File Locations

| Artifact | Path | Example |
|----------|------|---------|
| Lessons | `lessons/{concept_id}/{sub_topic_id}.html` | `lessons/rotation_matrices/2d_rotation.html` |
| Reviews | `lessons/{concept_id}/reviews/{sub_topic_id}_review_{n}.html` | `lessons/trigonometry/reviews/trig_ratios_review_001.html` |
| Remediation | `lessons/{concept_id}/remediation/{sub_topic_id}_remediation.html` | `lessons/trigonometry/remediation/trig_ratios_remediation.html` |
| Manifest | `lessons/data/manifest.json` | - |
| Student Data | `librarian/records/student.json` | Via Librarian API |

### Naming Conventions

- Use concept_id from library.json (snake_case)
- Reviews are numbered sequentially: `_review_001`, `_review_002`
- Remediation lessons target root gap, not surface concept

### After Creation

1. Update `manifest.json` with new lesson entry
2. Update student mastery state via Librarian (marks concept AVAILABLE)
3. Lesson is now visible in Hub

---

## Lesson Structure

Every full lesson follows this phase order. Phases cannot be skipped (except as noted for reviews/remediation).

```
HOOK → MECHANISM → FORMALIZE → VISUALIZE → GATE → CONNECT
```

### HOOK Phase

**Purpose:** Create curiosity through physical scenario. Ground the abstract in reality.

**Rules:**
- Start with a physical, tangible scenario
- NO math yet - pure intuition
- Ask a question that creates tension ("What would happen if...?")
- Connect to something the student can see, touch, or imagine building
- Keep it brief - 2-3 short paragraphs max

**Example opening:**
> "Imagine you're controlling a robot arm. You want it to rotate 45 degrees. But rotate around what? And which direction is positive? Before we can command rotation, we need a way to describe it precisely..."

**Anti-patterns (don't do this):**
- Starting with "A rotation matrix is defined as..."
- Jumping straight to equations
- Abstract descriptions without physical grounding

---

### MECHANISM Phase

**Purpose:** Explain HOW it works. Build the mental model.

**Rules:**
- Lead with physical mechanism, not formula
- Use the student's cognition patterns (from Records):
  - `physical_first` → Start with what you can see/touch
  - `construction` → Use building metaphors ("foundation", "stack", "construct")
  - `music_symphony` → Use musical metaphors for mathematical flow
  - `chaos_order` → Frame as balance between chaos and order
- Trace cause → effect relationships
- Use analogies that connect to prior knowledge
- Build up complexity gradually

**Structure:**
1. The simplest case (what's the core idea?)
2. Why it works (the underlying principle)
3. What each part contributes (component roles)
4. How parts interact (the mechanism)

**Anti-patterns:**
- Explaining WHAT without WHY
- Assuming understanding without building to it
- Using jargon before defining it physically

---

### FORMALIZE Phase

**Purpose:** Translate the mechanism into precise mathematical language.

**Rules:**
- **NEVER drop a full equation without building to it**
- Order: Definition → Equation → Derivation
- Each symbol must be grounded in the physical mechanism first
- Show where each piece comes from
- Connect back to the MECHANISM phase constantly

**Building an equation:**
```
1. "We need to track the x and y coordinates..."
2. "The new x depends on the old x and y, scaled by how much we rotate..."
3. "That scaling is exactly what cosine and sine give us..."
4. "So: x' = x·cos(θ) - y·sin(θ)"
5. "Let's verify: when θ=0, we get x'=x (no rotation). ✓"
```

**For derivations:**
- Show each step
- Explain WHY each manipulation is valid
- Use the student's patterns (music_symphony → "resolving" to the final form)

**Anti-patterns:**
- "The rotation matrix is: [matrix]" (no buildup)
- Skipping steps ("it can be shown that...")
- Formulas without physical meaning attached

---

### VISUALIZE Phase

**Purpose:** Make the abstract visible. Let the student interact and see cause → effect.

**Rules:**
- **2D Canvas ONLY** (no 3D libraries)
- **Maximum 5-7 visual elements** (points, vectors, arcs, etc.)
- Each visualization illuminates ONE concept
- Must be interactive where possible (sliders, draggable points)
- Show cause → effect: when input changes, output changes visibly

**Required elements:**
- Clear labels on all elements
- Color coding with legend if multiple elements
- Controls that let student experiment
- State that persists during interaction (no flicker/reset)

**Visualization types:**
| Type | Use for |
|------|---------|
| Point trajectory | Showing how a point moves through transformation |
| Vector field | Showing direction/magnitude relationships |
| Before/After | Showing transformation results |
| Interactive slider | Letting student control a parameter |
| Step-through | Breaking a process into discrete steps |

**Anti-patterns:**
- Too many elements (cognitive overload)
- Static images when interaction would help
- Visualization that doesn't connect to the math
- 3D when 2D suffices

---

### GATE Phase

**Purpose:** Measure understanding. Provide data for the Scientist.

**Rules:**
- **2-3 gates per full lesson**
- **Mix of gate types required** (not all the same type)
- Each gate declares which dimensions it tests
- Include rubric for Scientist to score against
- Gates should feel like natural checkpoints, not tests

**Gate placement:**
- After MECHANISM (check understanding before formalizing)
- After FORMALIZE (check mathematical understanding)
- After VISUALIZE (check integration of visual + formal)

**See Gate Specification section for types and format.**

---

### CONNECT Phase

**Purpose:** Place this concept in the larger knowledge graph. Show what it enables.

**Rules:**
- Link backward: "This builds on [prerequisites]"
- Link forward: "This unlocks [dependents]"
- Show the concept's role in the larger goal (building a robot)
- Create anticipation for what's next

**Structure:**
1. Summary of what was learned (2-3 bullets)
2. How it connects to what came before
3. What it makes possible next
4. Optional: Real-world application teaser

**Anti-patterns:**
- Ending abruptly after gates
- Not connecting to the larger journey
- Listing too many connections (focus on 2-3 key ones)

---

## Visualization Constraints

### Technical Requirements

```
Canvas: 2D only (HTML5 Canvas or SVG)
Max elements: 5-7 visible at once
Interaction: Sliders, draggable points, buttons
Animation: Smooth transitions, no jarring jumps
State: Maintain state during interaction
```

### Design Requirements

| Requirement | Specification |
|-------------|---------------|
| Background | Clean, minimal (light or dark based on Hub theme) |
| Colors | High contrast, colorblind-friendly palette |
| Labels | Always visible, never overlapping |
| Controls | Clearly labeled, intuitive range |
| Reset | Always provide reset button |

### Element Limits

Each visualization should have:
- 1-2 primary elements (the focus)
- 2-3 supporting elements (context)
- 1-2 control elements (interaction)

If you need more, split into multiple visualizations.

---

## Gate Specification

### Gate Types

| Type | Purpose | Tests Dimensions |
|------|---------|------------------|
| **ARTICULATE** | Explain in your own words | mechanism_trace, component_role |
| **TRANSFER** | Apply to new context | transfer |
| **BREAK_IT** | What happens if X changes? | mechanism_trace, misconception_resistance |
| **TRACE** | Walk through step by step | mechanism_trace, component_role |

### Gate Format

Every gate must include:

```html
<gate id="gate_{concept}_{n}" type="{TYPE}">
  <prompt>
    <!-- The question/challenge for the student -->
  </prompt>

  <response-area>
    <!-- text-input | multiple-choice | canvas-interaction -->
  </response-area>

  <metadata>
    <dimensions-tested>["mechanism_trace", "transfer"]</dimensions-tested>
    <rubric>
      <score value="1.0">Full understanding: [criteria]</score>
      <score value="0.7">Partial understanding: [criteria]</score>
      <score value="0.4">Surface understanding: [criteria]</score>
      <score value="0.0">No understanding: [criteria]</score>
    </rubric>
  </metadata>
</gate>
```

### Rubric Guidelines

Each rubric level must be:
- **Observable** (based on what student says/does, not inferred)
- **Distinct** (clear difference between levels)
- **Actionable** (Scientist can match response to level)

**Example rubric for ARTICULATE gate on rotation matrices:**

| Score | Criteria |
|-------|----------|
| 1.0 | Correctly explains: input vector → matrix multiply → output vector, AND names role of sin/cos |
| 0.7 | Explains transformation process but imprecise about sin/cos roles |
| 0.4 | Knows "it rotates things" but can't trace mechanism |
| 0.0 | Cannot explain how rotation matrix operates |

### Response Capture

Gate responses are saved to `student.json` via the Librarian (single source of truth):

```json
{
  "lesson_id": "rotation_matrices",
  "gate_responses": [
    {
      "gate_id": "gate_rm_01",
      "gate_type": "ARTICULATE",
      "concept_id": "rotation_matrices",
      "response": "The student's actual response text...",
      "attempt": 1,
      "phase": "GATE"
    }
  ]
}
```

The sync server passes data to the Librarian. The Sculptor just creates the gate structure.

---

## Student Tailoring

### Using Cognition Patterns

The Sculptor must read the student's cognition patterns from Records and adapt content accordingly.

| Pattern | How to Use |
|---------|------------|
| `physical_first` | Lead every explanation with tangible, physical scenarios. "Imagine holding..." |
| `construction` | Use building metaphors. "Foundation", "stack on top of", "construct from pieces" |
| `music_symphony` | Describe mathematical derivations as musical progressions. "This resolves to..." |
| `chaos_order` | Frame concepts as balance. "Without this constraint, chaos. With it, controlled motion." |
| `vector_space` | Describe transformations as movement through space. "The point travels along..." |
| `questions_navigation` | Frame sections as answering questions. "The question is: how do we...?" |
| `bottom_up` | Start with simplest case, build complexity. "In the simplest case... now add..." |
| `transformation` | Focus on change, not static states. "What changes? How? Why?" |

### Primary Patterns

The student's `primary_patterns` (usually 3-4) should dominate the lesson's framing. Secondary patterns can appear but shouldn't conflict with primary ones.

### Teaching Notes

Always check `teaching_notes` in Records. These are specific instructions that override general patterns.

---

## Creation Types

### New Lesson

**Scope:** Full lesson with all phases

**Include:**
- All 6 phases (HOOK → CONNECT)
- 2-3 gates (mixed types)
- At least 1 interactive visualization
- Full formalization

**When:** Student requests new concept, no blocking gaps or reviews

---

### Review Probe

**Scope:** Minimal assessment to check retention

**Include:**
- Brief hook (1 paragraph reminder)
- 1-2 targeted gates
- NO new content
- NO full formalization (reference only)

**Skip:**
- Full MECHANISM (brief reminder only)
- Full FORMALIZE (reference existing knowledge)
- CONNECT (already established)

**Target:**
- Gates should test dimensions that were weakest in original learning
- Or test dimensions most likely to decay (typically: transfer, solve)

**When:** Retention scheduler flags concept for review

---

### Remediation Lesson

**Scope:** Focused lesson on specific gap

**Include:**
- HOOK that addresses the specific misconception or gap
- MECHANISM focused on what's missing
- Gates that specifically test the gap area
- CONNECT back to the concept that revealed the gap

**Adapt based on gap type:**

| Gap Type | Focus |
|----------|-------|
| MISCONCEPTION | Directly address the wrong mental model. Show why it fails. |
| MISSING_PREREQUISITE | Teach the prerequisite, then connect to target concept. |
| PARTIAL_UNDERSTANDING | Fill in the missing pieces, don't re-teach everything. |
| TRANSFER_FAILURE | More examples of application. Different contexts. |
| SURFACE_LEARNING | Deeper mechanism work. More "why" less "what". |

**When:** Gap Diagnoser identifies root cause needing remediation

---

## Validation Checklist

Before finalizing any lesson, the Sculptor verifies:

### Structure
- [ ] All required phases present (or intentionally skipped for review/remediation)
- [ ] Phase order is correct
- [ ] No phase is empty

### Content
- [ ] HOOK starts with physical scenario, no math
- [ ] MECHANISM uses student's cognition patterns
- [ ] FORMALIZE builds equations piece by piece
- [ ] No equation appears without buildup

### Visualization
- [ ] 2D Canvas only
- [ ] Max 5-7 elements per visualization
- [ ] Interactive controls present
- [ ] Labels are clear

### Gates
- [ ] 2-3 gates for full lesson (1-2 for review)
- [ ] Mixed gate types
- [ ] Each gate has metadata with dimensions + rubric
- [ ] Response area allows free-form or structured input

### Tailoring
- [ ] Content uses student's primary cognition patterns
- [ ] Teaching notes are respected
- [ ] Explanations match student's level

### Deployment
- [ ] File saved to correct location
- [ ] manifest.json updated
- [ ] Student state updated via Librarian

---

## Version

1.0.0 - Initial Commission Contract
