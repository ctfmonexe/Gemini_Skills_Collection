---
name: clipper
description: Analyze frontend aesthetic references (ZIP code packages, images, videos, or URLs), build offline interactive multi-style, multi-direction, multi-effect combination preview studios with live parameter controls and one-click AI minimal code export, and distill finalized effects into AI-ready minimal implementations. Trigger when the user shares frontend UI/motion/animation references, mentions clipper or 前端审美裁剪, or uses workflow commands like 开工, 启动, 开始帮我分析, 定稿, 出最小实现, or 清理.
---

# clipper

Extract high-craft frontend visual and motion effects from raw references into offline interactive multi-variant preview studios and minimal AI-transferable reference kits.

## When to Use

- The user uploads or links a frontend ZIP archive, image, video, or URL and points out a specific aesthetic or motion highlight.
- The user invokes workflow commands such as `开工`, `启动`, `开始帮我分析`, `定稿`, `出最小实现`, or `清理`.
- The user mentions `clipper` or `前端审美裁剪`, or asks to turn a UI/animation reference into a minimal sample for another AI to reproduce.

## Command Protocol

- `开工` / `启动` / `开始帮我分析` (+ reference asset + highlight note): Execute Phase 1 (Analysis) and Phase 2 (Offline Multi-Combination Preview Studio ZIP).
- Feedback text or pasted parameter JSON: Execute Phase 3 (Iterate Preview Studio ZIP).
- `定稿` / `出最小实现`: Execute Phase 4 (Freeze final parameters and deliver the full gallery-ready Archive ZIP).
- `清理`: Clear temporary sandbox working files for the previous case and logically reset context so prior case details do not bleed into the next case. Remind the user after 5-8 cases in one chat that starting a fresh chat gives a true zero-context-rot reset while keeping this skill active.

## Steps

### Phase 1: Reference Analysis and Alignment Gate

1. Apply input-specific extraction rules:

   - **ZIP code package**: Unpack in the sandbox, locate the core HTML/CSS/JS/shader files behind the requested effect, and strip unrelated business logic.
   - **Image**: Deconstruct color palette, lighting, material (glass, noise, specular, shadow), typography, and layout proportions. If dynamic micro-interactions are requested from a static image, state explicitly which motion behaviors are inferred.
   - **Video**: Extract key frames to map the timeline (entrance, hold, exit, stagger, easing curve, and trigger mechanism). If the clip is long and no timestamp is given, ask for the target time range (for example `0:12-0:18`).
   - **URL**: Inspect page structure and styles. If login walls, anti-bot protections, or obfuscated canvas/WebGL bundles block inspection, report the exact blocker and ask for a 5-second screen recording, screenshot, or saved source rather than guessing.

2. Check alignment before coding:

   - If the user's highlight is clear and unambiguous, proceed straight to Phase 2 and include a brief mechanism breakdown with the preview ZIP.
   - If the description is abstract or the reference contains multiple competing effects, send a concise confirmation checklist (max 5 lines: target aesthetic point, core mechanism, planned tech stack) and wait for a nod before building.

### Phase 2: Offline Multi-Combination Preview Studio ZIP

1. Prefer native HTML, CSS, and Vanilla JS (including SVG/Canvas) so the effect transfers cleanly across React, Vue, and static HTML projects.
2. Only introduce a single mainstream library (such as GSAP or Three.js) when native implementation would compromise fidelity. Bundle required libraries locally under `vendor/` so the demo runs offline by double-clicking `index.html`.
3. **Default Multi-Style, Multi-Direction, Multi-Effect Combination Studio**: Never ship only a single rigid clone unless the user explicitly asks for a strict 1-to-1 only demo. Always set the faithful recreation of the original reference as the default preset, then expand it into a mix-and-match preview studio covering:

   - **Multiple styles**: 6-8 curated color palettes, material finishes, or visual themes (plus a light/dark stage toggle).
   - **Multiple directions or modes**: Relevant structural, directional, or interaction variations (for example horizontal vs. vertical flow, discrete vs. continuous, hover vs. scroll/click, or alternate geometry/component variants).
   - **Multiple effects**: 6-8 distinct motion, particle, lighting, or shader effect variations that can be freely combined with the styles and directions.
   - **Dual preview views**: Provide both an **Interactive Studio** (hero preview + quick mix-and-match pickers + Randomize button + collapsible tweak panel) and a **Combo Showcase Wall** (side-by-side live grid of curated combinations with one-click "Load into Studio" and "Copy for AI" actions).

4. **Dynamic One-Click AI Minimal Script Exporter**: Build an exporter module (`exporter.js`) into the preview studio so the user can take any active combination straight to another AI without waiting for Phase 4:

   - **Copy for AI (Prompt + Minimal Code)**: Dynamically generate a stripped-down, self-contained single-file HTML/CSS/JS snippet containing ONLY the currently selected palette's `:root` tokens and ONLY the currently selected effect's rendering logic, wrapped with a ready-to-paste AI prompt and explicit Do-Not-Break constraints.
   - **Download `minimal.html`**: Trigger a local download of that exact single-file minimal implementation for immediate offline verification.
   - **Copy Params (JSON)**: Keep a secondary button for copying exact parameter snapshots back into chat.

5. Verify all generated JavaScript and dynamically exported minimal scripts parse cleanly with zero syntax errors, then package and deliver as `<slug>-preview-v1.zip`.

### Phase 3: Iteration Loop

1. Apply user text feedback or pasted parameter JSON to update the preview studio.
2. Increment the version and deliver `<slug>-preview-vN.zip` until the user confirms satisfaction.
3. Do not generate the separate Phase 4 archive during iteration so you avoid maintaining duplicate diverging codebases.

### Phase 4: Minimal Implementation Archive ZIP

Trigger only on explicit finalization (`定稿` / `出最小实现`). Freeze the confirmed parameters and package a gallery-ready archive named `YYYYMMDD_<slug>.zip`:

```text
YYYYMMDD_<slug>/
├── preview/        # Finalized offline preview studio (with tweak panel, exporter, and local vendor/)
├── minimal/        # Stripped-down minimal implementation (index.html + optional vendor/)
├── SPEC.md         # AI-readable specification contract and ready-to-paste prompt
└── meta.json       # Structured metadata for future gallery indexing
```

Follow these rules for `minimal/`, `SPEC.md`, and `meta.json`:

- **Token decoupling in `minimal/`**: Strip the tweak panel and demo scaffolding. Hoist all reskinnable visual and motion tokens (colors, duration, easing, blur, scale, spacing) into a single `:root` CSS Custom Properties block at the top of the file. Use inline comments to separate safe-to-reskin tokens from load-bearing structural/physics logic.
- **`SPEC.md` required sections**:
  - One-sentence visual goal and core mechanism anchor (exact DOM/CSS/JS hooks).
  - Tunable parameter table mapped to `:root` tokens and confirmed default values.
  - External dependencies and offline/browser constraints.
  - **Do Not Break (Anti-Patterns)**: Explicit list of shortcuts downstream AIs must avoid (such as replacing custom `cubic-bezier` with `ease`, removing `overflow: hidden` wrappers, or switching GPU transforms to layout properties).
  - **Ready-to-Paste AI Prompt**: A concise prompt block the user can copy directly alongside `minimal/` and `SPEC.md` when instructing another AI.
- **`meta.json` required fields**: `id`, `name`, `slug`, `created_at`, `category`, `tags`, `tech_stack`, `dependencies`, `trigger_type`, `source_type`, `preview_entry`, `minimal_entry`.

## Gotchas

- Never claim that saying `清理` physically erases earlier chat messages; explain transparently that it clears sandbox temp files and resets logical focus, and recommend a new chat periodically.
- Never rely on remote CDN links as the sole runtime dependency in offline preview ZIPs; vendor necessary libraries locally so archived ZIPs remain runnable years later.
- Never skip programmatic syntax verification of generated JS and exported minimal code before delivering a ZIP.
