#!/usr/bin/env python3
"""Resuelve la wiki según el alcance registrado en una instalación."""
import json
import os
from pathlib import Path
import stat
import argparse

INSTALL_MANIFEST = '.local-mem-install.json'
PROJECT_DIRECTORY = '.local-mem'
PROJECT_MANIFEST = 'project-manifest.json'


def is_redirect(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


def local_path(path, *, require_directory=False):
    if '..' in Path(os.fspath(path)).parts:
        raise ValueError('la ruta no puede contener componentes ..')
    path = Path(os.path.abspath(os.fspath(path)))
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current /= part
        if is_redirect(current):
            raise ValueError(f'ruta enlazada: {current}')
    if require_directory and not path.is_dir():
        raise ValueError(f'el proyecto no es un directorio existente: {path}')
    return path


def memory_scope(skill_root):
    manifest = Path(skill_root) / INSTALL_MANIFEST
    if not manifest.exists() and not manifest.is_symlink():
        return 'skill'
    if is_redirect(manifest) or not manifest.is_file():
        raise ValueError('manifiesto de instalación ausente, enlazado o inválido')
    try:
        data = json.loads(manifest.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f'manifiesto de instalación inválido: {exc}') from exc
    scope = data.get('memory_scope', 'skill') if isinstance(data, dict) else None
    if scope not in ('skill', 'project'):
        raise ValueError('memory_scope inválido en el manifiesto de instalación')
    return scope


def project_manifest(project_root):
    path = project_root / PROJECT_DIRECTORY / PROJECT_MANIFEST
    local_path(path)
    if is_redirect(path) or not path.is_file():
        raise ValueError('falta el manifiesto válido de la memoria del proyecto')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f'manifiesto de memoria de proyecto inválido: {exc}') from exc
    if not isinstance(data, dict) or data.get('format') != 1 or data.get('scope') != 'project':
        raise ValueError('manifiesto de memoria de proyecto incompatible')
    return data


def resolve_wiki(skill_root, project_root=None):
    skill_root = local_path(skill_root, require_directory=True)
    scope = memory_scope(skill_root)
    if scope == 'skill':
        if project_root is not None:
            raise ValueError('--project-root no se admite en modo skill')
        wiki = skill_root / 'wiki'
    else:
        if project_root is None:
            raise ValueError('el modo project requiere --project-root')
        project = local_path(project_root, require_directory=True)
        metadata = project_manifest(project)
        format_path = skill_root / 'WIKI_FORMAT'
        if is_redirect(format_path) or not format_path.is_file():
            raise ValueError('falta WIKI_FORMAT local en la raíz de la skill')
        skill_format = format_path.read_text(encoding='utf-8').strip()
        if metadata.get('wiki_format') != skill_format:
            raise ValueError('WIKI_FORMAT de la wiki project no coincide con la skill instalada')
        wiki = project / PROJECT_DIRECTORY / 'wiki'
    local_path(wiki)
    return wiki


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill-root', required=True)
    parser.add_argument('--project-root')
    args = parser.parse_args()
    try:
        print(resolve_wiki(args.skill_root, args.project_root))
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
