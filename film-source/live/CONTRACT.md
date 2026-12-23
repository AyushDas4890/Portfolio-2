# Live sculptures: shared contract

Goal: the portfolio page plays a pre-rendered camera film of a hall (Blender/Cycles) with six sculptures on stands. The sculptures must now
move (turn on their stands). So the film is re-made WITHOUT the moving parts ("clean plate"), and the moving parts are drawn live with WebGL2
on top, through the same camera, matching the film's look closely enough that nobody notices the join.

Scratch root `R=/tmp/claude-0/s/795787191887/scratchpad/` . Site root `O=/home/user/Portfolio-2/rebuild/`.
Rules for everyone: never delete or overwrite files you did not create; no `rm`; write long scripts with a file tool, then run them with a plain
command; no git commands; no network; no new dependencies; no Higgsfield tools. Only touch the files listed under your job.
4 CPU cores are shared by all: only Job A may run long renders. Use `R/bl/bin/python` for bpy (5.3.1), `R/tools/bin/python` for
numpy/pillow/scipy/OpenEXR. bpy rewrites sys.path, so use absolute paths in scripts.

## Scene facts
- `R/blend/scene.py` builds everything (exec it; gives M materials, BAYS, pose helpers, set_cam(p,yaw,pitch), render(path,w,h,spp), S scene, cy cycles).
  `R/blend/path.py` = camera path. `R/tour/cam.json` = {n:501, sub:4, t:[...], cam:[[x,y,z,yaw,pitch]...], d:[...]}, one row per film frame.
- Metres, Z up. yaw 0 looks along +Y, positive = left; pitch positive = up.
  right=(cos yaw, sin yaw, 0); forward=(-sin yaw cos pitch, cos yaw cos pitch, sin pitch); up=(sin yaw sin pitch, -cos yaw sin pitch, cos pitch).
- Film coordinates are a 1600x900 frame, focal F=1600*24/36=1066.667: X=800+F*dot(rel,right)/z, Y=450-F*dot(rel,up)/z, z=dot(rel,forward). Frames are 1280x720.
- Look: linear render -> AgX, look "AgX - Medium High Contrast", exposure 0.7 -> 8 bit -> `grade()` in `R/film_enc.py` (bloom, then lift: out=1-(1-in)*(1-stage), stage=#150B04)
  -> unsharp (see `R/finish.py`).

## Moving parts (everything else, including plinths, screens, the CO2 post and the glass tubes, stays in the film)
| part id | what (see scene.py) | pivot |
|---|---|---|
| relay | both logo blobs AND the two copper posts holding them | (-5,11,0) |
| atoms | black sphere, two copper spheres, the four cream bond rods | (5,11,1.95) |
| ring | glowing interval ring around the molecule | (5,11,1.95) |
| disc-T-N | the glowing plates in the five tubes, T=0..4 tube, N=0..T plate | centre of that plate |
| helix | all rods and balls of the helix (not its round base) | (5,21,0) |
| pill | pill body, white dot, two lines, both hanging cables | (-5,31,2.05) |
| bar-0..5 | the six waveform bars of the pill | centre of that bar |
| fruit-0..3 | each half avocado: skin, flesh, rim, pit | (5, 31+(1.5-i)*1.0, h+.53), h=.45+i*.36 |

## Files between jobs
`O/models/models.json`, `O/models/models.bin`, `O/models/env-0.png`..`env-5.png`, `O/models/lut.png` (Job B writes, Job C reads):
- models.bin: vertex block then index block. Vertex = 12 bytes: Int16 x,y,z (position minus part pivot, unit 1/4096 m), Int16 pad, Int8 nx,ny,nz (/127), Int8 pad.
  Index = Uint32. Keep the total under about 120k triangles; smooth normals where the scene is smooth; bake modifiers and curve bevels.
- models.json: {"vertexBytes":N,"indexCount":M,"materials":[{"name","color":[linear r,g,b],"rough","metal","coat","emit":[linear r,g,b already times strength]}],
  "parts":[{"id","piece":0..5,"pivot":[x,y,z],"prims":[{"mat":i,"first":firstIndex,"count":n}]}],
  "sh":[six arrays of 9 [r,g,b]] (irradiance SH, already convolved: E/pi for normal n = sum c_lm Y_lm(n), real SH order Y00,Y1-1,Y10,Y11,Y2-2,Y2-1,Y20,Y21,Y22, z up),
  "lights":[per piece: [{"pos","dir","color":[r,g,b],"power","coneCos","blend"}...]] (the two spots of bay_lights for that piece),
  "occluders":[[x0,x1,y0,y1,z0,z1],...] (boxes that can hide sculptures: pillars, plinths and steps, side walls),
  "pipe":[[x,y,z],...] (smooth points along the overhead return pipe, critic to searcher)}
- env-i.png: 512x256 equirect panorama of the scene-linear radiance seen from the middle of piece i with ALL moving parts hidden, lights on.
  u=0..1 is atan2(y,x) from -pi to pi, v=0 is straight up. Each channel stored as round(255*clamp((log2(max(c,2^-8))+8)/16)).
- lut.png: 33 slices side by side, 1089x33. Slice = blue, x in slice = red, y = green, all from 0 at index 0. Input axis value c (linear) = 2^(v*16-10), v=index/32.
  Output = display 0..1 after AgX + look + exposure 0.7 AND after the stage lift, WITHOUT bloom.

`R/page/sculptures.js` (Job C writes, the lead integrates into the page's inline script): defines one global function
`createSculptures(canvas, base)` -> Promise resolving to an object, rejecting with a reason if WebGL2 or the files are unavailable:
- `resize(cssW, cssH, dpr)`
- `draw({cam:[x,y,z,yaw,pitch], view:{tx,ty,k}, time, spin:[6 numbers], alpha})`: cam is the camera on screen; a film point (X,Y) lands on CSS pixel (tx+k*X, ty+k*Y);
  `time` in seconds drives idle motion; `spin[i]` is the turntable angle in radians for piece i, 0 = the pose in the film; transparent background, premultiplied alpha.
- `software`: true when the renderer is SwiftShader/llvmpipe or similar.
At time=0 with spin all 0 every part must sit exactly in the pose it has in Blender.

`O/film-plate.mp4` (Job A writes): same 501 frames, size and encoding as `O/film.mp4`, with the moving parts gone but their soft shadows, floor reflections and glow kept.
