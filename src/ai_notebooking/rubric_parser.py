import re
import json
from typing import Dict, Any, List
from .parser import pdf_to_text


def heuristics_from_text(text: str) -> Dict[str, Any]:
    """Very small heuristic parser: look for lines with point amounts and section names.

    Example matches:
      "Analysis — 10 pts"
      "Code (10 points)"

    This will not perfectly parse all rubrics but provides a starting JSON schema.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    sections: List[Dict[str, Any]] = []
    # Regex to find patterns like "Name - 10 pts" or "10 points - Name"
    rx1 = re.compile(r"(?P<name>.+?)\s*[\-–—:]\s*(?P<points>\d+)\s*(?:pts|points)?", re.I)
    rx2 = re.compile(r"(?P<points>\d+)\s*(?:pts|points)\s*[\-–—:]\s*(?P<name>.+)", re.I)
    rx3 = re.compile(r"(?P<name>.+?)\s*\((?P<points>\d+)\s*(?:pts|points)\)", re.I)

    for line in lines:
        m = rx1.search(line) or rx2.search(line) or rx3.search(line)
        if m:
            name = m.group('name').strip()
            try:
                pts = int(m.group('points'))
            except Exception:
                pts = 0
            # create simple keywords from name words
            keywords = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", name)][:6]
            sections.append({
                'id': re.sub(r"\s+", "_", name.lower()),
                'description': name,
                'points': pts,
                'keywords': keywords
            })

    # If we didn't find structured lines, try to infer high-level headings: lines in ALL-CAPS
    if not sections:
        for i, line in enumerate(lines):
            if line.isupper() and len(line) < 80:
                name = line.title()
                sections.append({'id': name.lower().replace(' ', '_'), 'description': name, 'points': 5, 'keywords': [w.lower() for w in name.split()][:4]})

    return {'sections': sections}


def pdf_to_rubric(pdf_path: str, out_json: str) -> None:
    text = pdf_to_text(pdf_path)
    schema = heuristics_from_text(text)
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2)


def clean_rubric(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Attempt to clean obvious extraction artifacts from a parsed rubric schema.

    - Remove entries with extremely short or non-alphanumeric descriptions
    - Deduplicate by normalized description
    - Keep sections with non-zero points and reasonable descriptions
    """
    seen = set()
    cleaned = {'sections': []}
    for s in schema.get('sections', []):
        desc = s.get('description', '')
        pts = s.get('points', 0)
        # Normalize
        norm = ''.join(ch.lower() for ch in desc if ch.isalnum() or ch.isspace()).strip()
        if not norm or len(norm) < 3:
            # skip garbage unless it has many points
            if pts <= 0:
                continue
        # skip (cid) or repeated markers
        if norm.startswith('cid') and pts == 0:
            continue
        if norm in seen:
            continue
        seen.add(norm)
        # create keywords if missing
        keywords = s.get('keywords') or [w.lower() for w in re.findall(r"[A-Za-z]{3,}", desc)][:6]
        cleaned['sections'].append({
            'id': s.get('id') or norm.replace(' ', '_')[:64],
            'description': desc.strip(),
            'points': pts,
            'keywords': keywords
        })
    return cleaned
