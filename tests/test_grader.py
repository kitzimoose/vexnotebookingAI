import json
import nbformat
from src.ai_notebooking.grader import rule_based_grade


def make_nb(text):
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell(source=text)]
    return nb


def test_rule_based_grade_simple(tmp_path):
    nb = make_nb('analysis strategy and some code')
    nb_path = tmp_path / 'test.ipynb'
    nbformat.write(nb, str(nb_path))
    rubric = {'sections': [{'id':'analysis','points':5,'keywords':['analysis','strategy']}, {'id':'code','points':5,'keywords':['def','motor']}]}
    report = rule_based_grade(str(nb_path), rubric)
    assert report['max_points'] == 10
    assert report['total_points'] >= 5
