"""
Comprehensive Test Suite for The Librarian

Tests:
1. Basic Operations - node retrieval, search
2. Graph Traversal - prerequisites, dependents, paths
3. Material Gathering - the core function
4. Edge Cases - invalid inputs, empty sets
5. Consistency - topological order, completeness
6. Performance - timing on various queries
"""

import sys
import time
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from librarian import Librarian

# ANSI colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'

def test_header(name):
    print(f"\n{CYAN}{'='*60}{RESET}")
    print(f"{CYAN}{BOLD}  {name}{RESET}")
    print(f"{CYAN}{'='*60}{RESET}")

def test_pass(name, details=""):
    print(f"  {GREEN}PASS{RESET} {name} {YELLOW}{details}{RESET}")

def test_fail(name, reason):
    print(f"  {RED}FAIL{RESET} {name}: {reason}")

def test_info(msg):
    print(f"  {YELLOW}INFO{RESET} {msg}")


class LibrarianTestSuite:
    def __init__(self):
        self.lib = Librarian()
        self.passed = 0
        self.failed = 0
        self.errors = []

    def run_all(self):
        print(f"\n{BOLD}THE LIBRARIAN - Test Suite{RESET}")
        print(f"Testing against library with {len(self.lib.nodes)} nodes, {len(self.lib.edges)} edges\n")

        self.test_basic_operations()
        self.test_graph_traversal()
        self.test_learning_paths()
        self.test_gather_materials()
        self.test_edge_cases()
        self.test_consistency()
        self.test_performance()

        self.print_summary()

    # ==================== BASIC OPERATIONS ====================

    def test_basic_operations(self):
        test_header("BASIC OPERATIONS")

        # Test get_node
        node = self.lib.get_node("trigonometry")
        if node and node['title']:
            self.passed += 1
            test_pass("get_node('trigonometry')", f"-> {node['title']}")
        else:
            self.failed += 1
            test_fail("get_node('trigonometry')", "Node not found")

        # Test get_node with invalid ID
        node = self.lib.get_node("nonexistent_concept")
        if node is None:
            self.passed += 1
            test_pass("get_node('nonexistent')", "-> None (correct)")
        else:
            self.failed += 1
            test_fail("get_node('nonexistent')", "Should return None")

        # Test get_all_nodes
        nodes = self.lib.get_all_nodes()
        if len(nodes) == 74:
            self.passed += 1
            test_pass("get_all_nodes()", f"-> {len(nodes)} nodes")
        else:
            self.failed += 1
            test_fail("get_all_nodes()", f"Expected 74, got {len(nodes)}")

        # Test get_nodes_by_layer
        layer_0 = self.lib.get_nodes_by_layer(0)
        if len(layer_0) == 3:
            self.passed += 1
            test_pass("get_nodes_by_layer(0)", f"-> {len(layer_0)} nodes")
        else:
            self.failed += 1
            test_fail("get_nodes_by_layer(0)", f"Expected 3, got {len(layer_0)}")

        # Test search_nodes
        results = self.lib.search_nodes("kinematic")
        if len(results) >= 3:  # forward, differential, inverse kinematics
            self.passed += 1
            test_pass("search_nodes('kinematic')", f"-> {len(results)} matches")
        else:
            self.failed += 1
            test_fail("search_nodes('kinematic')", f"Expected >=3, got {len(results)}")

        # Test search_fragments
        frags = self.lib.search_fragments("matrix")
        if len(frags) > 0:
            self.passed += 1
            test_pass("search_fragments('matrix')", f"-> {len(frags)} matches")
        else:
            self.failed += 1
            test_fail("search_fragments('matrix')", "No fragments found")

    # ==================== GRAPH TRAVERSAL ====================

    def test_graph_traversal(self):
        test_header("GRAPH TRAVERSAL")

        # Test direct prerequisites
        prereqs = self.lib.get_direct_prerequisites("forward_kinematics")
        expected = {'rotation_matrices', 'coordinate_systems', 'homogeneous_transforms',
                    'degrees_of_freedom', 'quaternions'}
        if set(prereqs) == expected:
            self.passed += 1
            test_pass("get_direct_prerequisites('forward_kinematics')", f"-> {len(prereqs)} prereqs")
        else:
            self.failed += 1
            test_fail("get_direct_prerequisites", f"Got {prereqs}, expected {expected}")
            self.errors.append(f"FK prereqs: got {set(prereqs)}, expected {expected}")

        # Test direct dependents
        deps = self.lib.get_direct_dependents("trigonometry")
        if 'rotation_matrices' in deps and 'coordinate_systems' in deps:
            self.passed += 1
            test_pass("get_direct_dependents('trigonometry')", f"-> {deps}")
        else:
            self.failed += 1
            test_fail("get_direct_dependents", f"Missing expected dependents in {deps}")

        # Test all prerequisites (transitive)
        all_prereqs = self.lib.get_all_prerequisites("slam_basics")
        if len(all_prereqs) > 20:  # SLAM should have many prerequisites
            self.passed += 1
            test_pass("get_all_prerequisites('slam_basics')", f"-> {len(all_prereqs)} total")
        else:
            self.failed += 1
            test_fail("get_all_prerequisites", f"Expected >20, got {len(all_prereqs)}")

        # Test all dependents
        all_deps = self.lib.get_all_dependents("trigonometry")
        if len(all_deps) > 10:  # Trig unlocks many things
            self.passed += 1
            test_pass("get_all_dependents('trigonometry')", f"-> {len(all_deps)} total")
        else:
            self.failed += 1
            test_fail("get_all_dependents", f"Expected >10, got {len(all_deps)}")

        # Test layer 0 has no prerequisites
        for node_id in self.lib.layers.get(0, []):
            prereqs = self.lib.get_direct_prerequisites(node_id)
            if len(prereqs) > 0:
                self.failed += 1
                test_fail(f"Layer 0 node '{node_id}'", f"Has prerequisites: {prereqs}")
                break
        else:
            self.passed += 1
            test_pass("Layer 0 nodes have no prerequisites", "-> Verified")

    # ==================== LEARNING PATHS ====================

    def test_learning_paths(self):
        test_header("LEARNING PATHS")

        # Test path from trig to forward_kinematics
        path = self.lib.get_learning_path("trigonometry", "forward_kinematics")
        if path and path[0] == "trigonometry" and path[-1] == "forward_kinematics":
            self.passed += 1
            test_pass("path(trig -> FK)", f"-> {' -> '.join(path)}")
        else:
            self.failed += 1
            test_fail("path(trig -> FK)", f"Invalid path: {path}")

        # Test path to self
        path = self.lib.get_learning_path("trigonometry", "trigonometry")
        if path == ["trigonometry"]:
            self.passed += 1
            test_pass("path(trig -> trig)", "-> [trigonometry]")
        else:
            self.failed += 1
            test_fail("path(trig -> trig)", f"Expected self, got {path}")

        # Test impossible path (reverse direction)
        path = self.lib.get_learning_path("slam_basics", "trigonometry")
        if path is None:
            self.passed += 1
            test_pass("path(SLAM -> trig)", "-> None (correct, wrong direction)")
        else:
            self.failed += 1
            test_fail("path(SLAM -> trig)", f"Should be None, got {path}")

        # Test topological sort with connected nodes
        nodes = ["forward_kinematics", "dh_parameters", "differential_kinematics"]
        sorted_nodes = self.lib.topological_sort(nodes)
        # FK should come first (others depend on it)
        if sorted_nodes[0] == "forward_kinematics":
            self.passed += 1
            test_pass("topological_sort", f"-> {sorted_nodes}")
        else:
            self.failed += 1
            test_fail("topological_sort", f"FK should be first, got {sorted_nodes}")

    # ==================== GATHER MATERIALS ====================

    def test_gather_materials(self):
        test_header("GATHER MATERIALS (Core Function)")

        # Basic gather
        result = self.lib.gather_materials("forward_kinematics")
        if result.get('gap_count', 0) > 0 and not result.get('error'):
            self.passed += 1
            test_pass("gather(FK, no known)",
                     f"-> {result['gap_count']} concepts, {result['stats']['total_fragments']} frags")
        else:
            self.failed += 1
            test_fail("gather(FK, no known)", str(result.get('error', 'Empty result')))

        # Gather with known prerequisites
        result = self.lib.gather_materials("forward_kinematics",
                                           known=["trigonometry", "linear_algebra"])
        # Should have fewer concepts than gathering from scratch
        if result['gap_count'] < 10:
            self.passed += 1
            test_pass("gather(FK, known=[trig, linalg])", f"-> {result['gap_count']} concepts")
        else:
            self.failed += 1
            test_fail("gather(FK, known)", f"Gap too large: {result['gap_count']}")

        # Gather with fragment type filter
        result = self.lib.gather_materials("forward_kinematics",
                                           fragment_types=["intuition"])
        intuition_count = result['stats']['total_fragments']
        result_all = self.lib.gather_materials("forward_kinematics")
        all_count = result_all['stats']['total_fragments']
        if intuition_count < all_count:
            self.passed += 1
            test_pass("gather(FK, types=[intuition])",
                     f"-> {intuition_count} frags (vs {all_count} total)")
        else:
            self.failed += 1
            test_fail("gather with type filter", "Filter didn't reduce fragments")

        # Gather for SLAM (complex case)
        result = self.lib.gather_materials("slam_basics", known=["trigonometry"])
        if result['gap_count'] > 30:  # SLAM needs many concepts
            self.passed += 1
            test_pass("gather(SLAM, known=[trig])",
                     f"-> {result['gap_count']} concepts across {result['stats']['layers_spanned']} layers")
        else:
            self.failed += 1
            test_fail("gather(SLAM)", f"Expected >30 concepts, got {result['gap_count']}")

        # Verify materials are in topological order
        result = self.lib.gather_materials("inverse_kinematics")
        materials = result['materials']
        for i, mat in enumerate(materials):
            for prereq in mat.get('direct_prerequisites', []):
                # Find prereq position
                prereq_pos = next((j for j, m in enumerate(materials) if m['id'] == prereq), -1)
                if prereq_pos >= i:
                    self.failed += 1
                    test_fail("Topological order",
                             f"{prereq} should come before {mat['id']}")
                    break
        else:
            self.passed += 1
            test_pass("Materials in topological order", "-> Verified")

    # ==================== EDGE CASES ====================

    def test_edge_cases(self):
        test_header("EDGE CASES")

        # Invalid target
        result = self.lib.gather_materials("nonexistent_concept")
        if 'error' in result:
            self.passed += 1
            test_pass("gather(nonexistent)", f"-> Error: {result['error']}")
        else:
            self.failed += 1
            test_fail("gather(nonexistent)", "Should return error")

        # Empty known list
        result = self.lib.gather_materials("forward_kinematics", known=[])
        if not result.get('error'):
            self.passed += 1
            test_pass("gather(FK, known=[])", "-> Works correctly")
        else:
            self.failed += 1
            test_fail("gather with empty known", str(result.get('error')))

        # Known includes invalid node
        result = self.lib.gather_materials("forward_kinematics",
                                           known=["trigonometry", "fake_node"])
        if not result.get('error'):
            self.passed += 1
            test_pass("gather(FK, known=[trig, fake])", "-> Ignores invalid known")
        else:
            self.failed += 1
            test_fail("gather with invalid known", str(result.get('error')))

        # Target already known
        result = self.lib.gather_materials("trigonometry", known=["trigonometry"])
        if result['gap_count'] == 1:  # Just the target itself
            self.passed += 1
            test_pass("gather(trig, known=[trig])", f"-> {result['gap_count']} concept (just target)")
        else:
            self.failed += 1
            test_fail("gather target already known", f"Expected 1, got {result['gap_count']}")

        # Get fragments for node with no pool
        frags = self.lib.get_fragments("nonexistent")
        if frags == []:
            self.passed += 1
            test_pass("get_fragments(nonexistent)", "-> []")
        else:
            self.failed += 1
            test_fail("get_fragments(nonexistent)", f"Expected [], got {frags}")

    # ==================== CONSISTENCY CHECKS ====================

    def test_consistency(self):
        test_header("CONSISTENCY CHECKS")

        # All edges reference valid nodes
        invalid_edges = []
        for edge in self.lib.edges:
            if edge['from'] not in self.lib.nodes:
                invalid_edges.append(f"Invalid from: {edge['from']}")
            if edge['to'] not in self.lib.nodes:
                invalid_edges.append(f"Invalid to: {edge['to']}")

        if not invalid_edges:
            self.passed += 1
            test_pass("All edges reference valid nodes", f"-> {len(self.lib.edges)} edges OK")
        else:
            self.failed += 1
            test_fail("Edge validity", str(invalid_edges[:3]))

        # No self-loops
        self_loops = [e for e in self.lib.edges if e['from'] == e['to']]
        if not self_loops:
            self.passed += 1
            test_pass("No self-loop edges", "-> Verified")
        else:
            self.failed += 1
            test_fail("Self-loops found", str(self_loops))

        # Layers are contiguous (0, 1, 2, ... n)
        layers = sorted(self.lib.layers.keys())
        expected = list(range(len(layers)))
        if layers == expected:
            self.passed += 1
            test_pass("Layers are contiguous", f"-> {layers}")
        else:
            self.failed += 1
            test_fail("Layer contiguity", f"Expected {expected}, got {layers}")

        # All nodes have at least one fragment
        empty_nodes = [nid for nid, node in self.lib.nodes.items()
                       if len(node.get('pool', [])) == 0]
        if not empty_nodes:
            self.passed += 1
            test_pass("All nodes have fragments", "-> Verified")
        else:
            self.failed += 1
            test_fail("Empty nodes", str(empty_nodes))

        # Check for cycles (would break topological sort)
        # Simple check: can we topo-sort all nodes?
        all_ids = list(self.lib.nodes.keys())
        sorted_all = self.lib.topological_sort(all_ids)
        if len(sorted_all) == len(all_ids):
            self.passed += 1
            test_pass("Graph is acyclic (DAG)", "-> Verified via topo-sort")
        else:
            self.failed += 1
            test_fail("Cycle detection", f"Topo-sort returned {len(sorted_all)}/{len(all_ids)}")

    # ==================== PERFORMANCE ====================

    def test_performance(self):
        test_header("PERFORMANCE")

        # Time gather for simple concept
        start = time.time()
        for _ in range(100):
            self.lib.gather_materials("forward_kinematics")
        elapsed = time.time() - start
        avg_ms = (elapsed / 100) * 1000

        if avg_ms < 50:
            self.passed += 1
            test_pass("gather(FK) x100", f"-> {avg_ms:.2f}ms avg")
        else:
            self.failed += 1
            test_fail("Performance", f"Too slow: {avg_ms:.2f}ms")

        # Time gather for complex concept
        start = time.time()
        for _ in range(100):
            self.lib.gather_materials("slam_basics", known=["trigonometry"])
        elapsed = time.time() - start
        avg_ms = (elapsed / 100) * 1000

        if avg_ms < 100:
            self.passed += 1
            test_pass("gather(SLAM) x100", f"-> {avg_ms:.2f}ms avg")
        else:
            self.failed += 1
            test_fail("Performance", f"Too slow: {avg_ms:.2f}ms")

        # Time all prerequisites for deep node
        start = time.time()
        for _ in range(1000):
            self.lib.get_all_prerequisites("slam_basics")
        elapsed = time.time() - start
        avg_ms = (elapsed / 1000) * 1000

        if avg_ms < 5:
            self.passed += 1
            test_pass("get_all_prerequisites x1000", f"-> {avg_ms:.3f}ms avg")
        else:
            self.failed += 1
            test_fail("Performance", f"Too slow: {avg_ms:.3f}ms")

    # ==================== SUMMARY ====================

    def print_summary(self):
        print(f"\n{'='*60}")
        total = self.passed + self.failed
        pct = (self.passed / total * 100) if total > 0 else 0

        if self.failed == 0:
            print(f"{GREEN}{BOLD}ALL TESTS PASSED{RESET}")
        else:
            print(f"{RED}{BOLD}SOME TESTS FAILED{RESET}")

        print(f"\n  Passed: {GREEN}{self.passed}{RESET}")
        print(f"  Failed: {RED}{self.failed}{RESET}")
        print(f"  Total:  {total} ({pct:.1f}%)")

        if self.errors:
            print(f"\n{RED}Errors:{RESET}")
            for err in self.errors[:5]:
                print(f"  - {err}")

        print(f"{'='*60}\n")


if __name__ == "__main__":
    suite = LibrarianTestSuite()
    suite.run_all()
