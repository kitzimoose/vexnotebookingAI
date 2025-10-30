"""Minimal upload-only web app.

This file replaces the previous multi-page web UI with a tiny Flask app that
only accepts a single PDF upload and converts it to a notebook using the
existing parser. The goal is to keep a minimal HTTP surface so you can
upload a notebook PDF and get back the generated .ipynb path.

Usage:
  PYTHONPATH=. python -m src.ai_notebooking.webapp

Endpoints:
  GET /             - simple HTML form to upload a PDF
  POST /upload      - form multipart upload with field 'pdf'; returns JSON {notebook: path}
"""

import sys
import json
from pathlib import Path
from flask import Flask, request, jsonify

# ensure package imports work when running module
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src'
sys.path.insert(0, str(SRC))

from ai_notebooking import parser

app = Flask(__name__)

UPLOAD_DIR = ROOT / 'uploads'
CONVERTED_DIR = ROOT / 'converted'
for d in (UPLOAD_DIR, CONVERTED_DIR):
    d.mkdir(exist_ok=True)


@app.route('/')
def index():
    # ultra-minimal upload form
    return ("<html><body>"
            "<h3>Upload notebook PDF</h3>"
            "<form method=post enctype=multipart/form-data action=\"/upload\">"
            "<input type=file name=pdf accept=application/pdf />"
            "<input type=submit value=Upload />"
            "</form></body></html>")


@app.route('/upload', methods=['POST'])
def upload_pdf():
    f = request.files.get('pdf')
    if not f:
        return jsonify({'error': 'no pdf provided'}), 400
    fname = f.filename or 'upload.pdf'
    save_path = UPLOAD_DIR / fname
    f.save(save_path)

    out_nb = CONVERTED_DIR / (Path(fname).stem + '.ipynb')
    try:
        parser.pdf_to_notebook(str(save_path), str(out_nb))
    except Exception as e:
        return jsonify({'error': 'conversion_failed', 'details': str(e)}), 500
    rel = str(out_nb.relative_to(ROOT))
    return jsonify({'notebook': rel})


"""
To run the minimal upload app during development:

    PYTHONPATH=. python -m src.ai_notebooking.webapp

We intentionally avoid calling app.run() on import so test runners or other
importers won't accidentally start the development server.
"""
