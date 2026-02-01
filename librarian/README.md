# The Librarian

Knowledge Graph Retrieval System for Robotics Education

## Overview

The Librarian is a deterministic system that manages the knowledge graph for teaching robotics. It handles:
- **Retrieval**: Get concepts and their teaching materials
- **Traversal**: Find prerequisites, dependents, and learning paths
- **Ordering**: Topologically sort concepts for proper teaching sequence
- **Validation**: Check graph health and fragment ordering
- **Difficulty Estimation**: Predict learning effort for any path

## Stats

| Metric | Value |
|--------|-------|
| Total Nodes | 74 |
| Total Edges | 91 |
| Total Fragments | 468 |
| Layers | 7 (0=foundation, 6=integration) |

## Structure

```
librarian/
├── __init__.py           # Package entry point
├── README.md             # This file
├── core/
│   ├── __init__.py
│   ├── librarian.py      # The Librarian class
│   └── library.json      # Knowledge graph data
├── records/
│   └── student.json      # Student profile (Schema v2.0)
├── tests/
│   ├── __init__.py
│   ├── test_librarian.py # 33 unit tests
│   ├── test_api.py       # 28 API tests
│   ├── test_hard.py      # Edge case tests
│   ├── test_validation.py# Validation tests
│   └── test_difficulty.py# Difficulty tests
└── tools/
    ├── rebuild_library.py     # Rebuild library.json
    └── server.py              # Dev HTTP server
```

Visual documentation is in `../MentalModelingOfSystem/`.

## Usage

```python
from librarian import Librarian

lib = Librarian()

# Get materials for teaching a concept
materials = lib.gather_materials(
    target="forward_kinematics",
    known=["trigonometry", "linear_algebra"]
)

# Check graph health
issues = lib.validate_completeness()

# Estimate difficulty
difficulty = lib.estimate_difficulty(
    from_known=["trigonometry"],
    to_target="slam_basics"
)
```

## Key Methods

| Method | Purpose |
|--------|---------|
| `gather_materials()` | Main function - get ordered teaching materials |
| `get_all_prerequisites()` | Get all concepts needed before a target |
| `topological_sort()` | Order concepts for teaching sequence |
| `validate_completeness()` | Check for orphans, dead-ends, missing intuitions |
| `check_fragment_order()` | Find nodes with equations before intuitions |
| `estimate_difficulty()` | Calculate difficulty score for a learning path |

## Running Tests

```bash
cd librarian/tests
python test_librarian.py    # 33 unit tests
python test_validation.py   # Validation tests
python test_difficulty.py   # Difficulty tests
python test_hard.py         # Edge case tests
```

## Visual Documentation

Open these files in a browser (run `python -m http.server 8080` from RoboticsV2):

| File | URL |
|------|-----|
| The Library | `http://localhost:8080/MentalModelingOfSystem/library.html` |
| The Librarian | `http://localhost:8080/MentalModelingOfSystem/librarian_visual.html` |
| The Scientist | `http://localhost:8080/MentalModelingOfSystem/scientist_visual.html` |

The Library visual shows Records v2.0:
- Mastery dimensions (6 dimensions, 0.0-1.0 scale)
- State machine (LOCKED → OPERATIONAL)
- Reviews due (spaced repetition)
- Active gaps (diagnosed issues)
- Detected patterns (learning patterns)

## Version

1.0.0 - Initial release with complete graph, validation, and difficulty estimation
