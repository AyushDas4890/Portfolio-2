cd /tmp/claude-0/s/795787191887/scratchpad/plate
until grep -q MASKDONE mask.log; do sleep 2; done
../tools/bin/python boxes.py
../bl/bin/python fill.py > fill.log 2>&1
../tools/bin/python comp.py
for p in 0 1 2; do PART=$p ../bl/bin/python depth.py > depth$p.log 2>&1 & done; wait
../tools/bin/python finish_plate.py
echo RUNEND
