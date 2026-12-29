---
name: ui-design
description: Apply the irom Design System (Apple HIG-led tokens, 4px spacing, typography, accessibility) and eliminate AI Slop across web UIs.
---

# irom UI Design & Anti-AI-Slop Skill

Use this skill whenever designing, building, or reviewing web UI in `~/dev/core/` or personal apps.

## Rules

1. Read `~/dev/core/dev-blueprints/design/DESIGN-SYSTEM.md` and `docs/IROM.md` first.
2. Never hardcode colors that ignore `irom-theme.css` variables (`--irom-bg`, `--irom-surface`, `--irom-raised`, `--irom-border`, `--irom-fg`, `--irom-muted`, `--irom-accent`, `--irom-accent-fg`, `--irom-secondary`).
3. Strictly use the 4px spacing scale (`4 / 8 / 12 / 16 / 24 / 32 / 48 px`). Never mix arbitrary values.
4. Keep visual hierarchy crisp: 1 primary CTA (`ir-action`) per view/section, clear secondary buttons, `tabular-nums` for counts/times, and `max-width: 68ch` for long prose.
5. Implement all four UI states: loading skeleton (no layout shift), purposeful empty state with a single next action, error alert with retry, and disabled busy state.
6. Verify accessibility: WCAG AA contrast (>= 4.5:1 for normal text), visible `:focus-visible`, keyboard navigation, 44px touch targets on coarse pointers, and `prefers-reduced-motion: reduce`.

## Anti-AI-Slop Self-Review Checklist

- [ ] No decorative gradients, neon glows, glassmorphism, or heavy drop shadows.
- [ ] No nested cards inside cards or gratuitous badge clutter.
- [ ] No generic AI marketing copy or emoji-decorated section headers.
- [ ] No unlinked controls or sidebar sections unrelated to the active tab.
- [ ] Verified at 390px, 768px, and 1280px in both light and dark modes with real Japanese text.
