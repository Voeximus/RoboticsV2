# SENSEI: AI-Integrated Learning System

A complete educational platform for robotics, designed without writing code. Built by specifying system architecture and using AI (Claude) as the execution engine.

**This project demonstrates a new pattern for building software: specification-driven development with AI as the runtime.**

---

## What This Is

A working educational system with:
- **74 robotics concepts** organized in a prerequisite graph
- **468 teaching fragments** (intuitions, definitions, equations, examples)
- **6-dimensional understanding model** (not just "did you learn it")
- **Spaced repetition** with gap diagnosis
- **Beautiful visual interface** (Hub with three worlds)
- **Complete lesson infrastructure** (CSS, JS, server, persistence)

But more importantly, this is a demonstration of **patterns for integrating AI into systems**:

| Pattern | What It Solves |
|---------|----------------|
| Protocol documents as executable specs | AI drifts and forgets. Protocols are programs it follows. |
| Role-based agents (Hats) | One AI, multiple distinct behaviors triggered by context. |
| Package system (Contracts) | Forcing functions that prevent wrong outputs. |
| State/execution separation | AI is stateless. JSON holds truth. Survives context loss. |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                          HUB                                 │  ← Visual interface
│  ┌─────────────────────────────────────────────────────┐    │
│  │                  COURTYARD                           │    │
│  │         (animated landing - choose your path)        │    │
│  └────────────┬────────────────┬───────────────┬───────┘    │
│               ↓                ↓               ↓             │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────┐    │
│  │    JOURNEY     │  │    LIBRARY     │  │  CHRONICLE  │    │
│  │ (learn/create) │  │   (explore)    │  │  (reflect)  │    │
│  └────────────────┘  └────────────────┘  └─────────────┘    │
├─────────────────────────────────────────────────────────────┤
│                     AI AGENTS (Hats)                         │
│            ┌──────────────────────────────────┐             │
│            │  SCULPTOR    │    SCIENTIST      │             │
│            │  (creates)   │    (measures)     │             │
│            └──────────────────────────────────┘             │
├─────────────────────────────────────────────────────────────┤
│                        TOOLS                                 │
│            ┌──────────────────────────────────┐             │
│            │  Workshop    │   Instruments     │             │
│            │  (3 tools)   │   (7 methods)     │             │
│            └──────────────────────────────────┘             │
├─────────────────────────────────────────────────────────────┤
│                       LIBRARIAN                              │
│            ┌─────────────┬─────────────────┐                │
│            │   STACKS    │     RECORDS     │                │
│            │ (knowledge) │    (student)    │                │
│            └─────────────┴─────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

---

## The Key Patterns

### 1. Protocol Documents as Executable Specifications

See [PROTOCOL.md](PROTOCOL.md) - this isn't documentation, it's a program Claude executes:

```markdown
## SCIENTIST PROTOCOL

TRIGGER: "I finished [lesson_name]" or "Analyze my session"

EXECUTE:
1. Read the session from student.json
2. For each gate response, score dimensions 0.0-1.0
3. Create session_package with exact field names
4. Call Librarian.receive_session_package()
5. ...

CONFIRM (you must report):
- [ ] Dimensions scored: {list}
- [ ] State transition: {from} → {to}
- [ ] student.json UPDATED (not just displayed)
```

The AI follows this like code. CONFIRM blocks force it to verify completion.

### 2. Role-Based Agents (The Hat System)

One AI wears different "hats" with distinct behaviors:

| Hat | Reads | Executes | Outputs |
|-----|-------|----------|---------|
| **Scientist** | Session data | 10-step protocol | session_package |
| **Sculptor** | Context bundle | 9-step protocol | Validated lesson |
| **Navigator** | library.json | Query methods | Knowledge retrieval |

Each hat has its own protocol document, tools, and triggers.

### 3. Package System (Contracts as Forcing Functions)

Instead of calling random methods:

```
Scientist creates package → Librarian.receive_session_package() → Done
```

One entry point. One format. The package is a contract - if malformed, rejected.

### 4. Separation of State and Execution

```
Librarian (JSON data) → Tools (pure functions) → AI (execution) → Librarian (persistence)
```

- AI is stateless - reads current state, acts, writes new state
- Knowledge survives context loss
- System is auditable (full history in JSON)

---

## The 6 Dimensions of Understanding

Not "did you learn it" but HOW you understand it:

| Type | Dimension | What It Measures |
|------|-----------|------------------|
| Knowledge | `mechanism_trace` | Can trace HOW it works step-by-step |
| Knowledge | `component_role` | Knows what each part contributes |
| Knowledge | `transfer` | Can apply to new contexts |
| Knowledge | `misconception_resistance` | Avoids common traps |
| Performance | `solve` | Can work through problems |
| Performance | `build` | Can construct from scratch |

**Threshold:** All 6 must reach ≥ 0.80 for OPERATIONAL status.

---

## Project Status

### Complete and Working
- **Librarian** - 70+ methods, 99 tests passing
- **Tools** - Instruments (7 methods) + Workshop (3 tools)
- **Protocol documents** - PROTOCOL.md, COMMISSION.md, SCIENTIST.md, SCULPTOR.md
- **Lesson infrastructure** - CSS, JS, server, sync
- **Hub interface** - All 3 worlds designed
- **Knowledge graph** - 74 concepts, 109 sub-topics, 468 fragments

### Not Yet Connected
- Hub pulling live data from Librarian (visual designs complete, wiring pending)

---

## File Structure

```
RoboticsV2/
├── README.md                 # You are here
├── PROTOCOL.md               # Master execution document for AI
├── COMMISSION.md             # Rules for lesson creation
├── SCIENTIST.md              # Assessment and measurement specs
├── SCULPTOR.md               # Lesson design philosophy
├── PROGRESS.md               # Development journal (15 sessions)
│
├── librarian/                # Knowledge management system
│   ├── core/
│   │   ├── librarian.py      # 70+ methods
│   │   └── library.json      # 74 concepts, 468 fragments
│   ├── records/
│   │   └── student.json      # Student profile and progress
│   └── tests/                # 44 unit tests
│
├── tools/                    # AI instruments
│   ├── instruments.py        # Scientist's 7 measurement tools
│   ├── workshop.py           # Sculptor's 3 creation tools
│   └── test_*.py             # 55 tests
│
├── hub/                      # Visual interface
│   ├── courtyard.html        # Landing (3-panel choice)
│   └── worlds/
│       ├── journey/          # Learning path
│       ├── library/          # Knowledge exploration
│       └── chronicle/        # Progress reflection
│
├── lessons/                  # Lesson delivery system
│   ├── styles/base.css       # Design system (16KB)
│   ├── scripts/              # Navigation, gates, sync
│   └── trigonometry/         # Example lesson
│
├── MentalModelingOfSystem/   # Visual documentation
│   └── *.html                # 8 reference pages
│
└── save_server.py            # HTTP server + persistence
```

---

## Quick Start

### Verify the system works:
```bash
cd RoboticsV2
python test_records.py        # Should show "ALL SYSTEMS OPERATIONAL"

# Full test suite (99 tests)
cd librarian/tests && python test_librarian.py
cd ../../tools && python test_instruments.py && python test_workshop.py
```

### View the Hub:
```bash
python save_server.py
# Open http://localhost:8080/hub/courtyard.html
```

### View visual documentation:
```bash
python -m http.server 8080
# Open http://localhost:8080/MentalModelingOfSystem/complete_tools.html
```

---

## What You Can Learn From This

### If you're building AI-integrated systems:
- Read [PROTOCOL.md](PROTOCOL.md) for executable specification patterns
- Study the package system in `librarian/core/librarian.py`
- See how tools constrain AI behavior in `tools/`

### If you're building educational systems:
- The 6-dimension model in [SCIENTIST.md](SCIENTIST.md)
- Sub-topics architecture (1 concept = N focused lessons)
- Gate types and rubrics in [COMMISSION.md](COMMISSION.md)

### If you're exploring non-coder system design:
- Read [PROGRESS.md](PROGRESS.md) - full development journal
- 35+ documented design decisions with rationale
- Pattern: systematic trials → comparison → decision → cleanup

---

## The Origin Story

This was built in ~15 sessions over a few days by someone who doesn't code.

The approach:
1. Design the system architecture (on paper, in conversation)
2. Specify behavior through protocol documents
3. Use AI to implement the specifications
4. Iterate through trials until designs are right
5. Delete what you don't choose (stay clean)

The insight: **You don't need to code to be a systems architect.** You need to think in state, flow, contracts, and constraints. AI handles the implementation.

---

## License

MIT - Use freely, build upon it, make something better.

---

## Acknowledgments

Built with Claude (Anthropic). The AI executed the specifications. The human designed the system.

This is what's possible when you treat AI as a constrained execution engine rather than an oracle.
