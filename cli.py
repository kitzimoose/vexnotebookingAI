#!/usr/bin/env python3
"""CLI for the vexnotebookingAI prototype.

Commands:
  convert <input.pdf> <output.ipynb>
  grade <notebook.ipynb> <rubric.json> [--out report.json]
"""
import argparse
import json
import os
from src.ai_notebooking import parser


def cmd_convert(args):
    parser.pdf_to_notebook(args.input, args.output)
    print(f'Wrote {args.output}')


def cmd_grade(args):
    # import grader lazily to avoid top-level import errors if the original grader module is broken
    try:
        from src.ai_notebooking import grader2 as grader_module
    except Exception:
        from src.ai_notebooking import grader as grader_module
    # load rubric JSON (file expected)
    with open(args.rubric, 'r', encoding='utf-8') as f:
        r = json.load(f)
    report = grader_module.grade_notebook(args.notebook, r)
    out = args.out or 'grade_report.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print(f'Wrote report: {out}')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')

    c1 = sub.add_parser('convert')
    c1.add_argument('input')
    c1.add_argument('output')
    c1.set_defaults(func=cmd_convert)

    c2 = sub.add_parser('grade')
    c2.add_argument('notebook')
    c2.add_argument('rubric')
    c2.add_argument('--out')
    c2.set_defaults(func=cmd_grade)

    args = ap.parse_args()
    if not hasattr(args, 'func'):
        ap.print_help()
        return
    args.func(args)


if __name__ == '__main__':
    main()
