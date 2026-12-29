import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from studio.catalog import ROOT, STYLES, build, css, dev_root, digest, dump, get, publish
from studio.projects import META, changes, current, listing


class StudioTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dev = Path(temp.name)
        self.root = self.dev / "irom-dev-template"
        shutil.copytree(ROOT / "templates", self.root / "templates")
        shutil.copytree(ROOT / "design", self.root / "design")
        self.orgs = current()
        publish(self.orgs, self.root)
        self.org = get(self.orgs, "personal")
        self.project = self.dev / "app"
        self.project.mkdir()
        self.style = self.project / STYLES["web"]
        self.style.parent.mkdir(parents=True)
        navy = get(self.org["themes"], "navy")
        self.style.write_text(css(navy))
        self.manifest = self.project / META
        self.manifest.write_text(dump(dict(org="personal", theme="navy", adapter="web", snapshot=navy,
                                           style_hash=digest(css(navy)))))

    def apply(self, action, **kwargs):
        cmd = dict(path="app", action=action, **kwargs)
        preview = changes(self.root, cmd)
        changes(self.root, {**cmd, "apply": True, "revision": preview["revision"]})
        return preview

    def test_palette_and_undo(self):
        before = self.style.read_text()
        self.assertIn("#2f5d50", self.apply("theme", theme="forest")["diff"])
        self.assertEqual(listing(self.root)[0]["theme"], "forest")
        self.apply("undo")
        self.assertEqual(before, self.style.read_text())

    def test_organization_scope_and_conflicts(self):
        with self.assertRaises(ValueError):
            self.apply("theme", theme="kmc")
        with self.assertRaises(ValueError):
            changes(self.root, dict(action="theme", path="app", theme="ink", apply=True, revision="old"))
        self.style.write_text("manual")
        with self.assertRaises(ValueError):
            self.apply("theme", theme="ink")
        self.assertEqual(self.style.read_text(), "manual")

    def test_cannot_escape_or_edit_unknown_directories(self):
        (self.dev / "link").symlink_to(self.project)
        self.assertEqual(len(listing(self.root)), 1)
        self.style.unlink()
        self.style.symlink_to(self.root / "catalog.json")
        with self.assertRaises(ValueError):
            self.apply("theme", theme="ink")
        with self.assertRaises(ValueError):
            changes(self.root, {"path": "../app", "action": "undo"})

    def test_updates_do_not_replace_local_work(self):
        spec = json.loads(build(self.orgs))["organizations"][0]["templates"][0]
        self.manifest.write_text(dump({"org": "personal", "theme": "navy", "template": spec["id"],
                                       "version": "old", "base": spec["base"], "hashes": {}}))
        self.apply("update")
        readme = self.project / "README.md"
        self.assertEqual(readme.read_text(), spec["files"]["README.md"])
        readme.write_text("local work")
        (self.root / "templates/common/docs/TASK.md.tmpl").write_text("task v2")
        publish(self.orgs, self.root)
        self.apply("update")
        self.assertEqual(readme.read_text(), "local work")
        self.assertEqual((self.project / "docs/TASK.md").read_text(), "task v2")
        (self.root / "templates/web/README.md.tmpl").write_text("upstream")
        publish(self.orgs, self.root)
        with self.assertRaises(ValueError):
            self.apply("update")
        self.assertEqual(readme.read_text(), "local work")

    def test_invalid_color_and_duplicate_ids(self):
        self.org["themes"][0]["dark"]["bg"] = "red;"
        with self.assertRaises(ValueError):
            build(self.orgs)
        with self.assertRaises(ValueError):
            build([self.orgs[1], self.orgs[1]])

    def test_published_catalog(self):
        self.assertEqual((ROOT / "irom-catalog.json").read_text(), build(current()))
        for org in self.orgs:
            for theme in org["themes"]:
                for adapter in STYLES:
                    self.assertIn(theme["light"]["accent"], css(theme, adapter))

    def test_sync_ui_from_core_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            dev = Path(tmp)
            core = dev / "core"
            products = dev / "products"
            core.mkdir()
            products.mkdir()
            (core / ".omni-group").write_text("")
            (products / ".omni-group").write_text("")
            bp = core / "dev-blueprints"
            shutil.copytree(ROOT / "studio", bp / "studio")
            shutil.copytree(ROOT / "design", bp / "design")
            shutil.copytree(ROOT / "scripts", bp / "scripts")
            self.assertEqual(dev_root(bp), dev)

            app = products / "sample-app"
            (app / "web/src").mkdir(parents=True)
            navy = get(self.org["themes"], "navy")
            (app / STYLES["web"]).write_text(css(navy))
            (app / META).write_text(dump(dict(org="personal", theme="navy", adapter="web",
                                              snapshot=navy, style_hash=digest(css(navy)))))
            env = {k: v for k, v in os.environ.items() if k != "IROM_DEV_DIR"}
            res = subprocess.run([sys.executable, str(bp / "scripts/sync-ui"), "--apply"],
                                 capture_output=True, text=True, env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("products/sample-app/web/src/irom-ui.css", res.stdout)
            self.assertIn("products/sample-app/docs/IROM.md", res.stdout)
            self.assertTrue((app / "docs/IROM.md").is_file())

    def test_sync_assets_and_state_listing(self):
        from studio.__main__ import assets

        bundle = assets(ROOT)
        self.assertGreaterEqual(len(bundle["skills"]), 5)
        self.assertGreaterEqual(len(bundle["prompts"]), 4)
        self.assertGreaterEqual(len(bundle["typst"]), 3)

        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            # Pre-existing real directory must never be overwritten
            existing = home / ".claude/skills/ui-design"
            existing.mkdir(parents=True)
            (existing / "custom.txt").write_text("keep")

            dry = subprocess.run([sys.executable, str(ROOT / "scripts/sync-assets"), "--home", str(home)],
                                 capture_output=True, text=True)
            self.assertEqual(dry.returncode, 1)
            self.assertIn("skip (non-symlink exists)", dry.stderr)

            apply = subprocess.run([sys.executable, str(ROOT / "scripts/sync-assets"), "--apply", "--home", str(home)],
                                   capture_output=True, text=True)
            self.assertEqual(apply.returncode, 0, apply.stderr)
            self.assertTrue((home / ".codex/skills/ui-design").is_symlink())
            self.assertEqual((existing / "custom.txt").read_text(), "keep")

            # Idempotent re-run exits 0 with no pending actions
            again = subprocess.run([sys.executable, str(ROOT / "scripts/sync-assets"), "--home", str(home)],
                                   capture_output=True, text=True)
            self.assertEqual(again.returncode, 0, again.stderr)
