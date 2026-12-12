# -*- coding: UTF-8 -*-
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
	return re.search(r"(^|[\s\-\|:])" + appName + r"(\s*[\-\|:]|$)", text, re.I) is not None


def _GetATGuideKey(at):
	return ""

def _IsSupportedBrowserProcess(processName):
	proc = (processName).lower()
	return (proc == 'chrome.exe'		or  proc == 'firefox.exe'  or  proc == 'msedge.exe'		or  proc == 'microsoftedge.exe'  or  proc == 'brave.exe'		 or  proc == 'opera.exe'  or  proc == 'operagx.exe'	   or  proc == 'vivaldi.exe'  or  proc == 'waterfox.exe'	  or  proc == 'librewolf.exe'  or  proc == 'floorp.exe'		or  proc == 'thorium.exe'  or  proc == 'arc.exe'		   or  proc == 'iexplore.exe')


def _DetectFocusedAccessibilityShortcutType(processName, windowTitle):
	proc  = (processName).lower()
	title = (windowTitle).lower()
	if proc == 'jfw.exe'  or  proc == 'jaw64.exe'  or  proc == 'jfw64.exe':
		return 'JAWSShortcut'
	if proc == 'nvda.exe'  or  proc == 'nvda_nouiaccess.exe':
		return 'NVDAShortcut'
	if proc == 'narrator.exe':
		return 'NarratorShortcut'
	if proc == 'magnify.exe':
		return 'MagnifierShortcut'
	if proc == 'zoomtext.exe'  or  proc == 'ztvideo.exe'  or  proc == 'ztangelia.exe'  or  proc == 'zoomdisplay.exe'  or  proc == 'fusion.exe'  or  proc == 'fsfusion.exe':
		return 'ZoomTextShortcut'
	if proc == 'voiceaccess.exe'  or  proc == 'voiceaccessui.exe':
		return 'VoiceAccessShortcut'
	if proc == 'natspeak.exe'  or  proc == 'dragon.exe'  or  proc == 'dragonbar.exe'  or  proc == 'dns.exe':
		return 'DragonShortcut'
	if proc == 'kesi1000.exe'  or  proc == 'k1000.exe'  or  proc == 'kurzweil1000.exe':
		return 'Kurzweil1000Shortcut'
	if proc == 'k3w.exe'  or  proc == 'k3000.exe'  or  proc == 'kesi3000.exe':
		return 'Kurzweil3000Shortcut'
	if proc == 'ipevovisualizer.exe'  or  proc == 'visualizer.exe'  or  proc == 'ipevo.exe':
		return 'IPEVOVisualizerShortcut'
	if proc == 'readandwrite.exe'  or  proc == 'readandwriteforwindows.exe'  or  proc == 'readwrite.exe'  or  proc == 'rw.exe':
		return 'ReadAndWriteShortcut'
	if proc == 'magic.exe'  or  proc == 'magic64.exe'  or  proc == 'fsmagic.exe':
		return 'MAGicShortcut'
	if proc == 'supernova.exe'  or  proc == 'snova.exe'  or  proc == 'dolsnova.exe'  or  proc == 'dolsupernova.exe':
		return 'SuperNovaShortcut'
	if proc == 'osk.exe':
		return 'OSKShortcut'
	if proc == 'speechuxwiz.exe'  or  proc == 'sapisvr.exe'  or  proc == 'wsrec.exe':
		return 'WindowsSpeechRecognitionShortcut'
	if ('naturalreader' in proc)  or  proc == 'nr.exe':
		return 'NaturalReaderShortcut'
	if proc == 'applicationframehost.exe'  or  proc == 'shellexperiencehost.exe':
		if ('voice access' in title):
			return 'VoiceAccessShortcut'
		if ('narrator' in title):
			return 'NarratorShortcut'
		if ('magnifier' in title):
			return 'MagnifierShortcut'
	return ''


def _DetectWebShortcutTypeFromText(rawText):
	text = (rawText).lower()
	if text == '':
		return ''
	if ('music.youtube.com' in text)  or  ('youtube music' in text):
		return 'YouTubeMusicShortcut'
	if ('youtube.com' in text)  or  ('youtu.be' in text)  or  ('youtube' in text):
		return 'YouTubeShortcut'
	if ('docs.google.com/document' in text)  or  ('google docs' in text):
		return 'GoogleDocsShortcut'
	if ('docs.google.com/spreadsheets' in text)  or  ('google sheets' in text):
		return 'GoogleSheetsShortcut'
	if ('docs.google.com/presentation' in text)  or  ('google slides' in text):
		return 'GoogleSlidesShortcut'
	if ('mail.google.com' in text)  or  ('gmail' in text)  or  ('google mail' in text):
		return 'GmailShortcut'
	if ('meet.google.com' in text)  or  ('google meet' in text):
		return 'GoogleMeetShortcut'
	if ('drive.google.com' in text)  or  ('google drive' in text):
		return 'GoogleDriveShortcut'
	if ('calendar.google.com' in text)  or  ('google calendar' in text):
		return 'GoogleCalendarShortcut'
	if ('chat.google.com' in text)  or  ('google chat' in text):
		return 'GoogleChatShortcut'
	if ('facebook.com' in text)  or  ('facebook' in text):
		return 'FacebookShortcut'
	if ('x.com' in text)  or  ('twitter.com' in text)  or  ('twitter' in text)  or  _rx('i)(^|[\\s\\-\\|/])x(\\s*[\\-\\|/]|$)', text):
		return 'XShortcut'
	if ('linkedin.com' in text)  or  ('linkedin' in text):
		return 'LinkedInShortcut'
	if ('github.com' in text)  or  ('github' in text):
		return 'GitHubWebShortcut'
	if ('notion.so' in text)  or  ('notion.site' in text)  or  ('notion' in text):
		return 'NotionShortcut'
	if ('dropbox.com' in text)  or  ('dropbox' in text):
		return 'DropboxShortcut'
	if ('figma.com' in text)  or  ('figjam' in text)  or  ('figma' in text):
		return 'FigmaShortcut'
	if ('trello.com' in text)  or  ('trello' in text):
		return 'TrelloShortcut'
	if ('canva.com' in text)  or  ('canva' in text):
		return 'CanvaShortcut'
	if ('monday.com' in text)  or  ('monday work' in text)  or  ('monday crm' in text)  or  ('monday dev' in text)  or  ('workcanvas' in text):
		return 'MondayShortcut'
	if ('teams.microsoft.com' in text)  or  ('microsoft teams' in text):
		return 'TeamsWebShortcut'
	if ('outlook.office.com' in text)  or  ('outlook.live.com' in text)  or  ('mail.live.com' in text)  or  ('hotmail.com' in text)  or  _TextHasAppTitleToken(text, 'outlook'):
		return 'OutlookOnlineShortcut'
	if ('onenote.officeapps.live.com' in text)  or  ('onenote.com' in text)  or  ('/launch/onenote' in text)  or  _TextHasAppTitleToken(text, 'onenote'):
		return 'OneNoteOnlineShortcut'
	if ('word-edit.officeapps.live.com' in text)  or  ('word-view.officeapps.live.com' in text)  or  ('/launch/word' in text)  or  ('word online' in text)  or  ('word for the web' in text)  or  _TextHasAppTitleToken(text, 'word'):
		return 'WordOnlineShortcut'
	if ('excel.officeapps.live.com' in text)  or  ('/launch/excel' in text)  or  ('excel online' in text)  or  ('excel for the web' in text)  or  _TextHasAppTitleToken(text, 'excel'):
		return 'ExcelOnlineShortcut'
	if ('powerpoint.officeapps.live.com' in text)  or  ('/launch/powerpoint' in text)  or  ('powerpoint online' in text)  or  ('powerpoint for the web' in text)  or  _TextHasAppTitleToken(text, 'powerpoint'):
		return 'PowerPointOnlineShortcut'
	if ('onedrive.live.com' in text)  or  ('onedrive.com' in text)  or  ('1drv.ms' in text)  or  ('onedrive' in text):
		return 'OneDriveWebShortcut'
	if ('sharepoint.com' in text)  or  ('sharepoint' in text):
		return 'SharePointOnlineShortcut'
	return ''


def _DetectAppShortcutType(processName, windowTitle, browserUrl=""):
	proc  = (processName).lower()
	title = (windowTitle).lower()
	focusedATType = _DetectFocusedAccessibilityShortcutType(processName, windowTitle)
	if focusedATType != '':
		return focusedATType
	if proc == 'winword.exe':
		return 'WordShortcut'
	if proc == 'excel.exe':
		return 'ExcelShortcut'
	if proc == 'powerpnt.exe':
		return 'PowerPointShortcut'
	if proc == 'outlook.exe':
		return 'OutlookShortcut'
	if proc == 'onenote.exe'  or  proc == 'onenoteim.exe':
		return 'OneNoteOnlineShortcut'
	if proc == 'msaccess.exe':
		return 'AccessShortcut'
	if proc == 'swriter.exe':
		return 'LibreWriterShortcut'
	if proc == 'scalc.exe':
		return 'LibreCalcShortcut'
	if proc == 'simpress.exe':
		return 'LibreImpressShortcut'
	if proc == 'soffice.exe'  or  proc == 'soffice.bin':
		if ('writer' in title)  or  ('.odt' in title)  or  ('.doc' in title):
			return 'LibreWriterShortcut'
		if ('calc' in title)  or  ('.ods' in title)  or  ('.xls' in title):
			return 'LibreCalcShortcut'
		if ('impress' in title)  or  ('.odp' in title)  or  ('.ppt' in title):
			return 'LibreImpressShortcut'
	if proc == 'reaper.exe'  or  proc == 'reaper64.exe':
		return 'ReaperShortcut'
	if proc == 'audacity.exe':
		return 'AudacityShortcut'
	if proc == 'obs64.exe'  or  proc == 'obs32.exe'  or  proc == 'obs.exe':
		return 'OBSShortcut'
	if proc == 'resolve.exe'  or  proc == 'davinciresolve.exe':
		return 'DaVinciResolveShortcut'
	if ('premiere' in proc)  or  proc == 'ppro.exe':
		return 'PremierProShortcut'
	if proc == 'vlc.exe':
		return 'VLCShortcut'
	if proc == 'wmplayer.exe':
		return 'WindowsMediaPlayerShortcut'
	if proc == 'spotify.exe':
		return 'SpotifyShortcut'
	if proc == 'foobar2000.exe':
		return 'Foobar2000Shortcut'
	if proc == 'itunes.exe':
		return 'ITunesShortcut'
	if proc == 'code.exe'  or  proc == 'code - insiders.exe':
		return 'VSCodeShortcut'
	if proc == 'notepad++.exe':
		return 'NotepadPlusPlusShortcut'
	if proc == 'notepad.exe':
		return 'NotepadShortcut'
	if proc == 'wordpad.exe':
		return 'WordPadShortcut'
	if proc == 'mspaint.exe':
		return 'PaintShortcut'
	if proc == 'snippingtool.exe'  or  proc == 'screenclippinghost.exe'  or  proc == 'screensketch.exe':
		return 'SnippingToolShortcut'
	if proc == 'calc.exe'  or  proc == 'calculator.exe':
		return 'CalculatorShortcut'
	if proc == 'taskmgr.exe':
		return 'TaskManagerShortcut'
	if proc == 'cmd.exe':
		return 'CommandPromptShortcut'
	if proc == 'powershell.exe'  or  proc == 'pwsh.exe':
		return 'PowerShellShortcut'
	if proc == 'windowsterminal.exe'  or  proc == 'wt.exe':
		return 'WindowsTerminalShortcut'
	if proc == 'systemsettings.exe'  or  proc == 'ms-settings.exe':
		return 'WindowsSettingsShortcut'
	if proc == 'photos.exe'  or  ('microsoft.photos' in proc):
		return 'PhotosShortcut'
	if proc == 'hxmail.exe'  or  proc == 'hxoutlook.exe'  or  proc == 'windowsmail.exe':
		return 'WindowsMailShortcut'
	if proc == 'hxcalendar.exe'  or  proc == 'windowscalendar.exe':
		return 'WindowsCalendarShortcut'
	if proc == 'windowsmaps.exe':
		return 'WindowsMapsShortcut'
	if proc == 'stickynotes.exe'  or  ('stickynotes' in proc):
		return 'StickyNotesShortcut'
	if ('soundrecorder' in proc)  or  ('voicerecorder' in proc)  or  proc == 'windowsvoicerecorder.exe':
		return 'VoiceRecorderShortcut'
	if proc == 'nvda.exe'  or  proc == 'nvda_nouiaccess.exe':
		return 'NVDAShortcut'
	if proc == 'jfw.exe'  or  proc == 'jaw64.exe':
		return 'JAWSShortcut'
	if proc == 'narrator.exe':
		return 'NarratorShortcut'
	if proc == 'magnify.exe':
		return 'MagnifierShortcut'
	if proc == 'zoomtext.exe'  or  proc == 'ztvideo.exe'  or  proc == 'ztangelia.exe':
		return 'ZoomTextShortcut'
	if proc == 'voiceaccess.exe':
		return 'VoiceAccessShortcut'
	if proc == 'natspeak.exe'  or  proc == 'dragon.exe'  or  proc == 'dragonbar.exe'  or  proc == 'dns.exe':
		return 'DragonShortcut'
	if proc == 'kesi1000.exe'  or  proc == 'k1000.exe'  or  proc == 'kurzweil1000.exe':
		return 'Kurzweil1000Shortcut'
	if proc == 'k3w.exe'  or  proc == 'k3000.exe'  or  proc == 'kesi3000.exe':
		return 'Kurzweil3000Shortcut'
	if proc == 'ipevovisualizer.exe'  or  proc == 'visualizer.exe'  or  proc == 'ipevo.exe':
		return 'IPEVOVisualizerShortcut'
	if proc == 'readandwrite.exe'  or  proc == 'readandwriteforwindows.exe'  or  proc == 'readwrite.exe':
		return 'ReadAndWriteShortcut'
	if proc == 'magic.exe'  or  proc == 'magic64.exe'  or  proc == 'fsmagic.exe':
		return 'MAGicShortcut'
	if proc == 'supernova.exe'  or  proc == 'snova.exe'  or  proc == 'dolsnova.exe':
		return 'SuperNovaShortcut'
	if proc == 'osk.exe':
		return 'OSKShortcut'
	if proc == 'speechuxwiz.exe'  or  proc == 'sapisvr.exe'  or  proc == 'wsrec.exe':
		return 'WindowsSpeechRecognitionShortcut'
	if ('naturalreader' in proc)  or  proc == 'nr.exe':
		return 'NaturalReaderShortcut'
	if proc == 'slack.exe':
		return 'SlackShortcut'
	if proc == 'discord.exe'  or  proc == 'discordptb.exe'  or  proc == 'discordcanary.exe':
		return 'DiscordShortcut'
	if ('zoom' in proc)  and   not ('zoomit' in proc):
		return 'ZoomShortcut'
	if (proc == 'teams.exe'  or  proc == 'ms-teams.exe'  or  proc == 'msteams.exe')  and   not ('steam' in proc):
		return 'TeamsShortcut'
	if proc == 'photoshop.exe'  or  proc == 'photoshop (beta).exe':
		return 'PhotoshopShortcut'
	if proc == '7zfm.exe':
		return 'SevenZipShortcut'
	if proc == 'winrar.exe':
		return 'WinRARShortcut'
	if proc == 'acrord32.exe'  or  proc == 'acrord64.exe'  or  proc == 'acrobat.exe'  or  proc == 'acrobatdc.exe':
		return 'AdobeReaderShortcut'
	if proc == 'explorer.exe'  and  windowTitle != ''  and   not ('program manager' in title):
		return 'FileExplorerShortcut'
	isBrowser = _IsSupportedBrowserProcess(proc)
	if isBrowser:
		webType = _DetectWebShortcutTypeFromText(title + ' ' + browserUrl)
		if webType != '':
			return webType
		return 'BrowserShortcut'
	return ''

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
