import io, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = r"C:\Users\aaron\Desktop\minion\legion\ui\index.html"
text = io.open(PATH, encoding="utf-8").read()

PAIRS = [
    ("—â€\x9dâ€\x9d", "└"),   # sub-line indicator (540, 1092)
    ("—â€\xa0â€™", "→"),      # history event separator (707, 949)
    ("—â€\xa0Â³", "└"),       # kids sub-item (967)
    ("—â€\xa0‘", "†"),        # supersedes dagger (618)
]
for old, new in PAIRS:
    n = text.count(old)
    text = text.replace(old, new)
    print(f"{new!r}: {n} replaced")

io.open(PATH, "w", encoding="utf-8", newline="\n").write(text)

debris = []
for i, l in enumerate(text.splitlines()):
    hits = re.findall(r"[ÃÂâ][\u0080-\u00ff\u20ac]", l)
    if hits:
        debris.append((i + 1, hits, l.strip()[:80]))
assert not debris, f"debris survived: {debris[:10]}"
for probe in ("the collective is greater than one — made by monkeys 🐵",
              "LEGION — Control Centre",
              "● admin by this machine",
              "○ the collective is not answering",
              "≥ 80%", "≠ permission", "✓", "✗", "▸", "▾", "🔒", "†", "·", "×", "•", "└", "→"):
    assert probe in text, f"MISSING: {probe!r}"
print("mojibake: ZERO debris lines — every glyph verified, the UI voice is clean")
