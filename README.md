# shirishve.com

My website: who I am, what I work on, and how to reach me. Live at https://shirishve.com.

It is one static page built with Astro. There is no script, no tracker and no third-party request.

- **Copy** is in `src/content/*.yaml`.
- **Colours** are in `src/lib/palette.ts`, light and dark. The build fails under WCAG AA contrast.
- **The portrait** is modelled, rigged and rendered by `scripts/avatar.py` in Blender.
  `scripts/avatar-images.py` turns the renders into the files in `public/`.

## Run it

Needs Node 24.

```
npm install
npm run dev       # http://localhost:4321
npm run verify    # format, types, contrast, build
```

To render the portrait again:

```
blender -b --factory-startup -P scripts/avatar.py -- <folder> still 800 48
blender -b --factory-startup -P scripts/avatar.py -- <folder> anim 480 32
python3 scripts/avatar-images.py <folder>
```

## Deploy

GitHub Pages. `.github/workflows/deploy.yml` builds and deploys on every push to `main`.
See [SECURITY.md](SECURITY.md).

## Licence

Code: MIT. Words, name and the portrait: not licensed for reuse.
