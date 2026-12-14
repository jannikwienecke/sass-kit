"""Score the recogniser on test sets.
Usage: python3 eval/score.py [--split dev|test|all] [--show N] [--cats wrong,unknown] testsets/W1.jsonl ...

Outcome per item:
  correct        exec and plan equals gold (or an acceptable plan)
  WRONG          exec and plan differs; or exec when gold is clarify          (critical: shown wrong)
  clarify_ok     clarify and gold is clarify and every gold option is offered
  option_miss    clarify, gold clarify, but a gold option is missing           (safe but poor)
  clarify_cost   clarify when gold is a plan, and the gold plan is among the options (one extra tap)
  clarify_bad    clarify when gold is a plan and gold is not among options    (counts as safe: user picks none -> AI)
  deferred       unknown (handed to the AI). For out_of_scope gold this is the right outcome.
"""
import json, sys, time, hashlib, os, argparse, statistics
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlu.recognizer import recognize, TODAY


def split_of(item_id):
    h = int(hashlib.sha1(item_id.encode()).hexdigest(), 16) % 100
    return "dev" if h < 40 else "test"


def norm_filter(f):
    f = dict(f)
    if f.get("op") == "between" and isinstance(f.get("value"), dict) and f["value"].get("from") == f["value"].get("to"):
        f["op"], f["value"] = "eq", f["value"]["from"]
    if f.get("op") in ("in", "not_in") and isinstance(f.get("value"), list):
        if len(f["value"]) == 1:
            f["op"] = "eq" if f["op"] == "in" else "ne"
            f["value"] = f["value"][0]
        else:
            f["value"] = sorted(f["value"])
    if f.get("op") in ("is_null", "not_null"):
        f.pop("value", None)
    return json.dumps(f, sort_keys=True, ensure_ascii=False)


def norm(p):
    if not isinstance(p, dict):
        return p
    p = json.loads(json.dumps(p))
    if "filters" in p:
        p["filters"] = sorted(norm_filter(f) for f in p["filters"])
    if p.get("intent") == "question":
        s = p.setdefault("slots", {})
        if p.get("type") == "replacement" and "date" not in s:
            s["date"] = TODAY.isoformat()
    if p.get("intent") == "create":
        p.setdefault("fields", {})
    for k in ("sort",):
        if k in p and not p[k]:
            p.pop(k)
    return json.dumps(p, sort_keys=True, ensure_ascii=False)


def classify(item, out):
    g = item["gold"]
    kind = g["kind"]
    golds = []
    if kind == "plan":
        golds = [norm(g["plan"])] + [norm(a) for a in item.get("acceptable", [])]
    st = out["status"]
    if st == "unknown":
        return "deferred"
    if kind == "out_of_scope":
        return "WRONG" if st == "exec" else "clarify_bad"
    if st == "exec":
        if kind == "plan" and norm(out["plan"]) in golds:
            return "correct"
        return "WRONG"
    # clarify
    opts = set(norm(o) for o in out["options"])
    if kind == "clarify":
        gopts = [norm(o) for o in g["options"]]
        return "clarify_ok" if all(o in opts for o in gopts) else "option_miss"
    return "clarify_cost" if any(x in opts for x in golds) else "clarify_bad"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--cats", default="WRONG")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    items = []
    for f in a.files:
        for line in open(f):
            line = line.strip()
            if line:
                items.append(json.loads(line))
    if a.split != "all":
        items = [it for it in items if split_of(it["id"]) == a.split]
    res = {}
    lat = []
    details = []
    for it in items:
        t0 = time.perf_counter()
        try:
            out = recognize(it["utterance"], it.get("context"))
        except Exception as e:  # a crash is treated as a defer, but reported
            out = {"status": "unknown", "reason": f"CRASH {type(e).__name__}: {e}"}
        lat.append((time.perf_counter() - t0) * 1000)
        c = classify(it, out)
        res[c] = res.get(c, 0) + 1
        details.append((c, it, out))
    n = len(items)
    oos = sum(1 for it in items if it["gold"]["kind"] == "out_of_scope")
    print(f"items {n} (split {a.split})   out_of_scope gold {oos}")
    order = ["correct", "clarify_ok", "clarify_cost", "deferred", "clarify_bad", "option_miss", "WRONG"]
    for c in order:
        v = res.get(c, 0)
        print(f"  {c:13s} {v:4d}  {100 * v / max(n, 1):5.1f}%")
    inscope = n - oos
    handled = res.get("correct", 0) + res.get("clarify_ok", 0)
    print(f"  handled locally without AI (correct + clarify_ok) of in-scope: {100 * handled / max(inscope, 1):.1f}%")
    print(f"  + one-tap clarify_cost: {100 * (handled + res.get('clarify_cost', 0)) / max(inscope, 1):.1f}%")
    print(f"  wrong-shown rate of all exec: {100 * res.get('WRONG', 0) / max(1, res.get('WRONG', 0) + res.get('correct', 0)):.2f}%")
    lat.sort()
    if lat:
        print(f"  latency ms p50 {statistics.median(lat):.2f}  p99 {lat[int(0.99 * (len(lat) - 1))]:.2f}  max {lat[-1]:.2f}")
    if a.show and a.split != "test":
        cats = set(a.cats.split(","))
        k = 0
        for c, it, out in details:
            if c in cats and k < a.show:
                k += 1
                print("----", c, it["id"], it["utterance"], "| ctx:", json.dumps(it.get("context"), ensure_ascii=False)[:160])
                print("   gold:", json.dumps(it["gold"], ensure_ascii=False)[:400])
                print("   got :", json.dumps(out, ensure_ascii=False)[:400])
    if a.json:
        json.dump([{"cat": c, "id": it["id"], "out": out} for c, it, out in details], open(a.json, "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
