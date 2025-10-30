import nbformat
from src.ai_notebooking.parser import text_to_notebook_cells


def test_heading_and_paragraph():
    text = """
    1. Introduction

    This is a short introduction paragraph about the project.
    """
    cells = text_to_notebook_cells(text)
    assert any(c.cell_type == 'markdown' and 'Introduction' in c.source for c in cells)


def test_code_detection():
    text = """
    def hello(name):
        print('hello', name)
    """
    cells = text_to_notebook_cells(text)
    assert any(c.cell_type == 'code' and 'def hello' in c.source for c in cells)
