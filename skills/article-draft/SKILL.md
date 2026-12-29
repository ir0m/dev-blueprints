---
name: article-draft
description: Turn Management stock memos, dev logs, or Study insights into structured Markdown + KaTeX articles for Portfolio.
---

# Portfolio Article Draft Skill

Convert raw notes or work logs into clear, honest Japanese technical or study articles for `irom-portfolio`.

## Structure

1. **Title**: Specific and factual (avoid clickbait).
2. **Summary (1–2 sentences)**: What was built/learned and why it matters.
3. **Body (Markdown + KaTeX)**:
   - Use `##` / `###` headings so the automatic table of contents stays scannable.
   - Start with the concrete problem/background, then design decisions (with trade-offs), implementation details, and verification/lessons learned.
   - Use `$...$` for inline math and `$$...$$` for display math when writing physics/math notes.
   - Never include private data, secrets, Tailnet hostnames, or unapproved third-party exam text.

## Output Format

Provide:
- Suggested `slug` (`[a-z0-9-]+`), `category` (`dev` / `study` / `memo`), `title`, `summary`, and full `body_md`.
