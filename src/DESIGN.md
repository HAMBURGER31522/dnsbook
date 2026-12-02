# dnsbook design spec (derived from zacharyzhang.com, verified 2026-12-03)

Sources: zacharyzhang.com/blog/ai-frontend-design-rules, /blog/app-animation, site CSS (palettes, base).

## Layout
- No boxes in boxes, no nested cards, no extra dividers. Group with alignment + whitespace.
- No taglines/subtitles/explanatory UI text.
- Whitespace 1.5x typical. All spacing multiples of 4px. Radius 8–40px by size.
## Color
- 90% neutral (white/gray/black), 10% one accent: Klein blue #002fa7 (dark mode #c3fffc-ish -> use #8fb3ff) used ONLY for annotation markers + active TOC item.
- Text #181818 primary, #6A6A6A secondary. Bg #ffffff / #f5f5f5. Dark: bg #121212, text #ededed, secondary #9a9a9a.
- No gradients, saturated, neon, complex shadows.
## Type
- Geist everywhere for UI/body; Instrument Serif (+ Songti fallback) only for chapter titles (as on his site).
- Headings bold 600; body 16px 400. Code: Geist Mono.
- Header: sticky, 1px bottom border; bracket nav "[ 目录 ]", toggles "Light | Dark", "EN | 中 | 对照" with underline on active.
## Interaction / motion
- Controls show by intent (copy buttons, anchor links on hover/focus).
- Drawer TOC unfolds from its button; items stagger 25ms; curve cubic-bezier(.32,.72,0,1); phone 350–500ms, desktop 2/3 (~280ms).
- Selection pill (language toggle) stretches leading edge first.
- Reveal on scroll: dy 16px, .42s, cubic-bezier(.22,1,.36,1).
- Annotation: inline marker expands into margin card (desktop) / bottom sheet (phone) growing from marker; transform/opacity only.
- Page nav: View Transitions API (cross-document @view-transition) with chapter title shared element; fallback direct.
- prefers-reduced-motion: only 150ms fade. Focus moves to opened panel, returns on close. Never lock input.
- Render acceptance: screenshot-check real pages.
