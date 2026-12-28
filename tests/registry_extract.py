import io, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = r"C:\Users\aaron\Desktop\minion\legion\ui\index.html"
text = io.open(PATH, encoding="utf-8").read()
lines = text.split("\n")

TITLES = {"collective": "Collective", "work": "Work", "members": "Members",
          "contracts": "Contracts", "evidence": "Evidence"}

# 1) transform the views object into the SCREENS registry
out, i, in_views, expect_obj_close = [], 0, False, False
depth = 0
hdr = re.compile(r"^  async (collective|work|members|contracts|evidence)\(\) \{$")
for ln in lines:
    m = hdr.match(ln)
    if m:
        name = m.group(1)
        out.append(f'  {name}: {{ title: "{TITLES[name]}", render: async function() {{')
        in_views = True
        depth = 1  # inside the method body
        continue
    if in_views:
        depth += ln.count("{") - ln.count("}")
        if depth == 0 and ln.strip() == "},":  # method's own close
            out.append("  } },")
            in_views = False
            expect_obj_close = True  # the registry's own }; comes next
            continue
        if depth == 0 and ln.strip() == "};":  # object close
            out.append("} };")
            in_views = False
            continue
    elif expect_obj_close and ln.strip() == "};":
        out.append("} };")  # the views object's close -> registry's close
        expect_obj_close = False
        continue
    out.append(ln)

text = "\n".join(out)

# 2) registry references
text = text.replace("const views = {", "const SCREENS = {")
text = text.replace("await views[state.view]();", "await SCREENS[state.view].render();")

# 3) the deep-link allowlist becomes a registry lookup
text = text.replace(
    'if (v && v !== state.view && ["collective", "work", "members", "contracts", "evidence"].includes(v)) go(v);',
    'if (v && v !== state.view && SCREENS[v]) go(v);')

# 4) nav buttons are GENERATED from the registry
old_nav = '''    <button data-v="collective" class="screen on">Collective</button>
    <button data-v="work" class="screen">Work</button>
    <button data-v="members" class="screen">Members</button>
    <button data-v="contracts" class="screen">Contracts</button>
    <button data-v="evidence" class="screen">Evidence</button>'''
assert old_nav in text, "nav block not found"
text = text.replace(old_nav, '    <div id="screenNav"></div>')

# 5) the generator itself, right after the SCREENS object closes
anchor = "} };\n\n// Work-screen project card"
assert anchor in text, "SCREENS close anchor not found"
gen = '''} };

// THE REGISTRY LAW (v2): the nav rail is generated from SCREENS — a screen
// is one entry here, never a nav edit.
Object.entries(SCREENS).forEach(([id, s]) => {
  const b = document.createElement("button");
  b.className = "screen";
  b.dataset.v = id;
  b.textContent = s.title;
  $("#screenNav").appendChild(b);
});

// Work-screen project card'''
text = text.replace(anchor, gen)

io.open(PATH, "w", encoding="utf-8", newline="\n").write(text)

# verdicts
assert "const SCREENS = {" in text
assert "SCREENS[state.view].render()" in text
assert text.count('title: "Collective"') == 1
assert text.count('title: "Work"') == 1
assert text.count('title: "Members"') == 1
assert text.count('title: "Contracts"') == 1
assert text.count('title: "Evidence"') == 1
assert 'id="screenNav"' in text and "Object.entries(SCREENS)" in text
assert 'views[state.view]' not in text and "const views" not in text
print("registry extraction: 5 screens converted, nav generated, references rewired")
