"""
Tests for estimate_difficulty() method
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from librarian import Librarian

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


def main():
    print(f"\n{BOLD}DIFFICULTY ESTIMATION - Test Suite{RESET}\n")

    lib = Librarian()

    # Test 1: Easy path (trig -> rotation_matrices)
    print(f"{CYAN}Test 1: Easy path{RESET}")
    d = lib.estimate_difficulty(['trigonometry'], 'rotation_matrices')
    print(f"  concepts={d['concept_count']}, frags={d['fragment_count']}, score={d['difficulty_score']}")
    if d['difficulty_score'] < 15:
        test_pass("Easy path score", f"score={d['difficulty_score']} < 15")
    else:
        test_fail("Easy path score", f"score={d['difficulty_score']} >= 15")

    # Test 2: Hard path (trig -> slam_basics)
    print(f"\n{CYAN}Test 2: Hard path{RESET}")
    d = lib.estimate_difficulty(['trigonometry'], 'slam_basics')
    print(f"  concepts={d['concept_count']}, frags={d['fragment_count']}, score={d['difficulty_score']}")
    if d['difficulty_score'] > 40:
        test_pass("Hard path score", f"score={d['difficulty_score']} > 40")
    else:
        test_fail("Hard path score", f"score={d['difficulty_score']} <= 40")

    # Test 3: Compare related concepts (FK -> IK should be easier than trig -> IK)
    print(f"\n{CYAN}Test 3: Related concepts easier{RESET}")
    d_fk_ik = lib.estimate_difficulty(['forward_kinematics'], 'inverse_kinematics')
    d_trig_ik = lib.estimate_difficulty(['trigonometry'], 'inverse_kinematics')
    print(f"  FK->IK score={d_fk_ik['difficulty_score']}, trig->IK score={d_trig_ik['difficulty_score']}")
    if d_fk_ik['difficulty_score'] < d_trig_ik['difficulty_score']:
        test_pass("Related concepts easier", "FK->IK < trig->IK")
    else:
        test_fail("Related concepts easier", "FK->IK should be easier")

    # Test 4: Math intensity calculation
    print(f"\n{CYAN}Test 4: Math intensity{RESET}")
    d = lib.estimate_difficulty(['trigonometry'], 'forward_kinematics')
    if 0 <= d['math_intensity'] <= 1:
        test_pass("Math intensity range", f"intensity={d['math_intensity']}")
    else:
        test_fail("Math intensity range", f"intensity={d['math_intensity']} not in [0,1]")

    # Test 5: Error handling
    print(f"\n{CYAN}Test 5: Error handling{RESET}")
    d = lib.estimate_difficulty(['trigonometry'], 'nonexistent')
    if 'error' in d:
        test_pass("Error handling", "Returns error for invalid target")
    else:
        test_fail("Error handling", "Should return error")

    # Test 6: All required fields present
    print(f"\n{CYAN}Test 6: Return structure{RESET}")
    d = lib.estimate_difficulty(['trigonometry'], 'rotation_matrices')
    required = ['concept_count', 'fragment_count', 'layers_spanned',
                'equation_count', 'math_intensity', 'difficulty_score']
    missing = [k for k in required if k not in d]
    if not missing:
        test_pass("Return structure", "All required fields present")
    else:
        test_fail("Return structure", f"Missing: {missing}")

    # Summary
    print(f"\n{'='*50}")
    total = passed + failed
    pct = (passed / total * 100) if total > 0 else 0
    if failed == 0:
        print(f"{GREEN}{BOLD}ALL TESTS PASSED{RESET}")
    else:
        print(f"{RED}{BOLD}SOME TESTS FAILED{RESET}")
    print(f"\n  Passed: {GREEN}{passed}{RESET}")
    print(f"  Failed: {RED}{failed}{RESET}")
    print(f"  Total:  {total} ({pct:.1f}%)")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
