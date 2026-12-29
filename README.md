# shirishvee.com

My website: who I am, what I work on, and how to reach me. Live at https://shirishvee.com.

It is one static page built with Astro. There is no script, no tracker and no third-party request.

- **Copy** is in `src/content/*.yaml`.
- **Colours** are in `src/lib/palette.ts`, one dark theme. The build fails under WCAG AA contrast.
- **The menu** is a group of radio buttons, so the arrow keys work without a script. On a phone the
  sections are one page.
- **The icons** are modelled and rendered by `scripts/icons.py` in Blender. `scripts/images.py` turns
  the renders and the portrait into the files in `public/`.

## Run it

Needs Node 24.

```
npm install
npm run dev       # http://localhost:4321
npm run verify    # format, types, contrast, build
```

To make the images again (icon names: me, projects, videos, contact, dice, tv, dial):

```
blender -b -P scripts/icons.py -- <icon name> <folder>
python3 scripts/images.py <portrait.png> <folder>
```

## Deploy

GitHub Pages. `.github/workflows/deploy.yml` builds and deploys on every push to `main`.
See [SECURITY.md](SECURITY.md).

## Licence

Code: MIT. Words, name and the portrait: not licensed for reuse.
