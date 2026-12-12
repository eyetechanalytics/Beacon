# -*- coding: UTF-8 -*-
# Beacon keyboard shortcut guides for NVDA.
# Copyright (C) 2026 EyeTech Analytics LLC.
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

import html
import json
import os

import wx

import addonHandler
import api
import globalPluginHandler
import gui
import languageHandler
import ui
from logHandler import log
from scriptHandler import script

from .detect import detect

addonHandler.initTranslation()

WEBSITE = "https://www.eyetechanalytics.com"
_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_data = None


def _loadData():
	"""Loads the guides in NVDA's language, falling back to English."""
	global _data
	if _data is not None:
		return _data
	lang = (languageHandler.getLanguage() or "en").replace("-", "_")
	for code in (lang, lang.split("_")[0], "en"):
		path = os.path.join(_DATA_DIR, code + ".json")
		if os.path.isfile(path):
			with open(path, encoding="utf-8") as f:
				_data = json.load(f)
			break
	return _data


def _renderItems(items):
	"""Turns guide items into simple HTML: headings for sections, one line per shortcut."""
	out = []
	for item in items:
		kind = item[0]
		if kind == "r":
			out.append("<p>%s: <b>%s</b></p>" % (html.escape(item[1]), html.escape(item[2])))
		elif kind in ("h1", "h2"):
			out.append("<%s>%s</%s>" % (kind, html.escape(item[1]), kind))
		else:
			out.append("<p>%s</p>" % html.escape(item[1]))
	return "\n".join(out)


def guideHtml(key, withNvdaCommands=False):
	"""Returns (title, html) for one guide, or (None, None) when the key is unknown."""
	data = _loadData()
	guide = data["guides"].get(key)
	if not guide:
		return None, None
	parts = ["<p>%s</p>" % html.escape(guide["description"])]
	parts.append(_renderItems(data["content"][guide["content"]]))
	overlay = data["nvda"].get(key) if withNvdaCommands else None
	if overlay:
		# Translators: heading above the NVDA commands that are useful in an application.
		# {app} is the name of the application's guide, for example "Microsoft Word Keyboard Shortcuts".
		parts.append("<h1>%s</h1>" % html.escape(_("NVDA commands for {app}").format(app=guide["title"])))
		parts.append(_renderItems(data["content"][overlay]))
	return guide["title"], "\n".join(parts)


def showGuide(key, withNvdaCommands=False):
	title, body = guideHtml(key, withNvdaCommands)
	if title is None:
		log.error("Beacon: no guide named %r" % key)
		return
	ui.browseableMessage(body, title, isHtml=True)


def showAbout():
	version = addonHandler.getCodeAddon().manifest["version"]
	lines = [
		# Translators: text of the About window. {version} is the add-on version.
		_("Beacon keyboard shortcut guides for NVDA, version {version}.").format(version=version),
		# Translators: text of the About window.
		_("NVDA+Alt+B shows the shortcuts for the application you are using."),
		# Translators: text of the About window.
		_("NVDA+Alt+H opens the list of all guides."),
		# Translators: text of the About window.
		_("You can change both commands in NVDA's Input Gestures dialog, under Beacon."),
		# Translators: text of the About window.
		_("Beacon is free, from EyeTech Analytics. Beacon for Windows, which also works with JAWS, Narrator and without a screen reader, is at www.eyetechanalytics.com."),
	]
	# Translators: title of the About window.
	ui.browseableMessage("\n".join("<p>%s</p>" % html.escape(x) for x in lines), _("About Beacon"), isHtml=True)


def buildMenu():
	"""Builds a wx.Menu of every guide, grouped as in Beacon for Windows."""
	def fill(menu, entries):
		for entry in entries:
			if entry == "-":
				menu.AppendSeparator()
			elif isinstance(entry[1], list):
				sub = wx.Menu()
				fill(sub, entry[1])
				menu.AppendSubMenu(sub, entry[0])
			else:
				item = menu.Append(wx.ID_ANY, entry[0])
				menu.Bind(wx.EVT_MENU, lambda evt, key=entry[1]: wx.CallAfter(showGuide, key), item)
	menu = wx.Menu()
	fill(menu, _loadData()["menu"])
	menu.AppendSeparator()
	# Translators: menu item that opens the EyeTech Analytics website.
	item = menu.Append(wx.ID_ANY, _("EyeTech Analytics &website"))
	menu.Bind(wx.EVT_MENU, lambda evt: os.startfile(WEBSITE), item)
	# Translators: menu item that shows information about this add-on.
	item = menu.Append(wx.ID_ANY, _("&About Beacon"))
	menu.Bind(wx.EVT_MENU, lambda evt: wx.CallAfter(showAbout), item)
	return menu


def focusedGuideKey():
	"""Works out which guide fits the application that has focus."""
	focus = api.getFocusObject()
	processName = ""
	try:
		processName = focus.appModule.appName or ""
	except Exception:
		pass
	title = ""
	try:
		title = api.getForegroundObject().name or ""
	except Exception:
		pass
	url = ""
	try:
		interceptor = focus.treeInterceptor
		if interceptor is not None:
			url = interceptor.documentConstantIdentifier or ""
	except Exception:
		pass
	return detect(processName, title, url)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	# Translators: the name of this add-on's category in NVDA's Input Gestures dialog.
	scriptCategory = _("Beacon")

	def __init__(self):
		super().__init__()
		self._toolsItem = None
		try:
			toolsMenu = gui.mainFrame.sysTrayIcon.toolsMenu
			self._toolsMenu = toolsMenu
			# Translators: the Beacon submenu in NVDA's Tools menu.
			self._toolsItem = toolsMenu.AppendSubMenu(buildMenu(), _("&Beacon shortcut guides"))
		except Exception:
			log.exception("Beacon: could not add the Tools menu entry")

	def terminate(self):
		try:
			if self._toolsItem is not None:
				self._toolsMenu.Remove(self._toolsItem)
		except Exception:
			pass
		super().terminate()

	def _popupMenu(self):
		menu = buildMenu()
		gui.mainFrame.prePopup()
		try:
			gui.mainFrame.PopupMenu(menu)
		finally:
			gui.mainFrame.postPopup()
			menu.Destroy()

	@script(
		# Translators: description of a command, shown in NVDA's Input Gestures dialog.
		description=_("Shows the keyboard shortcuts for the application that has focus"),
		gesture="kb:NVDA+alt+b",
	)
	def script_focusedApplication(self, gesture):
		key = focusedGuideKey()
		if key:
			wx.CallAfter(showGuide, key, True)
			return
		# Translators: spoken when Beacon has no guide for the focused application.
		ui.message(_("Beacon has no guide for this application. Opening the list of guides."))
		wx.CallAfter(self._popupMenu)

	@script(
		# Translators: description of a command, shown in NVDA's Input Gestures dialog.
		description=_("Opens the menu of all Beacon keyboard shortcut guides"),
		gesture="kb:NVDA+alt+h",
	)
	def script_guideMenu(self, gesture):
		wx.CallAfter(self._popupMenu)
