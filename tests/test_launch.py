import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

from profile import reconcile


MANAGED = """
banner-design brand context7 design design-system frontend-design graphify llm-council markitdown
playwright-cli ponytail ponytail-audit ponytail-debt ponytail-gain ponytail-help ponytail-review
ponytail-task-to-pr slides ui-styling ui-ux-pro-max

architect arena benchmark-checklist blast-radius bro correct create-formal-verification-skill
figure-it-out how in-your-own-words interrogate ketchup ketchup-video
maintain-formal-verification-skill no-comments no-prose poteto-mode principle-attack-the-premise
principle-boundary-discipline principle-build-the-lever principle-encode-lessons-in-structure
principle-exhaust-the-design-space principle-experience-first principle-explain-the-number
principle-fix-root-causes principle-foundational-thinking principle-guard-the-context-window
principle-laziness-protocol principle-make-operations-idempotent
principle-migrate-callers-then-delete-legacy-apis principle-minimize-reader-load
principle-model-the-domain principle-never-block-on-the-human principle-outcome-oriented-execution
principle-prove-it-works principle-redesign-from-first-principles
principle-separate-before-serializing-shared-state principle-sequence-verifiable-units
principle-subtract-before-you-add principle-test-behavior-not-implementation
principle-type-system-discipline reframe sharpen statechart tdd teach technical-writing
typescript-best-practices unslop why

ai-behavior-trees-utility-ai audio-design bevy-ecs camera-systems card-game create-game-assets
defold-core dialogue-systems ebitengine-game fps-shooter game-ai game-docs game-feel
game-from-ontology game-jam game-ui-ux godot-2d-movement godot-3d-essentials godot-animation
godot-audio godot-csharp godot-export godot-gdscript godot-gdscript-headless-testing
godot-multiplayer godot-nodes-scenes godot-physics godot-resources godot-shaders
godot-signals-groups godot-tilemap godot-ui-control input-systems itch-publish level-design
love2d-core ontology performance-optimization phaser-arcade-physics phaser-core physics-tuning
pixijs-rendering platformer procedural-gen prototype-fast puzzle pygame-core roblox-characters
roblox-datastores roblox-luau roblox-networking roblox-physics roblox-simulator-economy
roblox-studio-workflow roblox-ui roguelike router rpg save-systems shader-programming
steam-publish survival-crafting threejs-gltf-loading threejs-materials-lighting
threejs-scene-setup tower-defense unity-animation unity-build-pipeline unity-build-size
unity-csharp-scripting unity-input-system unity-navmesh unity-physics unity-scriptableobjects
unity-tilemap-2d unreal-behavior-trees unreal-blueprints unreal-cpp-gameplay
unreal-enhanced-input unreal-niagara unreal-packaging visual-novel
""".split()


class LaunchTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.home = tmp / 'home'
        self.project = tmp / 'project'
        self.project.mkdir()
        self.home.mkdir()
        self.root = self.home / '.agents-pame-dev'
        self.env = {'HOME': str(self.home), 'PATH': os.environ['PATH'], 'TMPDIR': str(tmp),
                    **{f'XDG_{key}_HOME': str(tmp / key) for key in ('CONFIG', 'DATA', 'CACHE', 'STATE')}}

    @unittest.skipUnless('PI_STUB' in os.environ, 'run nix flake check')
    def test_launcher(self):
        launcher = os.environ['PI_STUB']
        env = dict(self.env, PI_CODING_AGENT_DIR='unused', PI_CODING_AGENT_SESSION_DIR='unused')

        def run(*args, check=True, timeout=180):
            return subprocess.run([launcher, *args], env=env, cwd=self.project, check=check,
                                  text=True, capture_output=True, timeout=timeout)

        for flag in ('--agent-dir', '--agent-dir=unused'):
            self.assertEqual(run(flag, check=False).returncode, 2)
            self.assertEqual(list(self.home.iterdir()), [])
        (self.project / 'sibling.py').write_text('value = 42')
        args = ['two words', '--', '--agent-dir']
        self.assertEqual(json.loads(run(*args, timeout=600).stdout), [str(self.root), str(self.project), args])
        self.assertFalse((self.project / '__pycache__').exists())
        subprocess.run(['node', '--input-type=module', '-e',
                        'import { testBootstrap } from "./tests/probe.ts"; await testBootstrap()'],
                       env=dict(self.env, PI_CODING_AGENT_DIR=str(self.root)), timeout=30, check=True)
        sentinels = ['auth.json', 'sessions/sentinel', 'projects-memory/demo/sentinel']
        for name in sentinels:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('{}')
        state = self.root / '.managed.json'
        links = {p: p.lstat().st_ino for p in (self.root / 'skills').iterdir()}
        self.assertEqual(sorted(p.name for p in links), json.loads(state.read_text())['skills'])
        self.assertCountEqual([p.name for p in links], MANAGED)
        game = (self.root / 'rules/40-game.md').read_text().strip()
        self.assertIn('ontology/domain.md', game)
        self.assertTrue((self.root / 'AGENTS.md').read_text().rstrip().endswith(game))
        self.assertFalse((self.root / 'extensions/superpowers.ts').exists())
        self.assertFalse(os.path.lexists(self.home / '.cursor'))
        poteto = self.root / 'skills/poteto-mode'
        for path in ('worker.md', 'playbooks/feature.md', 'playbooks/eval.md', '../architect/SKILL.md',
                     '../principle-prove-it-works/SKILL.md'):
            self.assertTrue((poteto / path).is_file(), path)
        settings = json.loads((self.root / 'settings.json').read_text())
        self.assertEqual(settings['defaultProjectTrust'], 'ask')
        self.assertEqual(settings['defaultThinkingLevel'], 'xhigh')
        self.assertIs(settings['enableSkillCommands'], True)
        self.assertEqual(settings['theme'], 'dark')
        self.assertEqual(settings['extensions'], ['-builtin:mcp'])
        self.assertEqual(len(settings['packages']), 5)
        for package in settings['packages']:
            self.assertRegex(package, r'^npm:pi-[a-z-]+@[0-9]+\.[0-9]+\.[0-9]+$')
        run('--version')
        for path, inode in links.items():
            self.assertEqual(path.lstat().st_ino, inode)
        for name in sentinels:
            self.assertEqual((self.root / name).read_text(), '{}')
        (self.root / 'rules/10-git.md').write_text('personal')
        failure = run(check=False)
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn('10-git.md', failure.stderr)
        self.assertEqual(failure.stdout, '')

    def test_render_and_recover(self):
        self.enterContext(patch.dict(os.environ, self.env, clear=True))
        self.root.mkdir()
        settings = self.root / 'settings.json'
        user = {'lastChangelogVersion': '1.2.3', 'unknown': {'a': 1},
                'extensions': ['local.ts', '-old.ts'],
                'packages': [{'source': 'npm:user@1', 'skills': []}, 'npm: other ']}
        settings.write_text(json.dumps(dict(user, packages=user['packages'] + ['npm: \ufeffmanaged@1 '])))
        files = {}
        for name in ('AGENTS.md', 'rules/b.md', 'rules/a.md', 'prompts/example.md'):
            path = self.project / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(name + '\n\n')
            files[name] = str(path)
        m = dict(profile='pame-dev', sources={}, origins={}, files=files,
                 settings={'enableSkillCommands': True, 'packages': ['npm:managed@1'],
                           'extensions': ['-builtin:mcp']})
        reconcile(m)
        agents = self.root / 'AGENTS.md'
        self.assertEqual(agents.read_text(), 'AGENTS.md\n\nrules/a.md\n\nrules/b.md\n')
        state = self.root / '.managed.json'
        before = state.read_bytes()
        prior = json.loads(settings.read_text())
        expected = dict(user, enableSkillCommands=True, extensions=user['extensions'] + ['-builtin:mcp'])
        self.assertEqual(prior, dict(expected, packages=user['packages'] + ['npm:managed@1']))
        del files['prompts/example.md']
        prompt = self.root / 'prompts/example.md'
        prompt.write_text('mine')
        Path(files['rules/a.md']).write_text('changed')
        m['settings']['packages'] = ['npm:managed@2']
        with patch('profile.sm') as cli, self.assertRaisesRegex(RuntimeError, str(prompt)):
            reconcile(m)
        cli.assert_not_called()
        self.assertEqual(prompt.read_text(), 'mine')
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(json.loads(settings.read_text()), prior)
        prompt.write_text('prompts/example.md\n\n')
        # Simulate interruption just before ownership is committed.
        replace = os.replace

        def interrupt(src, dst):
            if dst == state:
                raise RuntimeError('interrupted')
            replace(src, dst)

        with patch('os.replace', interrupt), self.assertRaisesRegex(RuntimeError, 'interrupted'):
            reconcile(m)
        self.assertEqual(state.read_bytes(), before)
        reconcile(m)
        self.assertFalse(prompt.exists())
        self.assertEqual(agents.read_text(), 'AGENTS.md\n\nchanged\n\nrules/b.md\n')
        self.assertEqual(json.loads(settings.read_text()), dict(expected, packages=user['packages'] + ['npm:managed@2']))
        stamps = [p.stat().st_mtime_ns for p in (state, agents, settings)]
        reconcile(m)
        self.assertEqual(stamps, [p.stat().st_mtime_ns for p in (state, agents, settings)])

    def test_stale_settings_lock(self):
        self.enterContext(patch.dict(os.environ, self.env, clear=True))
        self.root.mkdir()
        settings = self.root / 'settings.json'
        settings.write_text('{"sentinel":"mine"}')
        m = dict(profile='pame-dev', sources={}, origins={}, files={}, settings={'theme': 'dark'})
        lock = self.root / 'settings.json.lock'
        lock.mkdir()
        with patch('profile.sm') as cli:
            with self.assertRaisesRegex(RuntimeError, str(lock)):
                reconcile(m)
            sentinel = lock / 'keep'
            sentinel.write_text('mine')
            os.utime(lock, (1, 1))
            with self.assertRaisesRegex(RuntimeError, str(lock)):
                reconcile(m)
            self.assertEqual(sentinel.read_text(), 'mine')
            self.assertEqual(settings.read_text(), '{"sentinel":"mine"}')
            cli.assert_not_called()
        sentinel.unlink()
        # A kill can leave an empty lock either before or after replacing settings.
        for _ in range(2):
            lock.mkdir(exist_ok=True)
            os.utime(lock, (1, 1))
            reconcile(m)
            self.assertFalse(lock.exists())
            self.assertEqual(json.loads(settings.read_text()), {'sentinel': 'mine', 'theme': 'dark'})

    def test_conflicts_before_provisioning(self):
        self.enterContext(patch.dict(os.environ, self.env, clear=True))
        self.root.mkdir()
        files = {'AGENTS.md': __file__, 'rules/a.md': __file__}
        m = dict(profile='pame-dev', sources={}, origins={}, files=files,
                 settings={'theme': 'dark', 'enableSkillCommands': True, 'extensions': ['-builtin:mcp'],
                           'packages': ['npm:pi-hermes-memory@0.13.0']})
        with patch('profile.sm', side_effect=AssertionError('unexpected CLI call')) as cli:
            for name in ('AGENTS.md', 'rules', 'settings.json', 'settings.json.lock', '.managed.json', 'npm'):
                path = self.root / name
                path.symlink_to(self.project)
                with self.assertRaisesRegex(RuntimeError, str(path)):
                    reconcile(m)
                path.unlink()
            for name, value in [('AGENTS.md', 'mine'), ('settings.json', '{'),
                                ('settings.json', '{"packages":["npm:pi-hermes-memory@0.12.0"]}'),
                                ('settings.json', '{"packages":["npm: pi-hermes-memory@0.12.0"]}'),
                                ('settings.json', '{"packages":[{"source":"npm: \\tpi-hermes-memory "}]}'),
                                ('settings.json', '{"enableSkillCommands":1}'),
                                ('settings.json', '{"nested":[NaN]}'),
                                ('settings.json', '{"other":Infinity}'),
                                ('settings.json', '{"other":-Infinity}'),
                                ('settings.json', '{"other":1e999}'),
                                ('settings.json', '{"theme":"mine"}'),
                                ('settings.json', '{"other":1,"other":2}'),
                                ('settings.json', '{"extensions":["+builtin:mcp"]}'),
                                ('.managed.json', '{"files":{"../auth.json":"bad"}}')]:
                path = self.root / name
                path.write_text(value)
                with self.subTest(value=value), self.assertRaises(RuntimeError):
                    reconcile(m)
                self.assertEqual(path.read_text(), value)
                path.unlink()
            cli.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(list(self.project.iterdir()), [])

    def rpc(self, offline):
        probe = self.home.parent / 'probe.json'
        probe.unlink(missing_ok=True)
        cmd = ['unshare', '-Urn', 'sh', '-ec', 'ip link set lo up; exec "$@"', 'sh',
               os.environ['PI_LAUNCHER'], '--mode', 'rpc', '--no-session',
               '-e', str(Path(__file__).with_name('probe.ts').resolve()), '--model', 'fixture/probe']
        if offline:
            cmd.append('--offline')
        env = dict(self.env, PROBE_PATH=str(probe), npm_config_offline='true', npm_config_ignore_scripts='true')
        with tempfile.TemporaryFile('w+') as errors, subprocess.Popen(
                cmd, cwd=self.project, env=env, text=True, start_new_session=True,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors) as proc:
            timer = threading.Timer(360 if offline else 600, os.killpg, args=(proc.pid, signal.SIGKILL))
            timer.start()

            def request(kind, **kwargs):
                proc.stdin.write(json.dumps(dict(id='probe', type=kind, **kwargs)) + '\n')
                proc.stdin.flush()
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get('id') == 'probe':
                        self.assertTrue(reply['success'], reply)
                        return reply.get('data')
                self.fail(f'No reply to {kind}')

            try:
                commands = request('get_commands')['commands']
                names = [c['name'] for c in commands]
                required = {'skill:poteto-mode', 'skill:game-from-ontology', 'skill:router', 'skill:ontology'}
                self.assertNotIn('skill:using-superpowers', names)
                self.assertFalse(required.difference(names))
                request('prompt', message='/skill:poteto-mode check two words')
                for line in proc.stdout:
                    if json.loads(line).get('type') == 'agent_settled':
                        break
            finally:
                proc.stdin.close()
                proc.stdout.read()
                proc.wait()
                timer.cancel()
                errors.seek(0)
                diagnostics = errors.read()
                if diagnostics:
                    print(diagnostics)
            self.assertEqual(proc.returncode, 0, diagnostics)
            self.assertNotRegex(diagnostics.lower(), r'duplicate skill|collision|skill .*conflict|'
                                r'failed to (load extension|install)|was not loaded')
        for name in ('graphify', 'simplify', 'revise-agents-md', 'memory-insights', 'ponytail',
                     'mcp', 'history-status', 'ultracompact'):
            self.assertEqual(names.count(name), 1, names)
        skills = [c['name'][6:] for c in commands if c['source'] == 'skill']
        self.assertCountEqual(skills, MANAGED + ['council-mode', 'pi-subagents', 'ultra-compact'])
        raw = probe.read_text()
        self.assertNotIn('superpowers:using-superpowers bootstrap for pi', raw)
        data = json.loads(raw)
        skill = self.root / 'skills/poteto-mode/SKILL.md'
        body = skill.read_text().split('---\n', 2)[2].strip()
        expected = (f'<skill name="poteto-mode" location="{skill}">\n'
                    f'References are relative to {skill.parent}.\n\n{body}\n</skill>\n\ncheck two words')
        users = [m['content'] for m in data['messages'] if m['role'] == 'user']
        self.assertEqual(users, [[{'type': 'text', 'text': expected}]])
        print('offline:', offline, 'skills:', len(skills), 'tools:', data['tools'])
        for name in ('memory_search', 'read', 'write', 'edit', 'bash', 'subagent', 'mcp'):
            self.assertEqual(data['tools'].count(name), 1)
        parts = [Path('AGENTS.md'), *sorted(Path('rules').glob('*.md'))]
        compiled = '\n\n'.join(path.read_text().rstrip() for path in parts)
        self.assertEqual(data['prompt'].count(compiled), 1)
        for name in ('.agent', '.agents', '.pi', '.claude', '.cursor', '.pi-pame-dev',
                     '.agents-power-dev', '.agents-game-dev', '.agents-p-dev'):
            self.assertFalse(os.path.lexists(self.home / name), name)

    @unittest.skipUnless('PI_LAUNCHER' in os.environ, 'set PI_LAUNCHER and PI_MANIFEST for native Linux RPC')
    def test_native(self):
        manifest = json.loads(Path(os.environ['PI_MANIFEST']).read_text())
        self.assertEqual(manifest['profile'], 'pame-dev')
        self.assertCountEqual(manifest['origins'], MANAGED)
        for name, origin in manifest['origins'].items():
            for requirement in origin.get('requires', []):
                if requirement.startswith('skill:'):
                    self.assertIn(requirement[6:], MANAGED, name)
        pins = manifest['settings']['packages']
        # Only npm has network. Prime a disposable cache without executing package scripts.
        cache = self.home.parent / 'npm-cache'
        self.env['npm_config_cache'] = str(cache)
        subprocess.run(['npm', 'install', '--prefix', self.home.parent / 'seed', '--legacy-peer-deps',
                        '--no-audit', '--no-fund', '--ignore-scripts', *(s.removeprefix('npm:') for s in pins)],
                       cwd=self.project, env=self.env, check=True, timeout=180)
        self.rpc(False)
        modules = self.root / 'npm/node_modules'
        for pin in pins:
            name, version = pin[4:].rsplit('@', 1)
            self.assertEqual(json.loads((modules / name / 'package.json').read_text())['version'], version)
        for agent, role in [('worker', 'writer'), ('reviewer', 'read-only')]:
            definition = (modules / 'pi-subagents/agents' / f'{agent}.md').read_text()
            self.assertIn(f'name: {agent}\n', definition)
            self.assertIn(f'acceptanceRole: {role}\n', definition)
            self.assertNotIn('\nmodel:', definition)
        sentinel = self.root / 'pi-hermes-memory/sentinel'
        sentinel.write_text('mine')
        links = {p: p.lstat().st_ino for p in (self.root / 'skills').iterdir()}
        self.rpc(True)
        self.assertEqual(sentinel.read_text(), 'mine')
        for path, inode in links.items():
            self.assertEqual(path.lstat().st_ino, inode)
