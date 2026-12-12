from pathlib import Path
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.source = self.root / 'source'
        self.project = self.root / 'project'
        self.source.mkdir()
        self.project.mkdir()
        for name in ('SKILL.md', 'VERSION', 'WIKI_FORMAT', 'wiki-model-files.txt'):
            shutil.copy2(ROOT / name, self.source / name)
        for name in ('agents', 'references', 'scripts', 'templates', 'wiki-model'):
            shutil.copytree(ROOT / name, self.source / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        self.dest = self.project / '.agents/skills/local-mem'

    def run_install(self, *args, reply='s\n'):
        return subprocess.run([sys.executable, str(self.source / 'scripts/install.py'), str(self.project), *args], input=reply, text=True, capture_output=True)

    def run_update(self, *args, reply='s\n'):
        return subprocess.run([sys.executable, str(self.source / 'scripts/update.py'), str(self.project), *args], input=reply, text=True, capture_output=True)

    def test_install_update_and_preserve_wiki(self):
        self.assertEqual(self.run_install().returncode, 0)
        self.assertFalse(self.dest.exists())
        result = self.run_install('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        if shutil.which('sh'):
            check = subprocess.run(['sh', str(self.dest / 'scripts/wiki.sh'), 'check'], text=True, capture_output=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn('wiki.state: valid', check.stdout)
        elif shutil.which('pwsh'):
            check = subprocess.run(['pwsh', '-NoProfile', '-File', str(self.dest / 'scripts/wiki.ps1'), 'check'], text=True, capture_output=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn('wiki.state: valid', check.stdout)
        record = self.dest / 'wiki/30_resources/note.md'
        record.write_text('contenido local', encoding='utf-8')
        template = self.dest / 'wiki/_templates/area.md'
        template.write_text('personalizado', encoding='utf-8')
        (self.source / 'SKILL.md').write_text('nueva versión', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Wiki: revisar diferencias: _templates/area.md', result.stdout)
        self.assertEqual(template.read_text(), 'personalizado')
        self.assertEqual(record.read_text(), 'contenido local')
        self.assertEqual(self.run_update('--apply').returncode, 0)
        (self.dest / 'SKILL.md').write_text('cambio local')
        self.assertNotEqual(self.run_update('--apply').returncode, 0)

    def test_model_test_data_is_not_installed_and_alternate_destination(self):
        (self.source / 'wiki-model/30_resources/extra.md').write_text('prueba')
        alternate = self.root / 'skills'
        result = self.run_install('--skills-dir', str(alternate), '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((alternate / 'local-mem/wiki/30_resources/extra.md').exists())

    def test_model_templates_match(self):
        for path in (self.source / 'templates/wiki-layout').iterdir():
            if path.name == 'AGENTS.md': model = self.source / 'wiki-model/AGENTS.md'
            elif path.name == 'catalog.json': model = self.source / 'wiki-model/_indexes/catalog.json'
            else: model = self.source / 'wiki-model/_templates/' / path.name
            self.assertEqual(path.read_bytes(), model.read_bytes(), str(path))

    def test_format_and_existing_destination_rejected(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        (self.source / 'WIKI_FORMAT').write_text('999\n')
        self.assertNotEqual(self.run_update('--apply').returncode, 0)

    def test_update_migrates_format_three_with_review_and_archives_global_index(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        manifest_path = self.dest / '.local-mem-install.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        format_path = self.dest / 'WIKI_FORMAT'
        format_path.write_text('3\n', encoding='utf-8')
        portable_format = format_path.read_bytes().replace(b'\r\n', b'\n')
        manifest['files']['WIKI_FORMAT'] = hashlib.sha256(portable_format).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
        catalog = self.dest / 'wiki/_indexes/catalog.json'
        catalog.unlink()
        old_index = self.dest / 'wiki/_indexes/INDEX.md'
        original_index = '# Índices\n\n## Dominios\n- [Engineering](../20_domains/engineering/)\n'
        old_index.write_text(original_index, encoding='utf-8')
        domain = self.dest / 'wiki/20_domains/engineering'
        domain.mkdir()
        (domain / 'domain.yml').write_text('format: 1\nid: engineering\ntitle: Engineering\nstatus: active\nscope: contextual\nareas: []\nrouting:\n  rules: []\n', encoding='utf-8')
        (domain / 'AGENTS.md').write_text('# Dominio: Engineering\n', encoding='utf-8')
        shutil.copy2(self.source / 'templates/wiki-layout/domain-INDEX.md', domain / 'INDEX.md')
        (domain / 'records').mkdir()
        (domain / 'resources').mkdir()
        legacy = self.dest / 'wiki/30_resources/legacy.md'
        legacy.write_text('# Nota antigua\nTexto heredado.\n', encoding='utf-8')
        archive = self.dest / 'wiki/40_archive/legacy-index.md'
        archive.write_text('archivo local', encoding='utf-8')
        blocked = self.run_update()
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn('ya existe 40_archive/legacy-index.md', blocked.stderr)
        self.assertEqual(old_index.read_text(encoding='utf-8'), original_index)
        archive.unlink()

        plan = self.run_update()
        self.assertEqual(plan.returncode, 0, plan.stderr)
        self.assertIn('migración explícita WIKI_FORMAT 3 -> 4', plan.stdout)
        self.assertIn('metadata parcial en 30_resources/legacy.md', plan.stdout)
        self.assertEqual(old_index.read_text(encoding='utf-8'), original_index)
        self.assertFalse(catalog.exists())

        applied = self.run_update('--apply')
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual((self.dest / 'WIKI_FORMAT').read_text(encoding='utf-8').strip(), '4')
        self.assertFalse((self.dest / 'wiki/_indexes/INDEX.md').exists())
        self.assertEqual((self.dest / 'wiki/40_archive/legacy-index.md').read_text(encoding='utf-8'), original_index)
        migrated = json.loads((self.dest / 'wiki/_indexes/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(migrated['navigation'], [{'label': 'Engineering', 'path': '20_domains/engineering'}])
        self.assertTrue(any(item['path'] == '30_resources/legacy.md' for item in migrated['warnings']))
        if shutil.which('sh'):
            check = subprocess.run(['sh', str(self.dest / 'scripts/wiki.sh'), 'check'], capture_output=True, text=True)
        elif shutil.which('pwsh'):
            check = subprocess.run(['pwsh', '-NoProfile', '-File', str(self.dest / 'scripts/wiki.ps1'), 'check'],
                                   capture_output=True, text=True)
        else:
            self.fail('no hay un shell compatible para validar la wiki instalada')
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_installed_wiki_is_visible_to_host_git(self):
        subprocess.run(['git', 'init', '-q', str(self.project)], check=True)
        result = self.run_install('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        subprocess.run(['git', '-C', str(self.project), 'add', '.agents'], check=True)
        tracked = subprocess.check_output(['git', '-C', str(self.project), 'ls-files'], text=True)
        self.assertIn('.agents/skills/local-mem/wiki/AGENTS.md', tracked)

    def test_lock_and_existing_unmanaged_destination_stop(self):
        self.dest.mkdir(parents=True)
        self.assertNotEqual(self.run_update('--apply').returncode, 0)
        self.dest.rmdir()
        self.assertEqual(self.run_install('--apply').returncode, 0)
        (self.dest / 'wiki/.local-mem.lock').write_text('operación activa')
        self.assertNotEqual(self.run_update('--apply').returncode, 0)

    def test_portable_inventory_and_operations(self):
        result = self.run_install('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads((self.dest / '.local-mem-install.json').read_text())
        expected = {'SKILL.md', 'VERSION', 'WIKI_FORMAT', 'agents/openai.yaml',
                    *(f'references/{name}' for name in ('content-operations.md', 'instance-contract.md', 'legacy-wiki-migration.md', 'search.md', 'wiki-operations.md', 'capabilities.json')),
                    *(f'scripts/{name}' for name in ('wiki.sh', 'wiki.ps1', 'content.py', 'search.py', 'wiki_root.py'))}
        expected.update(p.relative_to(self.source).as_posix() for p in (self.source / 'templates').rglob('*') if p.is_file())
        self.assertEqual(set(manifest['files']), expected)
        for name in re.findall(r'\]\((references/[^)#]+)', (self.dest / 'SKILL.md').read_text(encoding='utf-8')):
            self.assertTrue((self.dest / name).is_file(), name)
        for command in ([sys.executable, str(self.dest / 'scripts/search.py'), 'memoria', '--scope', 'indexes'],
                        [sys.executable, str(self.dest / 'scripts/content.py'), 'template', '--type', 'decision'],
                        [sys.executable, str(self.dest / 'scripts/content.py'), 'reindex']):
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        for shell in (['sh', str(self.dest / 'scripts/wiki.sh')],
                      ['pwsh', '-NoProfile', '-File', str(self.dest / 'scripts/wiki.ps1')]):
            if shutil.which(shell[0]):
                result = subprocess.run(shell + ['check'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('wiki.state: valid', result.stdout)

    def test_update_retires_old_managed_files_and_preserves_local_data(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        manifest_path = self.dest / '.local-mem-install.json'
        manifest = json.loads(manifest_path.read_text())
        manifest['format'] = 1
        manifest['files'] = {name: hashlib.sha256((self.dest / name).read_bytes()).hexdigest()
                             for name in manifest['files']}
        retired = ('scripts/release-check.sh', 'scripts/release-check.ps1',
                   'scripts/install.py', 'scripts/update.py', 'scripts/quick_validate.py',
                   'scripts/validate-skill.py', 'references/release-readiness.md')
        for name in retired:
            old_file = self.dest / name
            shutil.copy2(self.source / name, old_file)
            manifest['files'][name] = hashlib.sha256(old_file.read_bytes()).hexdigest()
        old_name = retired[0]
        old_file = self.dest / old_name
        manifest_path.write_text(json.dumps(manifest))
        note = self.dest / 'wiki/30_resources/note.md'
        note.write_text('memoria')
        unmanaged = self.dest / 'scripts/custom.py'
        unmanaged.write_text('local')
        plan = self.run_update()
        self.assertEqual(plan.returncode, 0, plan.stderr)
        self.assertIn('Skill: retirar: ' + old_name, plan.stdout)
        old_file.write_text('modificado')
        self.assertNotEqual(self.run_update('--apply').returncode, 0)
        old_file.unlink()
        self.assertNotEqual(self.run_update('--apply').returncode, 0)
        shutil.copy2(self.source / old_name, old_file)
        result = self.run_update('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in retired:
            self.assertFalse((self.dest / name).exists())
        self.assertEqual(note.read_text(), 'memoria')
        self.assertEqual(unmanaged.read_text(), 'local')
        self.assertNotIn(old_name, json.loads(manifest_path.read_text())['files'])

    def load_installer(self):
        spec = importlib.util.spec_from_file_location('local_mem_installer', self.source / 'scripts/install.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_bash_script_is_kept_in_windows_install_inventory(self):
        module = self.load_installer()
        source_script = module.SOURCE / 'scripts/wiki.sh'
        with mock.patch.object(module.os, 'name', 'nt'):
            installed = module.installed_bytes('scripts/wiki.sh', source_script)
        self.assertEqual(installed, source_script.read_bytes().replace(b'\r\n', b'\n'))

    def test_update_holds_lock_when_replacing_installation(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        module = self.load_installer()
        original_rename = Path.rename
        observed = []
        def rename(path, destination):
            if path == self.dest:
                lock = self.dest / 'wiki/.local-mem.lock'
                observed.append(lock.read_text(encoding='utf-8'))
                blocked = subprocess.run([sys.executable, str(self.dest / 'scripts/content.py'),
                                          'create', '--path', '30_resources/new.md', '--input', str(self.source / 'SKILL.md')],
                                         capture_output=True, text=True)
                self.assertNotEqual(blocked.returncode, 0)
                self.assertIn('bloqueada', blocked.stderr)
            result = original_rename(path, destination)
            if path.name == 'local-mem' and path.parent.name.startswith('.local-mem-install-'):
                self.assertTrue((self.dest / 'wiki/.local-mem.lock').is_file())
                observed.append('lock publicado')
            return result
        with mock.patch.object(sys, 'argv', ['update.py', str(self.project), '--apply']), \
             mock.patch('builtins.input', return_value='s'), mock.patch.object(Path, 'rename', rename):
            module.main('update')
        self.assertTrue(observed)
        self.assertIn('operation: update-skill', observed[0])
        self.assertIn('lock publicado', observed)
        self.assertFalse((self.dest / 'wiki/.local-mem.lock').exists())

    def test_failed_publication_and_restore_preserve_backup(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        note = self.dest / 'wiki/30_resources/note.md'
        note.write_text('respaldo', encoding='utf-8')
        module = self.load_installer()
        original_rename = Path.rename
        def rename(path, destination):
            if path.name == 'local-mem' and path.parent.name.startswith('.local-mem-install-'):
                self.dest.mkdir()
                (self.dest / 'ocupado').write_text('otro proceso')
                raise OSError('publicación fallida')
            if path.name == 'previous':
                raise OSError('restauración fallida')
            return original_rename(path, destination)
        with mock.patch.object(sys, 'argv', ['update.py', str(self.project), '--apply']), \
             mock.patch('builtins.input', return_value='s'), mock.patch.object(Path, 'rename', rename):
            with self.assertRaises(OSError):
                module.main('update')
        backups = list(self.dest.parent.glob('.local-mem-install-*/previous'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / 'wiki/30_resources/note.md').read_text(encoding='utf-8'), 'respaldo')
        self.assertTrue((backups[0] / 'wiki/.local-mem.lock').exists())

    def test_new_wiki_accepts_pending_decision(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        document = self.root / 'pending.md'
        document.write_text('---\nid: pending\ntype: pending-decision\nstatus: pending\ncreated: 2026-11-17\nupdated: 2026-11-17\nsummary: Decisión por resolver\nauthor: human\nsources: []\n---\n\n# Pendiente\n', encoding='utf-8')
        result = subprocess.run([sys.executable, str(self.dest / 'scripts/content.py'), 'create',
                                 '--path', '00_inbox/decisions-pending/pending.md', '--input', str(document)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_git_checkout_with_crlf_can_update(self):
        subprocess.run(['git', 'init', '-q', str(self.project)], check=True)
        self.assertEqual(self.run_install('--apply').returncode, 0)
        subprocess.run(['git', '-C', str(self.project), 'add', '.agents'], check=True)
        subprocess.run(['git', '-C', str(self.project), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                        'commit', '-qm', 'installation'], check=True)
        checkout = self.root / 'checkout'
        subprocess.run(['git', '-c', 'core.autocrlf=true', 'clone', '-q', str(self.project), str(checkout)], check=True)
        converted = checkout / '.agents/skills/local-mem/SKILL.md'
        self.assertIn(b'\r\n', converted.read_bytes())
        installed_shell = checkout / '.agents/skills/local-mem/scripts/wiki.sh'
        self.assertIn(b'\r\n', installed_shell.read_bytes())
        result = subprocess.run([sys.executable, str(self.source / 'scripts/update.py'), str(checkout), '--apply'],
                                input='s\n', text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b'\r\n', installed_shell.read_bytes())
        if sys.platform != 'win32':
            self.assertTrue(installed_shell.stat().st_mode & 0o111)
        if shutil.which('sh'):
            check = subprocess.run(['sh', str(installed_shell), 'check'], text=True, capture_output=True)
        elif shutil.which('pwsh'):
            check = subprocess.run(['pwsh', '-NoProfile', '-File', str(checkout / '.agents/skills/local-mem/scripts/wiki.ps1'), 'check'], text=True, capture_output=True)
        else:
            check = None
        if check is not None:
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn('wiki.state: valid', check.stdout)

    def test_legacy_manifest_tolerates_eol_conversion_but_not_content_edits(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        manifest_path = self.dest / '.local-mem-install.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        manifest['format'] = 1
        manifest['files'] = {name: hashlib.sha256((self.dest / name).read_bytes()).hexdigest()
                             for name in manifest['files']}
        manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
        portable = self.dest / 'SKILL.md'
        original = portable.read_bytes().replace(b'\r\n', b'\n')
        portable.write_bytes(original.replace(b'\n', b'\r\n'))
        self.assertEqual(self.run_update().returncode, 0)
        portable.write_bytes(original + b'changed\n')
        self.assertNotEqual(self.run_update('--apply').returncode, 0)
        portable.write_bytes(original.replace(b'\n', b'\r\n'))
        self.assertEqual(self.run_update('--apply').returncode, 0)
        self.assertEqual(json.loads(manifest_path.read_text(encoding='utf-8'))['format'], 3)

    def test_git_ignores_lock_but_versions_wiki(self):
        subprocess.run(['git', 'init', '-q', str(self.project)], check=True)
        self.assertEqual(self.run_install('--apply').returncode, 0)
        lock = self.dest / 'wiki/.local-mem.lock'
        lock.write_text('en uso', encoding='utf-8')
        result = subprocess.run(['git', '-C', str(self.project), 'check-ignore', str(lock)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        subprocess.run(['git', '-C', str(self.project), 'add', '.agents'], check=True)
        tracked = subprocess.check_output(['git', '-C', str(self.project), 'ls-files'], text=True)
        self.assertIn('.agents/skills/local-mem/wiki/.gitignore', tracked)
        self.assertNotIn('.agents/skills/local-mem/wiki/.local-mem.lock', tracked)

    def test_existing_gitignore_is_reported_without_overwrite(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        ignore = self.dest / 'wiki/.gitignore'
        ignore.write_text('/otro\n', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('debe excluir /.local-mem.lock', result.stdout)
        self.assertEqual(ignore.read_text(encoding='utf-8'), '/otro\n')


if __name__ == '__main__':
    unittest.main()
