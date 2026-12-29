---
name: typst-doc
description: Author clean Japanese academic reports, physics/math notes, and slides in Typst using dev-blueprints templates.
---

# Typst Document Authoring Skill

Use templates from `~/dev/core/dev-blueprints/typst/` (`report.typ`, `math-note.typ`, `slides.typ`) as starting points.

## Rules

- Set `lang: "ja"` and prefer Japanese sans/serif fallback fonts installed on Linux (`Noto Serif CJK JP`, `Noto Sans CJK JP`, `Harano Aji Mincho`).
- Keep consistent 4pt/8pt rhythm in margins, spacing, and callout blocks; use `#1d3f72` (irom navy) sparingly for accents and print-friendly grayscale for dense math proofs.
- Label important equations (`<eq:...>`) and reference them cleanly; verify units and boundary conditions in physics derivations.
- Compile with `typst compile` and inspect diagnostics until 0 errors/warnings remain.
