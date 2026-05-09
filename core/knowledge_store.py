"""
GICAP - In-Memory Knowledge Store
Thread-safe bridge between the Entity Agent and the Tactical Dashboard.
Uses NetworkX as a lightweight local graph (no Neo4j needed for prototype).
"""

import networkx as nx
from typing import Optional
from core.schemas import Entity, Relationship, ExtractedKnowledge


class KnowledgeStore:
    """Holds all extracted entities and relationships in a NetworkX graph."""

    def __init__(self):
        self.graph = nx.DiGraph()
        self._event_log: list[str] = []

    def ingest(self, knowledge: ExtractedKnowledge, source: str = ""):
        """Add extracted entities and relationships to the graph."""
        for entity in knowledge.entities:
            # Normalize name to prevent duplicates due to casing
            name = entity.name.strip().title()
            self.graph.add_node(
                name,
                type=entity.type.value,
                description=entity.description or "",
                aliases=entity.aliases,
            )

        for rel in knowledge.relationships:
            # Ensure both endpoints exist as nodes
            src = rel.source_entity.strip().title()
            tgt = rel.target_entity.strip().title()
            if not self.graph.has_node(src):
                self.graph.add_node(src, type="Unknown", description="", aliases=[])
            if not self.graph.has_node(tgt):
                self.graph.add_node(tgt, type="Unknown", description="", aliases=[])

            self.graph.add_edge(
                src, tgt,
                relationship_type=rel.relationship_type,
                evidence=rel.evidence,
                confidence=rel.confidence,
                cause=rel.cause,
                impact=rel.impact
            )

        self._event_log.append(f"Ingested {len(knowledge.entities)}E/{len(knowledge.relationships)}R from {source}")

    def get_nodes(self) -> list[dict]:
        """Return all nodes with their attributes for rendering."""
        nodes = []
        for name, attrs in self.graph.nodes(data=True):
            nodes.append({"name": name, **attrs})
        return nodes

    def get_edges(self) -> list[dict]:
        """Return all edges with their attributes for rendering."""
        edges = []
        for src, tgt, attrs in self.graph.edges(data=True):
            edges.append({"source": src, "target": tgt, **attrs})
        return edges

    def get_log(self) -> list[str]:
        return list(self._event_log)

    @property
    def node_count(self) -> int:
        return self.graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        return self.graph.number_of_edges()
