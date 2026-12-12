#!/usr/bin/env python3
"""Instala una copia nueva de local-mem desde este repositorio local."""
import argparse
import difflib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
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
    'scripts/wiki_root.py',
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
PROJECT_DIRECTORY = '.local-mem'
PROJECT_MANIFEST = 'project-manifest.json'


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


def stage_skill_package(target, stage, src, version, memory_scope, *,
                        retired=(), remove_wiki=False):
    """Prepara los archivos portables de la skill para publicación transaccional."""
    if target.exists():
        shutil.copytree(target, stage)
    else:
        stage.mkdir()
    if remove_wiki:
        shutil.rmtree(stage / 'wiki')
    for name in retired:
        (stage / name).unlink()
    for name, source in src.items():
        destination = stage / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(installed_bytes(name, source))
        if name == 'scripts/wiki.sh':
            destination.chmod(destination.stat().st_mode | 0o111)
    manifest = {'format': 3, 'version': version, 'memory_scope': memory_scope,
                'files': {name: portable_digest(path) for name, path in src.items()}}
    (stage / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                                  encoding='utf-8')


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


def project_metadata(project):
    metadata = project / PROJECT_DIRECTORY
    local_path(metadata)
    if metadata.exists() and not metadata.is_dir():
        raise ValueError(f'{PROJECT_DIRECTORY} debe ser un directorio local')
    return metadata, metadata / 'wiki', metadata / PROJECT_MANIFEST


def load_project_manifest(path, fmt):
    local_path(path)
    if not path.is_file():
        raise ValueError('falta el manifiesto de memoria del proyecto; revisión manual necesaria')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f'manifiesto de memoria del proyecto inválido: {exc}') from exc
    if (not isinstance(data, dict) or data.get('format') != 1 or data.get('scope') != 'project' or
            data.get('wiki_format') != fmt or not isinstance(data.get('model_files'), dict)):
        raise ValueError('manifiesto de memoria del proyecto incompatible; revisión manual necesaria')
    for name, value in data['model_files'].items():
        path_value = Path(name)
        if (path_value.is_absolute() or '..' in path_value.parts or not path_value.parts or
                not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value)):
            raise ValueError(f'entrada inválida en manifiesto de memoria del proyecto: {name}')
    return data


def write_lock(path, operation):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise ValueError('la wiki está bloqueada; revisa .local-mem.lock')
    data = (f'operation: {operation}\npid: {os.getpid()}\nhost: {socket.gethostname()}\n'
            f'paths: operación completa\nstage: execute\n').encode('utf-8')
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
    return data


def validate_skill_wiki(skill):
    """Valida la wiki de origen con el intérprete nativo de la plataforma."""
    if os.name == 'nt':
        executable = shutil.which('pwsh') or shutil.which('powershell')
        if not executable:
            raise ValueError('se requiere PowerShell para validar la wiki antes de migrar')
        command = [executable, '-NoProfile', '-File', str(skill / 'scripts/wiki.ps1'),
                   '-Command', 'check']
    else:
        executable = shutil.which('sh')
        if not executable:
            raise ValueError('se requiere sh para validar la wiki antes de migrar')
        command = [executable, str(skill / 'scripts/wiki.sh'), 'check']
    validation = subprocess.run(command, capture_output=True, text=True)
    if validation.returncode:
        raise ValueError('la wiki skill de origen no es válida; no se puede migrar: ' +
                         (validation.stderr.strip() or validation.stdout.strip()))


def project_main(mode, args, target, parent, old, old_scope, src, model, version, fmt):
    """Instala/actualiza el modo project con manifest y publicación protegidos."""
    memory_scope = args.memory_scope or old_scope or 'project'
    migrating = mode == 'update' and old_scope != 'project'
    if memory_scope != 'project':
        raise ValueError('el retorno de memoria project a skill no está soportado; mueve la wiki manualmente')
    metadata, wiki, project_manifest_path = project_metadata(args.project)
    if mode == 'install' and target.exists():
        raise ValueError('el destino ya existe; usa scripts/update.py para actualizar una instalación administrada')
    if mode == 'update' and not target.exists():
        raise ValueError('la instalación no existe; usa scripts/install.py para crearla')
    if mode == 'update' and (not target.is_dir() or not (target / MANIFEST).is_file()):
        raise ValueError('destino existente sin manifiesto de instalación; revisión manual necesaria')
    if target.exists() and (target / '.git').exists():
        raise ValueError('el destino es un repositorio Git; no se puede actualizar como copia instalada')
    skill_existing = files(target) if target.exists() else {}
    if mode == 'update':
        for name, expected in old.get('files', {}).items():
            if name not in skill_existing or not matches_manifest(skill_existing[name], expected, old['format']):
                raise ValueError(f'archivo administrado modificado o ausente: {name}')
        for name in src:
            if name in skill_existing and name not in old['files']:
                raise ValueError(f'colisión con archivo no administrado: {name}')
        if not (target / 'WIKI_FORMAT').is_file():
            raise ValueError('WIKI_FORMAT ausente; se requiere migración explícita')
        old_fmt = (target / 'WIKI_FORMAT').read_text(encoding='utf-8').strip()
        if old_fmt != fmt:
            raise ValueError('WIKI_FORMAT diferente; la migración project debe prepararse explícitamente')

    if migrating:
        source_wiki = target / 'wiki'
        local_path(source_wiki)
        if not source_wiki.is_dir():
            raise ValueError('falta la wiki skill de origen para la migración')
        if (source_wiki / '.local-mem.lock').exists():
            raise ValueError('la wiki de origen está bloqueada; resuelve el lock antes de migrar')
        validate_skill_wiki(target)
        if wiki.exists() or wiki.is_symlink() or project_manifest_path.exists() or project_manifest_path.is_symlink():
            raise ValueError('destino project existente; no se fusionan wikis ni manifiestos')
        project_existing = {}
        prior_project_manifest = None
    elif mode == 'install':
        if wiki.exists() or wiki.is_symlink() or project_manifest_path.exists() or project_manifest_path.is_symlink():
            raise ValueError('destino project existente; instalación nueva no sobrescribe ni adopta datos')
        project_existing = {}
        prior_project_manifest = None
    else:
        local_path(wiki)
        if not wiki.is_dir():
            raise ValueError('wiki project ausente')
        if (wiki / '.local-mem.lock').exists():
            raise ValueError('la wiki está bloqueada; resuelve el lock antes de actualizar')
        prior_project_manifest = load_project_manifest(project_manifest_path, fmt)
        project_existing = files(wiki)

    migration_model_changes = []
    if migrating:
        source_wiki = target / 'wiki'
        project_existing = files(source_wiki)
        project_existing.pop('.local-mem.lock', None)
        # El manifiesto conserva el baseline canónico de esta versión. Así,
        # una plantilla local distinta se detecta como cambio y nunca como
        # una versión antigua del modelo que se pueda sobrescribir.
        model_baseline = {name: digest(source) for name, source in model.items()}
        migration_model_changes = [name for name, source in model.items()
                                   if name in project_existing and
                                   digest(project_existing[name]) != digest(source)]
        additions = [name for name in model if name not in project_existing]
        for name in additions:
            conflict = model_path_conflict(source_wiki, name)
            if conflict is not None:
                raise ValueError(f'colisión con ruta del modelo durante migración: {name}')
        removals, model_updates = [], []
    elif mode == 'install':
        additions = list(model)
        removals, model_updates = [], []
        model_baseline = {}
    else:
        old_model = prior_project_manifest['model_files']
        model_baseline = {}
        additions, removals, model_updates = [], [], []
        for name, expected in old_model.items():
            current = project_existing.get(name)
            if current is None or digest(current) != expected:
                raise ValueError(f'archivo de modelo de proyecto modificado o ausente: wiki/{name}')
            if name not in model:
                removals.append(name)
        for name, source in model.items():
            key = 'wiki/' + name
            current = project_existing.get(name)
            if current is None:
                if name in old_model:
                    raise ValueError(f'archivo administrado ausente: wiki/{name}')
                conflict = model_path_conflict(wiki, name)
                if conflict is not None:
                    raise ValueError(f'colisión con ruta del modelo: wiki/{name}')
                additions.append(name)
            elif name not in old_model:
                raise ValueError(f'colisión con archivo no administrado: wiki/{name}')
            elif digest(source) != old_model[name]:
                model_updates.append(name)
            model_baseline[name] = digest(source)

    skill_snapshot = {name: digest(path) for name, path in skill_existing.items()}
    project_snapshot = {name: digest(path) for name, path in project_existing.items()}
    project_manifest_snapshot = digest(project_manifest_path) if project_manifest_path.is_file() and not migrating else None
    source_snapshot = {name: digest(path) for name, path in src.items()}
    model_snapshot = {name: digest(path) for name, path in model.items()}
    changed = sorted(name for name, path in src.items()
                     if name not in skill_existing or digest(path) != digest(skill_existing[name]))
    retired = sorted(set(old.get('files', {})) - set(src))

    print(f'Operación: {"instalación" if mode == "install" else "actualización"}; alcance de memoria: project; proyecto: {args.project}; skill: {target}')
    for label, entries in [('Skill: crear o actualizar', changed), ('Skill: retirar', retired),
                           ('Wiki project: añadir', additions), ('Wiki project: actualizar modelo', model_updates),
                           ('Wiki project: retirar modelo', removals)]:
        for entry in entries:
            print(f'{label}: {entry}')
    if migrating:
        print(f'Migración de wiki: {source_wiki} -> {wiki}')
        for name, path in sorted(project_existing.items()):
            print(f'Migración de contenido: {name} sha256={digest(path)}')
        for name in migration_model_changes:
            print('Migración: se conserva el archivo de modelo que difiere del modelo actual: '
                  f'wiki/{name} (modelo sha256={digest(model[name])})')
        if migration_model_changes:
            print('Las actualizaciones de proyecto se detendrán hasta resolver esos cambios locales.')
    if not args.apply:
        print('Plan de solo lectura. Ejecuta con --apply para confirmar y aplicar.')
        return
    if input('¿Aplicar este plan? [s/N] ').strip().lower() != 's':
        print('Operación cancelada.')
        return

    parent.mkdir(parents=True, exist_ok=True)
    local_path(parent)
    created_metadata = not metadata.exists()
    metadata.mkdir(parents=True, exist_ok=True)
    local_path(metadata)
    project_temp = Path(tempfile.mkdtemp(prefix='.local-mem-project-', dir=metadata))
    skill_temp = Path(tempfile.mkdtemp(prefix='.local-mem-install-', dir=parent))
    skill_backup = skill_temp / 'previous'
    project_backup = project_temp / 'previous-wiki'
    project_manifest_backup = project_temp / 'previous-manifest'
    lock_path = (target / 'wiki/.local-mem.lock' if migrating else wiki / '.local-mem.lock') if mode == 'update' else None
    lock_data = None
    published_skill = published_project = published_manifest = False
    preserve_backups = False
    try:
        if mode == 'install' and target.exists() or mode == 'update' and not target.exists():
            raise ValueError('el destino de skill cambió durante la confirmación; vuelve a generar el plan')
        if migrating and (wiki.exists() or wiki.is_symlink() or project_manifest_path.exists() or project_manifest_path.is_symlink()):
            raise ValueError('el destino project cambió durante la confirmación; vuelve a generar el plan')
        if mode == 'install' and (wiki.exists() or wiki.is_symlink() or project_manifest_path.exists() or project_manifest_path.is_symlink()):
            raise ValueError('el destino project cambió durante la confirmación; vuelve a generar el plan')
        if mode == 'update' and not migrating:
            local_path(wiki)
            local_path(project_manifest_path)
            if not wiki.is_dir() or not project_manifest_path.is_file():
                raise ValueError('la memoria project cambió durante la confirmación; vuelve a generar el plan')
        if lock_path is not None:
            lock_data = write_lock(lock_path, 'migrate-skill-to-project' if migrating else 'update-project-memory')

        stage_skill = skill_temp / 'local-mem'
        stage_skill_package(target, stage_skill, src, version, 'project',
                            retired=retired, remove_wiki=migrating)

        stage_wiki = project_temp / 'wiki'
        if migrating:
            shutil.copytree(target / 'wiki', stage_wiki)
        elif wiki.exists():
            shutil.copytree(wiki, stage_wiki)
        else:
            stage_wiki.mkdir()
        for name in additions:
            destination = stage_wiki / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(model[name], destination)
            model_baseline[name] = digest(destination)
        for name in model_updates:
            shutil.copy2(model[name], stage_wiki / name)
            model_baseline[name] = digest(stage_wiki / name)
        for name in removals:
            (stage_wiki / name).unlink()
            model_baseline.pop(name, None)
        (project_temp / PROJECT_MANIFEST).write_text(json.dumps(
            {'format': 1, 'scope': 'project', 'version': version, 'wiki_format': fmt,
             'model_files': model_baseline}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

        current_skill = files(target) if target.exists() else {}
        if migrating:
            current_lock = current_skill.pop('wiki/.local-mem.lock', None)
            if current_lock is None or current_lock.read_bytes() != lock_data:
                raise ValueError('el lock de origen cambió durante la preparación')
        if ({name: digest(path) for name, path in current_skill.items()} != skill_snapshot or
                {name: digest(path) for name, path in src.items()} != source_snapshot or
                {name: digest(path) for name, path in model.items()} != model_snapshot):
            raise ValueError('los archivos cambiaron durante la preparación; vuelve a generar el plan')
        if not migrating:
            if project_manifest_snapshot is not None and digest(project_manifest_path) != project_manifest_snapshot:
                raise ValueError('el manifiesto de memoria project cambió durante la preparación')
            current_project = files(wiki) if wiki.exists() else {}
            if lock_data is not None:
                current_lock = current_project.pop('.local-mem.lock', None)
                if current_lock is None or current_lock.read_bytes() != lock_data:
                    raise ValueError('el lock de memoria project cambió durante la preparación')
            if {name: digest(path) for name, path in current_project.items()} != project_snapshot:
                raise ValueError('la wiki project cambió durante la preparación; vuelve a generar el plan')

        if wiki.exists():
            wiki.rename(project_backup)
        stage_wiki.rename(wiki)
        published_project = True
        if project_manifest_path.exists():
            project_manifest_path.rename(project_manifest_backup)
        (project_temp / PROJECT_MANIFEST).rename(project_manifest_path)
        published_manifest = True
        if target.exists():
            target.rename(skill_backup)
        stage_skill.rename(target)
        published_skill = True
    except BaseException:
        rollback_errors = []
        if published_skill:
            try:
                shutil.rmtree(target)
            except OSError as exc:
                rollback_errors.append(str(exc))
        if skill_backup.exists():
            try:
                skill_backup.rename(target)
            except OSError as exc:
                rollback_errors.append(str(exc))
        if published_manifest:
            try:
                project_manifest_path.unlink()
            except OSError as exc:
                rollback_errors.append(str(exc))
        if project_manifest_backup.exists():
            try:
                project_manifest_backup.rename(project_manifest_path)
            except OSError as exc:
                rollback_errors.append(str(exc))
        if published_project:
            try:
                shutil.rmtree(wiki)
            except OSError as exc:
                rollback_errors.append(str(exc))
        if project_backup.exists():
            try:
                project_backup.rename(wiki)
            except OSError as exc:
                rollback_errors.append(str(exc))
        if rollback_errors:
            preserve_backups = True
            raise ValueError('falló la publicación y la reversión; conserva respaldos en {} y {}: {}'.format(
                skill_temp, project_temp, '; '.join(rollback_errors)))
        raise
    finally:
        if lock_data is not None:
            for final_lock in (wiki / '.local-mem.lock', target / 'wiki/.local-mem.lock'):
                if final_lock.is_file() and final_lock.read_bytes() == lock_data:
                    final_lock.unlink()
        if preserve_backups:
            print(f'Se conservaron archivos de recuperación en {skill_temp} y {project_temp}.', file=sys.stderr)
        elif skill_temp.exists():
            shutil.rmtree(skill_temp)
        if not preserve_backups and project_temp.exists():
            shutil.rmtree(project_temp)
        if created_metadata and metadata.exists() and not any(metadata.iterdir()):
            metadata.rmdir()
    print(('Migración project completada.' if migrating else
           'Instalación project completada.' if mode == 'install' else 'Actualización project completada.') +
          ' Valida la memoria con scripts/wiki.sh check --project-root PROJECT o scripts/wiki.ps1 -ProjectRoot PROJECT.')


def main(mode):
    parser = argparse.ArgumentParser(description=('Instala una copia nueva de local-mem.' if mode == 'install' else 'Actualiza una instalación existente de local-mem.'))
    parser.add_argument('project', type=Path, help='directorio del proyecto anfitrión')
    parser.add_argument('--skills-dir', type=Path, help='directorio padre de skills; por defecto PROJECT/.agents/skills')
    parser.add_argument('--memory-scope', choices=('skill', 'project'), help='alcance propietario de la wiki')
    parser.add_argument('--apply', action='store_true', help='aplicar el plan tras confirmación interactiva')
    args = parser.parse_args()
    project = local_path(args.project)
    if not project.is_dir():
        raise ValueError('el proyecto debe ser un directorio existente')
    parent = local_path(args.skills_dir or project / '.agents' / 'skills')
    target = local_path(parent / 'local-mem')
    if target == SOURCE or SOURCE in target.parents or target in SOURCE.parents:
        raise ValueError('el destino no puede solaparse con el repositorio fuente')
    old = {}
    old_scope = None
    if mode == 'update' and target.exists():
        manifest_path = target / MANIFEST
        if not target.is_dir() or not manifest_path.is_file():
            raise ValueError('destino existente sin manifiesto de instalación; revisión manual necesaria')
        local_path(manifest_path)
        old = json.loads(manifest_path.read_text(encoding='utf-8'))
        if not isinstance(old, dict) or old.get('format') not in (1, 2, 3) or not isinstance(old.get('files'), dict):
            raise ValueError('manifiesto de instalación incompatible')
        old_scope = old.get('memory_scope', 'skill')
        if old_scope not in ('skill', 'project'):
            raise ValueError('memory_scope inválido en manifiesto de instalación')
    project_mode = (mode == 'install' and args.memory_scope == 'project') or (
        mode == 'update' and (old_scope == 'project' or args.memory_scope == 'project'))
    if project_mode:
        project_main(mode, args, target, parent, old, old_scope, source_files(), model_files(),
                     (SOURCE / 'VERSION').read_text(encoding='utf-8').strip(),
                     (SOURCE / 'WIKI_FORMAT').read_text(encoding='utf-8').strip())
        return
    if mode == 'update' and args.memory_scope == 'skill' and old_scope == 'project':
        raise ValueError('el retorno de memoria project a skill no está soportado; mueve la wiki manualmente')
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
        if old.get('format') not in (1, 2, 3) or not isinstance(old.get('files'), dict):
            raise ValueError('manifiesto de instalación incompatible')
        if old.get('memory_scope', 'skill') != 'skill':
            raise ValueError('memory_scope project requiere el flujo de actualización project')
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
        stage_skill_package(target, stage, src, version, 'skill', retired=removed)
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
