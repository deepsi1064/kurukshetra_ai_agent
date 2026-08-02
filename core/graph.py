"""
core/graph.py — NetworkX relationship graph between characters.
"""
from typing import Dict, List, Optional
import networkx as nx

BASE_RELATIONSHIPS = [
    ("krishna",    "arjuna",     "friendship",  0.95, "Eternal bond of Nara-Narayana"),
    ("krishna",    "duryodhana", "opposition",  0.80, "Dharma vs Adharma"),
    ("krishna",    "karna",      "respect",     0.65, "Recognizes Karna's greatness"),
    ("arjuna",     "karna",      "rivalry",     0.90, "Greatest rivalry of the age"),
    ("arjuna",     "duryodhana", "opposition",  0.75, "Enemies since childhood"),
    ("karna",      "duryodhana", "loyalty",     0.98, "Undying debt of friendship"),
    ("karna",      "arjuna",     "rivalry",     0.85, "Bitter rival, secret brother"),
    ("duryodhana", "karna",      "friendship",  0.95, "The only one who believed in him"),
    ("duryodhana", "arjuna",     "jealousy",    0.90, "Consumes Duryodhana completely"),
    ("duryodhana", "krishna",    "distrust",    0.85, "Sees Krishna's manipulation"),
]

REL_COLORS = {
    "friendship": "#4caf50", "loyalty":   "#2196f3",
    "rivalry":    "#f44336", "opposition":"#9c27b0",
    "respect":    "#ff9800", "jealousy":  "#795548",
    "distrust":   "#607d8b", "betrayal":  "#e91e63",
    "alliance":   "#00bcd4", "truce":     "#80cbc4",
}


class RelationshipGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        for c in ["krishna", "arjuna", "karna", "duryodhana"]:
            self.graph.add_node(c)
        for s, d, t, w, desc in BASE_RELATIONSHIPS:
            self.graph.add_edge(s, d, type=t, weight=w, description=desc, dynamic=False)

    def update_edge(self, src: str, dst: str, rel_type: str, delta: float, desc: str = ""):
        if self.graph.has_edge(src, dst):
            old = self.graph[src][dst]
            nw  = max(0.0, min(1.0, old["weight"] + delta))
            self.graph[src][dst].update({"weight": nw, "type": rel_type, "dynamic": True,
                                          "description": desc or old.get("description", "")})
        else:
            self.graph.add_edge(src, dst, type=rel_type,
                                weight=max(0.0, min(1.0, 0.5 + delta)),
                                description=desc, dynamic=True)

    def all_edges(self) -> List[Dict]:
        return [{
            "from": s.capitalize(), "to": d.capitalize(),
            "type": data.get("type", "?"),
            "weight": round(data.get("weight", 0.5), 2),
            "description": data.get("description", ""),
            "color": REL_COLORS.get(data.get("type", ""), "#888"),
            "dynamic": data.get("dynamic", False),
        } for s, d, data in self.graph.edges(data=True)]


_graph: Optional[RelationshipGraph] = None


def get_graph() -> RelationshipGraph:
    global _graph
    if not _graph: _graph = RelationshipGraph()
    return _graph
