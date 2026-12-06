#!/usr/bin/env python3
"""Summarise the [lwv] lines printed by the patched main_ros."""
import re, sys, statistics as st
log, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
txt = open(log, errors="replace").read()
objs = [dict(re.findall(r"(\w+)=(\([^)]*\)|[-\w.]+)", l)) for l in txt.splitlines() if "[lwv] OBJ" in l]
frames = re.findall(r"\[lwv\] frame (\d+) done", txt)
finished = re.search(r"\[lwv\] finished, processed frames=(\d+)", txt)
tot = [float(x) for x in re.findall(r"total time cost::([\d.]+)ms", txt)][1:]   # frame 1 has nothing to track
pe = [float(x) for x in re.findall(r"point_estimator cost time:([\d.]+)ms", txt)]
oe = [float(x) for x in re.findall(r"optical_estimator cost time:([\d.]+)ms", txt)]
print("\n================ demo summary ================")
print(f"frames processed: {len(frames)}  (finished line: {'yes' if finished else 'no'})  wall time {t1-t0:.1f} s")
if tot: print(f"tracking time per frame (Timer 'total time cost'): mean {st.mean(tot):.1f} ms, median {st.median(tot):.1f} ms")
if oe: print(f"  optical-flow estimator per frame: mean {st.mean(oe):.1f} ms")
if pe: print(f"  point-cloud estimator + KF + undistortion per frame: mean {st.mean(pe):.1f} ms")
n_ok = 0
bad = []
if objs:
    sp = [float(o["speed_kmh"]) for o in objs]
    raw = [float(o["len_along_v_raw"]) for o in objs]
    und = [float(o["len_along_v_undist"]) for o in objs]
    n_ok = sum(1 for s in sp if s == s)
    bad = [x for x in sp if not (x == x) or x > 250]
    print(f"implausible speed estimates (>250 km/h or NaN): {len(bad)} of {len(sp)} ({100.0*len(bad)/len(sp):.1f}%)")
    sp_ok = [x for x in sp if x == x and x <= 250]
    if bad: print(f"  (stats below exclude them)"); 
    tracks = sorted({o["track"] for o in objs}, key=int)
    print(f"object velocity estimates: {len(objs)} over {len(tracks)} tracks; speed km/h mean {st.mean(sp_ok):.1f}, median {st.median(sp_ok):.1f}, max {max(sp_ok):.1f}")
    mv = [(r, u) for s, r, u in zip(sp, raw, und) if 10 < s <= 250 and r > 0]
    if mv:
        r, u = zip(*mv)
        print(f"  mean extent reduction (raw - undistorted) {st.mean(a-b for a,b in mv):+.3f} m")
        print(f"moving objects (>10 km/h): {len(mv)} estimates; mean extent along velocity raw {st.mean(r):.3f} m -> undistorted {st.mean(u):.3f} m "
              f"(shrunk in {sum(1 for a,b in mv if b<a)}/{len(mv)})")
    for t in tracks[:15]:
        s = [float(o["speed_kmh"]) for o in objs if o["track"] == t]
        print(f"  track {t:>3}: {len(s):3d} frames, speed km/h median {st.median(s):6.1f}")
ok = finished is not None and len(frames) > 0 and n_ok > 0 and len(bad) < 0.05 * len(objs)   # tolerate <5% outliers
print(f"[demo] RESULT: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
