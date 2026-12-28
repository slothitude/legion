import json, sys, urllib.request

PROMPT = """REVIEW this batch of changes to LEGION (single-binary Rust HTTP server + baked-in single-file HTML GUI):

1. GUI popup fix: .hidden{display:none} was declared BEFORE .modal-back{display:flex} - same specificity, later rule won, Settings modal could never visually close (operator locked out for hours). Fix: .modal-back.hidden{display:none !important}. Verified with an in-page probe (modal className + elementFromPoint stamped every second) and a real CDP click on Close.
2. Sovereign-host auth: GUI used to send a stored localStorage token on every call; after server hardening (bad token = 401), a stale token locked the owner out. Fix: on loopback hostnames the GUI never sends the token (loopback trust is the credential); 401 on sovereign host clears the stored token and retries tokenless. Non-loopback hosts still send the token. Server unchanged: wrong credential presented from loopback still 401s.
3. Removed ALL window.prompt/alert from the GUI (they froze the page); toast strip for failures; task fail/breach/evidence carry inline inputs or honest defaults like "(failed via Control Centre - no reason given)".
4. GET /?settings=1 strips the modal's hidden class server-side (no client JS in the path).
5. Connector daemon subscribes to unauthenticated SSE /v1/events, wakes on mail - inbox delivery 0.8-1.2s vs 30s poll.
6. Member sweep: suspended 131 stale test members (reversible), kept 11 alive + all revoked, nothing online touched.

Answer: (a) holes in the sovereign-host/401-self-heal law (CSRF from a LAN page against loopback? hostile localhost page?); (b) is the !important fix sound or a smell - better root fix?; (c) risks of removing all prompts for the audit trail; (d) top 3 things missing to call this GUI operator-ready."""

body = json.dumps({
    "model": "qwen4-fast",
    "messages": [
        {"role": "system", "content": "You are a harsh senior code reviewer. Be specific, bullets only, max 400 words."},
        {"role": "user", "content": PROMPT},
    ],
    "temperature": 0.2,
}).encode()

req = urllib.request.Request("http://192.168.0.33:8180/v1/chat/completions",
                             data=body, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=240) as r:
    out = json.loads(r.read().decode())
print(out["choices"][0]["message"]["content"])

