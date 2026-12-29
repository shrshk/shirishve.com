# CLAUDE.md

Personal website for shirishvee.com: one simple static page. Astro 7, TypeScript, plain CSS, no client script.

- Copy lives in `src/content/*.yaml`, validated by `src/lib/content.ts`.
- `npm run verify` runs format, types, contrast and a build. Run it before every commit.
- Colours: `src/lib/palette.ts` is the source of truth and `src/styles/site.css` mirrors it.
- Icons: `scripts/icons.py` (Blender, run on the Mac Air). `scripts/images.py` makes everything in `public/`.
- The menu in `src/pages/index.astro` is radio buttons and CSS. Keep it working without a script.
- Hosting: GitHub Pages, deployed on every push to `main`.

## Rules

- Keep it simple: one menu, one dark theme, system font, no scroll effects, no jokes in the copy.
- Copy is plain and factual. Do not invent facts.
- Nothing confidential from work: no employer, product, client, team size or figures.
- The portrait is the only picture of the owner. Do not commit the photo it was made from.
- Respect `prefers-reduced-motion`: the menu then changes without movement.
- Commit as `Shirish Veerabattini <shirish101k@gmail.com>`.
