"""Quick test of Librarian with Stacks + Records"""
from librarian import Librarian

lib = Librarian()

print("=" * 50)
print("STACKS (Knowledge)")
print("=" * 50)
stats = lib.get_library_stats()
print(f"Nodes: {stats['total_nodes']}")
print(f"Edges: {stats['total_edges']}")
print(f"Fragments: {stats['total_fragments']}")

print()
print("=" * 50)
print("RECORDS (Student)")
print("=" * 50)
print(f"Name: {lib.get_student_name()}")
print(f"Primary patterns: {lib.get_primary_patterns()}")
print(f"Mastered: {len(lib.get_mastered_concepts())}")
print(f"Available: {len(lib.get_available_concepts())}")

print()
print("Teaching notes:")
for note in lib.get_teaching_notes()[:3]:
    print(f"  - {note}")

print()
print("Next concepts to learn:")
for c in lib.get_next_concepts(3):
    print(f"  - {c['title']} ({c['fragment_count']} frags)")

print()
print("=" * 50)
print("COMBINED: gather_for_student()")
print("=" * 50)
result = lib.gather_for_student("rotation_matrices")
print(f"Target: {result['target']['title']}")
print(f"Gap to fill: {result['gap_count']} concepts")
print(f"Total fragments: {result['stats']['total_fragments']}")

print()
print("=" * 50)
print("ALL SYSTEMS OPERATIONAL")
print("=" * 50)
