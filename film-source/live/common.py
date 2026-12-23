import sys,time,os
_R='/tmp/claude-0/s/795787191887/scratchpad/'
exec(open(_R+'plate/scene_plate.py').read()); exec(open(_R+'blend/path.py').read())
CAMT=json.load(open(ROOT+'tour/cam.json'))['t']
PO=[o for v in PARTS.values() for o in v]
NAMES=sorted(f[:-4] for f in os.listdir(ROOT+'tour/key2') if f.endswith('.png'))
FR={n:int(n[1:])*(4 if n[0]=='k' else 1) for n in NAMES}
if os.environ.get('ONLY'): NAMES=os.environ['ONLY'].split(',')
