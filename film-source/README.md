# Portfolio rebuild

The site is `../rebuild/`: static, no build step. Serve that folder (`npx serve rebuild`); opening `index.html` directly also works, with a simpler film player.

- `index.html`: all markup, CSS, JS and case-study data (`<script id="cases">`).
- `film.mp4`: the camera tour, 501 frames, H.264 without B-frames.
- `film-plate.mp4`: the same tour without the moving parts of the sculptures; the page draws those live (WebGL2) from `models/` on top.
  Without a graphics card, WebCodecs or motion the page plays `film.mp4`, which has still sculptures in it. `?live=0` or `?live=1` forces either.
- `vendor/`: GSAP 3.15.1 (scroll, camera, page transitions) and anime.js 4.5.0 (small UI moments).
- `film-source/` (this folder): the Blender scene and the tour path. In order: `render.py`, `encode.py`, `depth.py`, `warp.py`, `closeup.py`, `encode.py --film`.

The camera stops at six sculptures, set in `film-source/path.py`. Cards, clickable sculptures and floor-plan labels are placed by projecting hall coordinates through the camera path in `<script id="cam">`, one row per film frame, so film, path and page have to change together.

`film-source/live/` holds the scripts behind the live sculptures (`CONTRACT.md` explains the pieces). They were written against a scratch folder, so set the root paths at the top of each before running.

## Deploying to Cloudflare Pages

Live at https://ayush-das-portfolio.pages.dev (project `ayush-das-portfolio`). Everything in `../rebuild/` becomes public, so keep other files out of it. From the repository root:

1. `npx wrangler login`
2. `npx wrangler pages deploy rebuild --project-name ayush-das-portfolio --branch main`

Pushing to GitHub does not update the site. `../rebuild/_headers` sets the caching, and Cloudflare allows 25 MiB per file. If the address changes, update `og:url` and `og:image` in `index.html`.

`../vercel.json` stops Vercel from building the `claude/epic-goldberg-4muqvv` branch. It does not affect `main`.
