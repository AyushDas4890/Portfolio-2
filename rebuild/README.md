# Portfolio rebuild

Static site, no build step. Serve this folder (`npx serve rebuild`); opening `index.html` directly also works, with a simpler film player.

- `index.html`: all markup, CSS, JS and case-study data (`<script id="cases">`).
- `film.mp4`: the camera tour, 501 frames, H.264 without B-frames.
- `film-plate.mp4`: the same tour without the moving parts of the sculptures; the page draws those live (WebGL2) from `models/` on top.
  Without a graphics card, WebCodecs or motion the page plays `film.mp4`, which has still sculptures in it. `?live=0` or `?live=1` forces either.
- `vendor/`: GSAP 3.15.1 (scroll, camera, page transitions) and anime.js 4.5.0 (small UI moments).
- `film-source/`: the Blender scene and the tour path. In order: `render.py`, `encode.py`, `depth.py`, `warp.py`, `closeup.py`, `encode.py --film`.

The camera stops at six sculptures, set in `film-source/path.py`. Cards, clickable sculptures and floor-plan labels are placed by projecting hall coordinates through the camera path in `<script id="cam">`, one row per film frame, so film, path and page have to change together.

`film-source/live/` holds the scripts behind the live sculptures (`CONTRACT.md` explains the pieces). They were written against a scratch folder, so set the root paths at the top of each before running.

## Deploying to Cloudflare

This folder is uploaded as it is, as an assets-only Worker. Run from the repository root (Node 22.19 or newer):

1. `npx cf@latest auth login`
2. `npx cf@latest deploy rebuild --dry-run` lists what would happen without uploading.
3. `npx cf@latest deploy rebuild`

`../cloudflare.config.ts` sets the name, `_headers` the caching, and `.assetsignore` keeps `film-source/` and this file off the site. Cloudflare allows 25 MiB per file.

After the first deploy, change the `og:image` address in `index.html` to the new domain, or link previews will have no picture.

`../vercel.json` stops Vercel from building the `claude/epic-goldberg-4muqvv` branch. It does not affect `main`.
