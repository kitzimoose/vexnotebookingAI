import io
import re
import textwrap
from typing import List
from pdfminer.high_level import extract_text
import nbformat


def pdf_to_text(path: str) -> str:
    """Extract text from a PDF file using pdfminer.six.

    Args:
        path: path to the PDF file

    Returns:
        Extracted text as a single string.
    """
    text = extract_text(path)
    # If extraction returned very little text, attempt OCR fallback (if available)
    if not text or len(text.strip()) < 200:
        try:
            from pdf2image import convert_from_path
            import pytesseract
            from PIL import Image
        except Exception:
            # OCR dependencies missing; return whatever pdfminer gave
            return text

        # Try to render first N pages and OCR them
        try:
            pages = convert_from_path(path, dpi=200, first_page=1, last_page=5)
            ocr_text = []
            for img in pages:
                ocr_text.append(pytesseract.image_to_string(img))
            ocr_joined = "\n\n".join(ocr_text)
            # if OCR produced more content, return it appended to original
            if len(ocr_joined.strip()) > len(text.strip()):
                return (text + "\n\n" + ocr_joined).strip()
        except Exception:
            # Any OCR failure, return original extraction
            return text

    return text


def text_to_notebook_cells(text: str) -> List[nbformat.NotebookNode]:
    """Heuristic converter: split extracted text into markdown/code cells.

    Improvements over the previous version:
    - Better detection of headings using keyword lists and regexes
    - Detect lists and tables as markdown
    - More robust code heuristics (comments, assignment operators)
    """
    cells: List[nbformat.NotebookNode] = []

    # Remove common leading indentation (helps with indented triple-quoted test strings),
    # normalize line endings and split into lines
    text = textwrap.dedent(text)
    lines = [ln.rstrip() for ln in text.replace('\r\n', '\n').replace('\r', '\n').split('\n')]

    # Group lines into blocks separated by blank lines
    blocks: List[List[str]] = []
    cur: List[str] = []
    for ln in lines:
        if ln.strip() == '':
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)

    # common section heading keywords in VEX notebooks
    heading_keywords = ('design', 'analysis', 'results', 'conclusion', 'introduction', 'objective', 'objectives', 'programming', 'build', 'mechanical', 'electrical', 'sensors', 'autonomous', 'driver', 'competition', 'strategy')

    def looks_like_code(block: List[str]) -> bool:
        text_block = '\n'.join(block)
        indent_count = sum(1 for l in block if l.startswith(' ') or l.startswith('\t'))
        keyword_count = sum(1 for l in block if any(k in l for k in ('def ', 'class ', 'import ', 'for ', 'while ', 'return ', 'self', '->', '#')))
        punctuation_count = sum(1 for l in block if any(ch in l for ch in (':', '==', '+=', '->', '(', '=', 'print(')))
        # detect lines that look like lists of parameters or code-like sequences
        short_lines = sum(1 for l in block if len(l.strip()) < 120 and any(ch in l for ch in (':', '=')))
        if len(block) >= 1 and (indent_count >= max(1, len(block)//2) or keyword_count >= 1 or punctuation_count >= max(1, len(block)//3) or short_lines >= max(1, len(block)//2)):
            return True
        return False

    def looks_like_heading(block: List[str]) -> bool:
        # only treat single-line blocks as headings (avoid misclassifying short paragraphs)
        if len(block) != 1:
            return False
        first = block[0].strip()
        if first.startswith('#'):
            return True
        if len(first) < 100:
            low = first.lower()
            word_count = len(low.split())
            # numeric headings like '1.' or '2.1.'
            if re.match(r'^[0-9]+(\.[0-9]+)*\.?$', low) or re.match(r'^[0-9]+(\.[0-9]+)*\.', first):
                return True
            if low.endswith(':'):
                return True
            # phrase headings like 'Design' or 'Programming'
            for kw in heading_keywords:
                # accept keywords appearing in short single-line headings only
                if word_count <= 6 and kw in low:
                    return True
            # ALL CAPS is often a heading
            if first.isupper() and len(first.split()) <= 6:
                return True
        return False

    def looks_like_list(block: List[str]) -> bool:
        return all(re.match(r'^[\-\*\u2022\d\)\.]', l.strip()) is not None for l in block[:5])

    for block in blocks:
        joined = '\n'.join(block).strip()
        if joined.startswith('```') or '```' in joined:
            code = joined.replace('```', '').strip()
            cells.append(nbformat.v4.new_code_cell(source=code))
            continue

        # code heuristics
        if looks_like_code(block):
            cells.append(nbformat.v4.new_code_cell(source=joined))
            continue

        # heading heuristics
        if looks_like_heading(block):
            # make a markdown heading level 2
            cells.append(nbformat.v4.new_markdown_cell(source='## ' + joined))
            continue

        # list heuristics
        if looks_like_list(block):
            md = '\n'.join(block)
            cells.append(nbformat.v4.new_markdown_cell(source=md))
            continue

        # Default: merge short lines into paragraphs. If the block already has multiple
        # paragraphs (blank-line separated), keep them; otherwise join lines with spaces.
        if len(block) == 1:
            md = joined
        else:
            avg_len = sum(len(l) for l in block) / len(block) if block else 0
            if avg_len < 80:
                md = ' '.join(l.strip() for l in block)
            else:
                md = '\n'.join(block)

        cells.append(nbformat.v4.new_markdown_cell(source=md))

    return cells


def pdf_to_notebook(pdf_path: str, ipynb_path: str) -> None:
    """Convert a PDF to a simple Jupyter notebook and save it.

    Args:
        pdf_path: input PDF file path
        ipynb_path: output .ipynb path to write
    """
    text = pdf_to_text(pdf_path)
    nb = nbformat.v4.new_notebook()
    nb.cells = text_to_notebook_cells(text)
    # Post-process: merge adjacent short markdown cells to reduce fragmentation
    nb = merge_small_markdown_cells(nb)
    nb.metadata['generated_by'] = 'ai_notebooking.pdf_to_notebook'
    with open(ipynb_path, 'w', encoding='utf-8') as f:
        nbformat.write(nb, f)


def merge_small_markdown_cells(nb: nbformat.NotebookNode, char_threshold: int = 240) -> nbformat.NotebookNode:
    """Merge adjacent markdown cells if they are small (to reduce fragmentation).

    Args:
        nb: notebook object
        char_threshold: maximum characters per cell to consider merging

    Returns:
        Modified notebook with merged markdown cells.
    """
    merged = []
    i = 0
    while i < len(nb.cells):
        cell = nb.cells[i]
        if cell.cell_type == 'markdown':
            buf = [cell.source.strip()]
            j = i + 1
            while j < len(nb.cells) and nb.cells[j].cell_type == 'markdown' and sum(len(x) for x in buf) < char_threshold:
                buf.append(nb.cells[j].source.strip())
                j += 1
            merged_text = '\n\n'.join([b for b in buf if b])
            merged.append(nbformat.v4.new_markdown_cell(source=merged_text))
            i = j
        else:
            merged.append(cell)
            i += 1
    nb.cells = merged
    return nb
