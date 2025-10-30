#!/usr/bin/env python3
"""Batch-grade PDFs or notebooks in a folder using the project's grader.

Behavior:
- If `rubric.json` exists in repo root it will be used. Otherwise, if `rubric.pdf` exists
  it will be parsed heuristically to create `rubric.json`.
- For each PDF in `downloads/` the script will convert it to `converted/` and then grade it.
- Outputs per-notebook JSON report in `reports/` and a combined `reports/summary.json`.
"""
import os
import glob
import json
from pathlib import Path
from src.ai_notebooking import parser, rubric_parser, rubric as rubric_mod, grader


ROOT = Path('.')
DOWNLOADS = ROOT / 'downloads'
CONVERTED = ROOT / 'converted'
REPORTS = ROOT / 'reports'

os.makedirs(CONVERTED, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)


def load_or_build_rubric():
    if (ROOT / 'rubric.json').exists():
        return json.loads((ROOT / 'rubric.json').read_text())
    if (ROOT / 'rubric.pdf').exists():
        print('Parsing rubric.pdf -> rubric.json (heuristic)')
        rubric_parser.pdf_to_rubric(str(ROOT / 'rubric.pdf'), str(ROOT / 'rubric.json'))
        return json.loads((ROOT / 'rubric.json').read_text())
    raise FileNotFoundError('No rubric.json or rubric.pdf found in repo root')


def convert_and_grade_all():
    rubric = load_or_build_rubric()
    reports = []
    files = sorted(glob.glob(str(DOWNLOADS / '*.pdf')))
    if not files:
        print('No PDFs found in downloads/. Place student PDFs there and re-run.')
        return

    for pdf in files:
        name = Path(pdf).stem
        ipynb = CONVERTED / f'{name}.ipynb'
        print(f'Converting {pdf} -> {ipynb}')
        try:
            parser.pdf_to_notebook(pdf, str(ipynb))
        except Exception as e:
            print('Conversion failed:', e)
            continue

        print(f'Grading {ipynb}')
        report = grader.grade_notebook(str(ipynb), rubric)
        out = REPORTS / f'{name}.report.json'
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        reports.append({'student': name, 'report_path': str(out), 'score': report.get('total_points', 0), 'max': report.get('max_points', 0)})

    summary_path = REPORTS / 'summary.json'
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(reports, f, indent=2)

    print('Wrote reports to', REPORTS)


if __name__ == '__main__':
    convert_and_grade_all()
