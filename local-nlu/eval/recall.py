"""Candidate recall: is the gold plan (or every gold clarify option) among the top-k candidates?
Usage: python3 eval/recall.py [--split dev|test|all] [--miss N] testsets/*.jsonl"""
import json, sys, os, time, argparse, statistics
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from eval.score import split_of, norm
from nlu.candidates import candidates
from nlu import recognizer as R

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="+")
ap.add_argument("--split", default="all")
ap.add_argument("--miss", type=int, default=0)
a = ap.parse_args()
items = [json.loads(l) for f in a.files for l in open(f) if l.strip()]
if a.split != "all":
    items = [it for it in items if split_of(it["id"]) == a.split]
KS = (1, 3, 5, 10, 20, 50)
hit = {k: 0 for k in KS}
n = 0
oos = {"n": 0, "empty": 0, "sizes": []}
lat, sizes, misses = [], [], []
strict_unknown = {"n": 0, "hit20": 0}
for it in items:
    t0 = time.perf_counter()
    cands, total = candidates(it["utterance"], it.get("context"), k=50)
    lat.append((time.perf_counter() - t0) * 1000)
    g = it["gold"]
    cn = [norm(c) for c in cands]
    if g["kind"] == "out_of_scope":
        oos["n"] += 1
        oos["empty"] += not cands
        oos["sizes"].append(len(cands))
        continue
    n += 1
    sizes.append(len(cands))
    if g["kind"] == "plan":
        golds = [norm(g["plan"])] + [norm(x) for x in it.get("acceptable", [])]
        pos = min([cn.index(x) for x in golds if x in cn], default=None)
    else:
        gopts = [norm(o) for o in g["options"]]
        pos = max(cn.index(o) for o in gopts) if all(o in cn for o in gopts) else None
    for k in KS:
        hit[k] += pos is not None and pos < k
    st = R.recognize(it["utterance"], it.get("context"))["status"]
    if st == "unknown":
        strict_unknown["n"] += 1
        strict_unknown["hit20"] += pos is not None
    if pos is None:
        misses.append((it["id"], it["utterance"], it.get("context", {}).get("prev") and it["context"]["prev"][-1]["utterance"],
                       json.dumps(g.get("plan") or g.get("options"), ensure_ascii=False)[:160], len(cands)))
print(f"items {len(items)} ({a.split}); in-scope {n}; out_of_scope {oos['n']}")
for k in KS:
    print(f"  gold in top-{k:<2}  {hit[k]:4d}  {100*hit[k]/n:5.1f}%")
print(f"  of the {strict_unknown['n']} the strict recogniser defers: gold in top-20 for {strict_unknown['hit20']} "
      f"({100*strict_unknown['hit20']/max(1,strict_unknown['n']):.1f}%)")
print(f"  candidates per item: median {statistics.median(sizes)}, mean {statistics.mean(sizes):.1f}, zero for {sizes.count(0)}")
print(f"  out_of_scope: no candidates for {oos['empty']} of {oos['n']}")
lat.sort()
print(f"  latency ms p50 {lat[len(lat)//2]:.1f}  p99 {lat[int(len(lat)*.99)]:.1f}  max {lat[-1]:.1f}")
for m in misses[:a.miss]:
    print("  MISS", *m)
