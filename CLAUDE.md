# CLAUDE.md

Personal website for shirishve.com: one simple static page. Astro 7, TypeScript, plain CSS, no client script.

- Copy lives in `src/content/*.yaml`, validated by `src/lib/content.ts`.
- `npm run verify` runs format, types, contrast and a build. Run it before every commit.
- Colours: `src/lib/palette.ts` is the source of truth and `src/styles/site.css` mirrors it.
- The portrait comes from `scripts/avatar.py` (Blender, run on the Mac Air) and `scripts/avatar-images.py`.
- Hosting: GitHub Pages, deployed on every push to `main`.

## Rules

- Keep it simple: one column, system font, no scroll effects, no decoration, no jokes in the copy.
- Copy is plain and factual. Do not invent facts.
- Nothing confidential from work: no employer, product, client, team size or figures.
- No photographs of the owner. The portrait is the only image.
- Respect `prefers-reduced-motion`: the still portrait replaces the animated one.
- Commit as `Shirish Veerabattini <shirish101k@gmail.com>`.
