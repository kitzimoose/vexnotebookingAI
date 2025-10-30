"""Batch convert PDFs in downloads/ to notebooks in converted/, grade them, and produce JSONL dataset.

Usage: run from repo root with the configured Python environment.
"""
import os
import json
from glob import glob
from src.ai_notebooking import parser
from src.ai_notebooking import grader2 as grader


DOWNLOADS = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'downloads')
CONVERTED = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'converted')
REPORTS = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'reports')
RUBRIC_JSON = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'rubric.json')


def ensure_dirs():
    os.makedirs(CONVERTED, exist_ok=True)
    os.makedirs(REPORTS, exist_ok=True)


def find_pdfs():
    # Find PDFs in downloads/ (not in downloads/rubric/)
    pattern = os.path.join(DOWNLOADS, '*.pdf')
    return [p for p in glob(pattern) if os.path.isfile(p)]


def load_rubric():
    if os.path.exists(RUBRIC_JSON):
        with open(RUBRIC_JSON, 'r', encoding='utf-8') as f:
            return json.load(f)
    # fallback: empty rubric
    return {'sections': []}


def convert_and_grade_all():
    ensure_dirs()
    rubric = load_rubric()
    pdfs = find_pdfs()
    dataset_lines = []
    for p in pdfs:
        name = os.path.splitext(os.path.basename(p))[0]
        ipynb = os.path.join(CONVERTED, f"{name}.ipynb")
        print('Converting', p, '->', ipynb)
        try:
            parser.pdf_to_notebook(p, ipynb)
        except Exception as e:
            print('Conversion failed for', p, e)
            # fallback: write minimal notebook with extracted text
            text = parser.pdf_to_text(p)
            import nbformat
            nb = nbformat.v4.new_notebook()
            nb.cells = [nbformat.v4.new_markdown_cell(source=text if text else 'No text')]
            nbformat.write(nb, ipynb)

        print('Grading', ipynb)
        try:
            report = grader.rule_based_grade(ipynb, rubric)
        except Exception as e:
            print('Grading failed for', ipynb, e)
            report = {'path': ipynb, 'total_points': 0, 'max_points': 0, 'breakdown': []}

        out_report = os.path.join(REPORTS, f'report_{name}.json')
        with open(out_report, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        print('Wrote report', out_report)

        # prepare a dataset JSONL line (rule-based labels)
        # extract notebook text
        nb_text = parser.pdf_to_text(p)
        dataset_line = {
            'notebook_id': name,
            'notebook_text': nb_text,
            'rubric': rubric,
            'grade': {b['id']: b.get('awarded', 0) for b in report.get('breakdown', [])},
            'feedback': {b['id']: b.get('comment', '') for b in report.get('breakdown', [])},
            'source_pdf': p,
        }
        dataset_lines.append(dataset_line)

    # write JSONL dataset
    jsonl_path = os.path.join(REPORTS, 'dataset_initial.jsonl')
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for obj in dataset_lines:
            f.write(json.dumps(obj) + '\n')
    print('Wrote dataset JSONL:', jsonl_path)


if __name__ == '__main__':
    convert_and_grade_all()
