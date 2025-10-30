import json
from typing import Dict, Any
import nbformat
from . import llm


def _load_notebook_text(ipynb_path: str) -> str:
    nb = nbformat.read(ipynb_path, as_version=4)
    parts = []
    for c in nb.cells:
        parts.append(f"[{c.cell_type}]\n{c.source}\n")
    return "\n".join(parts)


def rule_based_grade(ipynb_path: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
    nb_text = _load_notebook_text(ipynb_path).lower()
    report = {"path": ipynb_path, "total_points": 0, "max_points": 0, "breakdown": []}
    for s in rubric.get("sections", []):
        sid = s.get("id") or ""
        pts = int(s.get("points", 0) or 0)
        report["max_points"] += pts
        keywords = s.get("keywords", []) or []
        found = False
        for kw in keywords:
            if kw and kw.lower() in nb_text:
                found = True
                break
        if not found and sid and sid.lower() in nb_text:
            found = True
        awarded = pts if found else 0
        report["total_points"] += awarded
        comment = f"Keywords matched: {', '.join(keywords[:5])}" if found and keywords else ("Section id found" if found else "")
        report["breakdown"].append({"id": sid, "max": pts, "awarded": awarded, "found": found, "comment": comment})
    return report


def grade_notebook(ipynb_path: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
    if hasattr(llm, 'has_key') and llm.has_key():
        try:
            resp = llm.simple_feedback(json.dumps({"notebook_text": _load_notebook_text(ipynb_path), "rubric": rubric}))
            if resp:
                try:
                    return json.loads(resp)
                except Exception:
                    pass
        except Exception:
            pass
    return rule_based_grade(ipynb_path, rubric)
