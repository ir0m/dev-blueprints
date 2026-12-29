"""Register a project once, after connecting its CSS entry point."""
import argparse
from .catalog import ROOT, STYLES, css, dev_root, digest, dump, get, require, save
from .projects import META, current, safe_file


def register(folder, org, theme, adapter):
    dev = dev_root(ROOT)
    require(folder.resolve().is_relative_to(dev) and folder.is_dir() and not folder.is_symlink()
            and "prizm" not in folder.relative_to(dev).as_posix().lower(), "dev 配下の対象プロジェクトを指定してください")
    item = get(get(current(), org)["themes"], theme)
    style = safe_file(folder, STYLES[adapter])
    meta = safe_file(folder, META)
    require(not style.exists() and not meta.exists(), "登録済みです")
    generated = css(item, adapter)
    save(style, generated)
    save(meta, dump({"org": org, "theme": theme, "adapter": adapter,
                     "snapshot": item, "style_hash": digest(generated)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("adapter", choices=STYLES)
    parser.add_argument("--org", default="personal")
    parser.add_argument("--theme", default="navy")
    args = parser.parse_args()
    register(dev_root(ROOT) / args.project, args.org, args.theme, args.adapter)
