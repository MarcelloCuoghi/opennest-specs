#!/usr/bin/env python3
"""Controllo degli identificativi stabili di opennest-specs.

- Definizioni: righe di tabella delle RFC che iniziano con un ID
  (SAF-, INV-, DEV-, OBS-, ALM-, ENG-, AND-, CAP-, REG-, con o senza -T)
  e campi `id:` di hazard-register.yaml (H-) e test-matrix.yaml (VAL-).
- Errore se un ID è definito più di una volta.
- Errore se un ID citato in Markdown, YAML o CSV del repo non è definito.

Uso: python3 tools/check-ids.py [radice-del-repo]
"""
import os
import re
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
DOCS = os.path.join(ROOT, 'docs')
PREFIXES = r'(?:SAF|INV|DEV|OBS|ALM|ENG|AND|CAP|REG)'
ROW = re.compile(r'^\|\s*\**\s*(' + PREFIXES + r'-T?\d+)\b')
YAML_ID = re.compile(r'^\s*-?\s*id:\s*["\']?((?:VAL|H)-\d+)')
REF = re.compile(r'\b((?:SAF|INV|DEV|OBS|ALM|ENG|AND|CAP|REG|VAL|H)-T?\d+)\b')
SKIP_DIRS = {'.git', 'site', 'scratch', '.venv', 'venv', 'node_modules'}
EXTS = ('.md', '.yaml', '.yml', '.csv')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read().splitlines()


defs = {}
for dirpath, _, files in os.walk(os.path.join(DOCS, 'rfcs')):
    for name in sorted(files):
        if name.endswith('.md') and not name.startswith('_'):
            path = os.path.join(dirpath, name)
            for n, line in enumerate(read(path), 1):
                m = ROW.match(line)
                if m:
                    defs.setdefault(m.group(1), []).append(f'{os.path.relpath(path, ROOT)}:{n}')
for rel in ('safety/hazard-register.yaml', 'validation/test-matrix.yaml'):
    path = os.path.join(DOCS, rel)
    for n, line in enumerate(read(path), 1):
        m = YAML_ID.match(line)
        if m:
            defs.setdefault(m.group(1), []).append(f'docs/{rel}:{n}')

errors = []
for key in sorted(defs):
    if len(defs[key]) > 1:
        errors.append(f'ID duplicato {key}: ' + ', '.join(defs[key]))

for dirpath, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for name in sorted(files):
        if not name.endswith(EXTS) or name == 'CHANGELOG.md':
            continue
        path = os.path.join(dirpath, name)
        for n, line in enumerate(read(path), 1):
            for m in REF.finditer(line):
                if m.group(1) not in defs:
                    errors.append(f'ID non definito {m.group(1)}: {os.path.relpath(path, ROOT)}:{n}')

print(f'ID definiti: {len(defs)}')
for e in errors:
    print(e)
sys.exit(1 if errors else 0)
