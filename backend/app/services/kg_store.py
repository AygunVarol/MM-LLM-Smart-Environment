
import os
from rdflib import Graph, Namespace
from rdflib.namespace import RDFS
from typing import Dict, Any, List

DATA_KG = os.getenv("KG_PATH", "../data/kg.ttl")
EX = Namespace("http://example.org/")

class KGStore:
    def __init__(self, path: str = DATA_KG):
        self.g = Graph()
        self.g.parse(path, format="turtle")
        self.path = path

    def sparql(self, query: str) -> List[Dict[str, Any]]:
        results = []
        for row in self.g.query(query):
            results.append({var: str(val) for var,val in row.asdict().items()})
        return results

    def recommended_range(self, metric_label: str):
        q = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?min ?max WHERE {{
          ?m a <http://example.org/Metric> ; rdfs:label ?label .
          FILTER (lcase(str(?label)) = lcase("{metric_label}"))
          OPTIONAL {{ ?m <http://example.org/recommendedMin> ?min . }}
          OPTIONAL {{ ?m <http://example.org/recommendedMax> ?max . }}
        }}
        """
        rows = self.sparql(q)
        if not rows: return None
        out = {}
        if rows[0].get("min") is not None:
            try: out["min"] = float(rows[0]["min"])
            except: pass
        if rows[0].get("max") is not None:
            try: out["max"] = float(rows[0]["max"])
            except: pass
        return out if out else None

    def short_context_for(self, text: str, limit: int = 6) -> str:
        words = [w.lower() for w in text.split() if len(w) >= 3]
        triples = []
        for s, p, o in self.g.triples((None, RDFS.label, None)):
            if any(w in str(o).lower() for w in words):
                triples.append(f"{s.split('/')[-1]} --label--> {o}")
                if len(triples) >= limit: break
        q = "SELECT ?p ?label WHERE { ?p a <http://example.org/Policy> ; rdfs:label ?label . }"
        for row in self.g.query(q):
            lab = str(row['label'])
            if any(w in lab.lower() for w in words):
                triples.append(f"Policy: {lab}")
                if len(triples) >= limit: break
        return "\n".join(triples)
