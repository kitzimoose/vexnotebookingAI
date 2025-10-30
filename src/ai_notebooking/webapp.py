import os
import sys
import json
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory, render_template

# ensure src is on path so we can import package modules
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

import os
import sys
import json
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory, render_template, Response

# ensure src is on path so we can import package modules
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from importlib import import_module
parser = import_module('ai_notebooking.parser')
# prefer the cleaned grader module (grader2); fall back to grader if missing
try:
    grader = import_module('ai_notebooking.grader')
except Exception:
    grader = import_module('ai_notebooking.grader2')

# API key placeholder for web UI users. Replace the string below with your key
# (search for PUTAPIKEYHERE) before starting the app. For safety we do not
# print or expose the key; setting it here will export it into the environment
# so the existing llm wrapper can pick it up.
API_KEY = "PUTAPIKEYHERE"
if API_KEY and API_KEY != 'PUTAPIKEYHERE':
    os.environ['OPENAI_API_KEY'] = API_KEY

app = Flask(__name__, static_folder=str(ROOT / 'static'), template_folder=str(ROOT / 'templates'))

UPLOAD_DIR = ROOT / 'uploads'
CONVERTED_DIR = ROOT / 'converted'
SUBMITTED_DIR = ROOT / 'submitted notebooks'
REPORTS_DIR = ROOT / 'reports'
for d in (UPLOAD_DIR, CONVERTED_DIR, SUBMITTED_DIR, REPORTS_DIR):
    d.mkdir(exist_ok=True)


def load_rubric_from_downloads() -> dict:
    """Load or generate a rubric JSON from files in downloads/rubric.

    - If `rubric.json` exists at the repo root, load and return it.
    - Else, if a PDF exists in `downloads/rubric/`, parse and clean it, save to `rubric.json`, and return.
    - Otherwise return an empty schema.
    """
    root_rubric = ROOT / 'rubric.json'
    if root_rubric.exists():
        try:
            return json.loads(root_rubric.read_text(encoding='utf-8'))
        except Exception:
            return {'sections': []}

    DOWNLOADS_RUBRIC = ROOT / 'downloads' / 'rubric'
    try:
        pdfs = list(DOWNLOADS_RUBRIC.glob('*.pdf'))
    except Exception:
        pdfs = []
    if not pdfs:
        return {'sections': []}

    pdf_path = str(pdfs[0])
    try:
        from ai_notebooking.rubric_parser import pdf_to_rubric, clean_rubric
        tmp_out = ROOT / 'rubric_parsed.json'
        pdf_to_rubric(pdf_path, str(tmp_out))
        parsed = json.loads(tmp_out.read_text(encoding='utf-8'))
        cleaned = clean_rubric(parsed)
        root_rubric.write_text(json.dumps(cleaned, indent=2), encoding='utf-8')
        return cleaned
    except Exception:
        return {'sections': []}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/convert', methods=['POST'])
def api_convert():
    # expects form file 'pdf'
    f = request.files.get('pdf')
    if not f:
        return jsonify({'error': 'no pdf file provided'}), 400
    filename = f.filename or 'upload.pdf'
    save_path = UPLOAD_DIR / filename
    f.save(save_path)
    # convert
    out_nb = CONVERTED_DIR / (Path(filename).stem + '.ipynb')
    try:
        parser.pdf_to_notebook(str(save_path), str(out_nb))
    except Exception as e:
        return jsonify({'error': 'conversion failed', 'details': str(e)}), 500
    return jsonify({'notebook': str(out_nb.relative_to(ROOT))})


@app.route('/rubric')
def rubric_page():
    return render_template('rubric.html')


@app.route('/preview')
def preview_page():
    return render_template('preview.html')


@app.route('/api/list', methods=['GET'])
def api_list():
    # list converted notebooks, reports, and submitted notebooks
    conv = [p.name for p in CONVERTED_DIR.glob('*.ipynb')]
    reps = [p.name for p in REPORTS_DIR.glob('report_*.json')]
    subs = [p.name for p in SUBMITTED_DIR.iterdir() if p.is_file()]
    return jsonify({'converted': conv, 'reports': reps, 'submitted': subs, 'api_key_in_use': API_KEY != 'PUTAPIKEYHERE'})


@app.route('/api/download/<kind>/<path:name>')
def api_download(kind, name):
    # kind: converted | report | submitted
    if kind == 'converted':
        folder = CONVERTED_DIR
    elif kind == 'report':
        folder = REPORTS_DIR
    elif kind == 'submitted':
        folder = SUBMITTED_DIR
    else:
        return jsonify({'error': 'invalid kind'}), 400
    p = folder / name
    if not p.exists():
        return jsonify({'error': 'not found'}), 404
    return send_from_directory(str(folder), name, as_attachment=True)


@app.route('/api/submit', methods=['POST'])
def api_submit():
    # upload a notebook to the submitted notebooks folder
    f = request.files.get('notebook')
    if not f:
        return jsonify({'error': 'no notebook file provided'}), 400
    filename = f.filename or 'submitted.ipynb'
    save_path = SUBMITTED_DIR / filename
    f.save(save_path)
    return jsonify({'saved': str(save_path.relative_to(ROOT))})


@app.route('/api/rubric', methods=['GET'])
def api_get_rubric():
    # return parsed rubric.json if exists
    path = ROOT / 'rubric.json'
    if not path.exists():
        return jsonify({'error': 'rubric.json not found'}), 404
    return jsonify(json.loads(path.read_text(encoding='utf-8')))


@app.route('/api/rubric/clean', methods=['POST'])
def api_clean_rubric():
    # Endpoint removed: rubric is read-only and always loaded from /downloads/rubric or root rubric.json
    return jsonify({'error': 'rubric clean endpoint removed; rubric is read-only'}), 410


@app.route('/api/rubric/save', methods=['POST'])
def api_save_rubric():
    # Endpoint removed: saving rubrics via web UI is disabled. The app always uses the rubric from /downloads/rubric.
    return jsonify({'error': 'rubric save endpoint removed; rubric is read-only'}), 410


@app.route('/api/grade', methods=['POST'])
def api_grade():
    # Use the project's rubric found in downloads/rubric/ (or root rubric.json)
    nb_file = request.files.get('notebook')

    if nb_file:
        nb_name = nb_file.filename or 'notebook.ipynb'
        nb_path = UPLOAD_DIR / nb_name
        nb_file.save(nb_path)
    else:
        nb_path_str = request.form.get('notebook_path')
        if not nb_path_str:
            return jsonify({'error': 'no notebook provided'}), 400
        nb_path = ROOT / nb_path_str

    # load rubric from downloads/rubric/ or root `rubric.json`
    rubric = load_rubric_from_downloads() if 'load_rubric_from_downloads' in globals() else ({'sections': []})

    try:
        report = grader.grade_notebook(str(nb_path), rubric)
    except Exception as e:
        return jsonify({'error': 'grading failed', 'details': str(e)}), 500
    return jsonify({'report': report})


@app.route('/static/<path:p>')
def static_files(p):
    return send_from_directory(str(ROOT / 'static'), p)


@app.route('/api/preview/html/<path:name>')
def api_preview_html(name: str):
    """Render a converted notebook as HTML and return the HTML content.

    This uses nbconvert's HTMLExporter to transform the notebook into HTML.
    """
    from nbconvert import HTMLExporter
    import nbformat

    nb_path = CONVERTED_DIR / name
    if not nb_path.exists():
        return jsonify({'error': 'notebook not found'}), 404

    try:
        nb = nbformat.read(str(nb_path), as_version=4)
        exporter = HTMLExporter()
        (body, resources) = exporter.from_notebook_node(nb)
        return Response(body, mimetype='text/html')
    except Exception as e:
        return jsonify({'error': 'failed to render notebook', 'details': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
