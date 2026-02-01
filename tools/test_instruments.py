"""
Tests for Scientist's Instruments.

Tests each of the 5 measurement instruments:
1. Observer - observe_session()
2. Dimension Scorer - measure_dimensions()
3. Gap Diagnoser - find_root_weakness()
4. Retention Scheduler - calculate_retention()
5. State Transitioner - transition_state()
"""

import unittest
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from instruments import Instruments, create_instruments
from librarian.core.librarian import Librarian


class TestInstrumentsInit(unittest.TestCase):
    """Test Instruments initialization."""

    def test_create_with_default_librarian(self):
        """Should create with default Librarian."""
        instruments = Instruments()
        self.assertIsNotNone(instruments.librarian)
        self.assertIsInstance(instruments.librarian, Librarian)

    def test_create_with_provided_librarian(self):
        """Should use provided Librarian instance."""
        lib = Librarian()
        instruments = Instruments(lib)
        self.assertIs(instruments.librarian, lib)

    def test_factory_function(self):
        """Factory function should work."""
        instruments = create_instruments()
        self.assertIsInstance(instruments, Instruments)

    def test_constants_defined(self):
        """Should have required constants."""
        instruments = Instruments()
        self.assertEqual(instruments.MASTERY_THRESHOLD, 0.80)
        self.assertEqual(len(instruments.DIMENSIONS), 6)


class TestObserver(unittest.TestCase):
    """Test observe_session() - Instrument 1."""

    def setUp(self):
        self.instruments = Instruments()

    def test_session_not_found(self):
        """Should return not found for missing session."""
        result = self.instruments.observe_session("nonexistent_lesson_xyz")
        self.assertFalse(result["found"])
        self.assertEqual(result["lesson_id"], "nonexistent_lesson_xyz")

    def test_returns_structured_data(self):
        """Should return properly structured observation."""
        # This will likely return not found since we don't have test sessions,
        # but we verify the structure is correct
        result = self.instruments.observe_session("test_lesson")

        # Should always have these keys
        self.assertIn("found", result)
        self.assertIn("lesson_id", result)

        # If not found, should have message
        if not result["found"]:
            self.assertIn("message", result)


class TestDimensionScorer(unittest.TestCase):
    """Test measure_dimensions() - Instrument 2."""

    def setUp(self):
        self.instruments = Instruments()

    def test_concept_not_found(self):
        """Should handle missing mastery record."""
        result = self.instruments.measure_dimensions("totally_fake_concept_xyz")
        self.assertFalse(result["found"])

    def test_returns_all_dimensions(self):
        """Should return all 6 dimension keys."""
        # Use a concept that likely has mastery data
        result = self.instruments.measure_dimensions("rotation_matrices")

        if result["found"]:
            self.assertIn("dimensions", result)
            dims = result["dimensions"]
            for dim in self.instruments.DIMENSIONS:
                self.assertIn(dim, dims)

    def test_blocking_dimensions_list(self):
        """Should identify blocking dimensions."""
        result = self.instruments.measure_dimensions("rotation_matrices")

        if result["found"]:
            self.assertIn("blocking_dimensions", result)
            self.assertIn("blocking_count", result)
            self.assertIsInstance(result["blocking_dimensions"], list)
            self.assertEqual(len(result["blocking_dimensions"]), result["blocking_count"])

    def test_operational_flag(self):
        """Should correctly set is_operational flag."""
        result = self.instruments.measure_dimensions("rotation_matrices")

        if result["found"]:
            self.assertIn("is_operational", result)
            # is_operational should be True only if no blocking dims AND state is OPERATIONAL
            if result["blocking_count"] > 0:
                self.assertFalse(result["is_operational"])


class TestGapDiagnoser(unittest.TestCase):
    """Test find_root_weakness() - Instrument 3."""

    def setUp(self):
        self.instruments = Instruments()

    def test_concept_not_found(self):
        """Should handle concept not in knowledge graph."""
        result = self.instruments.find_root_weakness("fake_concept_not_in_graph")
        self.assertFalse(result["found"])

    def test_returns_diagnosis_structure(self):
        """Should return proper diagnosis structure."""
        result = self.instruments.find_root_weakness("rotation_matrices")

        self.assertTrue(result["found"])
        self.assertIn("has_weakness", result)
        self.assertIn("concept_id", result)

    def test_depth_limit_respected(self):
        """Should not trace deeper than depth_limit."""
        result = self.instruments.find_root_weakness("slam_basics", depth_limit=2)

        self.assertTrue(result["found"])
        if result.get("weak_chain"):
            for item in result["weak_chain"]:
                self.assertLessEqual(item["depth"], 2)

    def test_root_is_self_when_no_weak_prereqs(self):
        """If prereqs are solid, root cause is self."""
        # For foundation concepts with no prereqs
        result = self.instruments.find_root_weakness("trigonometry")

        if result["found"] and result["has_weakness"]:
            self.assertTrue(result["root_is_self"])


class TestRetentionScheduler(unittest.TestCase):
    """Test calculate_retention() - Instrument 4."""

    def setUp(self):
        self.instruments = Instruments()

    def test_concept_not_found(self):
        """Should handle missing retention record."""
        result = self.instruments.calculate_retention("nonexistent_concept_xyz")
        self.assertFalse(result["found"])

    def test_returns_sm2_fields(self):
        """Should return SM-2 algorithm fields."""
        result = self.instruments.calculate_retention("rotation_matrices")

        if result["found"]:
            self.assertIn("interval_days", result)
            self.assertIn("ease_factor", result)
            self.assertIn("streak", result)
            self.assertIn("review_count", result)

    def test_due_calculation(self):
        """Should calculate is_due correctly."""
        result = self.instruments.calculate_retention("rotation_matrices")

        if result["found"]:
            self.assertIn("is_due", result)
            self.assertIn("days_until_due", result)


class TestStateTransitioner(unittest.TestCase):
    """Test transition_state() - Instrument 5."""

    def setUp(self):
        self.instruments = Instruments()

    def test_returns_transition_result(self):
        """Should return state transition result."""
        result = self.instruments.transition_state("rotation_matrices")

        self.assertIn("concept_id", result)
        self.assertIn("previous_state", result)
        self.assertIn("new_state", result)
        self.assertIn("transitioned", result)

    def test_transition_has_reason(self):
        """Should include reason for transition (or lack of)."""
        result = self.instruments.transition_state("rotation_matrices")
        self.assertIn("reason", result)


class TestConvenienceMethods(unittest.TestCase):
    """Test convenience methods."""

    def setUp(self):
        self.instruments = Instruments()

    def test_full_assessment_structure(self):
        """full_assessment should run all instruments."""
        result = self.instruments.full_assessment("rotation_matrices")

        self.assertEqual(result["concept_id"], "rotation_matrices")
        self.assertIn("dimensions", result)
        self.assertIn("root_weakness", result)
        self.assertIn("retention", result)
        self.assertIn("state_check", result)

    def test_review_queue_structure(self):
        """get_review_queue should return ordered list."""
        queue = self.instruments.get_review_queue()

        self.assertIsInstance(queue, list)

        # If queue has items, check structure
        if queue:
            item = queue[0]
            self.assertIn("concept_id", item)
            self.assertIn("days_overdue", item)
            self.assertIn("streak", item)
            self.assertIn("interval", item)

    def test_review_queue_sorted_by_urgency(self):
        """Queue should be sorted most urgent first."""
        queue = self.instruments.get_review_queue()

        if len(queue) > 1:
            for i in range(len(queue) - 1):
                self.assertGreaterEqual(
                    queue[i]["days_overdue"],
                    queue[i + 1]["days_overdue"]
                )


class TestIntegration(unittest.TestCase):
    """Integration tests - instruments working together."""

    def setUp(self):
        self.instruments = Instruments()

    def test_dimension_and_gap_diagnoser_consistency(self):
        """Gap diagnoser should use same data as dimension scorer."""
        concept = "rotation_matrices"

        dims = self.instruments.measure_dimensions(concept)
        gaps = self.instruments.find_root_weakness(concept)

        if dims["found"] and gaps["found"]:
            # If dimensions show operational, gap should show no weakness
            if dims["is_operational"]:
                self.assertFalse(gaps["has_weakness"])
            # If dimensions show blocking, gap should show weakness
            elif dims["blocking_count"] > 0:
                self.assertTrue(gaps["has_weakness"])

    def test_state_consistency_with_dimensions(self):
        """State should be consistent with dimension scores."""
        concept = "rotation_matrices"

        dims = self.instruments.measure_dimensions(concept)
        state = self.instruments.transition_state(concept)

        if dims["found"]:
            # If is_operational flag is True, state should be OPERATIONAL
            if dims["is_operational"]:
                self.assertEqual(state["new_state"], "OPERATIONAL")


if __name__ == "__main__":
    # Run tests
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Summary
    print("\n" + "=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")

    if result.wasSuccessful():
        print("\nALL INSTRUMENTS TESTS PASSED")
    else:
        print("\nSOME TESTS FAILED")
        sys.exit(1)
