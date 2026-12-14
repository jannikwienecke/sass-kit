"""Local candidates -> Jev picks one or 'none'. Caches every API answer so scoring can be redone offline.
Usage: TYPESAFE_API_KEY=... python3 eval/jev_run.py [--split dev|test|all] [--limit N] [--workers 8] [--dry] testsets/*.jsonl
Without a key (and not --dry) it stops. --dry prints one request body and exits."""
import json, sys, os, time, argparse, hashlib, threading, urllib.request, urllib.error, statistics
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from eval.score import split_of, norm
from eval.render import render, context_summary, day
from nlu.candidates import candidates
from nlu import recognizer as R

URL = os.environ.get("TYPESAFE_BASE_URL", "https://api.typesafe.ai").rstrip("/") + "/v1/systemone"
MODEL = os.environ.get("JEV_MODEL", "jev-1.14.0")  # pinned version (never jev-latest in production)
TODAY = "2026-12-14"
K = 8  # compact high-recall shortlist reduces option dilution & latency
NONE = "Z_none"
INSTR = ("A dispatcher in a German transport-management app typed `user_request_german` (it may contain typos, "
         "dialect, spoken-out numbers or names). `context` shows the open screen, the selected record and earlier turns. "
         "Pick the option that does exactly what the user asked: same action, same records, same filters, same dates. "
         "If an option adds, drops or changes any filter, negation, record, date or value, it is wrong. "
         "If the request is ambiguous, refers to something not listed, or no option matches exactly, pick "
         f"{NONE}.")
COVER = ("Does at least one option in `options` do exactly what `user_request_german` asks, with nothing added, dropped "
         "or changed? Answer no if the request is ambiguous or outside what the options can do.")
UNACC = ("Does `user_request_german` contain any constraint, negation, date, entity, or instruction that is missing "
         "from or contradicted by the best matching option?")
MODE_INSTR = "Classify `user_request_german` given `options` and `context`."
MODE_CRIT = {
    "single_clear": "Exactly one option in `options` matches the request completely and unambiguously",
    "ambiguous": "Multiple options are plausible or a name/date/role is ambiguous and needs clarification",
    "out_of_scope": "The request is outside transport management (weather, traffic, fuel, SMS/email, export, reminders)",
    "missing": "The request is in scope for TMS but none of the listed options expresses it accurately",
}
lock = threading.Lock()


def build(it):
    cands, _ = candidates(it["utterance"], it.get("context"), k=K)
    keys = [f"c{i+1:02d}" for i in range(len(cands))]
    crit = {k: render(c) for k, c in zip(keys, cands)}
    crit[NONE] = "None of the options matches exactly / unclear / not possible here"
    state = {"today": day(TODAY) + "2026", "user_request_german": it["utterance"], "context": context_summary(it.get("context"))}
    body = {"model": MODEL, "state": state, "questions": {
        "pick": {"type": "choice", "instructions": INSTR, "criteria": crit},
        "covered": {"type": "noul", "instructions": {"options": list(crit.values())[:-1], "question": COVER}},
        "unaccounted": {"type": "noul", "instructions": {"options": list(crit.values())[:-1], "question": UNACC}},
        "mode": {"type": "choice", "instructions": MODE_INSTR, "criteria": MODE_CRIT},
    }}
    return body, dict(zip(keys, cands))


def call(body, key, tries=1, timeout_s=0.9):
    """Interactive mode uses tries=1 and a tight deadline (INV8: never retry into a second sample)."""
    data = json.dumps(body, ensure_ascii=False).encode()
    for a in range(tries):
        req = urllib.request.Request(URL, data=data, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as r:
                out = json.load(r)
            out["_ms"] = (time.perf_counter() - t0) * 1000
            return out
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            return {"_error": e.code, "_msg": msg}
        except Exception as e:
            return {"_error": "timeout_or_net", "_msg": str(e)[:300]}


def golds(it):
    g = it["gold"]
    if g["kind"] == "plan":
        return [norm(g["plan"])] + [norm(x) for x in it.get("acceptable", [])]
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--split", default="all")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--cache", default="eval/jev_cache.jsonl")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    items = [json.loads(l) for f in a.files for l in open(f) if l.strip()]
    if a.split != "all":
        items = [it for it in items if split_of(it["id"]) == a.split]
    if a.limit:
        items = items[:a.limit]
    if a.dry:
        print(json.dumps(build(items[0])[0], ensure_ascii=False, indent=1)); return
    key = os.environ.get("TYPESAFE_API_KEY") or "proxy-injected"
    cache = {}
    if os.path.exists(a.cache):
        for l in open(a.cache):
            d = json.loads(l); cache[d["h"]] = d["resp"]

    def work(it):
        body, cmap = build(it)
        h = hashlib.sha1(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        resp = cache.get(h)
        if resp is None or "_error" in resp:
            resp = call(body, key)
            with lock, open(a.cache, "a") as f:
                f.write(json.dumps({"h": h, "id": it["id"], "resp": resp}, ensure_ascii=False) + "\n")
        return it, cmap, resp

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(work, items))
    score(res)


def score(res):
    errs = [r for _, _, r in res if "_error" in r]
    if errs:
        print(f"API errors: {len(errs)}; first: {errs[0]}")
    res = [x for x in res if "_error" not in x[2]]
    if not res:
        return
    models = {r.get("model") for _, _, r in res}
    c = {"right": 0, "wrong": 0, "none_ok": 0, "none_miss": 0}
    by = {}
    lat = []
    for it, cmap, r in res:
        lat.append(r["_ms"])
        pick = r["answers"]["pick"]["choice"]
        cov = r["answers"]["covered"]["noul"]
        g = golds(it)
        avail = any(norm(p) in g for p in cmap.values())
        bucket = it["gold"]["kind"] if it["gold"]["kind"] != "plan" else ("plan_in_cands" if avail else "plan_not_in_cands")
        strict = R.recognize(it["utterance"], it.get("context"))
        sp = strict.get("plan") if strict["status"] == "exec" else None
        if pick == NONE or pick not in cmap:
            out = "none_miss" if avail else "none_ok"
        else:
            out = "right" if norm(cmap[pick]) in g else "wrong"
        c[out] += 1
        b = by.setdefault(bucket, {"n": 0, "right": 0, "wrong": 0, "none": 0})
        b["n"] += 1
        b["right" if out == "right" else "wrong" if out == "wrong" else "none"] += 1
        it["_jev"] = {"out": out, "cov": cov, "pick_is_strict": sp is not None and pick in cmap and norm(cmap[pick]) == norm(sp),
                      "strict_ok": sp is not None and norm(sp) in g, "strict_exec": sp is not None}
    n = len(res)
    print(f"items {n}; model(s) {models}")
    for k, v in c.items():
        print(f"  {k:10s} {v:4d} {100*v/n:5.1f}%")
    for k, b in sorted(by.items()):
        print(f"  {k:18s} n={b['n']:4d} right {b['right']:4d} wrong {b['wrong']:4d} none {b['none']:4d}")
    # policies
    for t in (0.0, 0.5, 0.8, 0.9, 0.95):
        ok = wr = 0
        for it, _, _ in res:
            j = it["_jev"]
            if j["out"] in ("right", "wrong") and j["cov"] >= t:
                ok += j["out"] == "right"; wr += j["out"] == "wrong"
        print(f"  pick and covered>={t:.2f}: executed {ok+wr} ({100*(ok+wr)/n:.1f}%), right {ok}, WRONG {wr} ({100*wr/n:.2f}% of items)")
    ok = wr = 0
    for it, _, _ in res:
        j = it["_jev"]
        if j["pick_is_strict"]:
            ok += j["strict_ok"]; wr += not j["strict_ok"]
    print(f"  strict exec AND Jev agrees: executed {ok+wr} ({100*(ok+wr)/n:.1f}%), right {ok}, WRONG {wr} ({100*wr/n:.2f}%)")
    lat.sort()
    print(f"  Jev latency ms p50 {lat[len(lat)//2]:.0f} p95 {lat[int(len(lat)*.95)]:.0f} max {lat[-1]:.0f}")


if __name__ == "__main__":
    main()
