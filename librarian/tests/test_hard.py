"""
Hard Tests for The Librarian

These tests reveal actual weaknesses and limitations.
Each test category ends with INSIGHTS about what's missing.
"""

import sys
from pathlib import Path
from collections import Counter

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from librarian import Librarian

lib = Librarian()

# Colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
MAGENTA = '\033[95m'
RESET = '\033[0m'
BOLD = '\033[1m'
DIM = '\033[2m'


def header(name):
    print(f"\n{CYAN}{'='*70}{RESET}")
    print(f"{CYAN}{BOLD}  {name}{RESET}")
    print(f"{CYAN}{'='*70}{RESET}")


def insight(text):
    print(f"\n  {MAGENTA}{BOLD}INSIGHT:{RESET} {MAGENTA}{text}{RESET}")


def finding(name, result, good=True):
    color = GREEN if good else RED
    symbol = "[OK]" if good else "[!!]"
    print(f"  {color}{symbol}{RESET} {name}: {YELLOW}{result}{RESET}")


def info(text):
    print(f"  {DIM}{text}{RESET}")


# ==============================================================================
# TEST 1: COMPLETENESS - Are we missing implicit prerequisites?
# ==============================================================================

def test_completeness():
    header("TEST 1: PREREQUISITE COMPLETENESS")
    print("  Can you learn the target with ONLY the materials returned?\n")

    # Test: SLAM requires probability concepts, but are they all included?
    result = lib.gather_materials("slam_basics")
    gap_ids = set(result['gap'])

    # Check: Does SLAM path include Bayes rule? (needed for Bayes filter)
    has_bayes = 'bayes_rule' in gap_ids
    finding("SLAM path includes bayes_rule", has_bayes, has_bayes)

    # Check: Does SLAM path include gaussian_distribution? (needed for Kalman)
    has_gaussian = 'gaussian_distribution' in gap_ids
    finding("SLAM path includes gaussian_distribution", has_gaussian, has_gaussian)

    # Check: Does SLAM path include probability_basics?
    has_prob = 'probability_basics' in gap_ids
    finding("SLAM path includes probability_basics", has_prob, has_prob)

    # Now test what's actually connected
    info("\n  Checking edge connectivity...")
    bayes_filter_prereqs = lib.get_direct_prerequisites('bayes_filter')
    finding("bayes_filter direct prerequisites", bayes_filter_prereqs)

    kalman_prereqs = lib.get_direct_prerequisites('kalman_filter')
    finding("kalman_filter direct prerequisites", kalman_prereqs)

    # Find orphan concepts - nodes with no incoming edges that aren't layer 0
    info("\n  Checking for orphan concepts (no incoming edges, not layer 0)...")
    orphans = []
    for nid, node in lib.nodes.items():
        if node['layer'] > 0 and len(lib.get_direct_prerequisites(nid)) == 0:
            orphans.append(f"{nid} (layer {node['layer']})")

    if orphans:
        finding("Orphan concepts found", orphans, good=False)
    else:
        finding("No orphan concepts", "All non-foundation nodes have prerequisites")

    insight(
        "The librarian can only follow EXPLICIT edges. If an important prerequisite "
        "relationship isn't encoded as an edge, students will hit knowledge gaps. "
        "We may need a 'validate_completeness' tool that checks if the graph is complete."
    )


# ==============================================================================
# TEST 2: TEACHING ORDER - Is topological order actually good for teaching?
# ==============================================================================

def test_teaching_order():
    header("TEST 2: TEACHING ORDER QUALITY")
    print("  Topological order != optimal teaching order\n")

    result = lib.gather_materials("inverse_kinematics")
    materials = result['materials']

    # Check: Do intuitions come before equations within topics?
    info("Checking fragment ordering within nodes...")
    bad_ordering = []
    for mat in materials:
        types_order = [f['type'] for f in mat['fragments']]
        # Ideal: intuition should come before equation/derivation
        if 'intuition' in types_order and 'equation' in types_order:
            int_pos = types_order.index('intuition')
            eq_pos = types_order.index('equation')
            if int_pos > eq_pos:
                bad_ordering.append(mat['id'])

    if bad_ordering:
        finding("Nodes with equation before intuition", bad_ordering, good=False)
    else:
        finding("Fragment ordering", "Intuitions come before equations")

    # Check: Are hardware topics interleaved with math topics?
    info("\n  Checking topic interleaving...")
    layer_sequence = [mat['layer'] for mat in materials]
    jumps = sum(1 for i in range(1, len(layer_sequence))
                if abs(layer_sequence[i] - layer_sequence[i-1]) > 1)
    finding(f"Layer jumps in sequence (>1 layer)", f"{jumps} jumps in {len(materials)} nodes",
            good=(jumps < 3))

    # Check: Conceptual grouping
    info("\n  Checking conceptual grouping...")
    # Are all kinematics topics together? Or scattered?
    kinematics_positions = []
    for i, mat in enumerate(materials):
        if 'kinematic' in mat['id']:
            kinematics_positions.append(i)

    if kinematics_positions:
        spread = max(kinematics_positions) - min(kinematics_positions)
        finding(f"Kinematics topic spread", f"positions {kinematics_positions}, spread={spread}",
                good=(spread < 5))

    insight(
        "Topological sort ensures prerequisites come first, but doesn't optimize for: "
        "(1) grouping related concepts, (2) intuition-before-formalism within topics, "
        "(3) cognitive load management. Consider a 'optimize_teaching_order' post-processor."
    )


# ==============================================================================
# TEST 3: MINIMAL SET - Are we returning too much?
# ==============================================================================

def test_minimal_set():
    header("TEST 3: MINIMAL SUFFICIENT SET")
    print("  Are we returning the minimum needed, or everything tangentially related?\n")

    # Compare: Learning FK from scratch vs with some knowledge
    result_scratch = lib.gather_materials("forward_kinematics")
    result_with_math = lib.gather_materials("forward_kinematics",
                                            known=["trigonometry", "linear_algebra", "probability_basics"])

    info("Forward Kinematics:")
    finding("From scratch", f"{result_scratch['gap_count']} concepts")
    finding("With math knowledge", f"{result_with_math['gap_count']} concepts")

    saved = result_scratch['gap_count'] - result_with_math['gap_count']
    finding("Concepts saved by knowing math", saved)

    # Check: What percentage of layer 0 is actually needed for FK?
    layer_0_in_gap = [nid for nid in result_scratch['gap'] if lib.nodes[nid]['layer'] == 0]
    finding("Layer 0 concepts pulled in", f"{layer_0_in_gap} ({len(layer_0_in_gap)}/3)")

    # Is probability_basics needed for FK? (probably not)
    if 'probability_basics' in layer_0_in_gap:
        finding("probability_basics included for FK", "Possibly unnecessary?", good=False)
    else:
        finding("probability_basics NOT included for FK", "Correct - not needed")

    # Test: What if you want JUST differential drive, nothing fancy?
    result_dd = lib.gather_materials("differential_drive")
    info(f"\n  Differential Drive requires: {result_dd['gap_count']} concepts")

    # Does it pull in vision? Grasping? It shouldn't.
    irrelevant = [nid for nid in result_dd['gap']
                  if any(x in nid for x in ['vision', 'image', 'grasp', 'feature', 'neural'])]
    if irrelevant:
        finding("Irrelevant concepts for differential_drive", irrelevant, good=False)
    else:
        finding("No irrelevant concepts", "Clean minimal set")

    insight(
        "The librarian returns EXACTLY what the graph says is needed - no more, no less. "
        "If the graph has unnecessary edges, we return unnecessary concepts. "
        "Consider a 'prune_redundant' tool that analyzes which prerequisites are truly needed."
    )


# ==============================================================================
# TEST 4: FRAGMENT RELEVANCE - Are all fragments equally useful?
# ==============================================================================

def test_fragment_relevance():
    header("TEST 4: FRAGMENT RELEVANCE & BALANCE")
    print("  Not all fragments are equally important for learning\n")

    result = lib.gather_materials("inverse_kinematics")

    # Count fragment types across all materials
    type_counts = Counter()
    for mat in result['materials']:
        for frag in mat['fragments']:
            type_counts[frag['type']] += 1

    info("Fragment type distribution:")
    for ftype, count in type_counts.most_common():
        pct = count / sum(type_counts.values()) * 100
        bar = "#" * int(pct / 2)
        print(f"    {ftype:15} {count:3} ({pct:5.1f}%) {bar}")

    # Check balance
    total = sum(type_counts.values())
    intuition_pct = type_counts.get('intuition', 0) / total * 100
    definition_pct = type_counts.get('definition', 0) / total * 100
    equation_pct = type_counts.get('equation', 0) / total * 100

    finding(f"Intuition coverage", f"{intuition_pct:.1f}%",
            good=(intuition_pct >= 20))
    finding(f"Definition coverage", f"{definition_pct:.1f}%")
    finding(f"Equation coverage", f"{equation_pct:.1f}%")

    # Check: Are there any nodes with NO intuition?
    no_intuition = []
    for mat in result['materials']:
        types = [f['type'] for f in mat['fragments']]
        if 'intuition' not in types:
            no_intuition.append(mat['id'])

    if no_intuition:
        finding("Nodes lacking intuition fragments", no_intuition[:5], good=False)
    else:
        finding("All nodes have intuition", "Good coverage")

    # Check: Exercises?
    exercise_count = type_counts.get('exercise', 0)
    finding(f"Exercise fragments", f"{exercise_count} total",
            good=(exercise_count > 0))

    insight(
        "The librarian returns ALL fragments without scoring relevance. For a lesson, "
        "you might want: (1) fragment importance scoring, (2) automatic type balancing, "
        "(3) 'get_fragments_for_phase' that returns intuitions for intro, equations for deep dive."
    )


# ==============================================================================
# TEST 5: MULTIPLE LEARNING PATHS - Which path is better?
# ==============================================================================

def test_multiple_paths():
    header("TEST 5: PATH OPTIMIZATION")
    print("  Same destination, different starting points - which is better?\n")

    # Scenario: Student wants to learn localization
    # Path A: Start from trigonometry (math-first approach)
    # Path B: Start from sensors (hands-on approach)

    info("Target: localization_basics\n")

    # Check if both paths are possible
    path_from_trig = lib.get_learning_path("trigonometry", "localization_basics")
    path_from_sensors = lib.get_learning_path("sensors_overview", "localization_basics")

    if path_from_trig:
        result_trig = lib.gather_materials("localization_basics", known=["trigonometry"])
        finding("Path from trigonometry", f"{result_trig['gap_count']} concepts to learn")
    else:
        finding("Path from trigonometry", "No direct path exists", good=False)

    if path_from_sensors:
        result_sensors = lib.gather_materials("localization_basics", known=["sensors_overview"])
        finding("Path from sensors", f"{result_sensors['gap_count']} concepts to learn")
    else:
        finding("Path from sensors", "No direct path exists", good=False)

    # What's the overlap?
    if path_from_trig and path_from_sensors:
        gap_trig = set(result_trig['gap'])
        gap_sensors = set(result_sensors['gap'])
        overlap = gap_trig & gap_sensors
        only_trig = gap_trig - gap_sensors
        only_sensors = gap_sensors - gap_trig

        info(f"\n  Overlap: {len(overlap)} concepts")
        info(f"  Only in trig path: {len(only_trig)} concepts")
        info(f"  Only in sensors path: {len(only_sensors)} concepts")

        # Show what's different
        if only_trig:
            finding("Trig path includes extra", list(only_trig)[:3])
        if only_sensors:
            finding("Sensors path includes extra", list(only_sensors)[:3])

    insight(
        "The librarian doesn't know which path is 'better' - it just computes the gap. "
        "Consider a 'recommend_path' tool that factors in: (1) student's learning style, "
        "(2) total cognitive load, (3) practical vs theoretical preference."
    )


# ==============================================================================
# TEST 6: DIFFICULTY ESTIMATION - How hard is the jump?
# ==============================================================================

def test_difficulty():
    header("TEST 6: DIFFICULTY ESTIMATION")
    print("  Not all gaps are equal - some are harder to bridge\n")

    # Compare different learning goals
    goals = [
        ("trigonometry", "rotation_matrices", "Easy - one step"),
        ("trigonometry", "forward_kinematics", "Medium - few steps"),
        ("trigonometry", "slam_basics", "Hard - many steps"),
        ("forward_kinematics", "inverse_kinematics", "Medium - related"),
    ]

    for known, target, expected in goals:
        result = lib.gather_materials(target, known=[known])
        gap = result['gap_count']
        frags = result['stats']['total_fragments']
        layers = result['stats']['layers_spanned']

        difficulty_score = gap * 0.5 + frags * 0.1 + layers * 2
        info(f"\n  {known} -> {target} ({expected})")
        finding("Gap", f"{gap} concepts, {frags} fragments, {layers} layers")
        finding("Naive difficulty score", f"{difficulty_score:.1f}")

    # The librarian has no concept of "this is a big jump"
    info("\n  Current metrics available:")
    info("  - gap_count (number of concepts)")
    info("  - total_fragments (amount of content)")
    info("  - layers_spanned (depth of graph)")

    insight(
        "The librarian provides raw counts but no difficulty estimation. "
        "A 'estimate_difficulty' tool could factor in: (1) conceptual density, "
        "(2) math intensity, (3) average time-to-learn per topic, (4) prerequisite depth."
    )


# ==============================================================================
# TEST 7: REAL ARCHITECT QUERIES - What would the Architect actually ask?
# ==============================================================================

def test_architect_queries():
    header("TEST 7: REAL ARCHITECT QUERIES")
    print("  Testing queries the Architect would actually make\n")

    # Query 1: "Build me a lesson on robot arms"
    info('Query: "Materials for teaching robot arms"')
    info("  (No single node called 'robot_arms' - must interpret)")

    arm_related = lib.search_nodes("arm")
    kinematics = lib.search_nodes("kinematic")
    finding("Search 'arm'", [n['id'] for n in arm_related] if arm_related else "No matches")
    finding("Search 'kinematic'", [n['id'] for n in kinematics])

    # Query 2: "What should I teach before SLAM?"
    info('\n  Query: "What should I teach before SLAM?"')
    prereqs = lib.get_all_prerequisites("slam_basics")
    finding("Direct answer", f"{len(prereqs)} prerequisites")

    # But can we group them by theme?
    kinematics_prereqs = [p for p in prereqs if 'kinematic' in p]
    sensor_prereqs = [p for p in prereqs if 'sensor' in p or 'encoder' in p or 'imu' in p]
    vision_prereqs = [p for p in prereqs if 'vision' in p or 'image' in p or 'feature' in p]

    info("  Grouped by theme:")
    info(f"    Kinematics: {kinematics_prereqs}")
    info(f"    Sensors: {sensor_prereqs}")
    info(f"    Vision: {vision_prereqs}")

    # Query 3: "What's the fastest path to building a robot that moves?"
    info('\n  Query: "Fastest path to a moving robot"')
    # This is ambiguous - differential_drive? locomotion? odometry?
    candidates = ['differential_drive', 'locomotion_basics', 'odometry']
    for c in candidates:
        result = lib.gather_materials(c)
        finding(f"Path to {c}", f"{result['gap_count']} concepts")

    insight(
        "The Architect will ask fuzzy questions. The librarian only answers precise queries. "
        "Consider an 'interpret_query' layer (Claude-powered) that maps natural language "
        "to librarian API calls: 'robot arms' -> gather_materials('inverse_kinematics')."
    )


# ==============================================================================
# SUMMARY
# ==============================================================================

def print_summary():
    print(f"\n{'='*70}")
    print(f"{BOLD}SUMMARY OF LIBRARIAN LIMITATIONS{RESET}")
    print(f"{'='*70}\n")

    limitations = [
        ("Completeness", "Only follows explicit edges - implicit prerequisites can be missed"),
        ("Teaching Order", "Topological order != optimal teaching order"),
        ("Minimal Set", "Returns exactly what graph says - no redundancy pruning"),
        ("Fragment Relevance", "All fragments equal - no importance scoring"),
        ("Path Optimization", "No 'better path' concept - just computes gap"),
        ("Difficulty", "Raw counts only - no difficulty estimation"),
        ("Query Interpretation", "Precise queries only - no fuzzy/natural language"),
    ]

    print(f"  {BOLD}Current Limitations:{RESET}")
    for name, desc in limitations:
        print(f"    {YELLOW}*{RESET} {BOLD}{name}:{RESET} {desc}")

    print(f"\n  {BOLD}Suggested Tools to Build:{RESET}")
    tools = [
        "validate_completeness() - Check if graph has all needed edges",
        "optimize_teaching_order() - Reorder for pedagogy, not just topology",
        "prune_redundant() - Remove unnecessary prerequisites",
        "score_fragments() - Rank fragment importance",
        "estimate_difficulty() - Predict learning effort",
        "recommend_path() - Suggest best path based on student profile",
        "interpret_query() - Map natural language to API calls (Claude layer)",
    ]
    for tool in tools:
        print(f"    {CYAN}>{RESET} {tool}")

    print(f"\n{'='*70}\n")


# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == "__main__":
    print(f"\n{BOLD}THE LIBRARIAN - Hard Tests{RESET}")
    print(f"Revealing actual limitations and missing capabilities\n")

    test_completeness()
    test_teaching_order()
    test_minimal_set()
    test_fragment_relevance()
    test_multiple_paths()
    test_difficulty()
    test_architect_queries()

    print_summary()
