from __future__ import annotations

import difflib
import json
from pathlib import Path

from .catalog import ROOT, STYLES, css, dev_root, digest, dump, get, require, save, validate

META = ".irom.json"


def directories(dev, depth=0):
    for folder in sorted(dev.iterdir()):
        if folder.name.startswith(".") or "prizm" in folder.name.lower() or folder.is_symlink() or not folder.is_dir():
            continue
        if (folder / META).is_file() and not (folder / META).is_symlink():
            yield folder
        elif depth < 4 and (folder / ".omni-group").is_file():
            yield from directories(folder, depth + 1)


def safe_file(folder, rel):
    path = folder / rel
    require(path.resolve() == path.absolute() and path.is_relative_to(folder) and ".." not in Path(rel).parts,
            "プロジェクト外のパス・リンクは使えません")
    return path


def read(path):
    require(path.stat().st_size <= 1_000_000, "ファイルが大きすぎます")
    return path.read_text()


def metadata(folder):
    return json.loads(read(safe_file(folder, META)))


def current(root=ROOT):
    return validate(json.loads((root / "catalog.json").read_text()))


def listing(root=ROOT):
    dev = dev_root(root)
    result = []
    for folder in directories(dev):
        try:
            m = metadata(folder)
            adapter = m.get("adapter")
            version = m.get("version")
            result.append({"path": folder.relative_to(dev).as_posix(), "org": m["org"],
                           "theme": m["theme"], "template": m.get("template"), "version": version,
                           "adapter": adapter, "undo": bool(m.get("previous"))})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return result


def changes(root, request):
    dev = dev_root(root)
    folder = next((p for p in directories(dev) if p.relative_to(dev).as_posix() == request["path"]), None)
    require(folder, "未登録のプロジェクトです")
    m = metadata(folder)
    old = dump(m)
    org = get(current(root), m["org"])
    files = {}
    conflicts = []
    action = request["action"]
    if action == "update":
        catalog = json.loads((root / "irom-catalog.json").read_text())
        spec = get(get(catalog["organizations"], m["org"])["templates"], m["template"])
        require(spec["base"] == m["base"], "種類の異なるテンプレートには更新できません")
        for rel, text in spec["files"].items():
            path = safe_file(folder, rel)
            before = read(path) if path.is_file() else None
            expected = m["hashes"].get(rel)
            if expected == digest(text):
                # The upstream file has not changed. Preserve even a local deletion.
                continue
            if before == text:
                m["hashes"][rel] = digest(text)
            elif (digest(before) if before is not None else None) != expected:
                conflicts.append(rel)
            else:
                files[rel] = text
                m["hashes"][rel] = digest(text)
        if not conflicts:
            m["version"] = spec["version"]
    else:
        require(action in ("theme", "undo") and m["adapter"] in STYLES)
        rel = STYLES[m["adapter"]]
        existing = read(safe_file(folder, rel))
        require(digest(existing) == m["style_hash"], "テーマCSSに手編集があります。退避してから元に戻してください")
        if action == "undo":
            theme = m["previous"]
            validate([{**org, "themes": [theme], "templates": []}])
        else:
            theme = get(org["themes"], request["theme"])
        files[rel] = css(theme, m["adapter"])
        if m["snapshot"] != theme:
            m["previous"] = m["snapshot"]
        m["snapshot"] = theme
        m["theme"] = theme["id"]
        m["style_hash"] = digest(files[rel])
    edits = {}
    lines = []
    for rel, after in files.items():
        path = safe_file(folder, rel)
        before = read(path) if path.is_file() else None
        if before != after:
            edits[path] = (before, after)
            lines.extend(difflib.unified_diff((before or "").splitlines(True), after.splitlines(True), rel, rel))
    rev = digest(old + dump(m) + "".join(lines))
    changed = bool(edits) or old != dump(m)
    if request.get("apply"):
        require(request.get("revision") == rev, "差分が変わりました。もう一度ご確認ください")
        require(not conflicts, "独自変更があります。更新を中止しました")
        done = []
        try:
            for path, (before, after) in edits.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                save(path, after)
                done.append(path)
                if path.name == "check":
                    path.chmod(0o755)
            save(folder / META, dump(m))
        except OSError:
            for path in reversed(done):
                before = edits[path][0]
                if before is None:
                    path.unlink()
                else:
                    save(path, before)
            raise
    return {"changed": changed, "revision": rev, "diff": "".join(lines), "conflicts": conflicts, "files": len(edits)}
