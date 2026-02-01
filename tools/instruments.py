"""
Scientist's Instruments - Measurement tools for understanding assessment.

These instruments observe and measure student learning, providing the Scientist
(Claude) with structured data for judgment calls.

Philosophy: Code handles PRECISION. Claude handles JUDGMENT.
- Instruments gather and calculate
- Claude interprets and decides

All instruments use the Librarian as their data layer.
"""

import sys
from pathlib import Path
from typing import Optional
from datetime import datetime

# Add parent to path for librarian import
sys.path.insert(0, str(Path(__file__).parent.parent))
from librarian.core.librarian import Librarian


class Instruments:
    """
    The Scientist's 5 measurement instruments.

    1. observe_session() - Extract and structure session data
    2. measure_dimensions() - Get current dimension scores and state
    3. find_root_weakness() - Find deepest weak prerequisite
    4. calculate_retention() - Get SM-2 scheduling info
    5. transition_state() - Apply state machine rules
    """

    MASTERY_THRESHOLD = 0.80
    DIMENSIONS = [
        "mechanism_trace",
        "component_role",
        "transfer",
        "misconception_resistance",
        "solve",
        "build"
    ]

    def __init__(self, librarian: Optional[Librarian] = None):
        """
        Initialize with a Librarian instance.
        If none provided, creates one with default paths.
        """
        self.librarian = librarian or Librarian()

    # =========================================================================
    # INSTRUMENT 1: Observer
    # =========================================================================

    def observe_session(self, lesson_id: str) -> dict:
        """
        Extract and structure all data from a completed lesson session.

        The Observer captures:
        - Gate responses (what student articulated)
        - Attempt counts (how many tries per gate)
        - Navigation patterns (back-tracking, skipping)
        - Flags (confusion markers, help requests)

        Returns structured data ready for Scientist interpretation.

        Args:
            lesson_id: The lesson identifier (e.g., "rotation_matrices")

        Returns:
            dict with session data or empty dict if not found
        """
        session = self.librarian.get_session_by_lesson(lesson_id)

        if not session:
            return {
                "found": False,
                "lesson_id": lesson_id,
                "message": "No session found for this lesson"
            }

        # Extract gate responses
        gate_responses = []
        for response in session.get("gate_responses", []):
            gate_responses.append({
                "gate_id": response.get("gate_id"),
                "gate_type": response.get("gate_type"),
                "concept_id": response.get("concept_id"),
                "response_text": response.get("response"),
                "attempt_number": response.get("attempt", 1),
                "submitted_at": response.get("submitted_at"),
                "phase": response.get("phase")
            })

        # Extract navigation data
        navigation = session.get("navigation", {})

        # Extract flags
        flags = session.get("flags", [])

        # Compile observation
        return {
            "found": True,
            "lesson_id": lesson_id,
            "session_id": session.get("session_id"),
            "timestamp": session.get("timestamp"),
            "concepts_covered": session.get("concepts", []),
            "gate_responses": gate_responses,
            "total_gates": len(gate_responses),
            "navigation": {
                "back_count": navigation.get("back_count", 0),
                "revisits": navigation.get("revisits", []),
                "completion_order": navigation.get("completion_order", [])
            },
            "flags": flags,
            "flag_count": len(flags)
        }

    # =========================================================================
    # INSTRUMENT 2: Dimension Scorer
    # =========================================================================

    def measure_dimensions(self, concept_id: str) -> dict:
        """
        Get current dimension scores and mastery state for a concept.

        The Dimension Scorer reports:
        - All 6 dimension scores (0.0 to 1.0)
        - Which dimensions are blocking (< 0.80)
        - Current mastery state
        - Whether concept is operational

        Args:
            concept_id: The concept to measure

        Returns:
            dict with dimension scores and analysis
        """
        # Get raw dimension data from Librarian
        scores = self.librarian.get_dimension_scores(concept_id)
        blocking = self.librarian.get_blocking_dimensions(concept_id)
        mastery = self.librarian.get_mastery(concept_id)

        if not mastery:
            return {
                "found": False,
                "concept_id": concept_id,
                "message": "No mastery record for this concept"
            }

        # Calculate summary stats
        scored_dimensions = {k: v for k, v in scores.items() if v is not None}
        avg_score = sum(scored_dimensions.values()) / len(scored_dimensions) if scored_dimensions else 0.0

        return {
            "found": True,
            "concept_id": concept_id,
            "state": mastery.get("state", "LOCKED"),
            "dimensions": scores,
            "blocking_dimensions": blocking,
            "blocking_count": len(blocking),
            "average_score": round(avg_score, 3),
            "is_operational": len(blocking) == 0 and mastery.get("state") == "OPERATIONAL",
            "threshold": self.MASTERY_THRESHOLD
        }

    # =========================================================================
    # INSTRUMENT 3: Gap Diagnoser
    # =========================================================================

    def find_root_weakness(self, concept_id: str, depth_limit: int = 5) -> dict:
        """
        Trace back through prerequisites to find the deepest weak concept.

        The Gap Diagnoser doesn't just find what's weak - it finds WHY.
        If rotation_matrices is weak, is it because:
        - rotation_matrices itself wasn't learned well?
        - trigonometry foundations are shaky?
        - linear_algebra prerequisites are missing?

        This traces back to find the ROOT cause.

        Args:
            concept_id: The concept showing weakness
            depth_limit: How far back to trace (default 5 levels)

        Returns:
            dict with root weakness analysis
        """
        # Check if concept exists
        concept = self.librarian.get_node(concept_id)
        if not concept:
            return {
                "found": False,
                "concept_id": concept_id,
                "message": "Concept not found in knowledge graph"
            }

        # Get current state
        current_dims = self.measure_dimensions(concept_id)

        # If concept is operational, no weakness to find
        if current_dims.get("is_operational"):
            return {
                "found": True,
                "concept_id": concept_id,
                "has_weakness": False,
                "message": "Concept is operational, no weakness found"
            }

        # Trace back through prerequisites
        weak_chain = []
        visited = set()

        def trace_weakness(cid: str, depth: int) -> Optional[str]:
            """Recursively find deepest weak prerequisite."""
            if depth > depth_limit or cid in visited:
                return None
            visited.add(cid)

            # Get prerequisites
            prereqs = self.librarian.get_direct_prerequisites(cid)

            # Check each prerequisite
            weakest_prereq = None
            for prereq_id in prereqs:
                prereq_dims = self.measure_dimensions(prereq_id)

                # If prerequisite is weak, trace deeper
                if prereq_dims.get("blocking_count", 0) > 0:
                    weak_chain.append({
                        "concept_id": prereq_id,
                        "depth": depth,
                        "blocking": prereq_dims.get("blocking_dimensions", []),
                        "average_score": prereq_dims.get("average_score", 0)
                    })

                    # Try to go deeper
                    deeper = trace_weakness(prereq_id, depth + 1)
                    if deeper:
                        weakest_prereq = deeper
                    elif weakest_prereq is None:
                        weakest_prereq = prereq_id

            return weakest_prereq

        # Start tracing
        root_id = trace_weakness(concept_id, 1)

        # If no weak prereqs found, the issue is with the concept itself
        if not root_id:
            return {
                "found": True,
                "concept_id": concept_id,
                "has_weakness": True,
                "root_cause": concept_id,
                "root_is_self": True,
                "blocking_dimensions": current_dims.get("blocking_dimensions", []),
                "weak_chain": [],
                "diagnosis": f"Weakness is in {concept_id} itself, not prerequisites"
            }

        # Get root cause details
        root_dims = self.measure_dimensions(root_id)

        return {
            "found": True,
            "concept_id": concept_id,
            "has_weakness": True,
            "root_cause": root_id,
            "root_is_self": False,
            "root_blocking_dimensions": root_dims.get("blocking_dimensions", []),
            "root_average_score": root_dims.get("average_score", 0),
            "weak_chain": weak_chain,
            "chain_length": len(weak_chain),
            "diagnosis": f"Root weakness is {root_id}, {len(weak_chain)} concepts deep"
        }

    # =========================================================================
    # INSTRUMENT 4: Retention Scheduler
    # =========================================================================

    def calculate_retention(self, concept_id: str) -> dict:
        """
        Get retention/review scheduling information for a concept.

        The Retention Scheduler uses SM-2 algorithm data to report:
        - Current interval and ease factor
        - When review is due
        - Review history summary
        - Streak information

        Args:
            concept_id: The concept to check

        Returns:
            dict with retention scheduling data
        """
        retention = self.librarian.get_retention(concept_id)

        if not retention:
            return {
                "found": False,
                "concept_id": concept_id,
                "message": "No retention record for this concept"
            }

        # Parse dates
        next_review = retention.get("next_review")
        last_review = retention.get("last_review")

        # Calculate if due
        is_due = False
        days_until_due = None
        if next_review:
            try:
                next_date = datetime.fromisoformat(next_review.replace("Z", "+00:00"))
                now = datetime.now(next_date.tzinfo) if next_date.tzinfo else datetime.now()
                delta = next_date - now
                days_until_due = delta.days
                is_due = days_until_due <= 0
            except (ValueError, TypeError):
                pass

        return {
            "found": True,
            "concept_id": concept_id,
            "interval_days": retention.get("interval", 3),
            "ease_factor": retention.get("ease", 2.5),
            "streak": retention.get("streak", 0),
            "review_count": retention.get("review_count", 0),
            "next_review": next_review,
            "last_review": last_review,
            "is_due": is_due,
            "days_until_due": days_until_due
        }

    # =========================================================================
    # INSTRUMENT 5: State Transitioner
    # =========================================================================

    def transition_state(self, concept_id: str) -> dict:
        """
        Check and apply state machine transitions.

        This is a thin wrapper around the Librarian's check_and_transition_state(),
        providing the Scientist with state change information.

        State Machine:
            LEARNING -> TESTING: (manual, when lesson complete)
            TESTING -> OPERATIONAL: all 6 dimensions >= 0.80
            OPERATIONAL -> UNSTABLE: review due or gap detected
            UNSTABLE -> TESTING: after review completed

        Args:
            concept_id: The concept to check

        Returns:
            dict with transition result
        """
        return self.librarian.check_and_transition_state(concept_id)

    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================

    def full_assessment(self, concept_id: str) -> dict:
        """
        Run all instruments on a concept and compile results.

        This gives the Scientist a complete picture in one call.

        Args:
            concept_id: The concept to assess

        Returns:
            dict with all instrument outputs
        """
        return {
            "concept_id": concept_id,
            "dimensions": self.measure_dimensions(concept_id),
            "root_weakness": self.find_root_weakness(concept_id),
            "retention": self.calculate_retention(concept_id),
            "state_check": self.transition_state(concept_id)
        }

    def get_review_queue(self) -> list[dict]:
        """
        Get all concepts due for review, ordered by urgency.

        Returns:
            list of concepts due for review with retention info
        """
        due = self.librarian.get_due_reviews()

        # Enrich with retention details
        queue = []
        for concept_id in due:
            retention = self.calculate_retention(concept_id)
            queue.append({
                "concept_id": concept_id,
                "days_overdue": abs(retention.get("days_until_due", 0)) if retention.get("is_due") else 0,
                "streak": retention.get("streak", 0),
                "interval": retention.get("interval_days", 3)
            })

        # Sort by days overdue (most urgent first)
        queue.sort(key=lambda x: x["days_overdue"], reverse=True)

        return queue


# =============================================================================
# Module-level convenience
# =============================================================================

def create_instruments(librarian: Optional[Librarian] = None) -> Instruments:
    """Factory function to create Instruments instance."""
    return Instruments(librarian)
