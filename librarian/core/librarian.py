"""
The Librarian - Knowledge Graph Retrieval System

Deterministic operations over the Library of Alexandria.
The Librarian retrieves, traverses, filters, and orders knowledge.

Two sections:
- STACKS: The knowledge graph (concepts, prerequisites, fragments)
- RECORDS: The student profile (cognition, mastery, history)
"""

import json
from pathlib import Path
from collections import deque
from datetime import datetime
from typing import Optional


class Librarian:
    """
    The Librarian of the Library of Alexandria.

    Responsibilities:
    - STACKS: Traverse the prerequisite graph, retrieve nodes and fragments
    - RECORDS: Query student profile, track mastery, log history
    - Order materials in teachable sequence
    - Find learning paths between concepts
    """

    def __init__(self, library_path: str = None, records_path: str = None):
        # Stacks (knowledge graph)
        if library_path is None:
            library_path = Path(__file__).parent / "library.json"
        self.library_path = Path(library_path)
        self._load_library()
        self._build_indices()

        # Records (student data)
        if records_path is None:
            records_path = Path(__file__).parent.parent / "records" / "student.json"
        self.records_path = Path(records_path)
        self._load_records()

    def _load_library(self):
        """Load the library JSON file."""
        with open(self.library_path, encoding='utf-8') as f:
            self.library = json.load(f)
        self.nodes = {n['id']: n for n in self.library['graph']['nodes']}
        self.edges = self.library['graph']['edges']

    def _build_indices(self):
        """Build lookup indices for fast traversal."""
        # Prerequisites: node_id -> list of nodes that must come before
        self.prerequisites = {nid: [] for nid in self.nodes}
        # Dependents: node_id -> list of nodes that depend on this
        self.dependents = {nid: [] for nid in self.nodes}

        for edge in self.edges:
            from_id, to_id = edge['from'], edge['to']
            if to_id in self.prerequisites and from_id in self.nodes:
                self.prerequisites[to_id].append(from_id)
            if from_id in self.dependents and to_id in self.nodes:
                self.dependents[from_id].append(to_id)

        # Layer index: layer -> list of node_ids
        self.layers = {}
        for nid, node in self.nodes.items():
            layer = node['layer']
            if layer not in self.layers:
                self.layers[layer] = []
            self.layers[layer].append(nid)

    def _load_records(self):
        """Load the student records file."""
        if self.records_path.exists():
            with open(self.records_path, encoding='utf-8') as f:
                self.records = json.load(f)
        else:
            # Initialize empty records if file doesn't exist
            self.records = {
                "schema_version": "1.0",
                "last_updated": None,
                "profile": {"name": "Unknown", "cognition": {"patterns": [], "teaching_notes": []}},
                "mastery": {},
                "history": {"sessions": []}
            }

    def _save_records(self):
        """Save the student records file."""
        self.records["last_updated"] = datetime.now().isoformat()
        with open(self.records_path, 'w', encoding='utf-8') as f:
            json.dump(self.records, f, indent=2)

    # ==================== NODE OPERATIONS ====================

    def get_node(self, node_id: str) -> Optional[dict]:
        """Get a node by ID."""
        return self.nodes.get(node_id)

    def get_all_nodes(self) -> list[dict]:
        """Get all nodes."""
        return list(self.nodes.values())

    def get_nodes_by_layer(self, layer: int) -> list[dict]:
        """Get all nodes in a specific layer."""
        node_ids = self.layers.get(layer, [])
        return [self.nodes[nid] for nid in node_ids]

    def search_nodes(self, query: str) -> list[dict]:
        """Search nodes by title (case-insensitive substring match)."""
        query_lower = query.lower()
        results = []
        for node in self.nodes.values():
            if query_lower in node['title'].lower() or query_lower in node['id'].lower():
                results.append(node)
        return results

    # ==================== SUB-TOPIC OPERATIONS ====================

    def get_sub_topics(self, concept_id: str) -> list[dict]:
        """Get all sub-topics for a concept, ordered by 'order' field."""
        node = self.get_node(concept_id)
        if not node:
            return []
        sub_topics = node.get('sub_topics', [])
        return sorted(sub_topics, key=lambda x: x.get('order', 0))

    def get_sub_topic(self, concept_id: str, sub_topic_id: str) -> Optional[dict]:
        """Get a specific sub-topic by ID."""
        for st in self.get_sub_topics(concept_id):
            if st['id'] == sub_topic_id:
                return st
        return None

    def get_sub_topic_fragments(self, concept_id: str, sub_topic_id: str) -> list[dict]:
        """Get fragments for a specific sub-topic."""
        st = self.get_sub_topic(concept_id, sub_topic_id)
        if not st:
            return []

        node = self.get_node(concept_id)
        if not node:
            return []

        # Get fragment IDs from sub-topic
        frag_ids = set(st.get('fragments', []))

        # Return matching fragments from pool
        return [f for f in node.get('pool', []) if f['id'] in frag_ids]

    def get_available_sub_topics(self, concept_id: str) -> list[str]:
        """
        Get sub-topics that are available (prerequisites completed).
        Returns list of sub-topic IDs.
        """
        sub_topics = self.get_sub_topics(concept_id)
        if not sub_topics:
            return []

        # Get completed sub-topics from mastery
        mastery = self.get_mastery(concept_id) or {}
        completed = mastery.get('sub_topics', {})
        completed_ids = {st_id for st_id, data in completed.items()
                        if data.get('completed', False)}

        available = []
        for st in sub_topics:
            st_id = st['id']
            # Skip if already completed
            if st_id in completed_ids:
                continue
            # Check if all prerequisites are completed
            prereqs = st.get('prerequisites', [])
            if all(p in completed_ids for p in prereqs):
                available.append(st_id)

        return available

    def get_next_sub_topic(self, concept_id: str) -> Optional[str]:
        """Get the next available sub-topic to work on."""
        available = self.get_available_sub_topics(concept_id)
        return available[0] if available else None

    def get_concept_progress(self, concept_id: str) -> float:
        """
        Get completion progress for a concept (0.0 to 1.0).
        Progress = completed sub-topics / total sub-topics.
        """
        sub_topics = self.get_sub_topics(concept_id)
        if not sub_topics:
            return 0.0

        mastery = self.get_mastery(concept_id) or {}
        completed = mastery.get('sub_topics', {})
        completed_count = sum(1 for data in completed.values()
                            if data.get('completed', False))

        return completed_count / len(sub_topics)

    def is_concept_complete(self, concept_id: str) -> bool:
        """Check if all sub-topics for a concept are completed."""
        return self.get_concept_progress(concept_id) >= 1.0

    def complete_sub_topic(self, concept_id: str, sub_topic_id: str, session_id: str) -> dict:
        """
        Mark a sub-topic as completed.
        Returns updated mastery data.
        """
        mastery = self.records.get('mastery', {})

        # Initialize concept mastery if not exists
        if concept_id not in mastery or isinstance(mastery.get(concept_id), str):
            mastery[concept_id] = {
                'state': 'LEARNING',
                'sub_topics': {},
                'progress': 0.0,
                'dimensions': {
                    'mechanism_trace': {'score': None, 'history': []},
                    'component_role': {'score': None, 'history': []},
                    'transfer': {'score': None, 'history': []},
                    'misconception_resistance': {'score': None, 'history': []},
                    'solve': {'score': None, 'history': []},
                    'build': {'score': None, 'history': []}
                }
            }

        # Mark sub-topic as completed
        if 'sub_topics' not in mastery[concept_id]:
            mastery[concept_id]['sub_topics'] = {}

        mastery[concept_id]['sub_topics'][sub_topic_id] = {
            'completed': True,
            'completed_at': datetime.now().isoformat(),
            'session_id': session_id
        }

        # Update progress
        mastery[concept_id]['progress'] = self.get_concept_progress(concept_id)

        # Check if all sub-topics complete → transition to TESTING
        if self.is_concept_complete(concept_id):
            mastery[concept_id]['state'] = 'TESTING'

        self.records['mastery'] = mastery
        self._save_records()

        return mastery[concept_id]

    def update_dimension_score(self, concept_id: str, dimension: str,
                               value: float, source_sub_topic: str,
                               decay: float = 0.6) -> float:
        """
        Update a dimension score using weighted average with decay.

        Args:
            concept_id: The concept
            dimension: The dimension to update
            value: The new score (0.0 to 1.0)
            source_sub_topic: Which sub-topic this score came from
            decay: Decay factor for older scores (default 0.6)

        Returns:
            The new weighted average score.
        """
        mastery = self.records.get('mastery', {})

        # Initialize if needed
        if concept_id not in mastery:
            mastery[concept_id] = {
                'state': 'LEARNING',
                'sub_topics': {},
                'progress': 0.0,
                'dimensions': {}
            }

        if 'dimensions' not in mastery[concept_id]:
            mastery[concept_id]['dimensions'] = {}

        dims = mastery[concept_id]['dimensions']
        if dimension not in dims:
            dims[dimension] = {'score': None, 'history': []}

        # Add new entry to history
        dims[dimension]['history'].append({
            'value': value,
            'from': source_sub_topic,
            'date': datetime.now().isoformat(),
        })

        # Calculate weighted average
        history = dims[dimension]['history']
        sorted_history = sorted(history, key=lambda x: x['date'], reverse=True)

        total_weighted = 0.0
        total_weight = 0.0
        weight = 1.0

        for entry in sorted_history:
            total_weighted += entry['value'] * weight
            total_weight += weight
            weight *= decay

        new_score = total_weighted / total_weight if total_weight > 0 else value
        dims[dimension]['score'] = round(new_score, 3)

        self.records['mastery'] = mastery
        self._save_records()

        return dims[dimension]['score']

    def has_sub_topics(self, concept_id: str) -> bool:
        """Check if a concept has sub-topics defined."""
        node = self.get_node(concept_id)
        return bool(node and node.get('sub_topics'))

    # ==================== GRAPH TRAVERSAL ====================

    def get_direct_prerequisites(self, node_id: str) -> list[str]:
        """Get immediate prerequisites of a node."""
        return self.prerequisites.get(node_id, [])

    def get_direct_dependents(self, node_id: str) -> list[str]:
        """Get nodes that directly depend on this node."""
        return self.dependents.get(node_id, [])

    def get_all_prerequisites(self, node_id: str) -> list[str]:
        """
        Get ALL prerequisites (transitive closure).
        Returns nodes in topological order (foundations first).
        """
        if node_id not in self.nodes:
            return []

        visited = set()
        result = []

        def dfs(nid):
            if nid in visited:
                return
            visited.add(nid)
            for prereq in self.prerequisites.get(nid, []):
                dfs(prereq)
            result.append(nid)

        # Get prerequisites of the target (not including target itself)
        for prereq in self.prerequisites.get(node_id, []):
            dfs(prereq)

        return result

    def get_all_dependents(self, node_id: str) -> list[str]:
        """Get ALL nodes that depend on this node (transitive)."""
        if node_id not in self.nodes:
            return []

        visited = set()
        result = []

        def dfs(nid):
            if nid in visited:
                return
            visited.add(nid)
            result.append(nid)
            for dep in self.dependents.get(nid, []):
                dfs(dep)

        for dep in self.dependents.get(node_id, []):
            dfs(dep)

        return result

    def get_learning_path(self, from_id: str, to_id: str) -> Optional[list[str]]:
        """
        Find the shortest learning path from one concept to another.
        Returns None if no path exists (from must be prerequisite of to).
        """
        if from_id not in self.nodes or to_id not in self.nodes:
            return None

        if from_id == to_id:
            return [from_id]

        # BFS from target backwards through prerequisites
        queue = deque([(to_id, [to_id])])
        visited = {to_id}

        while queue:
            current, path = queue.popleft()

            for prereq in self.prerequisites.get(current, []):
                if prereq == from_id:
                    return [from_id] + path[::-1][:-1][::-1]  # Reverse to get start->end

                if prereq not in visited:
                    visited.add(prereq)
                    queue.append((prereq, [prereq] + path))

        return None  # No path exists

    def topological_sort(self, node_ids: list[str]) -> list[str]:
        """
        Sort nodes in topological order (prerequisites first).
        Only considers edges within the given node set.
        """
        node_set = set(node_ids)
        in_degree = {nid: 0 for nid in node_ids}

        # Count in-degrees (only from nodes in our set)
        for nid in node_ids:
            for prereq in self.prerequisites.get(nid, []):
                if prereq in node_set:
                    in_degree[nid] += 1

        # Kahn's algorithm
        queue = deque([nid for nid in node_ids if in_degree[nid] == 0])
        result = []

        while queue:
            current = queue.popleft()
            result.append(current)

            for dep in self.dependents.get(current, []):
                if dep in node_set:
                    in_degree[dep] -= 1
                    if in_degree[dep] == 0:
                        queue.append(dep)

        return result

    # ==================== FRAGMENT OPERATIONS ====================

    def get_fragments(self, node_id: str, fragment_type: Optional[str] = None) -> list[dict]:
        """
        Get fragments from a node, optionally filtered by type.
        Types: intuition, definition, derivation, equation, figure, example, exercise, code
        """
        node = self.nodes.get(node_id)
        if not node:
            return []

        fragments = node.get('pool', [])

        if fragment_type:
            fragments = [f for f in fragments if f.get('type') == fragment_type]

        return fragments

    def search_fragments(self, query: str) -> list[dict]:
        """
        Search all fragments by content (case-insensitive).
        Returns fragments with their parent node_id attached.
        """
        query_lower = query.lower()
        results = []

        for node_id, node in self.nodes.items():
            for frag in node.get('pool', []):
                if query_lower in frag.get('content', '').lower():
                    result = frag.copy()
                    result['node_id'] = node_id
                    result['node_title'] = node['title']
                    results.append(result)

        return results

    # ==================== MAIN GATHERING OPERATION ====================

    def gather_materials(
        self,
        target: str,
        known: list[str] = None,
        include_target: bool = True,
        fragment_types: list[str] = None
    ) -> dict:
        """
        THE MAIN LIBRARIAN FUNCTION.

        Gather all materials needed to teach a target concept,
        given what the student already knows.

        Args:
            target: The concept to teach
            known: Concepts the student already knows (skip these and their prereqs)
            include_target: Whether to include the target node itself
            fragment_types: Filter fragments to these types only

        Returns:
            {
                'target': target node,
                'known': list of known nodes,
                'gap': concepts between known and target,
                'materials': ordered list of nodes with fragments,
                'path': learning path,
                'stats': summary statistics
            }
        """
        known = known or []

        if target not in self.nodes:
            return {'error': f"Unknown concept: {target}"}

        # Get all prerequisites of target
        all_prereqs = self.get_all_prerequisites(target)

        # Calculate the "gap" - what's needed but not known
        known_set = set(known)

        # Also exclude prerequisites of known concepts (they're implicitly known)
        implicitly_known = set()
        for k in known:
            implicitly_known.update(self.get_all_prerequisites(k))
        implicitly_known.update(known_set)

        gap = [nid for nid in all_prereqs if nid not in implicitly_known]

        if include_target:
            gap.append(target)

        # Sort in topological order
        gap_sorted = self.topological_sort(gap)

        # Gather materials for each node
        materials = []
        total_fragments = 0

        for node_id in gap_sorted:
            node = self.nodes[node_id]
            fragments = node.get('pool', [])

            if fragment_types:
                fragments = [f for f in fragments if f.get('type') in fragment_types]

            materials.append({
                'id': node_id,
                'title': node['title'],
                'layer': node['layer'],
                'fragments': fragments,
                'fragment_count': len(fragments),
                'direct_prerequisites': [
                    p for p in self.prerequisites.get(node_id, [])
                    if p in set(gap_sorted)
                ]
            })
            total_fragments += len(fragments)

        return {
            'target': self.nodes[target],
            'known': [self.nodes[k] for k in known if k in self.nodes],
            'gap': gap_sorted,
            'gap_count': len(gap_sorted),
            'materials': materials,
            'stats': {
                'total_nodes': len(gap_sorted),
                'total_fragments': total_fragments,
                'layers_spanned': len(set(self.nodes[nid]['layer'] for nid in gap_sorted)) if gap_sorted else 0
            }
        }

    # ==================== VALIDATION OPERATIONS ====================

    def validate_completeness(self) -> dict:
        """
        Check graph for structural issues.

        Returns:
            dict with:
            - orphan_nodes: Nodes with no incoming edges (except layer 0)
            - dead_ends: Nodes with no outgoing edges (except max layer)
            - missing_intuitions: Nodes without intuition fragments
        """
        issues = {
            'orphan_nodes': [],
            'dead_ends': [],
            'missing_intuitions': []
        }

        # Find max layer (integration layer - allowed to be dead ends)
        max_layer = max(self.layers.keys())

        for node_id, node in self.nodes.items():
            layer = node['layer']

            # Check for orphan nodes (no incoming edges, not layer 0)
            if layer > 0 and len(self.prerequisites.get(node_id, [])) == 0:
                issues['orphan_nodes'].append(node_id)

            # Check for dead ends (no outgoing edges, not max layer)
            if layer < max_layer and len(self.dependents.get(node_id, [])) == 0:
                issues['dead_ends'].append(node_id)

            # Check for missing intuitions
            fragments = node.get('pool', [])
            has_intuition = any(f.get('type') == 'intuition' for f in fragments)
            if not has_intuition:
                issues['missing_intuitions'].append(node_id)

        return issues

    def check_fragment_order(self) -> list[str]:
        """
        Return nodes where equation appears before intuition.
        Intuition should come first for pedagogical reasons.
        """
        bad_ordering = []

        for node_id, node in self.nodes.items():
            fragments = node.get('pool', [])
            types_order = [f.get('type') for f in fragments]

            # Check if intuition comes before equation
            if 'intuition' in types_order and 'equation' in types_order:
                intuition_pos = types_order.index('intuition')
                equation_pos = types_order.index('equation')
                if intuition_pos > equation_pos:
                    bad_ordering.append(node_id)

        return bad_ordering

    # ==================== DIFFICULTY ESTIMATION ====================

    def estimate_difficulty(self, from_known: list[str], to_target: str) -> dict:
        """
        Estimate difficulty of learning path from known concepts to target.

        Args:
            from_known: List of concept IDs the student already knows
            to_target: The target concept to learn

        Returns:
            dict with:
            - concept_count: Number of concepts to learn
            - fragment_count: Total fragments in the learning path
            - layers_spanned: Number of layers crossed
            - math_intensity: Ratio of equations to total fragments (0-1)
            - difficulty_score: Weighted composite score
        """
        gap = self.gather_materials(target=to_target, known=from_known)

        if 'error' in gap:
            return {'error': gap['error']}

        # Count equations across all materials
        equation_count = 0
        derivation_count = 0
        for mat in gap.get('materials', []):
            for frag in mat.get('fragments', []):
                if frag.get('type') == 'equation':
                    equation_count += 1
                elif frag.get('type') == 'derivation':
                    derivation_count += 1

        total_frags = gap['stats']['total_fragments']
        math_intensity = (equation_count + derivation_count) / max(total_frags, 1)

        # Compute weighted difficulty score
        # Weights: concepts=0.5, fragments=0.1, layers=2.0, math_intensity=10
        difficulty_score = (
            gap['gap_count'] * 0.5 +
            total_frags * 0.1 +
            gap['stats']['layers_spanned'] * 2.0 +
            math_intensity * 10
        )

        return {
            'concept_count': gap['gap_count'],
            'fragment_count': total_frags,
            'layers_spanned': gap['stats']['layers_spanned'],
            'equation_count': equation_count,
            'derivation_count': derivation_count,
            'math_intensity': round(math_intensity, 3),
            'difficulty_score': round(difficulty_score, 1)
        }

    # ==================== ANALYSIS OPERATIONS ====================

    def analyze_concept(self, node_id: str) -> dict:
        """Get a full analysis of a concept."""
        if node_id not in self.nodes:
            return {'error': f"Unknown concept: {node_id}"}

        node = self.nodes[node_id]
        prereqs = self.get_all_prerequisites(node_id)
        deps = self.get_all_dependents(node_id)

        # Count fragment types
        fragment_types = {}
        for frag in node.get('pool', []):
            ftype = frag.get('type', 'unknown')
            fragment_types[ftype] = fragment_types.get(ftype, 0) + 1

        return {
            'node': node,
            'layer': node['layer'],
            'direct_prerequisites': self.get_direct_prerequisites(node_id),
            'all_prerequisites': prereqs,
            'prerequisite_count': len(prereqs),
            'direct_dependents': self.get_direct_dependents(node_id),
            'all_dependents': deps,
            'dependent_count': len(deps),
            'fragments': node.get('pool', []),
            'fragment_count': len(node.get('pool', [])),
            'fragment_types': fragment_types,
            'depth_to_learn': len(prereqs) + 1,  # How many concepts to learn from scratch
            'impact': len(deps)  # How many concepts this unlocks
        }

    def get_library_stats(self) -> dict:
        """Get overall library statistics."""
        total_fragments = sum(len(n.get('pool', [])) for n in self.nodes.values())

        fragment_types = {}
        for node in self.nodes.values():
            for frag in node.get('pool', []):
                ftype = frag.get('type', 'unknown')
                fragment_types[ftype] = fragment_types.get(ftype, 0) + 1

        return {
            'total_nodes': len(self.nodes),
            'total_edges': len(self.edges),
            'total_fragments': total_fragments,
            'layers': {l: len(nids) for l, nids in sorted(self.layers.items())},
            'fragment_types': fragment_types,
            'avg_fragments_per_node': total_fragments / len(self.nodes) if self.nodes else 0
        }


# ==================== RECORDS: PROFILE OPERATIONS ====================

    def get_student_data(self) -> dict:
        """Get the full student records (profile, mastery, retention, gaps, history)."""
        return self.records

    def get_student_name(self) -> str:
        """Get the student's name."""
        return self.records.get("profile", {}).get("name", "Unknown")

    def get_student_profile(self) -> dict:
        """Get the full student profile (name, cognition, preferences)."""
        return self.records.get("profile", {})

    def get_cognition_patterns(self) -> list[dict]:
        """Get all cognitive patterns for the student."""
        return self.records.get("profile", {}).get("cognition", {}).get("patterns", [])

    def get_primary_patterns(self) -> list[str]:
        """Get the student's primary cognitive pattern IDs."""
        return self.records.get("profile", {}).get("cognition", {}).get("primary_patterns", [])

    def get_teaching_notes(self) -> list[str]:
        """Get quick teaching notes for the student."""
        return self.records.get("profile", {}).get("cognition", {}).get("teaching_notes", [])

    def get_cognition_pattern(self, pattern_id: str) -> Optional[dict]:
        """Get a specific cognitive pattern by ID."""
        patterns = self.get_cognition_patterns()
        for p in patterns:
            if p.get("id") == pattern_id:
                return p
        return None

    # ==================== RECORDS: MASTERY OPERATIONS ====================

    def get_mastery(self, concept_id: str) -> Optional[dict]:
        """Get mastery state for a specific concept."""
        return self.records.get("mastery", {}).get(concept_id)

    def get_all_mastery(self) -> dict:
        """Get mastery state for all concepts (excludes schema/comment keys)."""
        mastery = self.records.get("mastery", {})
        return {k: v for k, v in mastery.items() if not k.startswith("_")}

    def get_mastered_concepts(self) -> list[str]:
        """Get list of concept IDs that are operational."""
        mastery = self.get_all_mastery()
        return [cid for cid, state in mastery.items()
                if state.get("state") == "operational"]

    def get_available_concepts(self) -> list[str]:
        """
        Get concepts that are available to learn.
        A concept is available if all its prerequisites are mastered.
        """
        mastered = set(self.get_mastered_concepts())
        available = []

        for node_id in self.nodes:
            # Skip already mastered
            if node_id in mastered:
                continue

            # Check if all prerequisites are mastered
            prereqs = self.get_direct_prerequisites(node_id)
            if all(p in mastered for p in prereqs):
                available.append(node_id)

        return available

    def get_concepts_by_state(self, state: str) -> list[str]:
        """Get all concepts in a given mastery state."""
        mastery = self.get_all_mastery()
        return [cid for cid, data in mastery.items()
                if data.get("state") == state]

    def update_mastery(self, concept_id: str, state_data: dict) -> bool:
        """
        Update mastery state for a concept.

        Args:
            concept_id: The concept to update
            state_data: Dict with any of: state, probability, dimension_scores, etc.

        Returns:
            True if successful, False if concept doesn't exist
        """
        if concept_id not in self.nodes:
            return False

        if "mastery" not in self.records:
            self.records["mastery"] = {}

        if concept_id not in self.records["mastery"]:
            self.records["mastery"][concept_id] = {
                "state": "available",
                "probability": 0.0,
                "last_seen": None,
                "attempts": 0,
                "dimension_scores": {}
            }

        # Update fields
        self.records["mastery"][concept_id].update(state_data)
        self.records["mastery"][concept_id]["last_seen"] = datetime.now().isoformat()

        self._save_records()
        return True

    def set_concept_operational(self, concept_id: str, probability: float = 0.85) -> bool:
        """Mark a concept as operational (mastered)."""
        return self.update_mastery(concept_id, {
            "state": "operational",
            "probability": probability
        })

    # ==================== RECORDS: HISTORY OPERATIONS ====================

    def get_session_history(self) -> list[dict]:
        """Get all session history."""
        return self.records.get("history", {}).get("sessions", [])

    def get_recent_sessions(self, count: int = 5) -> list[dict]:
        """Get the N most recent sessions."""
        sessions = self.get_session_history()
        return sessions[-count:] if sessions else []

    def get_session_by_lesson(self, lesson_id: str) -> Optional[dict]:
        """
        Find a session by lesson_id.
        Returns the most recent session for that lesson, or None if not found.
        """
        sessions = self.get_session_history()
        # Search in reverse (most recent first)
        for session in reversed(sessions):
            # Check various possible field names for lesson ID
            if session.get("lesson_id") == lesson_id:
                return session
            if lesson_id in session.get("concepts", []):
                return session
        return None

    def get_responses_for_concept(self, concept_id: str, limit: int = 10) -> list[dict]:
        """
        Get recent gate responses for a specific concept.
        Searches through all sessions and returns matching responses.

        Args:
            concept_id: The concept to find responses for
            limit: Maximum number of responses to return

        Returns:
            List of gate responses, most recent first
        """
        sessions = self.get_session_history()
        responses = []

        # Search sessions in reverse (most recent first)
        for session in reversed(sessions):
            gates = session.get("gates", [])
            for gate in gates:
                # Check if this gate is for the target concept
                gate_id = gate.get("gate_id", "")
                # Gate IDs are like "gate_rotation_matrices_01"
                # Extract concept from gate_id
                if concept_id in gate_id:
                    responses.append({
                        "session_id": session.get("session_id"),
                        "session_date": session.get("date"),
                        **gate
                    })
                    if len(responses) >= limit:
                        return responses

        return responses

    def add_session(self, session_data: dict) -> str:
        """
        Add a new session to history.

        Args:
            session_data: Dict with concepts_covered, phase, outcome, notes, etc.

        Returns:
            The session_id of the created session
        """
        if "history" not in self.records:
            self.records["history"] = {"sessions": []}

        sessions = self.records["history"]["sessions"]
        session_id = f"session_{len(sessions) + 1:04d}"

        session = {
            "session_id": session_id,
            "date": datetime.now().isoformat(),
            **session_data
        }

        sessions.append(session)
        self._save_records()
        return session_id

    def upsert_session(self, session_data: dict) -> str:
        """
        Update existing session or insert new one.

        Frontend owns the session_id. If a session with that ID exists,
        update it. Otherwise, insert as new.

        Args:
            session_data: Dict that MUST include 'session_id'

        Returns:
            The session_id
        """
        if "history" not in self.records:
            self.records["history"] = {"sessions": []}

        session_id = session_data.get("session_id")
        if not session_id:
            raise ValueError("session_data must include 'session_id'")

        sessions = self.records["history"]["sessions"]

        # Look for existing session
        for i, existing in enumerate(sessions):
            if existing.get("session_id") == session_id:
                # Update existing session (merge data)
                sessions[i] = {**existing, **session_data}
                self._save_records()
                return session_id

        # Not found - insert new
        sessions.append(session_data)
        self._save_records()
        return session_id

    # ==================== COMBINED OPERATIONS ====================

    def gather_for_student(self, target: str) -> dict:
        """
        Gather materials for a target concept using student's current mastery.
        Combines Stacks (knowledge) with Records (what student knows).
        """
        mastered = self.get_mastered_concepts()
        return self.gather_materials(target=target, known=mastered)

    def get_next_concepts(self, count: int = 3) -> list[dict]:
        """
        Get recommended next concepts to learn.
        Returns available concepts sorted by layer (easiest first).
        """
        available = self.get_available_concepts()

        # Sort by layer
        available_with_info = []
        for cid in available:
            node = self.nodes[cid]
            available_with_info.append({
                "id": cid,
                "title": node["title"],
                "layer": node["layer"],
                "fragment_count": len(node.get("pool", []))
            })

        available_with_info.sort(key=lambda x: (x["layer"], x["title"]))
        return available_with_info[:count]

    def get_student_summary(self) -> dict:
        """Get a summary of the student's current state."""
        mastery = self.get_all_mastery()
        total_concepts = len(self.nodes)

        states = {}
        for key, data in mastery.items():
            # Skip schema/comment keys
            if key.startswith("_"):
                continue
            if isinstance(data, dict):
                state = data.get("state", "unknown")
                states[state] = states.get(state, 0) + 1

        return {
            "name": self.get_student_name(),
            "total_concepts": total_concepts,
            "mastery_counts": states,
            "operational_count": states.get("operational", 0),
            "progress_percent": round(100 * states.get("operational", 0) / total_concepts, 1),
            "available_to_learn": len(self.get_available_concepts()),
            "session_count": len(self.get_session_history()),
            "primary_patterns": self.get_primary_patterns()
        }

    # ==================== SCIENTIST DATA RECEPTION ====================

    def receive_session_package(self, package: dict) -> str:
        """
        Main entry point for receiving data from the Scientist.
        Processes a complete session package and updates all Records sections.

        IMPORTANT: This merges analysis data into the EXISTING session that was
        created by upsert_session() during lesson completion. It does NOT create
        a new session.

        Args:
            package: Session package from Scientist containing:
                - session_id (REQUIRED - must match existing session)
                - date, session_type, concepts_covered
                - dimension_summary
                - gaps_diagnosed
                - patterns_detected
                - state_changes
                - retention_updates
                - scientist_notes

        Returns:
            session_id of the updated session
        """
        session_id = package.get("session_id")
        if not session_id:
            raise ValueError("Package must include 'session_id' to identify the session to update")

        # Update mastery for each concept
        for concept_id, dimensions in package.get("dimension_summary", {}).items():
            self.update_mastery_dimensions(concept_id, dimensions)

        # Process state changes
        for change in package.get("state_changes", []):
            self.update_mastery(change["concept"], {"state": change["to"]})

        # Add gaps
        for gap in package.get("gaps_diagnosed", []):
            self.add_gap(gap)

        # Add patterns
        for pattern in package.get("patterns_detected", []):
            self.add_pattern(pattern)

        # Update retention
        for ret in package.get("retention_updates", []):
            self.update_retention(ret["concept"], ret)

        # Merge analysis data into existing session
        analysis_data = {
            "session_id": session_id,
            "analyzed_at": datetime.now().isoformat(),
            "dimension_summary": package.get("dimension_summary", {}),
            "scientist_notes": package.get("scientist_notes", ""),
            "gaps_identified": [g.get("concept", g.get("id", "")) for g in package.get("gaps_diagnosed", [])],
            "patterns_detected": [p.get("pattern") for p in package.get("patterns_detected", [])],
            "state_changes": package.get("state_changes", []),
            "retention_updates": package.get("retention_updates", [])
        }

        return self.upsert_session(analysis_data)

    # ==================== MASTERY: DIMENSION OPERATIONS ====================

    def update_mastery_dimensions(self, concept_id: str, dimensions: dict) -> bool:
        """
        Update dimension scores for a concept.

        Args:
            concept_id: The concept to update
            dimensions: Dict of dimension_name -> score (0.0-1.0)

        Returns:
            True if successful
        """
        if concept_id not in self.nodes:
            return False

        if "mastery" not in self.records:
            self.records["mastery"] = {}

        if concept_id not in self.records["mastery"] or isinstance(self.records["mastery"].get(concept_id), str):
            self.records["mastery"][concept_id] = {
                "state": "learning",
                "dimensions": {},
                "threshold": 0.80,
                "blocking": [],
                "state_history": []
            }

        # Update dimensions
        current = self.records["mastery"][concept_id].get("dimensions", {})
        current.update(dimensions)
        self.records["mastery"][concept_id]["dimensions"] = current

        # Calculate blocking dimensions
        threshold = 0.80
        blocking = [dim for dim, score in current.items()
                   if score is not None and score < threshold]
        self.records["mastery"][concept_id]["blocking"] = blocking

        self._save_records()
        return True

    def get_dimension_scores(self, concept_id: str) -> Optional[dict]:
        """Get dimension scores for a concept."""
        mastery = self.get_mastery(concept_id)
        if mastery:
            return mastery.get("dimensions", {})
        return None

    def get_blocking_dimensions(self, concept_id: str) -> list[str]:
        """Get dimensions below threshold for a concept."""
        mastery = self.get_mastery(concept_id)
        if mastery:
            return mastery.get("blocking", [])
        return []

    def check_operational_ready(self, concept_id: str) -> dict:
        """
        Check if a concept is ready to become operational.

        Returns:
            dict with:
            - ready: bool
            - blocking: list of dimensions below threshold
            - dimensions: current scores
        """
        dimensions = self.get_dimension_scores(concept_id) or {}
        threshold = 0.80

        blocking = []
        for dim in ["mechanism_trace", "component_role", "transfer",
                   "misconception_resistance", "solve", "build"]:
            score = dimensions.get(dim)
            if score is None:
                blocking.append(dim)
            elif score < threshold:
                blocking.append(dim)

        return {
            "ready": len(blocking) == 0,
            "blocking": blocking,
            "dimensions": dimensions
        }

    def check_and_transition_state(self, concept_id: str) -> dict:
        """
        Check dimensions and apply state machine rules.
        Transitions state if conditions are met.

        State Machine:
            LEARNING -> TESTING: (manual, when lesson complete)
            TESTING -> OPERATIONAL: all 6 dimensions >= 0.80
            OPERATIONAL -> UNSTABLE: review due or gap detected (checked elsewhere)
            UNSTABLE -> TESTING: after review completed

        Returns:
            dict with:
            - concept_id: the concept
            - previous_state: state before check
            - new_state: state after check (may be same)
            - transitioned: bool, whether state changed
            - reason: why transition happened (or why not)
        """
        mastery = self.get_mastery(concept_id)
        if not mastery:
            return {
                "concept_id": concept_id,
                "previous_state": None,
                "new_state": None,
                "transitioned": False,
                "reason": "no_mastery_record"
            }

        current_state = mastery.get("state", "available")
        new_state = current_state
        reason = "no_transition_needed"

        # Check TESTING -> OPERATIONAL
        if current_state == "testing":
            ready = self.check_operational_ready(concept_id)
            if ready["ready"]:
                new_state = "operational"
                reason = "all_dimensions_above_threshold"
            else:
                reason = f"blocked_by: {ready['blocking']}"

        # Check OPERATIONAL -> UNSTABLE (review due)
        elif current_state == "operational":
            due_reviews = self.get_due_reviews()
            is_due = any(r["concept"] == concept_id for r in due_reviews)
            if is_due:
                new_state = "unstable"
                reason = "review_due"
            # Also check for active gaps
            active_gaps = self.get_active_gaps(concept_id)
            if active_gaps:
                new_state = "unstable"
                reason = f"active_gaps: {len(active_gaps)}"

        # Check UNSTABLE -> TESTING (after review)
        elif current_state == "unstable":
            # This transition happens after a review is completed
            # Check if review is no longer due and no active gaps
            due_reviews = self.get_due_reviews()
            is_due = any(r["concept"] == concept_id for r in due_reviews)
            active_gaps = self.get_active_gaps(concept_id)
            if not is_due and not active_gaps:
                new_state = "testing"
                reason = "review_completed_no_gaps"

        # Apply transition if state changed
        transitioned = new_state != current_state
        if transitioned:
            self.update_mastery(concept_id, {"state": new_state})

        return {
            "concept_id": concept_id,
            "previous_state": current_state,
            "new_state": new_state,
            "transitioned": transitioned,
            "reason": reason
        }

    # ==================== RETENTION OPERATIONS ====================

    def get_retention(self, concept_id: str) -> Optional[dict]:
        """Get retention schedule for a concept."""
        retention = self.records.get("retention", {})
        return retention.get(concept_id) if not concept_id.startswith("_") else None

    def update_retention(self, concept_id: str, data: dict) -> bool:
        """
        Update retention schedule for a concept.

        Args:
            concept_id: The concept
            data: Dict with interval, ease, next_review, etc.
        """
        if "retention" not in self.records:
            self.records["retention"] = {}

        if concept_id not in self.records["retention"]:
            self.records["retention"][concept_id] = {
                "interval": 3,
                "ease": 2.5,
                "next_review": None,
                "review_count": 0,
                "streak": 0,
                "history": []
            }

        self.records["retention"][concept_id].update(data)
        self._save_records()
        return True

    def get_due_reviews(self) -> list[dict]:
        """
        Get concepts due for review (next_review <= today).
        Returns list sorted by priority (most overdue first).
        """
        today = datetime.now().date().isoformat()
        due = []

        retention = self.records.get("retention", {})
        for concept_id, data in retention.items():
            if concept_id.startswith("_"):
                continue

            next_review = data.get("next_review")
            if next_review and next_review <= today:
                # Calculate days overdue
                from datetime import date
                review_date = date.fromisoformat(next_review)
                today_date = date.fromisoformat(today)
                overdue = (today_date - review_date).days

                # Calculate priority based on overdue and dependents
                dependents = len(self.get_all_dependents(concept_id))
                priority = overdue * 0.5 + dependents * 0.1

                due.append({
                    "concept": concept_id,
                    "title": self.nodes.get(concept_id, {}).get("title", concept_id),
                    "next_review": next_review,
                    "overdue_days": overdue,
                    "dependents": dependents,
                    "priority": round(priority, 2)
                })

        due.sort(key=lambda x: -x["priority"])
        return due

    def record_review_result(self, concept_id: str, result: str) -> dict:
        """
        Record result of a review and update schedule.
        Returns the calculated values so caller can see what changed.

        Args:
            concept_id: The concept reviewed
            result: "success" | "partial" | "fail"

        Returns:
            dict with previous values, new values, and what changed
        """
        retention = self.get_retention(concept_id)
        if not retention:
            self.update_retention(concept_id, {})
            retention = self.get_retention(concept_id)

        current_interval = retention.get("interval", 3)
        current_ease = retention.get("ease", 2.5)
        streak = retention.get("streak", 0)
        review_count = retention.get("review_count", 0)
        history = retention.get("history", [])

        # Calculate new values based on result
        if result == "success":
            new_interval = int(current_interval * current_ease)
            new_ease = min(current_ease + 0.1, 3.0)
            new_streak = streak + 1
        elif result == "partial":
            new_interval = max(int(current_interval * 0.5), 1)
            new_ease = current_ease
            new_streak = 0
        else:  # fail
            new_interval = 1
            new_ease = max(current_ease - 0.2, 1.3)
            new_streak = 0

        # Calculate next review date
        from datetime import timedelta
        next_review = (datetime.now() + timedelta(days=new_interval)).date().isoformat()

        # Add to history
        history.append({
            "date": datetime.now().date().isoformat(),
            "result": result,
            "interval_after": new_interval
        })

        self.update_retention(concept_id, {
            "interval": new_interval,
            "ease": round(new_ease, 2),
            "next_review": next_review,
            "review_count": review_count + 1,
            "streak": new_streak,
            "history": history
        })

        # Return values so caller can see what happened
        return {
            "concept_id": concept_id,
            "result": result,
            "previous": {
                "interval": current_interval,
                "ease": current_ease,
                "streak": streak
            },
            "new": {
                "interval": new_interval,
                "ease": round(new_ease, 2),
                "streak": new_streak,
                "next_review": next_review
            },
            "review_count": review_count + 1
        }

    # ==================== GAP OPERATIONS ====================

    def add_gap(self, gap_data: dict) -> str:
        """
        Add a new gap to active gaps.

        Args:
            gap_data: Dict with gap_type, concept, description, etc.

        Returns:
            The gap_id
        """
        if "gaps" not in self.records:
            self.records["gaps"] = {"active": [], "resolved": []}

        # Generate gap ID
        active = self.records["gaps"].get("active", [])
        resolved = self.records["gaps"].get("resolved", [])
        gap_id = f"gap_{len(active) + len(resolved) + 1:04d}"

        gap = {
            "id": gap_id,
            "detected_date": datetime.now().date().isoformat(),
            "resolved": False,
            "resolved_date": None,
            "remediation_tried": [],
            **gap_data
        }

        self.records["gaps"]["active"].append(gap)
        self._save_records()
        return gap_id

    def resolve_gap(self, gap_id: str) -> bool:
        """Mark a gap as resolved and move to resolved list."""
        if "gaps" not in self.records:
            return False

        active = self.records["gaps"].get("active", [])
        for i, gap in enumerate(active):
            if gap.get("id") == gap_id:
                gap["resolved"] = True
                gap["resolved_date"] = datetime.now().date().isoformat()
                self.records["gaps"]["resolved"].append(gap)
                active.pop(i)
                self._save_records()
                return True

        return False

    def get_active_gaps(self, concept_id: str = None) -> list[dict]:
        """Get active gaps, optionally filtered by concept."""
        gaps = self.records.get("gaps", {}).get("active", [])
        if concept_id:
            gaps = [g for g in gaps if g.get("concept") == concept_id]
        return gaps

    def get_remediation_history(self, concept_id: str) -> list[dict]:
        """Get all remediation attempts for a concept."""
        all_gaps = (self.records.get("gaps", {}).get("active", []) +
                   self.records.get("gaps", {}).get("resolved", []))

        remediations = []
        for gap in all_gaps:
            if gap.get("concept") == concept_id:
                for rem in gap.get("remediation_tried", []):
                    remediations.append({
                        "gap_id": gap.get("id"),
                        "gap_type": gap.get("gap_type"),
                        **rem
                    })

        return remediations

    # ==================== PATTERN OPERATIONS ====================

    def add_pattern(self, pattern_data: dict) -> bool:
        """Add a detected learning pattern."""
        if "patterns" not in self.records:
            self.records["patterns"] = {"detected": []}

        pattern = {
            "detected_date": datetime.now().date().isoformat(),
            **pattern_data
        }

        self.records["patterns"]["detected"].append(pattern)
        self._save_records()
        return True

    def get_patterns(self) -> list[dict]:
        """Get all detected learning patterns."""
        return self.records.get("patterns", {}).get("detected", [])

    # ==================== ARCHITECT CONTEXT ====================

    def get_full_context(self, concept_id: str) -> dict:
        """
        Get everything the Architect needs to know about a concept.
        Combines Stacks (knowledge) with Records (student history).
        """
        node = self.get_node(concept_id)
        if not node:
            return {"error": f"Unknown concept: {concept_id}"}

        # Get prerequisite solidity
        prereqs = self.get_all_prerequisites(concept_id)
        prereq_status = {}
        for p in prereqs:
            mastery = self.get_mastery(p)
            prereq_status[p] = {
                "state": mastery.get("state") if mastery else "available",
                "dimensions": mastery.get("dimensions", {}) if mastery else {}
            }

        return {
            "concept": node,
            "prerequisites": {
                "ids": prereqs,
                "status": prereq_status,
                "all_solid": all(
                    prereq_status.get(p, {}).get("state") == "operational"
                    for p in prereqs
                )
            },
            "mastery": self.get_mastery(concept_id),
            "dimensions": self.get_dimension_scores(concept_id),
            "blocking": self.get_blocking_dimensions(concept_id),
            "gaps": self.get_active_gaps(concept_id),
            "remediation_history": self.get_remediation_history(concept_id),
            "retention": self.get_retention(concept_id),
            "patterns": self.get_patterns(),
            "cognition": {
                "primary_patterns": self.get_primary_patterns(),
                "teaching_notes": self.get_teaching_notes()
            }
        }

    def get_prerequisite_solidity(self, concept_id: str) -> dict:
        """
        Check if all prerequisites are solid (operational).
        Returns details about any weak prerequisites.
        """
        prereqs = self.get_all_prerequisites(concept_id)

        solid = []
        weak = []

        for p in prereqs:
            mastery = self.get_mastery(p)
            state = mastery.get("state") if mastery else "available"

            if state == "operational":
                solid.append(p)
            else:
                weak.append({
                    "concept": p,
                    "title": self.nodes.get(p, {}).get("title", p),
                    "state": state,
                    "blocking": self.get_blocking_dimensions(p)
                })

        return {
            "all_solid": len(weak) == 0,
            "solid_count": len(solid),
            "weak_count": len(weak),
            "weak": weak
        }


# ==================== CLI INTERFACE ====================

if __name__ == "__main__":
    import sys

    lib = Librarian()

    print("=" * 60)
    print("THE LIBRARIAN - Library of Alexandria")
    print("=" * 60)

    # STACKS info
    stats = lib.get_library_stats()
    print(f"\n[STACKS] {stats['total_nodes']} nodes, {stats['total_edges']} edges, {stats['total_fragments']} fragments")
    print(f"Layers: {stats['layers']}")

    # RECORDS info
    print("\n" + "-" * 60)
    print("[RECORDS] Student Profile")
    print("-" * 60)
    summary = lib.get_student_summary()
    print(f"Name: {summary['name']}")
    print(f"Progress: {summary['operational_count']}/{summary['total_concepts']} concepts ({summary['progress_percent']}%)")
    print(f"Available to learn: {summary['available_to_learn']} concepts")
    print(f"Sessions completed: {summary['session_count']}")
    print(f"Primary patterns: {', '.join(summary['primary_patterns'])}")

    # Teaching notes
    notes = lib.get_teaching_notes()
    if notes:
        print(f"\nTeaching notes:")
        for note in notes[:3]:
            print(f"  - {note}")

    # Next concepts
    print("\n" + "-" * 60)
    print("Next concepts to learn:")
    print("-" * 60)
    for concept in lib.get_next_concepts(5):
        print(f"  Layer {concept['layer']}: {concept['title']} ({concept['fragment_count']} fragments)")
