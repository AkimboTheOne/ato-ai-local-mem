from pathlib import Path
import hashlib
import json
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


class ProjectScopeTests(unittest.TestCase):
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
            shutil.copytree(ROOT / name, self.source / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        self.dest = self.project / '.agents/skills/local-mem'
        self.project_metadata = self.project / '.local-mem'
        self.project_wiki = self.project_metadata / 'wiki'

    def run_install(self, *args, project=None, reply='s\n'):
        project = project or self.project
        return subprocess.run([sys.executable, str(self.source / 'scripts/install.py'),
                               str(project), *args], input=reply, text=True,
                              capture_output=True)

    def run_update(self, *args, project=None, reply='s\n'):
        project = project or self.project
        return subprocess.run([sys.executable, str(self.source / 'scripts/update.py'),
                               str(project), *args], input=reply, text=True,
                              capture_output=True)

    def test_project_install_routes_all_runtime_interfaces(self):
        result = self.run_install('--memory-scope', 'project', '--skills-dir',
                                  str(self.root / 'external-skills'), '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        external_skill = self.root / 'external-skills/local-mem'
        manifest = json.loads((external_skill / '.local-mem-install.json').read_text())
        self.assertEqual(manifest['memory_scope'], 'project')
        self.assertFalse((external_skill / 'wiki').exists())
        self.assertTrue((self.project_wiki / 'AGENTS.md').is_file())
        project_manifest = json.loads((self.project_metadata / 'project-manifest.json').read_text())
        self.assertEqual(project_manifest['scope'], 'project')
        self.assertEqual(set(project_manifest['model_files']),
                         set((self.source / 'wiki-model-files.txt').read_text().splitlines()))

        command = [sys.executable, str(external_skill / 'scripts/content.py'), 'template',
                   '--type', 'area', '--project-root', str(self.project)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('type: area', result.stdout)
        search = subprocess.run([sys.executable, str(external_skill / 'scripts/search.py'),
                                 'memoria', '--project-root', str(self.project)],
                                capture_output=True, text=True)
        self.assertEqual(search.returncode, 0, search.stderr)
        self.assertIn('"results"', search.stdout)
        check = subprocess.run(['sh', str(external_skill / 'scripts/wiki.sh'), 'check',
                                '--project-root', str(self.project)],
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn('wiki.state: valid', check.stdout)
        if shutil.which('pwsh'):
            check = subprocess.run(['pwsh', '-NoProfile', '-File',
                                    str(external_skill / 'scripts/wiki.ps1'),
                                    '-Command', 'check', '-ProjectRoot', str(self.project)],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn('wiki.state: valid', check.stdout)

        missing_root = subprocess.run([sys.executable,
                                       str(external_skill / 'scripts/search.py'), 'memoria'],
                                      capture_output=True, text=True)
        self.assertNotEqual(missing_root.returncode, 0)
        wrong_scope = subprocess.run([sys.executable,
                                      str(external_skill / 'scripts/search.py'), 'memoria',
                                      '--project-root', str(self.project / '..')],
                                     capture_output=True, text=True)
        self.assertNotEqual(wrong_scope.returncode, 0)

    def test_project_update_preserves_unmanaged_and_rejects_changed_model(self):
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply').returncode, 0)
        unmanaged = self.project_wiki / '30_resources/note.md'
        unmanaged.write_text('# Keep me\n', encoding='utf-8')
        managed = self.project_wiki / '_templates/area.md'
        managed.write_text(managed.read_text(encoding='utf-8') + '\n# Local edit\n', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('archivo de modelo de proyecto modificado', result.stderr)
        self.assertEqual(unmanaged.read_text(encoding='utf-8'), '# Keep me\n')
        self.assertIn('# Local edit', managed.read_text(encoding='utf-8'))

    def test_project_update_adds_model_files_and_preserves_unmanaged(self):
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply').returncode, 0)
        unmanaged = self.project_wiki / '30_resources/note.md'
        unmanaged.write_text('# Keep me\n', encoding='utf-8')
        template = self.source / 'wiki-model/_templates/area.md'
        template.write_text(template.read_text(encoding='utf-8') + '\n# New baseline\n', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Wiki project: actualizar modelo: _templates/area.md', result.stdout)
        self.assertIn('# New baseline', (self.project_wiki / '_templates/area.md').read_text())
        self.assertEqual(unmanaged.read_text(encoding='utf-8'), '# Keep me\n')

    def test_project_update_retires_removed_model_files(self):
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply').returncode, 0)
        retired = '_templates/archive.md'
        inventory = self.source / 'wiki-model-files.txt'
        inventory.write_text('\n'.join(name for name in inventory.read_text().splitlines()
                                        if name != retired) + '\n', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'Wiki project: retirar modelo: {retired}', result.stdout)
        self.assertFalse((self.project_wiki / retired).exists())
        manifest = json.loads((self.project_metadata / 'project-manifest.json').read_text())
        self.assertNotIn(retired, manifest['model_files'])

    def test_skill_to_project_migration_rollback_restores_both_locations(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        source_note = self.dest / 'wiki/30_resources/rollback.md'
        source_note.write_text('recoverable', encoding='utf-8')
        old_skill_manifest = (self.dest / '.local-mem-install.json').read_bytes()
        harness = r'''import importlib.util, pathlib, sys
module_path, project, destination = sys.argv[1:]
spec = importlib.util.spec_from_file_location('installer_under_test', module_path)
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
real_rename = pathlib.Path.rename
def fail_skill_publish(self, target):
    target = pathlib.Path(target)
    if self.name == 'local-mem' and self.parent.name.startswith('.local-mem-install-') and target == pathlib.Path(destination):
        raise OSError('injected publication failure')
    return real_rename(self, target)
pathlib.Path.rename = fail_skill_publish
sys.argv = [module_path, project, '--memory-scope', 'project', '--apply']
module.run('update')
'''
        result = subprocess.run([sys.executable, '-c', harness,
                                 str(self.source / 'scripts/install.py'), str(self.project), str(self.dest)],
                                input='s\n', text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('injected publication failure', result.stderr)
        self.assertEqual(source_note.read_text(encoding='utf-8'), 'recoverable')
        self.assertFalse(self.project_wiki.exists())
        self.assertFalse((self.project_metadata / 'project-manifest.json').exists())
        self.assertEqual((self.dest / '.local-mem-install.json').read_bytes(), old_skill_manifest)

    def test_migration_selects_native_windows_validator(self):
        spec = importlib.util.spec_from_file_location('installer_platform_test', ROOT / 'scripts/install.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with mock.patch.object(module.os, 'name', 'nt'), \
             mock.patch.object(module.shutil, 'which', side_effect=lambda name: 'pwsh.exe' if name == 'pwsh' else None), \
             mock.patch.object(module.subprocess, 'run') as run:
            run.return_value.returncode = 0
            module.validate_skill_wiki(self.dest)
        self.assertEqual(run.call_args.args[0], ['pwsh.exe', '-NoProfile', '-File',
                                                str(self.dest / 'scripts/wiki.ps1'), '-Command', 'check'])

    def test_guided_skill_to_project_migration_is_previewed_and_preserves_data(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        note = self.dest / 'wiki/30_resources/kept.md'
        note.write_text('# Kept\n', encoding='utf-8')
        preview = self.run_update('--memory-scope', 'project')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('sha256=', preview.stdout)
        self.assertFalse(self.project_wiki.exists())
        self.assertTrue(note.is_file())

        result = self.run_update('--memory-scope', 'project', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.project_wiki / '30_resources/kept.md').read_text(), '# Kept\n')
        self.assertFalse((self.dest / 'wiki').exists())
        manifest = json.loads((self.dest / '.local-mem-install.json').read_text())
        self.assertEqual(manifest['memory_scope'], 'project')
        self.assertTrue((self.project_metadata / 'project-manifest.json').is_file())

    def test_migration_preserves_custom_model_and_future_update_stops(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        relative = '_templates/area.md'
        installed_model = self.dest / 'wiki' / relative
        local_content = installed_model.read_text(encoding='utf-8') + '\n# Custom content\n'
        installed_model.write_text(local_content, encoding='utf-8')
        source_model = self.source / 'wiki-model' / relative

        preview = self.run_update('--memory-scope', 'project')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn(f'archivo de modelo que difiere del modelo actual: wiki/{relative}', preview.stdout)
        self.assertFalse(self.project_wiki.exists())

        migration = self.run_update('--memory-scope', 'project', '--apply')
        self.assertEqual(migration.returncode, 0, migration.stderr)
        migrated_model = self.project_wiki / relative
        self.assertEqual(migrated_model.read_text(encoding='utf-8'), local_content)
        manifest = json.loads((self.project_metadata / 'project-manifest.json').read_text())
        self.assertEqual(manifest['model_files'][relative],
                         hashlib.sha256(source_model.read_bytes()).hexdigest())

        followup = self.run_update()
        self.assertNotEqual(followup.returncode, 0)
        self.assertIn(f'archivo de modelo de proyecto modificado o ausente: wiki/{relative}', followup.stderr)
        self.assertEqual(migrated_model.read_text(encoding='utf-8'), local_content)

    def test_migration_refuses_existing_project_destination(self):
        self.assertEqual(self.run_install('--apply').returncode, 0)
        self.project_wiki.mkdir(parents=True)
        (self.project_wiki / 'existing.md').write_text('project data', encoding='utf-8')
        result = self.run_update('--memory-scope', 'project')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('destino project existente', result.stderr)
        self.assertTrue((self.dest / 'wiki').is_dir())
        self.assertEqual((self.project_wiki / 'existing.md').read_text(), 'project data')

    def test_two_project_installs_remain_isolated(self):
        first = self.project
        second = self.root / 'second-project'
        second.mkdir()
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply', project=first).returncode, 0)
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply', project=second).returncode, 0)
        (first / '.local-mem/wiki/30_resources/one.md').write_text('one')
        self.assertFalse((second / '.local-mem/wiki/30_resources/one.md').exists())

    def test_project_scope_rejects_symlink_project_root(self):
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply').returncode, 0)
        alias = self.root / 'project-alias'
        alias.symlink_to(self.project, target_is_directory=True)
        result = subprocess.run([sys.executable, str(self.dest / 'scripts/search.py'), 'x',
                                 '--project-root', str(alias)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('enlazada', result.stderr)

    def test_project_update_obeys_lock_and_migration_cancel_is_read_only(self):
        self.assertEqual(self.run_install('--memory-scope', 'project', '--apply').returncode, 0)
        lock = self.project_wiki / '.local-mem.lock'
        lock.write_text('operation: test\n', encoding='utf-8')
        result = self.run_update('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('bloqueada', result.stderr)
        self.assertEqual(lock.read_text(encoding='utf-8'), 'operation: test\n')

        other = self.root / 'other-project'
        other.mkdir()
        install = self.run_install('--apply', project=other)
        self.assertEqual(install.returncode, 0, install.stderr)
        source_wiki = other / '.agents/skills/local-mem/wiki'
        note = source_wiki / '30_resources/preserve.md'
        note.write_text('preserve', encoding='utf-8')
        canceled = self.run_update('--memory-scope', 'project', '--apply', project=other, reply='n\n')
        self.assertEqual(canceled.returncode, 0, canceled.stderr)
        self.assertTrue(note.is_file())
        self.assertFalse((other / '.local-mem/wiki').exists())


if __name__ == '__main__':
    unittest.main()
