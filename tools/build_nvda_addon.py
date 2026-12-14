#!/usr/bin/env python3
"""Builds the Beacon NVDA add-on from the same source as Beacon for Windows.

  python tools/build_nvda_addon.py

Reads   Beacon.ahk, content.ahk, lang/<code>/*.json
Writes  nvda-addon/addon/globalPlugins/beacon/data/<code>.json   guide text, ready to display
        nvda-addon/addon/globalPlugins/beacon/detect.py          which guide fits the focused app
        nvda-addon/addon/locale/<code>/LC_MESSAGES/nvda.mo       interface translations
        nvda-addon/beacon-<version>.nvda-addon                   the installable add-on

Nothing here is edited by hand: guides, menus and app detection all come from
Beacon's own source, so the add-on and Beacon for Windows stay in step.
"""
import collections, json, os, re, struct, sys, zipfile, ast

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_lang as BL

ROOT = BL.ROOT
ADDON = os.path.join(ROOT, "nvda-addon", "addon")
PLUGIN = os.path.join(ADDON, "globalPlugins", "beacon")
SRC = BL.read("Beacon.ahk")
STR = BL.STR

# ───────────────────────────── Beacon source → data ─────────────────────────────

def guide_table():
    """{guideKey: (title, description, contentFunctionName)} from InitializeShortcutGuides()."""
    out = collections.OrderedDict()
    pat = re.compile(r'ShortcutGuides\["(\w+)"\]\s*:=\s*Map\(\s*"title",\s*' + STR
                     + r',\s*"description",\s*' + STR + r',\s*"contentCallback",\s*(\w+)', re.S)
    for m in pat.finditer(SRC):
        out[m.group(1)] = (BL.ahk_unescape(m.group(2)), BL.ahk_unescape(m.group(3)), m.group(4))
    return out

def menu_structure():
    """Beacon's MenuStructure as nested Python lists."""
    start = SRC.index("Global MenuStructure := [") + len("Global MenuStructure := ")
    depth, i = 0, start
    while True:
        c = SRC[i]
        if c == '"':
            i = SRC.index('"', i + 1)
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                break
        i += 1
    text = SRC[start:i + 1]
    text = "\n".join(re.sub(r'\s;[^"]*$', "", line) for line in text.splitlines())
    return ast.literal_eval(text)

def nvda_overlays():
    """{guideKey: contentFunctionName}: NVDA's own commands for a given app (Beacon's nvdaMap)."""
    out = collections.OrderedDict()
    for m in re.finditer(r'nvdaMap\["(\w+)"\]\s*:=\s*(\w+)', SRC):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r'for bType in \[([^\]]+)\]\s*\{\s*nvdaMap\[bType\]\s*:=\s*(\w+)', SRC):
        for key in re.findall(r'"(\w+)"', m.group(1)):
            out[key] = m.group(2)
    return out

# ───────────────────────────── text → display items ─────────────────────────────

SYMBOLS = [(".", r"\.", "Period"), (",", ",", "Comma"), (";", ";", "Semicolon"), (":", ":", "Colon"),
           ("'", "'", "Apostrophe"), ('"', r"\x22", "Quotation mark"), ("`", r"\x60", "Backtick"),
           ("~", "~", "Tilde"), ("?", r"\?", "Question mark"), ("!", "!", "Exclamation point"),
           ("#", "#", "Number sign"), ("[", r"\[", "Left bracket"), ("]", r"\]", "Right bracket"),
           ("<", "<", "Less than"), (">", ">", "Greater than"), ("=", "=", "Equals sign"),
           ("+", r"\+", "Plus sign"), ("-", "-", "Minus sign"), ("*", r"\*", "Asterisk"),
           ("/", "/", "Slash"), ("\\", r"\\", "Backslash")]

def add_pronunciations(command):
    """Port of Beacon_AddShortcutKeyPronunciations(): names punctuation keys so they are spoken."""
    m = re.match(r"^-\s+(.+)$", command)
    if m:
        return "- " + add_pronunciations(m.group(1))
    c = command
    for symbol, esc, name in SYMBOLS:
        spoken = name + " (" + symbol + ")"
        lit = lambda _m, s=spoken: s
        if not re.match("^" + esc + r"\s*\(" + name + r"\)", c, re.I):
            c = re.sub("^" + esc + r"(?=$|\s|/|,)", lit, c)
        c = re.sub(r" \+ " + esc + r"(?!\s*\()", lambda _m, s=spoken: " + " + s, c)
        c = re.sub(" / " + esc + r"(?!\s*\()", lambda _m, s=spoken: " / " + s, c)
        c = re.sub(" or " + esc + r"(?!\s*\()", lambda _m, s=spoken: " or " + s, c)
    return re.sub(r",\s+", ", then ", c)

def localize_keys(command, pairs):
    """Port of Beacon_LocalizeKeyNames()."""
    if not pairs or re.match(r"^(Say\s|'|\[|(Get|Set|Clear)-[A-Za-z])", command, re.I):
        return command
    c = command
    for en, loc in pairs:
        c = re.sub(r"(?<![^\W_])" + re.escape(en) + r"(?![^\W_])", lambda _m, s=loc: s, c)
    return c

class Language:
    def __init__(self, code, funcs_units):
        self.code = code
        self.own, self.common, self.ui, self.keys = {}, {}, {}, []
        if code == "en":
            return
        folder = os.path.join(BL.LANG, code)
        occ = collections.defaultdict(list)
        for name, units in funcs_units.items():
            tr = BL.load(os.path.join(folder, name + ".json"), {}) or {}
            self.own[name] = tr
            for u in units:
                k = BL.key_of(u)
                occ[k].append((tr.get(k), isinstance(u, list)))
        for k, o in occ.items():          # same rule as build_lang.build_language()
            got = [json.dumps(t, ensure_ascii=False) for t, _ in o if t is not None]
            if got and len(set(got)) == 1 and (len(got) == len(o) or not o[0][1]):
                self.common[k] = next(t for t, _ in o if t is not None)
        self.ui = BL.load(os.path.join(folder, "_ui.json"), {}) or {}
        self.keys = sorted(BL.load(os.path.join(folder, "_keys.json"), []) or [], key=lambda p: -len(p[0]))

    def text(self, s):
        return self.ui.get(s) or s

    def unit(self, func, key):
        t = self.own.get(func, {}).get(key)
        return t if t is not None else self.common.get(key)

MARK = "\ue000"   # "show as written" marker, as in i18n.ahk

def localize_line(func, line, lang):
    """Port of Beacon_LocalizeContent() for one line."""
    t = line.strip()
    whole = lang.unit(func, t)
    if isinstance(whole, str):
        return whole
    m = BL.ROW_RE.match(line) or BL.ROW_RE2.match(line)
    if not m:
        return t
    tr = lang.unit(func, m.group(2).strip() + BL.SEP + m.group(3).strip())
    if not (isinstance(tr, list) and len(tr) == 2):
        return t
    cmd, desc = tr
    if cmd.startswith("="):
        cmd = MARK + cmd[1:]
    return cmd + ":  " + desc

def items_of(func, text, lang):
    """One guide's text as display items: ["h1"|"h2"|"t", text] or ["r", action, keys]."""
    items, in_banner = [], False
    for line in text.split("\n"):
        if not line.strip():
            continue
        if re.fullmatch(r"=+", line.strip()):
            in_banner = not in_banner
            continue
        t = localize_line(func, line, lang)
        m = BL.ROW_RE.match(t) or BL.ROW_RE2.match(t)   # port of Beacon_FormatShortcutRow()
        if m:
            cmd, desc = m.group(2).strip(), m.group(3).strip()
            if cmd.startswith(MARK):
                items.append(["r", desc, cmd[1:]])
                continue
            if BL.looks_like_shortcut(cmd):
                items.append(["r", desc, localize_keys(add_pronunciations(cmd), lang.keys)])
                continue
        t = t.replace(MARK, "")
        if in_banner:
            items.append(["h1", t])
        else:
            h = re.fullmatch(r"-{2,}\s*(.*?)\s*-{2,}", t)
            items.append(["h2", h.group(1)] if h and h.group(1) else ["t", t])
    return items

# ───────────────────────────── AutoHotkey detection → Python ─────────────────────────────

def ahk_function(name):
    m = re.search(r"^" + name + r"\([^)]*\)\s*\{\s*$", SRC, re.M)
    end = SRC.index("\n}", m.end())
    return SRC[m.end():end]

def ahk_expr(e, lower=True):
    """Converts the small subset of AutoHotkey expressions the detection functions use."""
    strings = []
    def stash(m):
        strings.append(BL.ahk_unescape(m.group(1)))
        return "\x00%d\x00" % (len(strings) - 1)
    e = re.sub(STR, stash, e)
    e = e.replace(":=", "\x01")
    e = re.sub(r"(?<![!<>=\x01])=(?!=)", "==", e)
    e = e.replace("\x01", "=")
    e = e.replace("||", " or ").replace("&&", " and ")
    e = re.sub(r"!(?!=)", " not ", e)
    e = re.sub(r"\s\.\s", " + ", e)
    e = re.sub(r"StrLower\(([^()]+)\)", r"(\1).lower()", e)
    e = re.sub(r"InStr\(([^(),]+),\s*(\x00\d+\x00)\)", r"(\2 in \1)", e)
    e = re.sub(r"RegExMatch\(([^(),]+),\s*(\x00\d+\x00)\)", r"_rx(\2, \1)", e)
    e = re.sub(r"\bBeacon_", "_", e)
    def unstash(m):
        s = strings[int(m.group(1))]
        return repr(s.lower() if lower and not s.startswith("i)") else s)
    return re.sub(r"\x00(\d+)\x00", unstash, e).strip()

def ahk_to_python(name, args):
    lines, out, indent, pending = [], [], 1, False
    for raw in ahk_function(name).splitlines():
        s = re.sub(r'\s;[^"]*$', "", raw).strip()
        if not s or s.startswith(";"):
            continue
        if lines and (s.startswith("||") or s.startswith("&&") or lines[-1].count("(") > lines[-1].count(")")):
            lines[-1] += " " + s
        else:
            lines.append(s)
    for s in lines:
        pad = "    " * (indent + (1 if pending else 0))
        pending_now = False
        if s == "}":
            indent -= 1
            continue
        m = re.fullmatch(r"if\s*\((.*)\)\s*(\{)?", s)
        if m:
            out.append(pad + "if " + ahk_expr(m.group(1)) + ":")
            if m.group(2):
                indent += 1
            else:
                pending_now = True
        elif s.startswith("return"):
            out.append(pad + "return " + (ahk_expr(s[6:].strip(), lower=False) or '""'))
        elif ":=" in s:
            out.append(pad + ahk_expr(s))
        else:
            raise SystemExit("Cannot convert %s: %s" % (name, s))
        pending = pending_now
    return "def _%s(%s):\n%s\n" % (name[len("Beacon_"):], ", ".join(args), "\n".join(out))

DETECT_HEAD = '''# -*- coding: UTF-8 -*-
# GENERATED FILE - do not edit.  Built by tools/build_nvda_addon.py from Beacon.ahk,
# so the add-on recognises exactly the applications Beacon for Windows does.
# Copyright (C) 2026 EyeTech Analytics LLC.  Released under GPL v2.
import re


def _rx(pattern, text):
	flags = 0
	if pattern.startswith("i)"):
		pattern, flags = pattern[2:], re.I
	return re.search(pattern, text, flags) is not None


def _TextHasAppTitleToken(text, appName):
	return re.search(r"(^|[\\s\\-\\|:])" + appName + r"(\\s*[\\-\\|:]|$)", text, re.I) is not None


def _GetATGuideKey(at):
	return ""

'''

DETECT_TAIL = '''
# Process names NVDA reports that Beacon's Windows-side list does not use.
_ALIASES = {
	"calculatorapp.exe": "calculator.exe",
}


def detect(processName, windowTitle, url=""):
	"""Returns the guide key for the focused application, or "" when Beacon has no guide for it."""
	processName = (processName or "").lower()
	if processName and not processName.endswith(".exe"):
		processName += ".exe"
	processName = _ALIASES.get(processName, processName)
	return _DetectAppShortcutType(processName, windowTitle or "", url or "")
'''

def build_detect():
    code = DETECT_HEAD
    code += ahk_to_python("Beacon_IsSupportedBrowserProcess", ["processName"]) + "\n\n"
    code += ahk_to_python("Beacon_DetectFocusedAccessibilityShortcutType", ["processName", "windowTitle"]) + "\n\n"
    code += ahk_to_python("Beacon_DetectWebShortcutTypeFromText", ["rawText"]) + "\n\n"
    code += ahk_to_python("Beacon_DetectAppShortcutType", ["processName", "windowTitle", 'browserUrl=""'])
    code += DETECT_TAIL
    code = code.replace("    ", "\t")
    compile(code, "detect.py", "exec")
    with open(os.path.join(PLUGIN, "detect.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    return code

# ───────────────────────────── gettext .mo ─────────────────────────────

def read_po(path):
    entries, msgid, msgstr, cur = {}, None, None, None
    def flush():
        if msgid is not None and msgstr:
            entries[msgid] = msgstr
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("msgid "):
            flush(); msgid, msgstr, cur = ast.literal_eval(line[6:]), "", "id"
        elif line.startswith("msgstr "):
            msgstr, cur = ast.literal_eval(line[7:]), "str"
        elif line.startswith('"'):
            if cur == "id": msgid += ast.literal_eval(line)
            elif cur == "str": msgstr += ast.literal_eval(line)
    flush()
    return entries

def write_mo(entries, path):
    keys = sorted(entries)
    ids = [k.encode("utf-8") for k in keys]
    strs = [entries[k].encode("utf-8") for k in keys]
    n = len(keys)
    koff, voff = 7 * 4, 7 * 4 + n * 8
    data_off = voff + n * 8
    kt, vt, blob = [], [], b""
    for b in ids:
        kt.append((len(b), data_off + len(blob))); blob += b + b"\0"
    for b in strs:
        vt.append((len(b), data_off + len(blob))); blob += b + b"\0"
    out = struct.pack("<7I", 0x950412DE, 0, n, koff, voff, 0, 0)
    for l, o in kt + vt:
        out += struct.pack("<2I", l, o)
    with open(path, "wb") as f:
        f.write(out + blob)

# ───────────────────────────── main ─────────────────────────────

def main():
    funcs = BL.content_functions()
    texts = {n: "".join(c) for n, c in funcs.items()}
    funcs_units = collections.OrderedDict((n, BL.units_of(t)) for n, t in texts.items())
    guides, menu, overlays = guide_table(), menu_structure(), nvda_overlays()
    skip = {"BeaconSettings", "IntroductionSection"}      # Windows-app-only entries

    def menu_for(lang, node):
        out = []
        for entry in node:
            if entry == [""]:
                if out and out[-1] != "-":
                    out.append("-")
            elif isinstance(entry[1], list):
                sub = menu_for(lang, entry[1])
                if sub:
                    out.append([lang.text(entry[0]), sub])
            elif entry[1] in guides and entry[1] not in skip:
                out.append([lang.text(entry[0]), entry[1]])
        while out and out[-1] == "-":
            out.pop()
        return out

    os.makedirs(os.path.join(PLUGIN, "data"), exist_ok=True)
    codes = ["en"] + sorted(c for c in os.listdir(BL.LANG)
                            if c != "en" and os.path.isdir(os.path.join(BL.LANG, c)))
    for code in codes:
        lang = Language(code, funcs_units)
        data = {"guides": {}, "nvda": {}, "content": {}, "menu": menu_for(lang, menu)}
        used = set()
        for key, (title, desc, func) in guides.items():
            if key in skip:
                continue
            data["guides"][key] = {"title": lang.text(title).replace("&&", "&"),
                                   "description": lang.text(desc), "content": func}
            used.add(func)
        for key, func in overlays.items():
            if key in data["guides"]:
                data["nvda"][key] = func
                used.add(func)
        for func in sorted(used):
            if func not in texts:
                raise SystemExit("No content function " + func)
            data["content"][func] = items_of(func, texts[func], lang)
        path = os.path.join(PLUGIN, "data", code + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        rows = sum(1 for c in data["content"].values() for i in c if i[0] == "r")
        print("%s: %d guides, %d NVDA overlays, %d shortcut rows, %d KB"
              % (code, len(data["guides"]), len(data["nvda"]), rows, os.path.getsize(path) // 1024))

    build_detect()

    for code in codes[1:]:
        po = os.path.join(ADDON, "locale", code, "LC_MESSAGES", "nvda.po")
        if os.path.exists(po):
            write_mo(read_po(po), po[:-3] + ".mo")

    manifest = open(os.path.join(ADDON, "manifest.ini"), encoding="utf-8").read()
    version = re.search(r'^version\s*=\s*"?([\d.]+)', manifest, re.M).group(1)
    out = os.path.join(ROOT, "nvda-addon", "beacon-%s.nvda-addon" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(ADDON):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                if name.endswith((".pyc", ".po")):
                    continue
                full = os.path.join(folder, name)
                z.write(full, os.path.relpath(full, ADDON).replace(os.sep, "/"))
    print("built %s (%d KB)" % (os.path.relpath(out, ROOT), os.path.getsize(out) // 1024))

if __name__ == "__main__":
    main()
