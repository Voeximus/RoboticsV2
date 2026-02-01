"""
Tests for Sculptor's Workshop.

Tests each of the 3 workshop tools:
1. Context Assembler - assemble_context()
2. Lesson Validator - validate_lesson()
3. Lesson Deployer - deploy_lesson()
"""

import unittest
import sys
import tempfile
import json
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from workshop import Workshop, create_workshop
from librarian.core.librarian import Librarian


class TestWorkshopInit(unittest.TestCase):
    """Test Workshop initialization."""

    def test_create_with_default_librarian(self):
        """Should create with default Librarian."""
        workshop = Workshop()
        self.assertIsNotNone(workshop.librarian)
        self.assertIsInstance(workshop.librarian, Librarian)

    def test_create_with_provided_librarian(self):
        """Should use provided Librarian instance."""
        lib = Librarian()
        workshop = Workshop(lib)
        self.assertIs(workshop.librarian, lib)

    def test_factory_function(self):
        """Factory function should work."""
        workshop = create_workshop()
        self.assertIsInstance(workshop, Workshop)

    def test_constants_defined(self):
        """Should have required constants."""
        workshop = Workshop()
        self.assertEqual(len(workshop.REQUIRED_PHASES), 6)
        self.assertEqual(len(workshop.GATE_TYPES), 4)
        self.assertIn("HOOK", workshop.REQUIRED_PHASES)
        self.assertIn("ARTICULATE", workshop.GATE_TYPES)


class TestContextAssembler(unittest.TestCase):
    """Test assemble_context() - Tool 1."""

    def setUp(self):
        self.workshop = Workshop()

    def test_concept_not_found(self):
        """Should return error for missing concept."""
        result = self.workshop.assemble_context("nonexistent_concept_xyz")
        self.assertFalse(result["success"])
        self.assertIn("error", result)

    def test_returns_concept_data(self):
        """Should return concept metadata."""
        result = self.workshop.assemble_context("rotation_matrices")

        self.assertTrue(result["success"])
        self.assertIn("concept", result)
        self.assertEqual(result["concept"]["id"], "rotation_matrices")
        self.assertIn("name", result["concept"])
        self.assertIn("layer", result["concept"])

    def test_returns_fragments_by_type(self):
        """Should organize fragments by type."""
        result = self.workshop.assemble_context("rotation_matrices")

        self.assertIn("fragments", result)
        frags = result["fragments"]
        self.assertIn("intuition", frags)
        self.assertIn("definition", frags)
        self.assertIn("equation", frags)
        self.assertIn("derivation", frags)
        self.assertIn("example", frags)

    def test_returns_prerequisites(self):
        """Should return prerequisite concepts."""
        result = self.workshop.assemble_context("rotation_matrices")

        self.assertIn("prerequisites", result)
        self.assertIn("prerequisite_count", result)
        self.assertIsInstance(result["prerequisites"], list)

    def test_returns_dependents(self):
        """Should return dependent concepts."""
        result = self.workshop.assemble_context("rotation_matrices")

        self.assertIn("dependents", result)
        self.assertIn("dependent_count", result)

    def test_returns_student_context(self):
        """Should return student context."""
        result = self.workshop.assemble_context("rotation_matrices")

        self.assertIn("student_context", result)
        ctx = result["student_context"]
        self.assertIn("mastery", ctx)
        self.assertIn("state", ctx)
        self.assertIn("cognition_patterns", ctx)

    def test_returns_creation_rules(self):
        """Should return creation rules based on type."""
        result = self.workshop.assemble_context("rotation_matrices", creation_type="lesson")

        self.assertIn("creation_rules", result)
        rules = result["creation_rules"]
        self.assertIn("required_phases", rules)
        self.assertIn("gate_types", rules)

    def test_remediation_includes_gaps(self):
        """Remediation type should include gaps to address."""
        result = self.workshop.assemble_context("rotation_matrices", creation_type="remediation")

        rules = result["creation_rules"]
        self.assertEqual(rules["focus"], "Address specific gaps")
        self.assertIn("gaps_to_address", rules)


class TestLessonValidator(unittest.TestCase):
    """Test validate_lesson() - Tool 2."""

    def setUp(self):
        self.workshop = Workshop()

    def test_empty_html_fails(self):
        """Empty HTML should fail validation."""
        result = self.workshop.validate_lesson("", "test_concept")

        self.assertFalse(result["valid"])
        self.assertGreater(result["error_count"], 0)

    def test_minimal_valid_html(self):
        """Minimal valid HTML should pass."""
        html = """
        <!DOCTYPE html>
        <html>
        <head><link rel="stylesheet" href="katex.css"></head>
        <body data-lesson-id="test_concept">
            <div data-phase="HOOK">Hook content</div>
            <div data-phase="MECHANISM">Mechanism content</div>
            <div data-phase="FORMALIZE">Formalize content</div>
            <div data-phase="VISUALIZE">
                <canvas id="viz"></canvas>
            </div>
            <div data-phase="GATE">
                <div data-gate-type="ARTICULATE" class="gate">Gate 1</div>
                <div data-gate-type="TRANSFER" class="gate">Gate 2</div>
            </div>
            <div data-phase="CONNECT">Connect content</div>
            <button class="next-btn">Next</button>
        </body>
        </html>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        # Should pass or have only warnings
        self.assertEqual(result["error_count"], 0, f"Errors: {result['errors']}")

    def test_detects_missing_phases(self):
        """Should detect missing required phases."""
        html = """
        <div data-phase="HOOK">Hook only</div>
        <button class="next-btn">Next</button>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertFalse(result["valid"])
        # Should mention missing phases
        self.assertTrue(any("Missing" in e for e in result["errors"]))

    def test_detects_too_few_gates(self):
        """Should detect insufficient gates."""
        html = """
        <div data-phase="HOOK">Hook</div>
        <div data-phase="MECHANISM">Mechanism</div>
        <div data-phase="FORMALIZE">Formalize</div>
        <div data-phase="VISUALIZE"><canvas></canvas></div>
        <div data-phase="GATE">
            <div data-gate-type="ARTICULATE">One gate only</div>
        </div>
        <div data-phase="CONNECT">Connect</div>
        <button class="next-btn">Next</button>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertTrue(any("gate" in e.lower() for e in result["errors"]))

    def test_detects_invalid_gate_types(self):
        """Should detect invalid gate types."""
        html = """
        <div data-gate-type="INVALID_TYPE">Bad gate</div>
        <div data-gate-type="ALSO_BAD">Another bad</div>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertTrue(any("Invalid gate" in e for e in result["errors"]))

    def test_detects_forbidden_3d(self):
        """Should detect forbidden 3D libraries."""
        html = """
        <script src="three.js"></script>
        <script>new THREE.WebGLRenderer()</script>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertTrue(any("forbidden" in e.lower() or "three" in e.lower()
                           for e in result["errors"]))

    def test_warns_about_mathjax(self):
        """Should warn about MathJax (prefer KaTeX)."""
        html = """
        <script src="mathjax.js"></script>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertTrue(any("mathjax" in w.lower() for w in result["warnings"]))

    def test_returns_info(self):
        """Should return informational messages."""
        html = """
        <div data-phase="HOOK">Test</div>
        """
        result = self.workshop.validate_lesson(html, "test_concept")

        self.assertIn("info", result)
        self.assertIsInstance(result["info"], list)


class TestLessonDeployer(unittest.TestCase):
    """Test deploy_lesson() - Tool 3."""

    def setUp(self):
        self.workshop = Workshop()
        # Use a temp directory for deployment tests
        self.temp_dir = tempfile.mkdtemp()
        self.workshop.LESSONS_DIR = Path(self.temp_dir) / "lessons"
        self.workshop.DATA_DIR = self.workshop.LESSONS_DIR / "data"
        self.workshop.MANIFEST_PATH = self.workshop.DATA_DIR / "manifest.json"

    def tearDown(self):
        # Clean up temp files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_deploy_creates_directories(self):
        """Should create directories if they don't exist."""
        html = self._get_valid_html()
        result = self.workshop.deploy_lesson(html, "test_concept", validate_first=False)

        self.assertTrue(result["success"])
        self.assertTrue(self.workshop.LESSONS_DIR.exists())
        self.assertTrue(self.workshop.DATA_DIR.exists())

    def test_deploy_writes_lesson_file(self):
        """Should write the lesson HTML file."""
        html = self._get_valid_html()
        result = self.workshop.deploy_lesson(html, "test_concept", validate_first=False)

        lesson_path = self.workshop.LESSONS_DIR / "test_concept.html"
        self.assertTrue(lesson_path.exists())
        self.assertEqual(lesson_path.read_text(encoding="utf-8"), html)

    def test_deploy_updates_manifest(self):
        """Should update manifest.json."""
        html = self._get_valid_html()
        self.workshop.deploy_lesson(html, "test_concept", validate_first=False)

        manifest = json.loads(self.workshop.MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertIn("lessons", manifest)
        self.assertIn("test_concept", manifest["lessons"])
        self.assertEqual(manifest["lessons"]["test_concept"]["file"], "test_concept.html")

    def test_deploy_updates_student_state(self):
        """Should update student state via Librarian."""
        html = self._get_valid_html()
        result = self.workshop.deploy_lesson(html, "test_concept", validate_first=False)

        # Check that student_updated flag is set
        self.assertTrue(result.get("student_updated"))

    def test_deploy_with_validation(self):
        """Should validate before deploying if requested."""
        invalid_html = "<div>Not a valid lesson</div>"
        result = self.workshop.deploy_lesson(invalid_html, "test_concept", validate_first=True)

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Validation failed")
        self.assertIn("validation", result)

    def test_deploy_review_type(self):
        """Review type should use _review suffix."""
        html = self._get_valid_html()
        result = self.workshop.deploy_lesson(html, "test_concept",
                                              creation_type="review",
                                              validate_first=False)

        lesson_path = self.workshop.LESSONS_DIR / "test_concept_review.html"
        self.assertTrue(lesson_path.exists())

    def test_deploy_remediation_type(self):
        """Remediation type should use _remediation suffix."""
        html = self._get_valid_html()
        result = self.workshop.deploy_lesson(html, "test_concept",
                                              creation_type="remediation",
                                              validate_first=False)

        lesson_path = self.workshop.LESSONS_DIR / "test_concept_remediation.html"
        self.assertTrue(lesson_path.exists())

    def _get_valid_html(self):
        """Get valid HTML for deployment tests."""
        return """
        <!DOCTYPE html>
        <html>
        <head><link rel="stylesheet" href="katex.css"></head>
        <body data-lesson-id="test_concept">
            <div data-phase="HOOK">Hook</div>
            <div data-phase="MECHANISM">Mechanism</div>
            <div data-phase="FORMALIZE">Formalize</div>
            <div data-phase="VISUALIZE"><canvas></canvas></div>
            <div data-phase="GATE">
                <div data-gate-type="ARTICULATE">Gate 1</div>
                <div data-gate-type="TRANSFER">Gate 2</div>
            </div>
            <div data-phase="CONNECT">Connect</div>
            <button class="next-btn">Next</button>
        </body>
        </html>
        """


class TestConvenienceMethods(unittest.TestCase):
    """Test convenience methods."""

    def setUp(self):
        self.workshop = Workshop()
        # Use temp directory
        self.temp_dir = tempfile.mkdtemp()
        self.workshop.LESSONS_DIR = Path(self.temp_dir) / "lessons"
        self.workshop.DATA_DIR = self.workshop.LESSONS_DIR / "data"
        self.workshop.MANIFEST_PATH = self.workshop.DATA_DIR / "manifest.json"

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_get_deployed_lessons_empty(self):
        """Should return empty list when no lessons deployed."""
        lessons = self.workshop.get_deployed_lessons()
        self.assertEqual(lessons, [])

    def test_get_deployed_lessons_after_deploy(self):
        """Should return lessons after deployment."""
        html = "<html></html>"
        self.workshop.deploy_lesson(html, "concept_a", validate_first=False)
        self.workshop.deploy_lesson(html, "concept_b", validate_first=False)

        lessons = self.workshop.get_deployed_lessons()
        self.assertEqual(len(lessons), 2)
        ids = [l["concept_id"] for l in lessons]
        self.assertIn("concept_a", ids)
        self.assertIn("concept_b", ids)

    def test_lesson_exists_false(self):
        """Should return False for non-existent lesson."""
        self.assertFalse(self.workshop.lesson_exists("nonexistent"))

    def test_lesson_exists_true(self):
        """Should return True for existing lesson."""
        html = "<html></html>"
        self.workshop.deploy_lesson(html, "my_concept", validate_first=False)
        self.assertTrue(self.workshop.lesson_exists("my_concept"))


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
        print("\nALL WORKSHOP TESTS PASSED")
    else:
        print("\nSOME TESTS FAILED")
        sys.exit(1)
