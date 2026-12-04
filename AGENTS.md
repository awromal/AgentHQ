# AgentHQ UI & UX Engineering Standards

Follow these principles on every frontend or UI change in this project (supported by globally installed skills: `modern-web-guidance`, `apple-design`, `ui-ux-pro-max`, `ux-heuristics`, `web-design-guidelines`, `interaction-design`, and `gsap-*`):

- **Google Modern Web Guidance**:
  - Use semantic native elements (`<dialog>`, `<button type="button">`, `<label>`, `<main>`, `<nav>`), native `showModal()`/`close()` with `overscroll-behavior: contain` on `:modal` and `::backdrop`, and `closedby="any"` (with pointer-bounds fallback).
  - Support full keyboard navigation (`ArrowLeft`/`ArrowRight`/`Home`/`End` on `role="tablist"`, visible `:focus-visible` rings, skip links).
- **Apple Design Guidelines**:
  - Instant feedback on pointer-down (`scale` micro-response), interruptible motion (`overwrite: "auto"`), symmetric entry/exit paths, translucent frosted chrome (`.apple-chrome-header`), and full support for `prefers-reduced-motion`, `prefers-reduced-transparency`, and `prefers-contrast`.
  - Optical sizing (`font-optical-sizing: auto`), balanced headings (`text-wrap: balance`), `tabular-nums` for scores/durations, and proper typographic quotes (`“”`) and ellipses (`…`).
- **UI/UX Pro Max & UX Heuristics**:
  - Compositor-only GSAP motion (`x`, `y`, `scale`, `scaleX`, `autoAlpha`) via `static/animations.js`, `min-w-0` on flex truncation containers, clear active-project orientation in title & header, and actionable inline error feedback.
