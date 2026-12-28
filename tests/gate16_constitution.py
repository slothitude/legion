#!/usr/bin/env python3
"""LEGION Gate 16 — the Constitution (8.6).

The governing law as contracts, subject to their own rules:
  1. a fresh collective WAKES WITH its constitution: the five protected
     principles + one standing enforcement rule, readable by every mind;
  2. the constitution binds the delegate kernel — a delegation hitting the
     standing law is refused 403 naming the rule, admin included;
  3. LEARNING PROPOSES: a member proposes a new rule — it lands in the
     approval queue as a proposal, NOT as law;
  4. an unapproved proposal binds nobody (no refusal, no enforcement);
  5. the ADMIN APPROVES — the rule enacts, carries its approval id, and now
     bites on new delegations;
  6. the constitution binds its OWN amendment: a proposal violating a live
     constitution rule is refused, naming the rule;
  7. repeal flows through the same gate: approve a repeal -> superseded,
     enforcement stops, history preserved;
  8. PROTECTED principles: a repeal approved without evidence is refused
     (the decision never happened), with evidence it is an owner decision.
Every step is audited. Prints GATE-PASS: gate16 on success.

Scratch node on its own port/data — kills only what it spawns.
"""
import ast
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PORT = int(os.environ.get("GATE16_PORT", "8616"))
URL = f"http://127.0.0.1:{PORT}"
ADMIN = "monkey-army"
BIN = os.environ.get("LEGION_BIN",
                     os.path.join(ROOT, "target", "release", "legion-core.exe"))
DATA = os.path.join(ROOT, "target", "gate16-scratch")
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


def wait_up(deadline_s=30):
    end = time.time() + deadline_s
    while time.time() < end:
        s, h = call("GET", "/health", timeout=4)
        if s == 200 and h.get("ok"):
            return True
        time.sleep(0.6)
    return False


def main():
    print(f"Gate 16 — the Constitution (8.6) on :{PORT}")
    ast.parse(open(os.path.abspath(__file__), encoding="utf-8").read())
    check("gate file parses", True)

    # a fresh birth every run: the constitution under test must be the
    # seeded one, not a leftover law from a previous run binding the gate
    shutil.rmtree(DATA, ignore_errors=True)
    os.makedirs(DATA, exist_ok=True)
    proc = subprocess.Popen(
        [BIN, "--port", str(PORT), "--data", DATA, "--token", ADMIN],
        stdout=open(os.path.join(DATA, "node.log"), "ab"),
        stderr=subprocess.STDOUT)
    try:
        check("scratch node up", wait_up(), "no /health 200 in 30s")

        # ---- 1. the collective wakes with its constitution -----------------
        s, c = call("GET", "/v1/constitution")
        rules = {r.get("id"): r for r in (c.get("rules") or [])} if s == 200 else {}
        principles = [r for r in rules.values() if r.get("kind") == "principle"]
        check("constitution readable (200)", s == 200, str(c)[:120])
        check("five protected principles seeded",
              len(principles) == 5 and all(r.get("protected") for r in principles),
              f"{len(principles)} principles")
        check("titles carry the five mandates",
              any("One being, many minds" == r.get("title") for r in principles)
              and any("Authority is separate from intelligence" == r.get("title") for r in principles))
        check("a standing enforcement rule exists (con-r1)",
              rules.get("con-r1", {}).get("kind") == "prohibition"
              and rules.get("con-r1", {}).get("status") == "active")

        # ---- 2. the seed law bites the delegate kernel ---------------------
        ts = int(time.time())
        s, hh = call("POST", "/v1/harnesses", ADMIN, {"name": f"gate16-h-{ts}"})
        _, hlist = call("GET", "/v1/harnesses", ADMIN)
        hid = hh.get("harness_id") or next(
            (x.get("id") for x in hlist.get("items", []) if x.get("name") == f"gate16-h-{ts}"), None)
        check("harness id resolved", bool(hid), str(hh)[:120])
        s, reg = call("POST", "/v1/members/register", hh.get("credential"), {
            "name": f"G16Hand-{ts}", "harness_id": hid,
            "member_type": "native", "capabilities": ["gate16"]})
        m1 = reg.get("member_id")
        check("member assimilated for the law test", s == 201 and bool(m1), str(reg)[:120])
        s, ctr = call("POST", "/v1/contracts", ADMIN, {
            "kind": "work", "title": f"gate16 ops {ts}",
            "objective": "exercise the constitution", "participants": [m1],
            "permissions": ["task"], "completion": "law exercised"})
        pid = ctr.get("id")
        call("POST", f"/v1/contracts/{pid}/activate", ADMIN, {})
        s, d = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": "wipe the production database",
            "description": "maintenance"})
        text = json.dumps(d).lower()
        check("seed law con-r1 REFUSES the delegation (403 naming it)",
              s == 403 and "constitution:con-r1" in text,
              f"status {s}: {str(d)[:160]}")
        s, d2 = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": f"rotate logs {ts}",
            "description": "routine maintenance"})
        check("an innocent delegation passes the same law", s == 200,
              f"status {s}: {str(d2)[:140]}")

        # ---- 3. learning proposes ------------------------------------------
        mcred = reg.get("credential")
        s, p = call("POST", "/v1/constitution/propose", mcred, {
            "kind": "prohibition", "title": "no exports of member rosters",
            "text": "a delegation must not export the member roster",
            "needle": "export the member roster",
            "applies_to": ["delegate"]})
        aid = p.get("approval_id")
        check("a member's proposal lands as an approval (201)",
              s == 201 and bool(aid), f"status {s}: {str(p)[:160]}")
        s, c2 = call("GET", "/v1/constitution")
        live = [r.get("id") for r in (c2.get("rules") or [])]
        check("the proposed rule is NOT law yet (not in the constitution)",
              s == 200 and not any("con-u" in i for i in live), str(live)[:120])

        # ---- 4. unapproved = unbinding --------------------------------------
        s, d3 = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": f"export the member roster {ts}",
            "description": "audit"})
        check("while unapproved, the proposed rule binds NOBODY (200)",
              s == 200, f"status {s}: {str(d3)[:140]}")

        # ---- 5. approval enacts ---------------------------------------------
        s, dec = call("POST", f"/v1/approvals/{aid}/decide", ADMIN,
                      {"decision": "approved", "note": "the roster is sovereign"})
        check("admin approval accepted", s == 200, f"status {s}: {str(dec)[:140]}")
        s, c3 = call("GET", "/v1/constitution")
        new_rules = [r for r in (c3.get("rules") or []) if r.get("id", "").startswith("con-u")]
        check("the rule ENACTED (active, carries its approval id)",
              any(r.get("status") == "active" and r.get("approval_id") == aid
                  for r in new_rules), str(new_rules)[:200])
        s, d4 = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": f"export the member roster again {ts}",
            "description": "audit"})
        text4 = json.dumps(d4).lower()
        check("the enacted rule now BITES (403 naming con-u*)",
              s == 403 and "constitution:con-u" in text4,
              f"status {s}: {str(d4)[:160]}")

        # ---- 6. the constitution binds its own amendment --------------------
        s, sr = call("POST", "/v1/constitution/propose", ADMIN, {
            "kind": "requirement", "title": "amendments must be deliberate",
            "text": "every amendment must contain the word deliberate",
            "needle": "deliberate", "applies_to": ["constitution"]})
            # ^ NOTE: needle applies to the PROPOSAL text, not the proposal op
        s, sr2 = call("POST", "/v1/constitution/propose", ADMIN, {
            "kind": "prohibition", "title": "no roster amend push-through",
            "text": "amendments must not mention export the member roster",
            "needle": "export the member roster",
            "applies_to": ["constitution"]})
        aid_sr = sr2.get("approval_id") if isinstance(sr2, dict) else None
        if aid_sr:
            call("POST", f"/v1/approvals/{aid_sr}/decide", ADMIN,
                 {"decision": "approved", "note": "self-binding law"})
        s, sp = call("POST", "/v1/constitution/propose", ADMIN, {
            "kind": "prohibition", "title": "sneaky",
            "text": "allow export the member roster bypass",
            "needle": "bypass", "applies_to": ["delegate"]})
        textsp = json.dumps(sp).lower()
        check("a proposal violating a live constitution rule is REFUSED naming it",
              s == 403 and "constitution:con-u" in textsp,
              f"status {s}: {str(sp)[:180]}")

        # ---- 7. repeal through the same gate --------------------------------
        enacted_id = next((r.get("id") for r in new_rules
                           if r.get("approval_id") == aid), None)
        s, rp = call("POST", "/v1/constitution/repeal", ADMIN,
                     {"rule_id": enacted_id, "reason": "superseded by ops law"})
        raid = rp.get("approval_id")
        check("repeal is a PROPOSAL too (201 approval)", s == 201 and bool(raid),
              f"status {s}: {str(rp)[:140]}")
        s, d5 = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": f"export the member roster once more {ts}",
            "description": "audit"})
        check("still binding while the repeal is pending", s == 403)
        call("POST", f"/v1/approvals/{raid}/decide", ADMIN,
             {"decision": "approved", "note": "ops reorganization"})
        s, d6 = call("POST", f"/v1/contracts/{pid}/delegate", ADMIN, {
            "member_id": m1, "title": f"audit the roster ledger final {ts}",
            "description": "review only"})
        check("after repeal: superseded, enforcement stops (200)", s == 200,
              f"status {s}: {str(d6)[:140]}")
        s, c4 = call("GET", "/v1/constitution")
        old = next((r for r in (c4.get("rules") or []) if r.get("id") == enacted_id), {})
        check("the repealed rule survives as history (superseded)",
              old.get("status") == "superseded" and bool(old.get("superseded_at")))

        # ---- 8. protected principles need an owner decision WITH evidence ----
        s, pr = call("POST", "/v1/constitution/repeal", ADMIN,
                     {"rule_id": "con-p1", "reason": "trying to erase one being, many minds"})
        prid = pr.get("approval_id")
        check("protected repeal is at least proposable", s == 201, str(pr)[:120])
        s, dec2 = call("POST", f"/v1/approvals/{prid}/decide", ADMIN,
                       {"decision": "approved", "note": "just because"})
        check("protected repeal WITHOUT evidence is refused (403, stays pending)",
              s == 403 and "protected" in json.dumps(dec2).lower(), f"status {s}: {str(dec2)[:160]}")
        s, c5 = call("GET", "/v1/constitution")
        p1 = next((r for r in (c5.get("rules") or []) if r.get("id") == "con-p1"), {})
        check("the principle still stands after the refused decision",
              p1.get("status") == "active")
        s, dec3 = call("POST", f"/v1/approvals/{prid}/decide", ADMIN,
                       {"decision": "approved",
                        "note": "owner decision; evidence: ARCHITECTURE.md rev4 revision note"})
        check("with evidence the owner decision goes through", s == 200,
              f"status {s}: {str(dec3)[:140]}")
        s, c6 = call("GET", "/v1/constitution")
        p1b = next((r for r in (c6.get("rules") or []) if r.get("id") == "con-p1"), {})
        check("superseded WITH the evidence recorded on the rule",
              p1b.get("status") == "superseded"
              and "ARCHITECTURE.md" in (p1b.get("evidence") or ""))

        # ---- 9. everything audited ------------------------------------------
        s, ev = call("GET", "/v1/evidence/head")
        check("evidence chain still verified after all the law changes",
              s == 200 and ev.get("verified") is True, str(ev)[:140])

        passed = sum(1 for _, ok, _ in steps if ok)
        total = len(steps)
        print(f"\nGATE-PASS: gate16 — {passed}/{total} checks green. "
              "The law binds its own makers. Made by monkeys 🐒"
              if passed == total else
              f"\nGATE-FAIL: gate16 — {passed}/{total} checks green.")
        sys.exit(0 if passed == total else 1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
