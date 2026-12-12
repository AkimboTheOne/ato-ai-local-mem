#!/usr/bin/env python3
"""Búsqueda local de candidatos en el catálogo o en el contenido completo."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata
from wiki_root import resolve_wiki

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / 'wiki'
CATALOG = WIKI / '_indexes/catalog.json'
CONTENT_ROOTS = {'00_inbox', '10_areas', '20_domains', '30_resources',
                 '40_archive', '50_daily', '60_exports', '_maps'}


def configure_wiki(project_root=None):
    global WIKI, CATALOG
    WIKI = resolve_wiki(ROOT, project_root)
    CATALOG = WIKI / '_indexes/catalog.json'

def is_redirect(path):
    """Detecta enlaces simbólicos y otros reparse points, incluidos junctions Windows."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)

def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c))

def tokens(value):
    return set(re.findall(r'[^\W_]+', normalize(value), re.UNICODE))

def validate_domain(domain):
    if not domain: return None
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}', domain): raise ValueError('id de dominio inválido')
    base = WIKI / '20_domains' / domain
    for part in (WIKI, WIKI / '20_domains', base):
        if is_redirect(part) or not part.is_dir(): raise ValueError('dominio ausente o no local')
    return base

def files(scope, domain):
    if is_redirect(WIKI) or not WIKI.is_dir(): raise ValueError('wiki ausente o no local')
    base = validate_domain(domain) or WIKI
    def traversal_error(error):
        raise error
    for folder, dirs, names in os.walk(base, followlinks=False, onerror=traversal_error):
        dirs.sort(); names.sort()
        for name in dirs + names:
            if is_redirect(Path(folder) / name): raise ValueError('se rechazan enlaces simbólicos y junctions: ' + str((Path(folder) / name).relative_to(WIKI)))
        for name in names:
            path = Path(folder) / name
            if path.suffix.lower() not in ('.md', '.yml', '.yaml'): continue
            is_index = name == 'INDEX.md' or '_indexes' in path.relative_to(WIKI).parts
            if scope == 'indexes' and not is_index: continue
            if scope == 'headers' and path.suffix.lower() not in ('.md', '.yml', '.yaml'): continue
            yield path

def lines_for(path, scope):
    lines = path.read_text(encoding='utf-8').splitlines()
    if scope != 'headers': return list(enumerate(lines, 1))
    in_front = bool(lines and lines[0] == '---')
    selected = []
    for number, line in enumerate(lines, 1):
        if in_front:
            selected.append((number, line))
            if number > 1 and line == '---': in_front = False
        elif path.suffix.lower() in ('.yml', '.yaml') or re.match(r'^#{1,6}\s+', line): selected.append((number, line))
    return selected

def metadata_text(value):
    if isinstance(value, dict):
        return ' '.join(metadata_text(item) for item in value.values())
    if isinstance(value, list):
        return ' '.join(metadata_text(item) for item in value)
    if value is None: return 'null'
    return str(value)

def validate_catalog_path(value):
    parts = value.split('/')
    if parts[0] not in CONTENT_ROOTS or not value.lower().endswith('.md'):
        raise ValueError('ruta fuera del contenido en catálogo: ' + value)
    current = WIKI
    for part in parts:
        current = current / part
        if is_redirect(current): raise ValueError('ruta enlazada en catálogo: ' + value)
    if not current.is_file(): raise ValueError('catálogo desactualizado para {}: ejecuta content.py reindex'.format(value))

def catalog_documents(domain):
    if is_redirect(WIKI) or not WIKI.is_dir(): raise ValueError('wiki ausente o no local')
    if is_redirect(CATALOG) or not CATALOG.is_file(): raise ValueError('catálogo ausente o no local; ejecuta content.py reindex')
    try:
        data = json.loads(CATALOG.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('catálogo JSON inválido: ' + str(exc))
    if not isinstance(data, dict) or data.get('schema_version') != 1 or not isinstance(data.get('documents'), list):
        raise ValueError('esquema de catálogo incompatible; ejecuta content.py reindex')
    prefix = '20_domains/' + domain + '/' if domain else None
    results = []
    for entry in data['documents']:
        if not isinstance(entry, dict): raise ValueError('entrada de catálogo inválida')
        path = entry.get('path')
        if not isinstance(path, str) or path.startswith('/') or '\\' in path or any(part in ('', '.', '..') for part in path.split('/')):
            raise ValueError('ruta inválida en catálogo')
        if prefix and not path.startswith(prefix): continue
        if not isinstance(entry.get('title'), str) or not isinstance(entry.get('summary'), str) or not isinstance(entry.get('metadata'), dict):
            raise ValueError('campos inválidos en catálogo: ' + path)
        results.append(entry)
    return results

def search_catalog(query, mode, domain, limit, pattern):
    terms = tokens(query)
    if mode == 'language' and not terms: raise ValueError('la consulta no contiene términos')
    results = []
    for entry in catalog_documents(domain):
        fields = [('title', entry['title']), ('summary', entry['summary'])]
        fields.extend(('metadata.' + key, metadata_text(value)) for key, value in sorted(entry['metadata'].items()))
        matches = []
        seen_terms = set()
        for name, text in fields:
            if mode == 'regex': matched = bool(pattern.search(text))
            elif mode == 'text': matched = normalize(query) in normalize(text)
            else:
                common = terms & tokens(text); seen_terms.update(common); matched = bool(common)
            if matched: matches.append(name)
        score = len(seen_terms) if mode == 'language' else len(matches)
        if score:
            validate_catalog_path(entry['path'])
            metadata = {key: value for key, value in entry['metadata'].items() if key != 'summary'}
            results.append({'path': entry['path'], 'score': score, 'title': entry['title'],
                            'summary': entry['summary'], 'metadata': metadata, 'matches': matches[:5]})
    results.sort(key=lambda item: (-item['score'], item['path']))
    return results[:limit]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query')
    parser.add_argument('--mode', choices=('text', 'regex', 'language'), default='text')
    parser.add_argument('--scope', choices=('catalog', 'content', 'indexes', 'headers'), default='catalog')
    parser.add_argument('--domain')
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--project-root')
    args = parser.parse_args()
    configure_wiki(args.project_root)
    if not args.query.strip() or args.limit < 1 or args.limit > 100: raise ValueError('consulta vacía o límite fuera de 1..100')
    pattern = re.compile(args.query, re.IGNORECASE) if args.mode == 'regex' else None
    if args.scope == 'catalog':
        validate_domain(args.domain)
        results = search_catalog(args.query, args.mode, args.domain, args.limit, pattern)
        print(json.dumps({'mode': args.mode, 'scope': args.scope, 'results': results}, ensure_ascii=False, indent=2))
        return
    results = []
    terms = tokens(args.query)
    if args.mode == 'language' and not terms: raise ValueError('la consulta no contiene términos')
    for path in files(args.scope, args.domain):
        selected = lines_for(path, args.scope)
        hits = []
        seen_terms = set()
        for number, line in selected:
            if args.mode == 'regex': matched = bool(pattern.search(line))
            elif args.mode == 'text': matched = normalize(args.query) in normalize(line)
            else:
                common = terms & tokens(line); seen_terms.update(common); matched = bool(common)
            if matched: hits.append({'line': number, 'text': line[:500]})
        if hits:
            results.append({'path': path.relative_to(WIKI).as_posix(), 'score': len(seen_terms) if args.mode == 'language' else len(hits), 'matches': hits[:5]})
    results.sort(key=lambda item: (-item['score'], item['path']))
    print(json.dumps({'mode': args.mode, 'scope': args.scope, 'results': results[:args.limit]}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    try: main()
    except (ValueError, OSError, UnicodeError, re.error) as exc:
        print('error: ' + str(exc), file=sys.stderr); sys.exit(2)
