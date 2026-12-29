---
name: code-review
description: Practical security, performance, reliability, and maintainability code review for self-hosted personal and product apps.
---

# Practical Code Review Skill

Apply right-sized engineering checks without introducing unnecessary complexity or distributed-system bloat.

## Checklist

### Security
- Parameterized SQL queries only (zero string interpolation in SQL).
- Zero raw `innerHTML` with untrusted or user-editable strings; use DOM APIs (`textContent`) or strict escaping.
- Secrets and API keys stay server-side only; never leak tokens or `.env` in logs, diffs, or URLs.
- Passkey/proxy auth (`X-Irom-Token`) and secure cookie flags remain intact.
- Uploads validate MIME/magic bytes, size limits, and safe filenames (no path traversal).

### Performance & UX
- Search inputs debounced (200–300ms); long lists paginated or bounded.
- Images use `loading="lazy"` and avoid layout shifts.
- No N+1 DB queries inside loops.
- External/API fetch calls set explicit timeouts and handle failure with retry.

### Maintainability & Reliability
- Clear module boundaries (avoid monolithic 600+ line files mixing DB, HTML, and routes).
- Atomic file writes (temp file + rename) for JSON/state files.
- No dead code, unused features, or speculative abstractions.
- Existing tests and type/build checks pass in isolation without touching live data or services.
