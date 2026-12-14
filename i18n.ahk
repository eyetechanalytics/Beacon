; =============================================================================
;                    BEACON LANGUAGE SUPPORT (i18n)
; =============================================================================
; English is the source language and lives in Beacon.ahk and content.ahk.
; Every other language is a generated file, lang_<code>.ahk, built from the
; plain-data translation files in the lang\ folder by tools\build_lang.py.
; Do not edit lang_<code>.ahk by hand; edit lang\<code>\*.tsv and rebuild.
;
; How text gets translated:
;   L10n("English text")            interface text (menus, dialogs, messages).
;   Beacon_LocalizeContent()     guide text.  Each guide is produced in English
;                                by its Get...Content() function, then rewritten
;                                line by line from that guide's translation map.
;   Beacon_LocalizeKeyNames()    key names as displayed (Shift -> Mayús).
;
; Anything without a translation falls back to English, so a partly translated
; language always works.
;
; Shortcut rows keep their keys in the English "canonical" spelling
; (Ctrl + Shift + N) inside the translation data, so that Announce Commands and
; row detection keep working.  The key names are swapped for display only.
; A translated row whose command starts with "=" is shown exactly as written
; (used for spoken voice commands and other text that is not a key combination).
; =============================================================================

Global Beacon_Lang := "en"                 ; active language code
Global Beacon_LangSetting := "auto"        ; "auto" or a language code, from the ini
Global Beacon_LangRegistry := Map()        ; "<lang>|<name>" -> function returning a Map/Array
Global Beacon_LangCache := Map()           ; "<lang>|<name>" -> loaded Map/Array
Global Beacon_LiteralRowMark := Chr(0xE000) ; private-use marker for "show as written" rows

; Languages offered in Settings, in display order.  Add a code here (and a
; Beacon_LangRegister_<code>() call below) when a new language file is added.
Global Beacon_SupportedLangs := ["en", "es"]
Global Beacon_LangDisplayNames := Map(
    "en", "English",
    "es", "Español (Spanish)",
    "fr", "Français (French)",
    "de", "Deutsch (German)",
    "pt", "Português (Portuguese)"
)

; Languages compiled into the program.  Every other language is a language
; pack: a data file in the Beacon_Languages folder beside the program, which
; Beacon can download from Settings ("Get more languages").
Global Beacon_BuiltInLangs := ["en", "es"]
Global Beacon_LangPacks := Map()           ; "<code>" -> Map("path", "name", "version", "beacon")
Global Beacon_LangPackIndexUrl := "https://raw.githubusercontent.com/eyetechanalytics/Beacon/main/languages/index.txt"

; Called once at startup, before any menu or window is built.
Beacon_InitLanguage() {
    global Beacon_Lang, Beacon_LangSetting, Beacon_SettingsFile

    Beacon_LangRegister_es()
    Beacon_ScanLanguagePacks()

    setting := "auto"
    try {
        setting := IniRead(Beacon_SettingsFile, "General", "Language", "auto")
    } catch {
    }
    Beacon_LangSetting := Beacon_NormalizeLangSetting(setting)
    Beacon_Lang := Beacon_ResolveLang(Beacon_LangSetting)
}

Beacon_NormalizeLangSetting(setting) {
    s := StrLower(Trim(setting))
    if (s = "auto" || s = "")
        return "auto"
    return Beacon_IsSupportedLang(s) ? s : "auto"
}

Beacon_IsSupportedLang(code) {
    global Beacon_SupportedLangs
    for lang in Beacon_SupportedLangs {
        if (lang = code)
            return true
    }
    return false
}

Beacon_ResolveLang(setting) {
    if (setting != "auto")
        return setting
    detected := Beacon_DetectSystemLang()
    return Beacon_IsSupportedLang(detected) ? detected : "en"
}

; Maps the Windows display language to one of Beacon's language codes.
; A_Language is the 4-digit hex language ID (0409 = English US, 0C0A = Spanish).
; The primary language is the low 10 bits.
Beacon_DetectSystemLang() {
    try {
        static primaryCodes := Map(
            0x01, "ar", 0x02, "bg", 0x03, "ca", 0x04, "zh", 0x05, "cs", 0x06, "da",
            0x07, "de", 0x08, "el", 0x0A, "es", 0x0B, "fi", 0x0C, "fr", 0x0D, "he",
            0x0E, "hu", 0x0F, "is", 0x10, "it", 0x11, "ja", 0x12, "ko", 0x13, "nl",
            0x14, "nb", 0x15, "pl", 0x16, "pt", 0x18, "ro", 0x19, "ru", 0x1B, "sk",
            0x1D, "sv", 0x1E, "th", 0x1F, "tr", 0x22, "uk", 0x24, "sl", 0x29, "fa",
            0x2A, "vi", 0x39, "hi")
        primary := Integer("0x" . A_Language) & 0x3FF
        if (primaryCodes.Has(primary))
            return primaryCodes[primary]
    } catch {
    }
    return "en"
}

; Switches language while Beacon is running and saves the choice.
Beacon_SetLanguageSetting(setting) {
    global Beacon_Lang, Beacon_LangSetting, Beacon_SettingsFile
    global Beacon_CommandIndexBuilt

    Beacon_LangSetting := Beacon_NormalizeLangSetting(setting)
    try {
        IniWrite(Beacon_LangSetting, Beacon_SettingsFile, "General", "Language")
    } catch {
    }
    newLang := Beacon_ResolveLang(Beacon_LangSetting)
    if (newLang = Beacon_Lang)
        return false

    Beacon_Lang := newLang
    InitBeaconMenu()                     ; rebuild menus with the new labels
    Beacon_CommandIndexBuilt := false    ; Announce Commands text is per language
    return true
}

; Returns the data registered under <lang>|<name>, or "" when there is none.
Beacon_GetLangData(lang, name) {
    global Beacon_LangRegistry, Beacon_LangCache
    key := lang . "|" . name
    if (Beacon_LangCache.Has(key))
        return Beacon_LangCache[key]
    data := ""
    if (Beacon_LangRegistry.Has(key)) {
        try {
            fn := Beacon_LangRegistry[key]
            data := fn()
        } catch {
            data := ""
        }
    } else if (Beacon_LangPacks.Has(lang)) {
        ; Loading a pack fills the cache with every section it contains.
        Beacon_LoadLanguagePack(lang)
        if (Beacon_LangCache.Has(key))
            return Beacon_LangCache[key]
    }
    Beacon_LangCache[key] := data
    return data
}

; Translates interface text.  Extra arguments fill {1}, {2}... placeholders.
L10n(text, args*) {
    global Beacon_Lang
    out := text
    if (Beacon_Lang != "en") {
        m := Beacon_GetLangData(Beacon_Lang, "#ui")
        if (IsObject(m) && m.Has(text))
            out := m[text]
    }
    if (args.Length > 0) {
        try {
            out := Format(out, args*)
        } catch {
            out := Format(text, args*)
        }
    }
    return out
}

; The label of the "show everything" entry in a guide's Filter list.
Beacon_AllSectionsLabel() {
    return L10n("All")
}

; Wraps a guide content function so its output comes back in the active
; language.  name is the content function's own name, which is also the name
; of its translation map.
Beacon_MakeLocalizedCallback(cb) {
    if (Type(cb) != "Func")
        return cb
    return Beacon_LocalizedCall.Bind(cb.Name, cb)
}

Beacon_LocalizedCall(name, cb) {
    global Beacon_Lang
    content := cb()
    if (Beacon_Lang = "en")
        return content
    return Beacon_LocalizeContent(name, content)
}

; Rewrites one guide's English text into the active language, line by line.
Beacon_LocalizeContent(name, content) {
    global Beacon_Lang, Beacon_LiteralRowMark

    guideMap := Beacon_GetLangData(Beacon_Lang, name)
    commonMap := Beacon_GetLangData(Beacon_Lang, "#common")
    hasGuide := IsObject(guideMap)
    hasCommon := IsObject(commonMap)
    if (!hasGuide && !hasCommon)
        return content

    out := ""
    lines := StrSplit(content, "`n", "`r")
    for index, line in lines {
        if (index > 1)
            out .= "`n"

        trimmed := Trim(line)
        if (trimmed = "" || RegExMatch(trimmed, "^=+$")) {
            out .= line
            continue
        }

        indent := ""
        if (RegExMatch(line, "^\s+", &lead))
            indent := lead[0]

        ; 1. Whole line (titles, section headers, notes, tips).
        translated := ""
        if (hasGuide && guideMap.Has(trimmed))
            translated := guideMap[trimmed]
        else if (hasCommon && commonMap.Has(trimmed))
            translated := commonMap[trimmed]
        if (translated != "") {
            out .= indent . translated
            continue
        }

        ; 2. Shortcut row: "Command:   Description".
        if (!RegExMatch(line, "^(\s*)(.{1,100}):\s{2,}(.+)$", &m)) {
            if (!RegExMatch(line, "^(\s*)(.{1,100}):\s*(.+)$", &m)) {
                out .= line
                continue
            }
        }
        rowKey := Trim(m[2]) . "`t" . Trim(m[3])
        if (hasGuide && guideMap.Has(rowKey))
            translated := guideMap[rowKey]
        else if (hasCommon && commonMap.Has(rowKey))
            translated := commonMap[rowKey]
        if (translated = "") {
            out .= line
            continue
        }

        parts := StrSplit(translated, "`t")
        if (parts.Length < 2) {
            out .= indent . translated
            continue
        }
        newCommand := parts[1]
        newDescription := parts[2]
        if (SubStr(newCommand, 1, 1) = "=")
            newCommand := Beacon_LiteralRowMark . SubStr(newCommand, 2)
        out .= m[1] . newCommand . ":  " . newDescription
    }
    return out
}

; Swaps English key names for the active language's names, for display only.
Beacon_LocalizeKeyNames(command) {
    global Beacon_Lang
    if (Beacon_Lang = "en")
        return command
    pairs := Beacon_GetLangData(Beacon_Lang, "#keys")
    if (!IsObject(pairs))
        return command
    ; Spoken commands, quoted text and PowerShell cmdlets are not key names.
    if (RegExMatch(command, "i)^(Say\s|'|\[|(Get|Set|Clear)-[A-Za-z])"))
        return command
    c := command
    for pair in pairs
        c := RegExReplace(c, "(?<![\p{L}\p{N}])\Q" . pair[1] . "\E(?![\p{L}\p{N}])", pair[2])
    return c
}

; SAPI language IDs (hex, as SAPI lists them) whose primary language matches
; the active Beacon language.  Used to pick a voice that can pronounce the text.
Beacon_VoiceMatchesLang(token, lang) {
    static primaryIds := Map("en", 0x09, "es", 0x0A, "fr", 0x0C, "de", 0x07, "pt", 0x16)
    if (!primaryIds.Has(lang))
        return false
    try {
        ids := token.GetAttribute("Language")
        for id in StrSplit(ids, ";") {
            id := Trim(id)
            if (id = "")
                continue
            if ((Integer("0x" . id) & 0x3FF) = primaryIds[lang])
                return true
        }
    } catch {
    }
    return false
}

; If the active language is not English and the current voice cannot speak it,
; switch to the first installed voice that can.  Leaves the voice alone when
; no matching voice is installed.
Beacon_SelectVoiceForLanguage(voice) {
    global Beacon_Lang
    if (Beacon_Lang = "en")
        return
    try {
        if (Beacon_VoiceMatchesLang(voice.Voice, Beacon_Lang))
            return
        voices := voice.GetVoices()
        loop voices.Count {
            token := voices.Item(A_Index - 1)
            if (Beacon_VoiceMatchesLang(token, Beacon_Lang)) {
                voice.Voice := token
                return
            }
        }
    } catch {
    }
}

; Replaces every guide and screen-reader-overlay content function with a
; wrapper that returns its text in the active language.  Called once at
; startup, after InitializeShortcutGuides() and InitATAppCombos().
Beacon_WrapContentCallbacks() {
    global ShortcutGuides, ATAppCombos

    guideKeys := []
    for guideKey, guideData in ShortcutGuides
        guideKeys.Push(guideKey)
    for guideKey in guideKeys {
        guideData := ShortcutGuides[guideKey]
        if (guideData.Has("contentCallback"))
            guideData["contentCallback"] := Beacon_MakeLocalizedCallback(guideData["contentCallback"])
    }

    for at, atMap in ATAppCombos {
        appKeys := []
        for appKey, cb in atMap
            appKeys.Push(appKey)
        for appKey in appKeys
            atMap[appKey] := Beacon_MakeLocalizedCallback(atMap[appKey])
    }
}

; =============================================================================
;                              LANGUAGE PACKS
; =============================================================================
; A language pack is a UTF-8 text file, <code>.beaconlang, built by
; tools\build_lang.py.  It holds data only (no program code):
;   line 1      BeaconLanguagePack<TAB>1
;   header      name<TAB>value lines (code, name, version, beacon), then a blank line
;   sections    a line starting with Chr(0x1E) names a section (#ui, #keys,
;               #common, or a guide's content function); each following line
;               is english Chr(0x1F) translation, with \\ \r \n escapes.
; =============================================================================

Beacon_LangPackFolder() {
    return A_ScriptDir . "\Beacon_Languages"
}

Beacon_IsBuiltInLang(code) {
    global Beacon_BuiltInLangs
    for lang in Beacon_BuiltInLangs {
        if (lang = code)
            return true
    }
    return false
}

; Reads the header of a pack.  Returns a Map (code, name, version, beacon), or
; "" when the file is not a language pack this version of Beacon understands.
Beacon_ReadLanguagePackHeader(path) {
    head := Map()
    try {
        f := FileOpen(path, "r", "UTF-8")
        if (!IsObject(f))
            return ""
        first := RTrim(f.ReadLine(), "`r`n")
        if (first != "BeaconLanguagePack`t1") {
            f.Close()
            return ""
        }
        Loop 12 {
            line := RTrim(f.ReadLine(), "`r`n")
            if (line = "")
                break
            parts := StrSplit(line, "`t", , 2)
            if (parts.Length = 2)
                head[parts[1]] := parts[2]
        }
        f.Close()
    } catch {
        return ""
    }
    if (!head.Has("code") || !RegExMatch(head["code"], "^[a-z]{2,3}(_[A-Za-z]{2,4})?$"))
        return ""
    if (!head.Has("name") || Trim(head["name"]) = "")
        head["name"] := head["code"]
    if (!head.Has("version") || !RegExMatch(head["version"], "^\d+$"))
        head["version"] := "0"
    if (!head.Has("beacon"))
        head["beacon"] := "0"
    return head
}

; Finds the language packs in a folder and adds them to the language list.
; Returns how many were added or replaced.
Beacon_ScanLanguagePacks(folder := "") {
    global Beacon_LangPacks, Beacon_SupportedLangs, Beacon_LangDisplayNames
    if (folder = "")
        folder := Beacon_LangPackFolder()
    found := 0
    try {
        Loop Files, folder . "\*.beaconlang" {
            head := Beacon_ReadLanguagePackHeader(A_LoopFileFullPath)
            if (!IsObject(head))
                continue
            code := head["code"]
            if (Beacon_IsBuiltInLang(code))
                continue
            if (Beacon_LangPacks.Has(code) && Beacon_LangPacks[code]["path"] != A_LoopFileFullPath
                && Integer(Beacon_LangPacks[code]["version"]) >= Integer(head["version"]))
                continue
            head["path"] := A_LoopFileFullPath
            Beacon_LangPacks[code] := head
            Beacon_ClearLangCache(code)
            if (!Beacon_IsSupportedLang(code))
                Beacon_SupportedLangs.Push(code)
            Beacon_LangDisplayNames[code] := head["name"]
            found++
        }
    } catch {
    }
    return found
}

; Forgets everything loaded for one language, so a new pack is read afresh.
Beacon_ClearLangCache(code) {
    global Beacon_LangCache, Beacon_LangPacks, Beacon_CommandIndexBuilt
    prefix := code . "|"
    stale := []
    for key, _ in Beacon_LangCache {
        if (SubStr(key, 1, StrLen(prefix)) = prefix)
            stale.Push(key)
    }
    for key in stale
        Beacon_LangCache.Delete(key)
    if (Beacon_LangPacks.Has(code) && Beacon_LangPacks[code].Has("loaded"))
        Beacon_LangPacks[code].Delete("loaded")
    Beacon_CommandIndexBuilt := false
}

Beacon_PackUnescape(s) {
    if (!InStr(s, "\"))
        return s
    out := ""
    i := 1
    n := StrLen(s)
    while (i <= n) {
        c := SubStr(s, i, 1)
        if (c = "\" && i < n) {
            d := SubStr(s, i + 1, 1)
            out .= (d == "n") ? "`n" : (d == "r") ? "`r" : d
            i += 2
        } else {
            out .= c
            i++
        }
    }
    return out
}

; Reads a whole pack into the language cache.  Called the first time any text
; in that language is needed.
Beacon_LoadLanguagePack(code) {
    global Beacon_LangPacks, Beacon_LangCache
    if (!Beacon_LangPacks.Has(code))
        return false
    info := Beacon_LangPacks[code]
    if (info.Has("loaded"))
        return true
    info["loaded"] := true
    try {
        text := FileRead(info["path"], "UTF-8")
    } catch {
        return false
    }
    rs := Chr(0x1E)
    us := Chr(0x1F)
    start := InStr(text, "`n" . rs)
    if (!start)
        return false
    section := ""
    data := ""
    isKeys := false
    Loop Parse, SubStr(text, start + 1), "`n", "`r" {
        line := A_LoopField
        if (line = "")
            continue
        if (SubStr(line, 1, 1) == rs) {
            section := SubStr(line, 2)
            isKeys := (section = "#keys")
            data := isKeys ? [] : Map()
            Beacon_LangCache[code . "|" . section] := data
            continue
        }
        if (section = "")
            continue
        cut := InStr(line, us)
        if (!cut)
            continue
        k := Beacon_PackUnescape(SubStr(line, 1, cut - 1))
        v := Beacon_PackUnescape(SubStr(line, cut + 1))
        if (isKeys)
            data.Push([k, v])
        else
            data[k] := v
    }
    return true
}

; SHA-256 of a file as 64 lowercase hex digits, or "" on failure.
Beacon_FileSHA256(path) {
    hProv := 0
    hHash := 0
    result := ""
    try {
        data := FileRead(path, "RAW")
        if (!DllCall("advapi32\CryptAcquireContextW", "Ptr*", &hProv, "Ptr", 0, "Ptr", 0, "UInt", 24, "UInt", 0xF0000000))
            return ""
        if (DllCall("advapi32\CryptCreateHash", "Ptr", hProv, "UInt", 0x800C, "Ptr", 0, "UInt", 0, "Ptr*", &hHash)
            && DllCall("advapi32\CryptHashData", "Ptr", hHash, "Ptr", data, "UInt", data.Size, "UInt", 0)) {
            digest := Buffer(32, 0)
            size := 32
            if (DllCall("advapi32\CryptGetHashParam", "Ptr", hHash, "UInt", 2, "Ptr", digest, "UInt*", &size, "UInt", 0)) {
                Loop 32
                    result .= Format("{:02x}", NumGet(digest, A_Index - 1, "UChar"))
            }
        }
    } catch {
        result := ""
    }
    if (hHash)
        DllCall("advapi32\CryptDestroyHash", "Ptr", hHash)
    if (hProv)
        DllCall("advapi32\CryptReleaseContext", "Ptr", hProv, "UInt", 0)
    return result
}

; Parses the text of a language index.  Returns an Array of Maps
; (code, name, version, beacon, size, sha256, url), or "" when it is not an index.
Beacon_ParseLanguagePackIndex(text) {
    lines := StrSplit(StrReplace(text, "`r", ""), "`n")
    if (lines.Length < 1 || lines[1] != "BeaconLanguageIndex`t1")
        return ""
    entries := []
    for i, line in lines {
        if (i = 1 || Trim(line) = "")
            continue
        f := StrSplit(line, "`t")
        if (f.Length < 7)
            continue
        if (!RegExMatch(f[1], "^[a-z]{2,3}(_[A-Za-z]{2,4})?$") || !RegExMatch(f[3], "^\d+$")
            || !RegExMatch(f[6], "i)^[0-9a-f]{64}$") || !RegExMatch(f[7], "i)^https://"))
            continue
        entries.Push(Map("code", f[1], "name", f[2], "version", f[3], "beacon", f[4],
            "size", f[5], "sha256", StrLower(f[6]), "url", f[7]))
    }
    return entries
}

Beacon_FetchLanguagePackIndex() {
    global Beacon_LangPackIndexUrl
    try {
        http := ComObject("WinHttp.WinHttpRequest.5.1")
        http.SetTimeouts(8000, 8000, 8000, 15000)
        http.Open("GET", Beacon_LangPackIndexUrl . "?t=" . A_TickCount, false)
        http.Send()
        if (http.Status != 200)
            return ""
        return Beacon_ParseLanguagePackIndex(http.ResponseText)
    } catch {
        return ""
    }
}

; What Settings shows beside a language in the "Get more languages" list.
;   "builtin" | "installed" | "update" | "needsnewer" | "available"
Beacon_LanguagePackState(entry) {
    global Beacon_LangPacks, Beacon_Version
    code := entry["code"]
    if (Beacon_IsBuiltInLang(code))
        return "builtin"
    if (Beacon_IsNewerVersion(entry["beacon"], Beacon_Version))
        return "needsnewer"
    if (Beacon_LangPacks.Has(code))
        return (Integer(entry["version"]) > Integer(Beacon_LangPacks[code]["version"])) ? "update" : "installed"
    return "available"
}

; Checks a downloaded (or local) pack file against its index entry and puts
; it in the Beacon_Languages folder.  Returns "" on success, or the reason.
Beacon_InstallLanguagePackFile(sourcePath, entry, folder := "") {
    if (folder = "")
        folder := Beacon_LangPackFolder()
    if (!FileExist(sourcePath))
        return L10n("The download did not arrive.")
    if (Beacon_FileSHA256(sourcePath) != entry["sha256"])
        return L10n("The downloaded file did not pass its integrity check, so it was not installed.")
    head := Beacon_ReadLanguagePackHeader(sourcePath)
    if (!IsObject(head) || head["code"] != entry["code"])
        return L10n("The downloaded file is not a Beacon language pack.")
    try {
        DirCreate(folder)
        FileCopy(sourcePath, folder . "\" . entry["code"] . ".beaconlang", true)
    } catch {
        return L10n("Beacon could not save the language in its own folder. If Beacon is in a protected folder, move it somewhere like Documents and try again.")
    }
    Beacon_ScanLanguagePacks(folder)
    return ""
}

; The "Get more languages" window.  Returns true when a language was installed.
Beacon_ShowLanguagePackDialog(ownerGui := "") {
    title := L10n("Beacon Languages")
    index := Beacon_FetchLanguagePackIndex()
    if (!IsObject(index)) {
        MsgBox(L10n("Beacon could not get the list of languages right now. Please check your internet connection and try again."), title, 48|4096)
        return false
    }
    if (index.Length = 0) {
        MsgBox(L10n("There are no extra languages to download yet."), title, 64|4096)
        return false
    }

    installedAny := false
    opts := "+AlwaysOnTop"
    if (IsObject(ownerGui))
        opts .= " +Owner" . ownerGui.Hwnd
    G := Gui(opts, title)
    G.SetFont("s10")
    G.Add("Text", "w480", L10n("Choose a language and press Download. Languages you add appear in the Language list in Settings."))
    LB := G.Add("ListBox", "w480 r8 y+8")
    StatusTxt := G.Add("Text", "w480 y+8", "")
    DlBtn := G.Add("Button", "w150 h30 y+10 Default", L10n("&Download"))
    CloseBtn := G.Add("Button", "w150 h30 x+10 yp", L10n("Close"))
    FillList(1)
    DlBtn.OnEvent("Click", DoDownload)
    CloseBtn.OnEvent("Click", (*) => G.Destroy())
    G.OnEvent("Close", (*) => G.Destroy())
    G.OnEvent("Escape", (*) => G.Destroy())
    if (IsObject(ownerGui))
        ownerGui.Opt("+Disabled")
    G.Show()
    LB.Focus()
    WinWaitClose("ahk_id " . G.Hwnd)
    if (IsObject(ownerGui)) {
        try ownerGui.Opt("-Disabled")
        try WinActivate("ahk_id " . ownerGui.Hwnd)
    }
    return installedAny

    StateLabel(state) {
        switch state {
            case "builtin":    return L10n("included with Beacon")
            case "installed":  return L10n("installed")
            case "update":     return L10n("update available")
            case "needsnewer": return L10n("needs a newer version of Beacon")
        }
        return L10n("not installed")
    }
    FillList(choose) {
        rows := []
        for entry in index
            rows.Push(entry["name"] . " - " . StateLabel(Beacon_LanguagePackState(entry)))
        LB.Delete()
        LB.Add(rows)
        LB.Choose(choose)
    }
    DoDownload(*) {
        pick := LB.Value
        if (!pick)
            return
        entry := index[pick]
        state := Beacon_LanguagePackState(entry)
        if (state = "builtin" || state = "installed") {
            MsgBox(L10n("{1} is already installed.", entry["name"]), title, 64|4096)
            return
        }
        if (state = "needsnewer") {
            MsgBox(L10n("{1} needs Beacon {2} or later. Update Beacon first.", entry["name"], entry["beacon"]), title, 48|4096)
            return
        }
        StatusTxt.Text := L10n("Downloading {1}...", entry["name"])
        DlBtn.Enabled := false
        tempFile := A_Temp . "\Beacon-" . entry["code"] . ".beaconlang.download"
        problem := ""
        try {
            if FileExist(tempFile)
                FileDelete(tempFile)
            Download(entry["url"], tempFile)
        } catch {
            problem := L10n("Beacon could not download the language. Please check your internet connection and try again.")
        }
        if (problem = "")
            problem := Beacon_InstallLanguagePackFile(tempFile, entry)
        try FileDelete(tempFile)
        DlBtn.Enabled := true
        StatusTxt.Text := ""
        if (problem != "") {
            MsgBox(problem, title, 48|4096)
            return
        }
        installedAny := true
        FillList(pick)
        MsgBox(L10n("{1} is installed. Choose it in the Language list in Settings.", entry["name"]), title, 64|4096)
    }
}

; -----------------------------------------------------------------------
; Beacon_RunLanguageSelfTest()
;   Run with "Beacon.exe /testlang".  Builds every guide, every screen
;   reader overlay, the menus and the Announce Commands index in every
;   supported language and writes the result to lang-selftest.txt next to
;   the program.  No hotkeys are registered and nothing is installed.
; -----------------------------------------------------------------------
Beacon_RunLanguageSelfTest() {
    global ShortcutGuides, ATAppCombos, MenuStructure
    global Beacon_Lang, Beacon_SupportedLangs, Beacon_CommandIndex, Beacon_GlobalCommandIndex

    nl := "`r`n"
    report := "Beacon language self-test  " . FormatTime(, "yyyy-MM-dd HH:mm:ss") . nl
    report .= "Windows display language ID: " . A_Language . "   detected: " . Beacon_DetectSystemLang() . nl
    errors := 0

    try {
        InitializeShortcutGuides()
        Beacon_InitLanguage()
        InitATAppCombos()
        Beacon_WrapContentCallbacks()
    } catch as err {
        errors++
        report .= "SETUP ERROR: " . err.Message . " (line " . err.Line . ")" . nl
    }
    report .= "Language setting: " . Beacon_LangSetting . "   active at startup: " . Beacon_Lang . nl . nl

    for lang in Beacon_SupportedLangs {
        Beacon_Lang := lang
        guides := 0
        overlays := 0
        lineCount := 0

        for guideKey, guideData in ShortcutGuides {
            try {
                cb := guideData["contentCallback"]
                text := Beacon_FormatShortcutRows(cb())
                lineCount += StrSplit(text, "`n").Length
                sections := Beacon_ParseSectionHeaders(text)
                if (sections.Length > 1)
                    Beacon_FilterToSection(text, sections[2])
                Beacon_FilterToSection(text, sections[1])
                L10n(guideData.Get("title", ""))
                L10n(guideData.Get("description", ""))
                guides++
            } catch as err {
                errors++
                report .= "ERROR " . lang . " guide " . guideKey . ": " . err.Message . " (line " . err.Line . ")" . nl
            }
        }

        for at, atMap in ATAppCombos {
            for appKey, cb in atMap {
                try {
                    Beacon_FormatShortcutRows(cb())
                    overlays++
                } catch as err {
                    errors++
                    report .= "ERROR " . lang . " overlay " . at . "/" . appKey . ": " . err.Message . " (line " . err.Line . ")" . nl
                }
            }
        }

        menuOk := "ok"
        try {
            BuildMenuFromStructure(MenuStructure)
        } catch as err {
            errors++
            menuOk := "ERROR " . err.Message . " (line " . err.Line . ")"
        }

        indexInfo := ""
        try {
            Beacon_BuildCommandIndex()
            commandCount := 0
            for guideKey, rows in Beacon_CommandIndex
                commandCount += rows.Count
            indexInfo := Beacon_CommandIndex.Count . " guides, " . commandCount . " commands, "
                . Beacon_GlobalCommandIndex.Count . " global"
        } catch as err {
            errors++
            indexInfo := "ERROR " . err.Message . " (line " . err.Line . ")"
        }

        report .= "[" . lang . "] guides: " . guides . "   overlays: " . overlays . "   lines: " . lineCount
            . "   menus: " . menuOk . "   announce index: " . indexInfo . nl
        report .= "     samples: " . L10n("Settings") . " | " . L10n("Close") . " | " . L10n("Filter") . " | "
            . L10n("Beacon {1} is available. You are using version {2}.", "9.9", "4.7") . " | "
            . Beacon_LocalizeKeyNames("Ctrl + Shift + Right Arrow") . nl
        try {
            report .= ShowSettingsDialog(true)
        } catch as err {
            errors++
            report .= "ERROR " . lang . " settings window: " . err.Message . " (line " . err.Line . ")" . nl
        }
    }

    ; Language packs: load the Spanish pack under a test code and check that it
    ; gives exactly what the built-in Spanish gives.
    try {
        packDir := A_ScriptDir . "\selftest-pack"
        if FileExist(packDir . "\index.txt") {
            entries := Beacon_ParseLanguagePackIndex(FileRead(packDir . "\index.txt", "UTF-8"))
            report .= nl . "Language packs: index entries " . (IsObject(entries) ? entries.Length : "UNREADABLE") . nl
            entry := entries[1]
            installDir := A_ScriptDir . "\selftest-pack\installed"
            problem := Beacon_InstallLanguagePackFile(packDir . "\" . entry["code"] . ".beaconlang", entry, installDir)
            report .= "     install " . entry["code"] . " (" . entry["name"] . ", version " . entry["version"] . "): "
                . (problem = "" ? "ok" : "FAILED " . problem) . "   sha256 " . Beacon_FileSHA256(packDir . "\" . entry["code"] . ".beaconlang") . nl
            bad := Map("code", entry["code"], "sha256", "0000000000000000000000000000000000000000000000000000000000000000")
            report .= "     wrong checksum refused: " . (Beacon_InstallLanguagePackFile(packDir . "\" . entry["code"] . ".beaconlang", bad, installDir) != "" ? "yes" : "NO") . nl
            report .= "     state: " . Beacon_LanguagePackState(entry) . "   in language list: " . (Beacon_IsSupportedLang(entry["code"]) ? "yes" : "NO")
                . "   name: " . Beacon_LangDisplayNames.Get(entry["code"], "?") . nl
            if (problem != "" || !Beacon_IsSupportedLang(entry["code"]))
                errors++
            differences := 0
            compared := 0
            for guideKey, guideData in ShortcutGuides {
                cb := guideData["contentCallback"]
                Beacon_Lang := "es"
                a := Beacon_FormatShortcutRows(cb()) . "|" . L10n(guideData.Get("title", ""))
                Beacon_Lang := entry["code"]
                b := Beacon_FormatShortcutRows(cb()) . "|" . L10n(guideData.Get("title", ""))
                compared++
                if (a !== b) {
                    differences++
                    if (differences <= 3)
                        report .= "     DIFFERENT: " . guideKey . nl
                }
            }
            for at, atMap in ATAppCombos {
                for appKey, cb in atMap {
                    Beacon_Lang := "es"
                    a := Beacon_FormatShortcutRows(cb())
                    Beacon_Lang := entry["code"]
                    b := Beacon_FormatShortcutRows(cb())
                    compared++
                    if (a !== b)
                        differences++
                }
            }
            uiDiff := 0
            esUi := Beacon_GetLangData("es", "#ui")
            Beacon_Lang := entry["code"]
            for k, v in esUi {
                if (L10n(k) !== v)
                    uiDiff++
            }
            report .= "     pack against built-in Spanish: " . compared . " guides and overlays compared, " . differences
                . " different; interface strings " . esUi.Count . " compared, " . uiDiff . " different" . nl
            errors += differences + uiDiff
        } else {
            report .= nl . "Language packs: no selftest-pack folder, not tested" . nl
        }
    } catch as err {
        errors++
        report .= "LANGUAGE PACK ERROR: " . err.Message . " (line " . err.Line . ")" . nl
    }

    report .= nl . "Errors: " . errors . nl

    ; A full sample guide in each non-English language, for reading.
    for lang in Beacon_SupportedLangs {
        if (lang = "en" || !Beacon_IsBuiltInLang(lang))
            continue
        Beacon_Lang := lang
        try {
            for sampleKey in ["ClipboardShortcut", "NVDAShortcut"] {
                cb := ShortcutGuides[sampleKey]["contentCallback"]
                report .= nl . "===== Sample: " . sampleKey . " guide in [" . lang . "] =====" . nl
                report .= StrReplace(Beacon_FormatShortcutRows(cb()), "`n", nl) . nl
            }
        } catch as err {
            report .= "SAMPLE ERROR " . lang . ": " . err.Message . nl
        }
    }

    path := A_ScriptDir . "\lang-selftest.txt"
    try FileDelete(path)
    try FileAppend(report, path, "UTF-8")
}
