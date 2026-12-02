#!/usr/bin/env python3
"""Instala una copia nueva de local-mem desde este repositorio local."""
import argparse
import difflib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent.parent
COMPONENTS = ('SKILL.md', 'VERSION', 'WIKI_FORMAT', 'agents', 'references', 'scripts', 'templates')
PORTABLE_FILES = (
    'SKILL.md', 'VERSION', 'WIKI_FORMAT', 'agents/openai.yaml',
    'references/content-operations.md', 'references/instance-contract.md',
    'references/legacy-wiki-migration.md', 'references/search.md',
    'references/wiki-operations.md', 'references/capabilities.json',
    'scripts/content.py', 'scripts/search.py', 'scripts/wiki.sh', 'scripts/wiki.ps1',
    'templates/records/convention.md', 'templates/records/decision.md',
    'templates/records/lesson.md', 'templates/records/project-context.md',
    'templates/wiki-layout/AGENTS.md', 'templates/wiki-layout/archive.md',
    'templates/wiki-layout/area.md', 'templates/wiki-layout/catalog.json', 'templates/wiki-layout/daily.md',
    'templates/wiki-layout/domain-AGENTS.md', 'templates/wiki-layout/domain-INDEX.md',
    'templates/wiki-layout/domain.yml', 'templates/wiki-layout/export.md',
    'templates/wiki-layout/map.md', 'templates/wiki-layout/pending-decision.md',
    'templates/wiki-layout/resource.md',
)
MANIFEST = '.local-mem-install.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def portable_digest(path):
    data = path.read_bytes()
    data.decode('utf-8')
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()


def installed_bytes(name, path):
    data = path.read_bytes()
    data.decode('utf-8')
    if name in ('scripts/wiki.sh', 'scripts/release-check.sh', 'tests/test-wiki.sh'):
        data = data.replace(b'\r\n', b'\n')
    return data


def matches_manifest(path, expected, version):
    data = path.read_bytes()
    if version == 2:
        return portable_digest(path) == expected
    if hashlib.sha256(data).hexdigest() == expected:
        return True
    # Los manifiestos anteriores registraban bytes de texto sin normalizar.
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        return False
    if b'\0' in data:
        return False
    lf = data.replace(b'\r\n', b'\n')
    return any(hashlib.sha256(value).hexdigest() == expected
               for value in (lf, lf.replace(b'\n', b'\r\n')))


def local_path(path):
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        attributes = getattr(part.lstat(), 'st_file_attributes', 0) if part.exists() or part.is_symlink() else 0
        if part.is_symlink() or attributes & 0x400:
            raise ValueError(f'ruta enlazada: {part}')
    return path


def files(root):
    result = {}
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f'directorio ausente o enlazado: {root}')
    for base, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            p = Path(base) / name
            local_path(p)
            if not p.is_dir() and not p.is_file():
                raise ValueError(f'archivo no regular: {p}')
        for name in names:
            p = Path(base) / name
            result[p.relative_to(root).as_posix()] = p
    return result


def model_path_conflict(root, name):
    """Busca directorios y variantes de ruta que colisionan con un archivo del modelo."""
    current = root
    for part in Path(name).parts:
        if not current.is_dir():
            return current
        matches = [child for child in current.iterdir() if child.name.casefold() == part.casefold()]
        if len(matches) > 1:
            return current
        if not matches:
            return None
        current = matches[0]
        if current.name != part:
            return current
    return current if current.is_dir() else None


def source_files():
    result = {}
    for name in PORTABLE_FILES:
        p = SOURCE / name
        local_path(p)
        if p.is_file():
            result[name] = p
        else:
            raise ValueError(f'componente ausente: {p}')
    return result


def model_files():
    root = SOURCE / 'wiki-model'
    result = {}
    for name in (SOURCE / 'wiki-model-files.txt').read_text(encoding='utf-8').splitlines():
        path = Path(name)
        if not name or path.is_absolute() or '..' in path.parts or name in result:
            raise ValueError(f'entrada de modelo inválida: {name}')
        p = local_path(root / path)
        if not p.is_file():
            raise ValueError(f'archivo del modelo ausente: {name}')
        result[name] = p
    return result


def build_catalog(wiki, legacy_index):
    module_path = SOURCE / 'scripts/content.py'
    spec = importlib.util.spec_from_file_location('local_mem_content_for_migration', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.catalog_bytes(wiki, legacy_index)


def main(mode):
    parser = argparse.ArgumentParser(description=('Instala una copia nueva de local-mem.' if mode == 'install' else 'Actualiza una instalación existente de local-mem.'))
    parser.add_argument('project', type=Path, help='directorio del proyecto anfitrión')
    parser.add_argument('--skills-dir', type=Path, help='directorio padre de skills; por defecto PROJECT/.agents/skills')
    parser.add_argument('--apply', action='store_true', help='aplicar el plan tras confirmación interactiva')
    args = parser.parse_args()
    project = local_path(args.project)
    if not project.is_dir():
        raise ValueError('el proyecto debe ser un directorio existente')
    parent = local_path(args.skills_dir or project / '.agents' / 'skills')
    target = local_path(parent / 'local-mem')
    if target == SOURCE or SOURCE in target.parents or target in SOURCE.parents:
        raise ValueError('el destino no puede solaparse con el repositorio fuente')
    if mode == 'install' and target.exists():
        raise ValueError('el destino ya existe; usa scripts/update.py para actualizar una instalación administrada')
    if mode == 'update' and not target.exists():
        raise ValueError('la instalación no existe; usa scripts/install.py para crearla')
    src = source_files()
    model = model_files()
    version = (SOURCE / 'VERSION').read_text(encoding='utf-8').strip()
    fmt = (SOURCE / 'WIKI_FORMAT').read_text(encoding='utf-8').strip()
    old = {}
    migration = False
    migration_catalog = None
    migration_warnings = []
    if target.exists():
        if (target / '.git').exists():
            raise ValueError('el destino es un repositorio Git; no se puede actualizar como copia instalada')
        if not target.is_dir() or not (target / MANIFEST).is_file():
            raise ValueError('destino existente sin manifiesto de instalación; revisión manual necesaria')
        local_path(target / MANIFEST)
        old = json.loads((target / MANIFEST).read_text(encoding='utf-8'))
        if old.get('format') not in (1, 2) or not isinstance(old.get('files'), dict):
            raise ValueError('manifiesto de instalación incompatible')
        for name in old['files']:
            path = Path(name)
            if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] not in COMPONENTS:
                raise ValueError(f'ruta inválida en manifiesto: {name}')
        if not (target / 'WIKI_FORMAT').is_file():
            raise ValueError('WIKI_FORMAT ausente; se requiere migración explícita')
        old_fmt = (target / 'WIKI_FORMAT').read_text(encoding='utf-8').strip()
        if old_fmt != fmt:
            if (old_fmt, fmt) != ('3', '4'):
                raise ValueError('WIKI_FORMAT diferente; solo se admite la migración explícita 3 -> 4')
            migration = True
        existing = files(target)
        if not (target / 'wiki').is_dir():
            raise ValueError('wiki instalada ausente')
        if (target / 'wiki/.local-mem.lock').exists():
            raise ValueError('la wiki está bloqueada; resuelve el lock antes de actualizar')
        if migration:
            wiki = target / 'wiki'
            old_index = wiki / '_indexes/INDEX.md'
            archive_index = wiki / '40_archive/legacy-index.md'
            new_catalog = wiki / '_indexes/catalog.json'
            if not old_index.is_file() or old_index.is_symlink():
                raise ValueError('falta _indexes/INDEX.md local para la migración 3 -> 4')
            if archive_index.exists() or archive_index.is_symlink():
                raise ValueError('conflicto: ya existe 40_archive/legacy-index.md')
            if new_catalog.exists() or new_catalog.is_symlink():
                raise ValueError('conflicto: ya existe _indexes/catalog.json en una wiki formato 3')
            migration_catalog = build_catalog(wiki, old_index)
            parsed_catalog = json.loads(migration_catalog.decode('utf-8'))
            migration_warnings = parsed_catalog['warnings']
        for name, expected in old['files'].items():
            if name not in existing or not matches_manifest(existing[name], expected, old['format']):
                raise ValueError(f'archivo administrado modificado o ausente: {name}')
        for name in src:
            if name in existing and name not in old['files']:
                raise ValueError(f'colisión con archivo no administrado: {name}')
    else:
        existing = {}
    snapshot = {name: digest(path) for name, path in existing.items()}
    source_snapshot = {name: digest(path) for name, path in src.items()}
    model_snapshot = {name: digest(path) for name, path in model.items()}
    changed = sorted(name for name, p in src.items() if name not in existing or digest(p) != digest(existing[name]))
    removed = sorted(set(old.get('files', {})) - set(src))
    additions, review = [], []
    for name, p in sorted(model.items()):
        key = 'wiki/' + name
        if key not in existing:
            conflict = model_path_conflict(target / 'wiki', name) if target.exists() else None
            if conflict is not None:
                relative = conflict.relative_to(target).as_posix()
                raise ValueError(f'colisión con ruta del modelo: wiki/{name} (existe {relative})')
            additions.append(name)
        elif digest(p) != digest(existing[key]):
            review.append(name)
    print(f'Operación: {"instalación" if mode == "install" else "actualización"}; versión de origen: {version}; destino: {target}')
    for label, entries in [('Skill: crear o actualizar', changed), ('Skill: retirar', removed),
                           ('Wiki: añadir', additions), ('Wiki: revisar diferencias', review)]:
        for entry in entries:
            print(f'{label}: {entry}')
    if migration:
        print('Wiki: migración explícita WIKI_FORMAT 3 -> 4')
        print('Wiki: archivar _indexes/INDEX.md en 40_archive/legacy-index.md')
        print('Wiki: convertir {} enlaces de dominio reconocibles'.format(len(json.loads(migration_catalog)['navigation'])))
        print('Wiki: generar _indexes/catalog.json con {} documentos'.format(len(json.loads(migration_catalog)['documents'])))
        for warning in migration_warnings:
            print('Wiki: revisar metadata parcial en {} ({})'.format(warning['path'], warning['reason']))
    for name in review:
        try:
            actual = existing['wiki/' + name].read_text(encoding='utf-8').splitlines(keepends=True)
            proposed = model[name].read_text(encoding='utf-8').splitlines(keepends=True)
            sys.stdout.writelines(difflib.unified_diff(actual, proposed, fromfile='wiki/' + name, tofile='modelo/' + name))
        except UnicodeError:
            print(f'No se puede mostrar el diff de {name}; revisa el archivo manualmente.')
    if '.gitignore' in review:
        print('Revisa wiki/.gitignore: debe excluir /.local-mem.lock; no se modifica automáticamente.')
    if not args.apply:
        print('Plan de solo lectura. Ejecuta con --apply para confirmar y aplicar.')
        return
    if input('¿Aplicar este plan? [s/N] ').strip().lower() != 's':
        print('Operación cancelada.')
        return
    # Preparar una copia completa antes de publicar; no se siguen enlaces.
    parent.mkdir(parents=True, exist_ok=True)
    local_path(parent)
    temporary = tempfile.mkdtemp(prefix='.local-mem-install-', dir=parent)
    backup = Path(temporary) / 'previous'
    lock_data = None
    published = False
    try:
        stage = Path(temporary) / 'local-mem'
        if (mode == 'install' and target.exists()) or (mode == 'update' and not target.exists()):
            raise ValueError('el destino cambió durante la confirmación; vuelve a generar el plan')
        if mode == 'update':
            lock_dir = target / 'wiki'
            lock_dir.mkdir(exist_ok=True)
            lock = lock_dir / '.local-mem.lock'
            try:
                fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError:
                raise ValueError('la wiki está bloqueada; revisa .local-mem.lock')
            lock_data = (f'operation: update-skill\npid: {os.getpid()}\nhost: {socket.gethostname()}\n'
                         f'paths: instalación completa\nstage: execute\n').encode('utf-8')
            with os.fdopen(fd, 'wb') as stream:
                stream.write(lock_data)
        if target.exists():
            shutil.copytree(target, stage)
        else:
            stage.mkdir()
        for name in removed:
            (stage / name).unlink()
        for name, p in src.items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(installed_bytes(name, p))
            if name == 'scripts/wiki.sh':
                dest.chmod(dest.stat().st_mode | 0o111)
        for name in additions:
            dest = stage / 'wiki' / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(model[name], dest)
        if migration:
            stage_wiki = stage / 'wiki'
            staged_index = stage_wiki / '_indexes/INDEX.md'
            staged_archive = stage_wiki / '40_archive/legacy-index.md'
            if staged_archive.exists() or staged_archive.is_symlink():
                raise ValueError('conflicto durante preparación: ya existe 40_archive/legacy-index.md')
            staged_archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged_index, staged_archive)
            staged_index.unlink()
            (stage_wiki / '_indexes/catalog.json').write_bytes(migration_catalog)
        manifest = {'format': 2, 'version': version, 'files': {k: portable_digest(v) for k, v in src.items()}}
        (stage / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        current = files(target) if target.exists() else {}
        if (mode == 'install' and target.exists()) or (mode == 'update' and not target.exists()):
            raise ValueError('el destino cambió durante la preparación; vuelve a generar el plan')
        if lock_data is not None:
            lock_path = current.pop('wiki/.local-mem.lock', None)
            if lock_path is None or lock_path.read_bytes() != lock_data:
                raise ValueError('el lock de la wiki cambió durante la preparación')
        elif 'wiki/.local-mem.lock' in current:
            raise ValueError('la wiki fue bloqueada durante la preparación')
        if ({k: digest(v) for k, v in current.items()} != snapshot or
                {k: digest(v) for k, v in source_files().items()} != source_snapshot or
                {k: digest(v) for k, v in model_files().items()} != model_snapshot):
            raise ValueError('los archivos cambiaron durante la preparación; vuelve a generar el plan')
        if target.exists():
            target.rename(backup)
        try:
            stage.rename(target)
            published = True
        except BaseException:
            if backup.exists():
                backup.rename(target)
            raise
    finally:
        if backup.exists() and not published:
            print(f'Se conservó la copia anterior en {backup}; recupera la instalación manualmente.', file=sys.stderr)
        else:
            if lock_data is not None:
                lock = target / 'wiki/.local-mem.lock'
                if not lock.is_file() or lock.read_bytes() != lock_data:
                    raise ValueError(f'no se pudo liberar el lock; revisa {lock} y {temporary}')
                lock.unlink()
            shutil.rmtree(temporary)
    print(f'{"Instalación" if mode == "install" else "Actualización"} completada. Valida la wiki con scripts/wiki.sh check o scripts/wiki.ps1 check.')


def run(mode):
    try:
        main(mode)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    run('install')
