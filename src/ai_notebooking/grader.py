import json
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
                """Simple rule-based grader: checks for keywords or section ids in the notebook text.

                Returns a report dict with total_points, max_points and breakdown per section.
                """
                nb_text = _load_notebook_text(ipynb_path).lower()
                report = {"path": ipynb_path, "total_points": 0, "max_points": 0, "breakdown": []}
                for s in rubric.get("sections", []):
                    sid = s.get("id") or ""
                    pts = int(s.get("points", 0) or 0)
                    report["max_points"] += pts
                    keywords = s.get("keywords", []) or []
                    found = False
                    # check keywords and id presence
                    for kw in keywords:
                        if kw and kw.lower() in nb_text:
                            found = True
                            break
                    if not found and sid and sid.lower() in nb_text:
                        found = True

                    awarded = pts if found else 0
                    report["total_points"] += awarded
                    comment = (
                        f"Keywords matched: {', '.join(keywords[:5])}"
                        if found and keywords
                        else ("Section id found" if found else "")
                    )
                    report["breakdown"].append({"id": sid, "max": pts, "awarded": awarded, "found": found, "comment": comment})
                return report


            def llm_assisted_grade(ipynb_path: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
                """Use the configured LLM to provide qualitative feedback and suggested scores.

                Returns the LLM response parsed as JSON or an empty dict on failure.
                """
                if not hasattr(llm, "has_key") or not llm.has_key():
                    return {}

                nb_text = _load_notebook_text(ipynb_path)
                prompt = {
                    "task": "Grade this VEX notebook against the provided rubric. Return a JSON object with total_points, max_points, and breakdown matching the rubric sections. Provide concise per-section feedback.",
                    "rubric": rubric,
                    "notebook_text": nb_text,
                }
                assistant = llm.simple_feedback(json.dumps(prompt), model="gpt-3.5-turbo")
                if not assistant:
                    return {}
                try:
                    parsed = json.loads(assistant)
                    return parsed
                except Exception:
                    return {}


            def grade_notebook(ipynb_path: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
                """Public grader: prefers LLM-assisted grading if available, else rule-based."""
                if hasattr(llm, "has_key") and llm.has_key():
                    resp = llm_assisted_grade(ipynb_path, rubric)
                    if resp:
                        return resp
                # fall back to rule-based
                return rule_based_grade(ipynb_path, rubric)
