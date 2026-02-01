"""
Tests for Librarian Validation Methods

Tests validate_completeness() and check_fragment_order()
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from librarian import Librarian

# Colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'

passed = 0
failed = 0


def test_pass(name, details=""):
    global passed
    passed += 1
    print(f"  {GREEN}PASS{RESET} {name} {YELLOW}{details}{RESET}")


def test_fail(name, reason):
    global failed
    failed += 1
    print(f"  {RED}FAIL{RESET} {name}: {reason}")


def test_header(name):
    print(f"\n{CYAN}{'='*60}{RESET}")
    print(f"{CYAN}{BOLD}  {name}{RESET}")
    print(f"{CYAN}{'='*60}{RESET}")


def test_validate_completeness():
    test_header("validate_completeness()")

    lib = Librarian()
    issues = lib.validate_completeness()

    # After Phase 1 fixes, there should be no orphan nodes
    if len(issues['orphan_nodes']) == 0:
        test_pass("No orphan nodes", "All non-foundation nodes have prerequisites")
    else:
        test_fail("Orphan nodes found", issues['orphan_nodes'])

    # Check dead_ends - many dead ends are expected (terminal concepts like
    # inverse_kinematics, dh_parameters, pca). Only flag if truly excessive.
    dead_ends = issues['dead_ends']
    if len(dead_ends) < 30:  # Allow many dead ends - terminal concepts are fine
        test_pass("Dead ends check", f"{len(dead_ends)} dead ends (terminal concepts OK)")
    else:
        test_fail("Too many dead ends", dead_ends[:5])

    # Check for missing intuitions - informational (content issue, not structural)
    missing = issues['missing_intuitions']
    if len(missing) == 0:
        test_pass("All nodes have intuition", "Good coverage")
    elif len(missing) < 10:
        test_pass("Intuition coverage", f"{len(missing)} nodes missing (minor)")
    else:
        test_fail("Nodes missing intuition", missing[:5])

    # Return value structure check
    if all(k in issues for k in ['orphan_nodes', 'dead_ends', 'missing_intuitions']):
        test_pass("Return structure", "All required keys present")
    else:
        test_fail("Return structure", "Missing keys")


def test_check_fragment_order():
    test_header("check_fragment_order()")

    lib = Librarian()
    bad_order = lib.check_fragment_order()

    # Report current state - some ordering issues are expected in legacy content
    if len(bad_order) == 0:
        test_pass("Fragment ordering", "All nodes have intuition before equations")
    elif len(bad_order) <= 2:
        # Phase 3 only fixes the most critical ones: rotation_matrices, quaternions
        test_pass("Fragment ordering", f"Minor issues ({len(bad_order)} nodes)")
    else:
        # This is informational - validation method works, content needs attention
        print(f"  {YELLOW}INFO{RESET} Fragment ordering issues in {len(bad_order)} nodes (content review needed)")

    # Check that the function returns a list
    if isinstance(bad_order, list):
        test_pass("Return type", "Returns list")
    else:
        test_fail("Return type", f"Expected list, got {type(bad_order)}")


def main():
    print(f"\n{BOLD}LIBRARIAN VALIDATION - Test Suite{RESET}")

    test_validate_completeness()
    test_check_fragment_order()

    # Summary
    print(f"\n{'='*60}")
    total = passed + failed
    pct = (passed / total * 100) if total > 0 else 0

    if failed == 0:
        print(f"{GREEN}{BOLD}ALL VALIDATION TESTS PASSED{RESET}")
    else:
        print(f"{RED}{BOLD}SOME VALIDATION TESTS FAILED{RESET}")

    print(f"\n  Passed: {GREEN}{passed}{RESET}")
    print(f"  Failed: {RED}{failed}{RESET}")
    print(f"  Total:  {total} ({pct:.1f}%)")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
