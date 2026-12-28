#!/usr/bin/env python3
"""LEGION Gate 18 — the connector inbox subscription (§2.5/2.6 bus tail).

The connector daemon (monkey_member.py) no longer delivers mail only on its
poll heartbeat: an SSE reader on the node's event stream trips an inbox bell
so the mailbox is checked the MOMENT an event naming the member fires.

Proof, end to end with real processes:
  1. two members assimilated through the connector (register subcommand);
  2. the admin grants the sender the message permission (default deny);
  3. the listener's daemon runs with a 30s poll interval;
  4. mail is sent; the daemon must PRINT it in well under the interval —
     only the subscription bell explains a fast arrival;
  5. the daemon keeps heartbeating (presence reported) while listening.
Poll-only delivery is the backstop, never a lie: since= remains the truth.
Prints GATE-PASS: gate18 on success.

Scratch processes only — the gate kills what it spawns.
"""
import ast
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

URL = os.environ.get("LEGION_URL", "http://127.0.0.1:8601")
ADMIN = os.environ.get("LEGION_TOKEN", "monkey-army")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONNECTOR = os.path.join(ROOT, "monkey_member.py")
PY = sys.executable
steps = []


def check(name, cond, detail=""):
    steps.append((name, bool(cond), detail))
    print(f"  {'✓' if cond else '✗ FAIL'} {name}" + (f" — {detail}" if detail and not cond else ""))
    return bool(cond)


def call(method, path, token=ADMIN, body=None, timeout=30):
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


def run_connector(args, home):
    return subprocess.run(
        [PY, CONNECTOR, *args, "--url", URL, "--home", home],
        capture_output=True, text=True, timeout=60)


def main():
    print(f"Gate 18 — the connector inbox subscription on {URL}")
    ast.parse(open(os.path.abspath(__file__), encoding="utf-8").read())
    check("gate file parses", True)
    ast.parse(open(CONNECTOR, encoding="utf-8").read())
    check("connector parses (SseWake wired)", True)

    ts = int(time.time())
    s, hh = call("POST", "/v1/harnesses", ADMIN, {"name": f"gate18-h-{ts}"})
    _, hl = call("GET", "/v1/harnesses", ADMIN)
    hid = hh.get("harness_id") or next(
        (x.get("id") for x in hl.get("items", []) if x.get("name") == f"gate18-h-{ts}"), None)
    hcred = hh.get("credential")
    check("harness stood up", s == 201 and bool(hid and hcred))

    # ---- 1. two monkeys through the CONNECTOR -----------------------------
    homes = {}
    mids = {}
    creds = {}
    for role in ("sender", "listener"):
        home = os.path.join(ROOT, "target", f"gate18-{role}-{ts}")
        os.makedirs(home, exist_ok=True)
        homes[role] = home
        r = run_connector(["register", "--name", f"G18{role.capitalize()}-{ts}",
                           "--harness-cred", hcred, "--harness-id", hid,
                           "--capabilities", "gate18"],
                          home)
        state_path = os.path.join(home, "legion_member.json")
        ok = r.returncode == 0 and os.path.exists(state_path)
        check(f"connector registered the {role}", ok,
              f"rc={r.returncode} out={r.stdout[:120]} err={r.stderr[:120]}")
        state = json.load(open(state_path))
        mids[role] = state.get("member_id")
        creds[role] = state.get("credential")

    # ---- 2. default deny: the admin grants sender -> listener message -----
    s, _ = call("POST", "/v1/permissions", ADMIN, {
        "from": mids["sender"], "to": mids["listener"], "action": "message", "allow": True})
    check("admin granted the message permission", s in (200, 201), f"status {s}")

    # ---- 3. the listener's daemon: 30s poll, SSE bell armed ---------------
    log = open(os.path.join(homes["listener"], "daemon.log"), "ab")
    daemon = subprocess.Popen(
        [PY, CONNECTOR, "daemon", "--url", URL, "--home", homes["listener"],
         "--interval", "30", "--presence", "online"],
        stdout=log, stderr=subprocess.STDOUT)
    try:
        time.sleep(6)  # heartbeat + sse subscription
        dlog = open(os.path.join(homes["listener"], "daemon.log"), "rb").read().decode("utf-8", "replace")
        check("daemon heartbeats and arms the bell",
              "presence" in dlog and "inbox subscription live" in dlog, dlog[:200])

        # ---- 4. the stopwatch: mail must arrive WELL under the interval ----
        t0 = time.time()
        s, sent = call("POST", "/v1/messages", creds["sender"], {
            "from": mids["sender"], "to": mids["listener"],
            "type": "member.hello", "payload": {"text": f"bus tail bell {ts}"}})
        check("the sender's mail accepted (201)", s == 201, f"status {s}: {str(sent)[:120]}")

        deadline = time.time() + 15
        got = None
        while time.time() < deadline:
            dlog = open(os.path.join(homes["listener"], "daemon.log"), "rb").read().decode("utf-8", "replace")
            if f"bus tail bell {ts}" in dlog:
                got = time.time() - t0
                break
            time.sleep(0.4)
        elapsed = got if got is not None else 999
        check(f"mail delivered through the bell in {elapsed:.1f}s (< 10s; the poll alone would wait 30s)",
              elapsed < 10, "no delivery within 15s" if got is None else "")
        check("the bell actually rang (inbox bell logged)",
              "inbox bell" in open(os.path.join(homes["listener"], "daemon.log"), "rb").read().decode("utf-8", "replace"))
    finally:
        daemon.terminate()
        try:
            daemon.wait(timeout=8)
        except Exception:
            daemon.kill()

    passed = sum(1 for _, ok, _ in steps if ok)
    total = len(steps)
    print(f"\nGATE-PASS: gate18 — {passed}/{total} checks green. "
          "The mail sings, the monkey listens. Made by monkeys 🐒"
          if passed == total else
          f"\nGATE-FAIL: gate18 — {passed}/{total} checks green.")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
