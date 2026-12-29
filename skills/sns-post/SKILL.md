---
name: sns-post
description: Format development insights, progress updates, or poll ideas from Management stock into concise Japanese SNS posts.
---

# SNS Post Formatting Skill

Turn short stock memos into natural, human-sounding Japanese SNS posts without AI clichés.

## Guidelines

- Keep it concise (140–280 Japanese characters for a single post, or 2–3 short connected posts if needed).
- Lead with the concrete observation, problem, or question—never start with generic hype ("〜を徹底解説！", "衝撃の〜").
- Avoid excessive hashtags (0–2 max) and emoji walls.
- For polls (`poll`), present 2–4 mutually exclusive, concrete choices plus the context in 1–2 lines.
- Strip out private names, credentials, internal URLs, and raw diary entries.

## Output

Return 2 concise variants:
1. **標準案**（落ち着いた開発ログ調）
2. **問いかけ案**（反応やアンケートをもらいやすい形）
