#!/usr/bin/env python3
"""LEGION Gate 17 — the model trust profile (§12) + Model Development
Education as a testable capability.

The owner's model policy as DATA, enforced at member selection:
  1. a fresh collective wakes with the seeded policy: local preferred,
     open evaluated, claude optional and REFUSING education, proprietary
     optional — visible with per-member tier annotation;
  2. the selection query orders candidates by trust tier (local first,
     open next, optional last) and names every exclusion honestly;
  3. MODEL DEVELOPMENT EDUCATION: a member on a provider that refuses it
     (claude) is NOT selected for education work even when capable;
  4. the owner policy is CHANGEABLE BY THE OWNER: flipping refuses_
     education makes the same member selectable;
  5. a refused tier excludes a member from any work;
  6. every policy change is audited (trust-policy-set), and the policy
     restores to the owner's standing law at the end.
Designation law untouched: the collective brain order is never reordered
by trust (gate13's law stands). Prints GATE-PASS: gate17 on success.

Runs against the LIVE node (policy PATCH restores the seed at the end).
"""
import ast
import json
import os
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

URL = os.environ.get("LEGION_URL", "http://127.0.0.1:8601")
ADMIN = os.environ.get("LEGION_TOKEN", "monkey-army")
steps = []


def check(name, cond, detail=""):
    steps.append((name, bool(cond), detail))
    print(f"  {'✓' if cond else '✗ FAIL'} {name}" + (f" — {detail}" if detail and not cond else ""))
    return bool(cond)


def call(method, path, token=ADMIN, body=None, timeout=60):
    req = urllib.request.Request(URL + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")
    except urllib.error.URLError as e:
        return 0, {"error": str(e)}


def member_ids(sel):
    return [x.get("member_id") for x in sel.get("selected", [])]


def main():
    print(f"Gate 17 — the model trust profile (§12) on {URL}")
    ast.parse(open(os.path.abspath(__file__), encoding="utf-8").read())
    check("gate file parses", True)

    ts = int(time.time())

    # ---- 1. the seeded policy -------------------------------------------
    s, t = call("GET", "/v1/trust")
    entries = {e.get("name"): e for e in (t.get("policy", {}).get("entries") or [])} if s == 200 else {}
    check("trust policy readable (200)", s == 200, str(t)[:120])
    check("seeded: local preferred, open evaluated",
          entries.get("local", {}).get("tier") == "preferred"
          and entries.get("open", {}).get("tier") == "evaluated")
    check("seeded: claude optional and REFUSES education",
          entries.get("claude", {}).get("tier") == "optional"
          and entries.get("claude", {}).get("refuses_education") is True,
          str(entries.get("claude"))[:140])
    check("the law is stated: trust never reorders designation",
          "never reorders" in (t.get("law") or ""))

    # ---- 2. three members, three providers, same capability --------------
    hname = f"gate17-h-{ts}"
    s, hh = call("POST", "/v1/harnesses", ADMIN, {"name": hname})
    _, hl = call("GET", "/v1/harnesses", ADMIN)
    hid = hh.get("harness_id") or next(
        (x.get("id") for x in hl.get("items", []) if x.get("name") == hname), None)
    check("harness stood up", s == 201 and bool(hid and hh.get("credential")))

    def make_member(name, model):
        s, reg = call("POST", "/v1/members/register", hh.get("credential"), {
            "name": name, "harness_id": hid, "member_type": "native",
            "capabilities": ["model-development-education", "gate17"]})
        mid = reg.get("member_id")
        # the brain profile carries the provider (admin-governed resource
        # configuration — PUT /v1/brain/{id}, the gate13 law)
        s2, _ = call("PUT", f"/v1/brain/{mid}", ADMIN, {"primary": model})
        assert s2 == 200, f"brain profile PUT failed: {s2}"
        return mid

    m_local = make_member(f"G17Local-{ts}", "lmstudio/lfm3-omni-2b")
    m_open = make_member(f"G17Open-{ts}", "openrouter:qwen/qwen3-4b")
    m_claude = make_member(f"G17Claude-{ts}", "claude-sonnet-4")
    check("three members assimilated with provider profiles",
          bool(m_local and m_open and m_claude))

    # per-member annotation on the policy view
    s, t2 = call("GET", "/v1/trust")
    ann = {a.get("member_id"): a for a in (t2.get("members") or [])}
    check("policy view annotates each member's tier",
          ann.get(m_local, {}).get("tier") == "preferred"
          and ann.get(m_open, {}).get("tier") == "evaluated"
          and ann.get(m_claude, {}).get("tier") == "optional",
          f"local={ann.get(m_local)} open={ann.get(m_open)} claude={ann.get(m_claude)}")

    # ---- 3. the selection query: education work --------------------------
    s, sel = call("POST", "/v1/selection", ADMIN,
                  {"capability": "model-development-education"})
    ids = member_ids(sel)
    rows = {x.get("member_id"): x for x in (sel.get("selected") or [])}
    excluded = {x.get("member_id"): x for x in (sel.get("excluded") or [])}
    check("education selection: local member ranks 0 (preferred)",
          s == 200 and rows.get(m_local, {}).get("rank") == 0,
          str(rows.get(m_local))[:160])
    check("open member ranks 1 (evaluated), after the local member",
          rows.get(m_open, {}).get("rank") == 1
          and m_open in ids and ids.index(m_open) > ids.index(m_local))
    check("claude member EXCLUDED from education, refusal named",
          m_claude not in ids
          and "education" in (excluded.get(m_claude, {}).get("reason") or ""),
          str(excluded.get(m_claude))[:160])

    # ---- 4. ordinary work: claude is selectable (optional tier) ----------
    s, sel2 = call("POST", "/v1/selection", ADMIN, {"capability": "gate17"})
    ids2 = member_ids(sel2)
    rows2 = {x.get("member_id"): x for x in (sel2.get("selected") or [])}
    check("for ordinary work the claude member IS selectable (optional tier)",
          s == 200 and m_claude in ids2
          and rows2.get(m_claude, {}).get("tier") == "optional"
          and rows2.get(m_claude, {}).get("rank") == 2,
          str(rows2.get(m_claude))[:160])

    # ---- 5. the owner changes the policy ---------------------------------
    s, ch = call("PATCH", "/v1/trust", ADMIN,
                 {"name": "claude", "refuses_education": False,
                  "note": "owner decision (test): education permitted"})
    check("policy PATCH accepted (admin)", s == 200, str(ch)[:140])
    s, sel3 = call("POST", "/v1/selection", ADMIN,
                   {"capability": "model-development-education"})
    ids3 = member_ids(sel3)
    check("after the flip, the claude member is selectable for education",
          m_claude in ids3, str(sel3.get("selected"))[:160])
    s, ch2 = call("PATCH", "/v1/trust", ADMIN, {"name": "claude", "tier": "refused"})
    check("tier change to refused accepted", s == 200)
    s, sel4 = call("POST", "/v1/selection", ADMIN, {"capability": "gate17"})
    excluded4 = {x.get("member_id"): x for x in (sel4.get("excluded") or [])}
    check("a REFUSED tier excludes from ALL work, reason named",
          m_claude not in member_ids(sel4)
          and "refused" in (excluded4.get(m_claude, {}).get("reason") or ""),
          str(excluded4.get(m_claude))[:160])

    # ---- 6. non-admin cannot steer owner policy --------------------------
    s, reg2 = call("POST", "/v1/members/register", hh.get("credential"), {
        "name": f"G17NoPol-{ts}", "harness_id": hid,
        "member_type": "native", "capabilities": ["gate17"]})
    mcred2 = reg2.get("credential")
    s, denied = call("PATCH", "/v1/trust", mcred2, {"name": "local", "tier": "refused"})
    check("a member cannot rewrite owner policy (403)", s == 403, str(denied)[:120])

    # ---- 7. audited, and the standing law restored ------------------------
    s, act = call("GET", "/v1/activity")
    blob = json.dumps(act)
    check("policy changes audited (trust-policy-set)", "trust-policy-set" in blob)
    call("PATCH", "/v1/trust", ADMIN,
         {"name": "claude", "tier": "optional", "refuses_education": True,
          "note": "optional, never preferred — refuses model-development education, a capability Legion values"})
    s, t3 = call("GET", "/v1/trust")
    ent3 = {e.get("name"): e for e in (t3.get("policy", {}).get("entries") or [])}
    check("owner's standing law restored (claude optional, refuses education)",
          ent3.get("claude", {}).get("tier") == "optional"
          and ent3.get("claude", {}).get("refuses_education") is True)
    s, sel5 = call("POST", "/v1/selection", ADMIN,
                   {"capability": "model-development-education"})
    check("the world is back to the law: claude excluded from education again",
          m_claude not in member_ids(sel5))

    passed = sum(1 for _, ok, _ in steps if ok)
    total = len(steps)
    print(f"\nGATE-PASS: gate17 — {passed}/{total} checks green. "
          "The owner's model policy is data, enforced at selection. Made by monkeys 🐒"
          if passed == total else
          f"\nGATE-FAIL: gate17 — {passed}/{total} checks green.")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()


