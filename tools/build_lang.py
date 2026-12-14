#!/usr/bin/env python3
"""Beacon language tool.

  python tools/build_lang.py extract        write lang/en/*.json from Beacon.ahk and content.ahk
  python tools/build_lang.py build          write lang_<code>.ahk for every folder in lang/ except en
  python tools/build_lang.py import <code> <FuncName> <file>
                                            merge an aligned translation list into lang/<code>/<FuncName>.json

English lives in the .ahk source.  lang/en/ is a generated catalogue of every
translatable unit.  lang/<code>/ holds translations keyed by the English text,
so they survive edits to the English source; anything missing falls back to
English at run time.

Unit shapes
  line  : "English text"                     -> "Translated text"
  row   : ["Command", "Description"]         -> ["Command", "Description"]
          The command stays in canonical English key names (Ctrl + Shift + N)
          unless the localized application really uses a different key.
          A command starting with "=" is displayed exactly as written.
"""
import json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG = os.path.join(ROOT, "lang")
ROW_RE = re.compile(r"^(\s*)(.{1,100}):\s{2,}(.+)$")
ROW_RE2 = re.compile(r"^(\s*)(.{1,100}):\s*(.+)$")

# Port of Beacon_LooksLikeShortcutCommand() in Beacon.ahk.  Keep the two in step:
# a line is a shortcut row only when Beacon itself would format it as one.
_LOOKS = [re.compile(x, re.I) for x in [
    r"^(Ctrl|Control|Alt|Shift|Windows key|Windows \+|Win \+|WinKey|Insert|Caps ?Lock|Narrator|NVDA|JAWS|MAGic Key|SN Key|Right Ctrl|Left Ctrl|Numpad|Num Lock|Num [0-9+\-*/.]|F[1-9][0-2]?|PrtScn|Print Screen|AppsKey)(\b|$|[^A-Za-z0-9_])",
    r"^(Up|Down|Left|Right|Arrow|Home|End|Page Up|Page Down|Up/Down|Left/Right|Backspace|Delete|Esc|Escape|Enter|Tab|Space|Spacebar|Space bar|Any key|Mouse click|Touch|Click then drag|Scroll wheel|Drag title bar|Drag edge|Click X on OSK window|Microphone button)\b",
    r"^(Say\s+|'[^']+'|\[[^\]]+\])",
    r"^(Get|Set|Clear)-[A-Za-z]",
    r"^(Press|Hold)\s+",
    r"^(Click the|Click column|Middle-click|Double-click|Mouse selection)\b",
    r"^Windows$",
    r"^(Plus \(\+\)|Minus \(-\)|Num[+-]|Number \+ Enter|[+\-*/%#!\[\]]|[A-Z],|[A-Z]\s+or\b|[A-Z]\s+\+\s+[A-Z])",
    r"^([A-Z0-9?]{1,3}|[A-Z][0-9]|[0-9]-[0-9]|F[1-9][0-2]?)(\s*/|\s*\(|$)",
]]

def looks_like_shortcut(command):
    c = command.strip()
    if c.startswith("--"):
        return False
    m = re.match(r"^-\s+(.+)$", c)
    if m:
        return looks_like_shortcut(m.group(1))
    if re.fullmatch(r"(Tip|Tips|Note|Use|See|Key|Keys|Ex|eg)", c, re.I):
        return False
    return any(r.search(c) for r in _LOOKS)

def split_row(line):
    m = ROW_RE.match(line) or ROW_RE2.match(line)
    if not m:
        return None
    cmd, desc = m.group(2).strip(), m.group(3).strip()
    if not cmd or not desc or not looks_like_shortcut(cmd):
        return None
    return [cmd, desc]
SEP = "\t"

def ahk_unescape(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "`" and i + 1 < len(s):
            n = s[i + 1]
            out.append({"n": "\n", "t": "\t", "r": "\r"}.get(n, n))
            i += 2
        else:
            out.append(c); i += 1
    return "".join(out)

def ahk_escape(s):
    return (s.replace("`", "``").replace('"', '`"').replace("\r", "").replace("\n", "`n")
             .replace("\t", "`t").replace(";", "`;"))

STR = r'"((?:[^"`]|`.)*)"'

def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8-sig") as f:
        return f.read()

def content_functions():
    """Returns {func_name: [text lines of the English guide]} in source order."""
    funcs = collections.OrderedDict()
    cur = None
    for line in read("content.ahk").splitlines():
        m = re.match(r"^(Get[A-Za-z0-9_]*Content)\(\)\s*\{", line)
        if m:
            cur = m.group(1); funcs[cur] = []; continue
        if cur is None:
            continue
        if line.startswith("}"):
            cur = None; continue
        m = re.match(r'^\s*content\s*(?::=|\.=)\s*(.*)$', line)
        if not m:
            continue
        expr = m.group(1)
        h = re.match(r'^FormatHeader\(' + STR + r'\)\s*$', expr)
        if h:
            title = ahk_unescape(h.group(1)).upper()
            funcs[cur].append("\n===============================================\n      " + title
                              + "\n===============================================\n\n")
            continue
        parts = re.findall(STR, expr)
        rest = re.sub(STR, "", expr).replace(".", "").strip()
        if rest:
            raise SystemExit("Unparsed content expression in %s: %s" % (cur, line))
        funcs[cur].append("".join(ahk_unescape(p) for p in parts))
    return funcs

def units_of(text):
    """Splits guide text into translatable units, in order, without duplicates."""
    seen, units = set(), []
    for line in text.split("\n"):
        t = line.strip()
        if not t or re.fullmatch(r"=+", t):
            continue
        unit = split_row(line) or t
        key = SEP.join(unit) if isinstance(unit, list) else unit
        if key in seen:
            continue
        seen.add(key); units.append(unit)
    return units

def ui_strings():
    src = read("Beacon.ahk")
    found = collections.OrderedDict()
    for m in re.finditer(r'\bL10n\(' + STR, read("i18n.ahk")):
        if ahk_unescape(m.group(1)).strip():
            found.setdefault(ahk_unescape(m.group(1)), True)
    def add(s):
        s = ahk_unescape(s)
        if s.strip():
            found.setdefault(s, True)
    # T("...") calls
    for m in re.finditer(r'\bL10n\(' + STR, src):
        add(m.group(1))
    # Menu labels
    ms = src[src.index("Global MenuStructure := ["):]
    ms = ms[:ms.index("\n]\n") if "\n]\n" in ms else len(ms)]
    for m in re.finditer(r'\[\s*' + STR + r'\s*,', ms):
        add(m.group(1))
    # Guide titles, descriptions and action button labels
    for m in re.finditer(r'"(?:title|description|label)"\s*,\s*' + STR, src):
        add(m.group(1))
    # Always-available command descriptions for Announce Commands
    for m in re.finditer(r'Beacon_AddGlobalCommand\(commands,\s*' + STR + r'\s*,\s*' + STR + r'\)', src):
        add(m.group(2))
    return list(found)

def dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=0 if isinstance(data, list) else 1)
        f.write("\n")

def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def extract():
    funcs = content_functions()
    total = 0
    for name, chunks in funcs.items():
        u = units_of("".join(chunks))
        total += len(u)
        dump(os.path.join(LANG, "en", name + ".json"), u)
    ui = ui_strings()
    dump(os.path.join(LANG, "en", "_ui.json"), ui)
    print("extracted %d guide functions, %d units, %d interface strings" % (len(funcs), total, len(ui)))
    return funcs

def key_of(unit):
    return SEP.join(unit) if isinstance(unit, list) else unit

def import_aligned(code, name, path):
    en = load(os.path.join(LANG, "en", name + ".json"))
    tr = load(path)
    if en is None:
        raise SystemExit("No English catalogue for " + name)
    if len(en) != len(tr):
        raise SystemExit("%s: %d English units but %d translations" % (name, len(en), len(tr)))
    out_path = os.path.join(LANG, code, name + ".json")
    merged = load(out_path, {}) or {}
    for e, t in zip(en, tr):
        if t is None or t == "" or t == []:
            continue
        if isinstance(e, list) != isinstance(t, list):
            raise SystemExit("%s: shape mismatch at %r -> %r" % (name, e, t))
        if isinstance(t, list) and len(t) != 2:
            raise SystemExit("%s: row needs [command, description]: %r" % (name, t))
        merged[key_of(e)] = t
    dump(out_path, merged)
    print("%s/%s: %d of %d units translated" % (code, name, len(merged), len(en)))

def build_language(code, funcs_units, ui):
    folder = os.path.join(LANG, code)
    report, maps = [], collections.OrderedDict()

    # Guide maps
    occurrences = collections.defaultdict(list)   # english key -> [(func, translation or None)]
    for name, units in funcs_units.items():
        tr = load(os.path.join(folder, name + ".json"), {}) or {}
        done = 0
        stale = [k for k in tr if k not in {key_of(u) for u in units}]
        for u in units:
            k = key_of(u)
            t = tr.get(k)
            if t is not None:
                done += 1
            occurrences[k].append((name, t, isinstance(u, list)))
        report.append("%-45s %4d / %4d%s" % (name, done, len(units),
                      "   (%d stale entries)" % len(stale) if stale else ""))

    common = collections.OrderedDict()
    per_guide = collections.defaultdict(collections.OrderedDict)
    for k, occ in occurrences.items():
        translations = [json.dumps(t, ensure_ascii=False) for _, t, _ in occ if t is not None]
        if not translations:
            continue
        is_row = occ[0][2]
        unanimous = len(set(translations)) == 1
        complete = len(translations) == len(occ)
        if unanimous and (complete or not is_row):
            common[k] = next(t for _, t, _ in occ if t is not None)
        else:
            for name, t, _ in occ:
                if t is not None:
                    per_guide[name][k] = t

    ui_tr = load(os.path.join(folder, "_ui.json"), {}) or {}
    ui_map = collections.OrderedDict((s, ui_tr[s]) for s in ui if ui_tr.get(s))
    report.insert(0, "%-45s %4d / %4d" % ("Interface text", len(ui_map), len(ui)))
    keys = load(os.path.join(folder, "_keys.json"), []) or []
    keys = sorted(keys, key=lambda p: -len(p[0]))

    def value(t):
        return SEP.join(t) if isinstance(t, list) else t

    L = []
    L.append("; GENERATED FILE - do not edit.  Source: lang\\%s\\*.json, built by tools\\build_lang.py" % code)
    L.append("")
    L.append("Beacon_LangRegister_%s() {" % code)
    L.append("    global Beacon_LangRegistry")
    L.append('    Beacon_LangRegistry["%s|#ui"] := Beacon_Lang_%s__UI' % (code, code))
    L.append('    Beacon_LangRegistry["%s|#keys"] := Beacon_Lang_%s__Keys' % (code, code))
    L.append('    Beacon_LangRegistry["%s|#common"] := Beacon_Lang_%s__Common' % (code, code))
    for name in per_guide:
        L.append('    Beacon_LangRegistry["%s|%s"] := Beacon_Lang_%s_%s' % (code, name, code, name))
    L.append("}")

    def emit_map(fn, mapping):
        L.append("")
        L.append("%s() {" % fn)
        L.append("    m := Map()")
        for k, t in mapping.items():
            L.append('    m["%s"] := "%s"' % (ahk_escape(k), ahk_escape(value(t))))
        L.append("    return m")
        L.append("}")

    emit_map("Beacon_Lang_%s__UI" % code, ui_map)
    L.append("")
    L.append("Beacon_Lang_%s__Keys() {" % code)
    L.append("    k := []")
    for en, loc in keys:
        L.append('    k.Push(["%s", "%s"])' % (ahk_escape(en), ahk_escape(loc)))
    L.append("    return k")
    L.append("}")
    emit_map("Beacon_Lang_%s__Common" % code, common)
    for name, mapping in per_guide.items():
        emit_map("Beacon_Lang_%s_%s" % (code, name), mapping)

    with open(os.path.join(ROOT, "lang_%s.ahk" % code), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write("\n".join(L) + "\n")
    write_pack(code, ui_map, keys, common, per_guide, value)
    with open(os.path.join(folder, "coverage.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("Translation coverage for '%s' (translated units / total units)\n\n" % code)
        f.write("\n".join(report) + "\n")
    done = sum(1 for k, occ in occurrences.items() if any(t is not None for _, t, _ in occ))
    print("%s: interface %d/%d, guide units %d/%d, common %d, guide-specific maps %d"
          % (code, len(ui_map), len(ui), done, len(occurrences), len(common), len(per_guide)))

# Display names for the language list.  The pack carries its own name, so a
# language added later needs no change to Beacon itself.
PACK_NAMES = {
    "es": "Español (Spanish)", "fr": "Français (French)", "de": "Deutsch (German)",
    "pt": "Português (Portuguese)", "it": "Italiano (Italian)",
}
PACK_FORMAT = 1
PACK_DIR = os.path.join(ROOT, "lang-packs")
PACK_URL = "https://raw.githubusercontent.com/eyetechanalytics/Beacon/main/languages/%s.beaconlang"

def pack_escape(s):
    return s.replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")

def write_pack(code, ui_map, keys, common, per_guide, value):
    """lang-packs/<code>.beaconlang: the same data as lang_<code>.ahk, as a data
    file Beacon can download and load without being rebuilt.

    Line 1 is the format marker, then "name<TAB>value" header lines, then
    sections.  A section starts with a line "\x1e<section name>"; each entry is
    "english\x1ftranslation" with backslash, CR and LF escaped."""
    import hashlib, datetime
    version_file = os.path.join(LANG, code, "_pack_version.txt")
    body = []
    def section(name, pairs):
        body.append("\x1e" + name)
        for k, v in pairs:
            body.append(pack_escape(k) + "\x1f" + pack_escape(v))
    section("#ui", ui_map.items())
    section("#keys", keys)
    section("#common", ((k, value(t)) for k, t in common.items()))
    for name, mapping in per_guide.items():
        section(name, ((k, value(t)) for k, t in mapping.items()))
    body_text = "\n".join(body) + "\n"
    digest = hashlib.sha256(body_text.encode("utf-8")).hexdigest()
    # The pack version only goes up when the content changes.
    version, last = 1, ""
    if os.path.exists(version_file):
        parts = open(version_file, encoding="utf-8").read().split()
        if len(parts) == 2:
            version, last = int(parts[0]), parts[1]
            if last != digest:
                version += 1
    if last != digest:
        with open(version_file, "w", encoding="utf-8") as f:
            f.write("%d %s\n" % (version, digest))
    head = ["BeaconLanguagePack\t%d" % PACK_FORMAT, "code\t" + code,
            "name\t" + PACK_NAMES.get(code, code), "version\t%d" % version,
            "beacon\t" + beacon_version(), ""]
    os.makedirs(PACK_DIR, exist_ok=True)
    path = os.path.join(PACK_DIR, code + ".beaconlang")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head) + "\n" + body_text)

def beacon_version():
    m = re.search(r'Global Beacon_Version := "([^"]+)"', read("Beacon.ahk"))
    return m.group(1) if m else "0"

def write_pack_index():
    """lang-packs/index.txt: one line per pack, read by Beacon's "Get more languages" window.
    code <TAB> name <TAB> pack version <TAB> minimum Beacon version <TAB> size <TAB> sha256 <TAB> url"""
    import hashlib
    if not os.path.isdir(PACK_DIR):
        return
    lines = ["BeaconLanguageIndex\t%d" % PACK_FORMAT]
    for fn in sorted(os.listdir(PACK_DIR)):
        if not fn.endswith(".beaconlang"):
            continue
        raw = open(os.path.join(PACK_DIR, fn), "rb").read()
        head = dict(l.split("\t", 1) for l in raw.decode("utf-8").split("\n\n", 1)[0].split("\n")[1:])
        lines.append("\t".join([head["code"], head["name"], head["version"], head["beacon"],
                                str(len(raw)), hashlib.sha256(raw).hexdigest(), PACK_URL % head["code"]]))
    with open(os.path.join(PACK_DIR, "index.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("language packs: %d in lang-packs" % (len(lines) - 1))
    write_selftest_pack()

def write_selftest_pack():
    """test-builds/selftest-pack: the Spanish pack under the made-up code "zz", so
    "Beacon.exe /testlang" can install a pack and compare it with built-in Spanish."""
    import hashlib
    src = os.path.join(PACK_DIR, "es.beaconlang")
    if not os.path.exists(src):
        return
    out_dir = os.path.join(ROOT, "test-builds", "selftest-pack")
    os.makedirs(out_dir, exist_ok=True)
    raw = open(src, "rb").read().replace(b"code\tes\n", b"code\tzz\n", 1)
    raw = raw.replace("name\tEspañol (Spanish)\n".encode("utf-8"), b"name\tSelf-test copy of Spanish\n", 1)
    with open(os.path.join(out_dir, "zz.beaconlang"), "wb") as f:
        f.write(raw)
    with open(os.path.join(out_dir, "index.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("BeaconLanguageIndex\t%d\n" % PACK_FORMAT)
        f.write("\t".join(["zz", "Self-test copy of Spanish", "1", beacon_version(), str(len(raw)),
                            hashlib.sha256(raw).hexdigest(), PACK_URL % "zz"]) + "\n")

def build():
    funcs = extract()
    funcs_units = collections.OrderedDict((n, units_of("".join(c))) for n, c in funcs.items())
    ui = ui_strings()
    for code in sorted(os.listdir(LANG)):
        if code == "en" or not os.path.isdir(os.path.join(LANG, code)):
            continue
        build_language(code, funcs_units, ui)
    write_pack_index()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "extract":
        extract()
    elif cmd == "build":
        build()
    elif cmd == "import" and len(sys.argv) == 5:
        import_aligned(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
