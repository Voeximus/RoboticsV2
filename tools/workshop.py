"""
Sculptor's Workshop - Tools for lesson creation.

The Workshop provides the Sculptor (Claude) with precision tools for:
1. Assembling context (all materials needed to create a lesson)
2. Validating lessons (against COMMISSION.md rules)
3. Deploying lessons (writing files to correct locations)

Philosophy: Code handles PRECISION. Claude handles CREATIVITY.
- Workshop gathers materials and enforces rules
- Claude designs and sculpts the lesson

All workshop tools use the Librarian as their data layer.
"""

import sys
import re
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

# Add parent to path for librarian import
sys.path.insert(0, str(Path(__file__).parent.parent))
from librarian.core.librarian import Librarian


class Workshop:
    """
    The Sculptor's Workshop - 3 precision tools.

    1. assemble_context() - Gather all materials for lesson creation
    2. validate_lesson() - Check HTML against COMMISSION.md rules
    3. deploy_lesson() - Write files to correct locations
    """

    # Lesson structure phases (from COMMISSION.md)
    REQUIRED_PHASES = ["HOOK", "MECHANISM", "FORMALIZE", "VISUALIZE", "GATE", "CONNECT"]

    # Gate types (from COMMISSION.md)
    GATE_TYPES = ["ARTICULATE", "TRANSFER", "BREAK_IT", "TRACE"]

    # Paths
    LESSONS_DIR = Path(__file__).parent.parent / "lessons"
    DATA_DIR = LESSONS_DIR / "data"
    MANIFEST_PATH = DATA_DIR / "manifest.json"

    def __init__(self, librarian: Optional[Librarian] = None):
        """
        Initialize with a Librarian instance.
        If none provided, creates one with default paths.
        """
        self.librarian = librarian or Librarian()

    # =========================================================================
    # TOOL 1: Context Assembler
    # =========================================================================

    def assemble_context(self, concept_id: str, sub_topic_id: str = None, creation_type: str = "lesson") -> dict:
        """
        Gather all materials needed to create a lesson.

        This is the Sculptor's "palette" - everything needed before creating.

        Args:
            concept_id: The concept to create lesson for
            sub_topic_id: Specific sub-topic (if None, returns full concept context)
            creation_type: "lesson" | "review" | "remediation"

        Returns:
            dict with all materials:
            - concept: Full concept data (name, layer, description)
            - sub_topic: Sub-topic data if specified
            - fragments: Teaching fragments (sub-topic's or all) organized by type
            - prerequisites: What student should already know
            - dependents: What this unlocks (next sub-topics or dependent concepts)
            - student_context: Current mastery, gaps, patterns
            - creation_rules: Relevant rules from COMMISSION.md
        """
        # Validate concept exists
        concept = self.librarian.get_node(concept_id)
        if not concept:
            return {
                "success": False,
                "concept_id": concept_id,
                "error": "Concept not found in knowledge graph"
            }

        # If sub_topic_id provided, validate it exists
        sub_topic = None
        if sub_topic_id:
            sub_topic = self.librarian.get_sub_topic(concept_id, sub_topic_id)
            if not sub_topic:
                return {
                    "success": False,
                    "concept_id": concept_id,
                    "sub_topic_id": sub_topic_id,
                    "error": "Sub-topic not found"
                }

        # Get fragments - either for sub-topic or full concept
        if sub_topic_id:
            all_fragments = self.librarian.get_sub_topic_fragments(concept_id, sub_topic_id)
        else:
            all_fragments = self.librarian.get_fragments(concept_id)
        fragments_by_type = {
            "intuition": [],
            "definition": [],
            "equation": [],
            "derivation": [],
            "example": [],
            "other": []
        }
        for frag in all_fragments:
            ftype = frag.get("type", "other")
            if ftype in fragments_by_type:
                fragments_by_type[ftype].append(frag)
            else:
                fragments_by_type["other"].append(frag)

        # Get prerequisites
        prereq_ids = self.librarian.get_direct_prerequisites(concept_id)
        prerequisites = []
        for pid in prereq_ids:
            node = self.librarian.get_node(pid)
            if node:
                prerequisites.append({
                    "id": pid,
                    "name": node.get("name", pid),
                    "layer": node.get("layer")
                })

        # Get dependents (what this unlocks)
        dependent_ids = self.librarian.get_direct_dependents(concept_id)
        dependents = []
        for did in dependent_ids:
            node = self.librarian.get_node(did)
            if node:
                dependents.append({
                    "id": did,
                    "name": node.get("name", did),
                    "layer": node.get("layer")
                })

        # Get student context
        mastery = self.librarian.get_mastery(concept_id)
        active_gaps = self.librarian.get_active_gaps(concept_id)
        remediation_history = self.librarian.get_remediation_history(concept_id)
        cognition = self.librarian.get_primary_patterns()

        student_context = {
            "mastery": mastery,
            "state": mastery.get("state") if mastery else "LOCKED",
            "dimension_scores": mastery.get("dimensions", {}) if mastery else {},
            "active_gaps": active_gaps,
            "remediation_history": remediation_history,
            "cognition_patterns": cognition
        }

        # Creation rules based on type
        creation_rules = self._get_creation_rules(creation_type, student_context)

        # Build result
        result = {
            "success": True,
            "concept_id": concept_id,
            "creation_type": creation_type,
            "concept": {
                "id": concept_id,
                "name": concept.get("name", concept_id),
                "title": concept.get("title", concept_id),
                "layer": concept.get("layer"),
                "description": concept.get("description", "")
            },
            "fragments": fragments_by_type,
            "fragment_counts": {k: len(v) for k, v in fragments_by_type.items()},
            "total_fragments": len(all_fragments),
            "prerequisites": prerequisites,
            "prerequisite_count": len(prerequisites),
            "dependents": dependents,
            "dependent_count": len(dependents),
            "student_context": student_context,
            "creation_rules": creation_rules
        }

        # Add sub-topic info if specified
        if sub_topic:
            result["sub_topic"] = {
                "id": sub_topic["id"],
                "title": sub_topic["title"],
                "order": sub_topic.get("order", 1),
                "dimensions_targeted": sub_topic.get("dimensions_targeted", [])
            }

            # Override prerequisites with sub-topic prerequisites
            st_prereqs = sub_topic.get("prerequisites", [])
            result["sub_topic_prerequisites"] = st_prereqs

            # Get next sub-topics as dependents within concept
            all_sub_topics = self.librarian.get_sub_topics(concept_id)
            next_subs = [st for st in all_sub_topics
                        if sub_topic_id in st.get("prerequisites", [])]
            result["next_sub_topics"] = [{"id": st["id"], "title": st["title"]} for st in next_subs]

        # Add all sub-topics for reference
        if self.librarian.has_sub_topics(concept_id):
            all_subs = self.librarian.get_sub_topics(concept_id)
            result["all_sub_topics"] = [
                {"id": st["id"], "title": st["title"], "order": st.get("order", 1)}
                for st in all_subs
            ]

        return result

    def _get_creation_rules(self, creation_type: str, student_context: dict) -> dict:
        """Get relevant rules for the creation type."""
        base_rules = {
            "required_phases": self.REQUIRED_PHASES,
            "gate_types": self.GATE_TYPES,
            "gates_per_lesson": "2-3",
            "visualization": {
                "type": "2D Canvas only",
                "max_elements": "5-7",
                "must_have_purpose": True
            },
            "math_rendering": "KaTeX",
            "layout": "stepped/paginated",
            "device": "desktop only"
        }

        if creation_type == "lesson":
            return {
                **base_rules,
                "focus": "New concept introduction",
                "include_all_phases": True
            }
        elif creation_type == "review":
            return {
                **base_rules,
                "focus": "Reinforcement and retention",
                "include_all_phases": False,
                "skip_phases": ["HOOK"],
                "emphasis": "GATE and VISUALIZE"
            }
        elif creation_type == "remediation":
            gaps = student_context.get("active_gaps", [])
            return {
                **base_rules,
                "focus": "Address specific gaps",
                "gaps_to_address": gaps,
                "include_all_phases": False,
                "emphasis": "MECHANISM (trace what's broken)"
            }
        else:
            return base_rules

    # =========================================================================
    # TOOL 2: Lesson Validator
    # =========================================================================

    def validate_lesson(self, html_content: str, concept_id: str) -> dict:
        """
        Validate lesson HTML against COMMISSION.md rules.

        Checks:
        1. All required phases present
        2. At least 2 gates included
        3. Gates use valid types
        4. Visualization uses 2D Canvas (not Three.js/WebGL)
        5. Math uses KaTeX
        6. Navigation structure correct
        7. Data attributes for phase/gate tracking

        Args:
            html_content: The lesson HTML to validate
            concept_id: The concept this lesson is for

        Returns:
            dict with validation results and specific errors
        """
        errors = []
        warnings = []
        info = []

        # 1. Check required phases
        phase_check = self._check_phases(html_content)
        errors.extend(phase_check["errors"])
        info.append(f"Phases found: {phase_check['found']}")

        # 2. Check gates
        gate_check = self._check_gates(html_content)
        errors.extend(gate_check["errors"])
        warnings.extend(gate_check["warnings"])
        info.append(f"Gates found: {gate_check['count']} ({gate_check['types']})")

        # 3. Check visualization constraints
        viz_check = self._check_visualization(html_content)
        errors.extend(viz_check["errors"])
        warnings.extend(viz_check["warnings"])

        # 4. Check math rendering
        math_check = self._check_math(html_content)
        warnings.extend(math_check["warnings"])

        # 5. Check navigation structure
        nav_check = self._check_navigation(html_content)
        errors.extend(nav_check["errors"])

        # 6. Check data attributes
        data_check = self._check_data_attributes(html_content, concept_id)
        errors.extend(data_check["errors"])
        warnings.extend(data_check["warnings"])

        is_valid = len(errors) == 0

        return {
            "valid": is_valid,
            "concept_id": concept_id,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "summary": "VALID - ready for deployment" if is_valid else f"INVALID - {len(errors)} errors to fix"
        }

    def _check_phases(self, html: str) -> dict:
        """Check that all required phases are present."""
        found = []
        missing = []

        for phase in self.REQUIRED_PHASES:
            # Look for data-phase attribute or phase class/id
            patterns = [
                f'data-phase="{phase}"',
                f"data-phase='{phase}'",
                f'id="{phase.lower()}"',
                f'class="[^"]*{phase.lower()}[^"]*"'
            ]
            if any(re.search(p, html, re.IGNORECASE) for p in patterns):
                found.append(phase)
            else:
                missing.append(phase)

        errors = []
        if missing:
            errors.append(f"Missing required phases: {', '.join(missing)}")

        return {"found": found, "missing": missing, "errors": errors}

    def _check_gates(self, html: str) -> dict:
        """Check gate count and types."""
        errors = []
        warnings = []

        # Find all gates
        gate_pattern = r'data-gate-type=["\'](\w+)["\']'
        gates_found = re.findall(gate_pattern, html, re.IGNORECASE)

        # Also check for gate classes
        gate_class_pattern = r'class="[^"]*gate[^"]*"'
        gate_classes = re.findall(gate_class_pattern, html, re.IGNORECASE)

        count = max(len(gates_found), len(gate_classes))

        # Check count (2-3 required)
        if count < 2:
            errors.append(f"Too few gates: {count} found, minimum 2 required")
        elif count > 3:
            warnings.append(f"Many gates: {count} found, recommended 2-3")

        # Check gate types are valid
        invalid_types = [g for g in gates_found if g.upper() not in self.GATE_TYPES]
        if invalid_types:
            errors.append(f"Invalid gate types: {', '.join(invalid_types)}")

        return {
            "count": count,
            "types": gates_found,
            "errors": errors,
            "warnings": warnings
        }

    def _check_visualization(self, html: str) -> dict:
        """Check visualization constraints."""
        errors = []
        warnings = []

        # Check for forbidden 3D
        forbidden = ["three.js", "THREE.", "WebGLRenderer", "webgl"]
        for f in forbidden:
            if f.lower() in html.lower():
                errors.append(f"Forbidden visualization: {f} detected. Use 2D Canvas only.")

        # Check for canvas
        if "<canvas" not in html.lower():
            warnings.append("No <canvas> element found. VISUALIZE phase should use 2D Canvas.")

        return {"errors": errors, "warnings": warnings}

    def _check_math(self, html: str) -> dict:
        """Check math rendering uses KaTeX."""
        warnings = []

        # Check for MathJax (discouraged)
        if "mathjax" in html.lower():
            warnings.append("MathJax detected. KaTeX is preferred for faster rendering.")

        # Check KaTeX is included
        if "katex" not in html.lower():
            warnings.append("KaTeX not detected. Ensure KaTeX is loaded for math rendering.")

        return {"warnings": warnings}

    def _check_navigation(self, html: str) -> dict:
        """Check navigation structure."""
        errors = []

        # Look for next/back buttons
        has_next = bool(re.search(r'(next|forward)[-_]?(btn|button)?', html, re.IGNORECASE))
        has_back = bool(re.search(r'(back|prev|previous)[-_]?(btn|button)?', html, re.IGNORECASE))

        if not has_next:
            errors.append("No 'Next' navigation button found")

        # Back is optional for first phase but should exist
        if not has_back:
            pass  # Not an error, just expected behavior

        return {"errors": errors}

    def _check_data_attributes(self, html: str, concept_id: str) -> dict:
        """Check required data attributes for tracking."""
        errors = []
        warnings = []

        # Check lesson ID
        if f'data-lesson-id="{concept_id}"' not in html and f"data-lesson-id='{concept_id}'" not in html:
            warnings.append(f"Missing data-lesson-id=\"{concept_id}\" attribute")

        # Check for gate response capture
        if 'data-gate-' not in html:
            errors.append("No data-gate-* attributes found. Gates need tracking attributes.")

        return {"errors": errors, "warnings": warnings}

    # =========================================================================
    # TOOL 3: Lesson Deployer
    # =========================================================================

    def deploy_lesson(self, html_content: str, concept_id: str,
                      sub_topic_id: str = None,
                      creation_type: str = "lesson",
                      validate_first: bool = True) -> dict:
        """
        Deploy a lesson to the filesystem.

        Writes:
        1. lessons/{concept_id}/{sub_topic_id}.html - The lesson file (or lessons/{concept_id}.html if no sub-topic)
        2. Updates manifest.json - Adds lesson entry
        3. Updates student.json via Librarian - Marks concept as AVAILABLE

        Args:
            html_content: The validated lesson HTML
            concept_id: The concept ID
            sub_topic_id: The sub-topic ID (if applicable)
            creation_type: "lesson" | "review" | "remediation"
            validate_first: If True, validates before deploying

        Returns:
            dict with deployment result and file paths
        """
        # Validate first if requested
        if validate_first:
            validation = self.validate_lesson(html_content, concept_id)
            if not validation["valid"]:
                return {
                    "success": False,
                    "concept_id": concept_id,
                    "error": "Validation failed",
                    "validation": validation
                }

        # Ensure directories exist
        self.LESSONS_DIR.mkdir(exist_ok=True)
        self.DATA_DIR.mkdir(exist_ok=True)

        # Create concept subdirectory if using sub-topics
        if sub_topic_id:
            concept_dir = self.LESSONS_DIR / concept_id
            concept_dir.mkdir(exist_ok=True)

        # Determine filename based on type and sub-topic
        if sub_topic_id:
            if creation_type == "lesson":
                filename = f"{concept_id}/{sub_topic_id}.html"
            elif creation_type == "review":
                filename = f"{concept_id}/{sub_topic_id}_review.html"
            elif creation_type == "remediation":
                filename = f"{concept_id}/{sub_topic_id}_remediation.html"
            else:
                filename = f"{concept_id}/{sub_topic_id}.html"
        elif creation_type == "lesson":
            filename = f"{concept_id}.html"
        elif creation_type == "review":
            filename = f"{concept_id}_review.html"
        elif creation_type == "remediation":
            filename = f"{concept_id}_remediation.html"
        else:
            filename = f"{concept_id}.html"

        lesson_path = self.LESSONS_DIR / filename

        try:
            # Write lesson file
            lesson_path.write_text(html_content, encoding="utf-8")

            # Update manifest
            self._update_manifest(concept_id, sub_topic_id, filename, creation_type)

            # Update student mastery via Librarian (single source of truth)
            self._update_student_state(concept_id, creation_type)

            result = {
                "success": True,
                "concept_id": concept_id,
                "creation_type": creation_type,
                "files_written": {
                    "lesson": str(lesson_path),
                    "manifest": str(self.MANIFEST_PATH)
                },
                "student_updated": True,
                "message": f"Lesson deployed successfully: {filename}"
            }
            if sub_topic_id:
                result["sub_topic_id"] = sub_topic_id
            return result

        except Exception as e:
            return {
                "success": False,
                "concept_id": concept_id,
                "error": f"Deployment failed: {str(e)}"
            }

    def _update_manifest(self, concept_id: str, sub_topic_id: str, filename: str, creation_type: str):
        """Update manifest.json with new lesson entry."""
        manifest = {}
        if self.MANIFEST_PATH.exists():
            try:
                manifest = json.loads(self.MANIFEST_PATH.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                manifest = {}

        if "lessons" not in manifest:
            manifest["lessons"] = {}

        # For sub-topics, nest under concept
        if sub_topic_id:
            if concept_id not in manifest["lessons"]:
                manifest["lessons"][concept_id] = {
                    "concept_id": concept_id,
                    "sub_topics": {}
                }
            elif "sub_topics" not in manifest["lessons"][concept_id]:
                manifest["lessons"][concept_id]["sub_topics"] = {}

            manifest["lessons"][concept_id]["sub_topics"][sub_topic_id] = {
                "file": filename,
                "type": creation_type,
                "created": datetime.now().isoformat()
            }
        else:
            # Legacy: single lesson per concept
            manifest["lessons"][concept_id] = {
                "file": filename,
                "type": creation_type,
                "created": datetime.now().isoformat(),
                "concept_id": concept_id
            }

        manifest["last_updated"] = datetime.now().isoformat()

        self.MANIFEST_PATH.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8"
        )

    def _update_student_state(self, concept_id: str, creation_type: str):
        """Update student mastery via Librarian when lesson is deployed."""
        # For new lessons, mark concept as AVAILABLE if not already in progress
        if creation_type == "lesson":
            mastery = self.librarian.get_mastery(concept_id)
            if not mastery or mastery.get("state") == "LOCKED":
                self.librarian.update_mastery(concept_id, {
                    "state": "AVAILABLE",
                    "lesson_deployed": datetime.now().isoformat()
                })

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def get_deployed_lessons(self) -> list[dict]:
        """Get list of all deployed lessons."""
        if not self.MANIFEST_PATH.exists():
            return []

        try:
            manifest = json.loads(self.MANIFEST_PATH.read_text(encoding="utf-8"))
            lessons = manifest.get("lessons", {})
            return [
                {"concept_id": cid, **data}
                for cid, data in lessons.items()
            ]
        except (json.JSONDecodeError, KeyError):
            return []

    def lesson_exists(self, concept_id: str) -> bool:
        """Check if a lesson already exists for this concept."""
        lesson_path = self.LESSONS_DIR / f"{concept_id}.html"
        return lesson_path.exists()


# =============================================================================
# Module-level convenience
# =============================================================================

def create_workshop(librarian: Optional[Librarian] = None) -> Workshop:
    """Factory function to create Workshop instance."""
    return Workshop(librarian)
