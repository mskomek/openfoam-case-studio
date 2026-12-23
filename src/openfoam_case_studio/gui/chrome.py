"""Localized menu and toolbar construction for the OpenFOAM workbench."""

from __future__ import annotations

import wx

from . import i18n


def build_toolbar(frame):
    toolbar = frame.CreateToolBar(wx.TB_HORIZONTAL | wx.TB_FLAT)
    groups = ((('action.new_dictionary', wx.ART_NEW, frame.new_dictionary),
               ('action.new_case', wx.ART_FOLDER, frame.new_case),
               ('action.open', wx.ART_FILE_OPEN, frame._open_file_dialog),
               ('action.open_case', wx.ART_FOLDER_OPEN, frame._open_case_dialog)),
              (('action.save', wx.ART_FILE_SAVE, frame.save_current),
               ('action.lint_file', wx.ART_TICK_MARK, frame.lint_current),
               ('action.lint', wx.ART_EXECUTABLE_FILE, frame.lint_project)),
              (('action.workflow', wx.ART_NEW, frame.show_workflow),
               ('action.commands', wx.ART_LIST_VIEW, frame.command_catalog),
               ('action.job', wx.ART_NORMAL_FILE, frame.generate_job_script)),
              (('action.export', wx.ART_FILE_SAVE_AS, frame.diagnostics.export_report),
               ('action.cancel', wx.ART_CROSS_MARK, frame.cancel_work)))
    frame._tool_items = []
    for group in groups:
        if frame._tool_items:
            toolbar.AddSeparator()
        for key, art, handler in group:
            label = i18n.text(key)
            if key == "action.lint":
                frame.lint_button = wx.Button(toolbar, label=i18n.text("toolbar.lint"))
                frame.lint_button.SetToolTip(label)
                frame.lint_button.Bind(wx.EVT_BUTTON, lambda _event, callback=handler: callback())
                toolbar.AddControl(frame.lint_button)
                continue
            bitmap = wx.ArtProvider.GetBitmap(art, wx.ART_TOOLBAR, frame.FromDIP(wx.Size(16, 16)))
            tool = toolbar.AddTool(wx.ID_ANY, label, bitmap, shortHelp=label)
            tool.SetLongHelp(label)
            ident = tool.GetId()
            frame.Bind(wx.EVT_TOOL, lambda event, callback=handler: callback(), id=ident)
            frame._tool_items.append((ident, key))
    toolbar.AddSeparator()
    frame.release_label = wx.StaticText(toolbar, label=i18n.text("label.release"))
    toolbar.AddControl(frame.release_label)
    frame.release_choice = wx.ComboBox(toolbar, choices=["v2312"], style=wx.CB_READONLY)
    frame.release_choice.SetSelection(0)
    toolbar.AddControl(frame.release_choice)
    toolbar.Realize()


def _add_item(frame, menu, key, callback, accelerator="", check=False):
    ident = wx.NewIdRef()
    kind = wx.ITEM_CHECK if check else wx.ITEM_NORMAL
    item = menu.Append(ident, i18n.text(key), kind=kind)
    if accelerator:
        item.SetItemLabel(f"{i18n.text(key)}\t{accelerator}")
    frame.Bind(wx.EVT_MENU, lambda event: callback(), id=ident)
    return item


def build_menus(frame):
    bar = wx.MenuBar()
    file_menu = wx.Menu()
    _add_item(frame, file_menu, "action.new_dictionary", frame.new_dictionary, "Ctrl+N")
    _add_item(frame, file_menu, "action.new_case", frame.new_case)
    _add_item(frame, file_menu, "action.open", frame._open_file_dialog, "Ctrl+O")
    _add_item(frame, file_menu, "action.open_case", frame._open_case_dialog)
    frame.recent_menu = wx.Menu()
    file_menu.AppendSubMenu(frame.recent_menu, i18n.text("menu.recent"))
    file_menu.AppendSeparator()
    _add_item(frame, file_menu, "action.save", frame.save_current, "Ctrl+S")
    _add_item(frame, file_menu, "action.export", frame.diagnostics.export_report)
    _add_item(frame, file_menu, "action.exit", frame.Close)
    edit_menu = wx.Menu()
    _add_item(frame, edit_menu, "action.find", frame.find_text, "Ctrl+F")
    _add_item(frame, edit_menu, "action.replace", frame.replace_text, "Ctrl+H")
    _add_item(frame, edit_menu, "action.goto", frame.goto_line, "Ctrl+G")
    _add_item(frame, edit_menu, "action.convert", frame.convert_document, "Ctrl+E")
    _add_item(frame, edit_menu, "action.undo_insert", frame.undo_insert, "Ctrl+U")
    lint_menu = wx.Menu()
    _add_item(frame, lint_menu, "action.lint_file", frame.lint_current, "F6")
    _add_item(frame, lint_menu, "action.lint", frame.lint_project, "Shift+F6")
    _add_item(frame, lint_menu, "action.workflow", frame.show_workflow)
    _add_item(frame, lint_menu, "action.commands", frame.command_catalog)
    _add_item(frame, lint_menu, "action.job", frame.generate_job_script)
    _add_item(frame, lint_menu, "action.auto_lint", frame.toggle_auto_lint, check=True)
    view_menu = wx.Menu()
    _add_item(frame, view_menu, "action.lang_en", lambda: frame.set_language("en"))
    _add_item(frame, view_menu, "action.lang_tr", lambda: frame.set_language("tr"))
    view_menu.AppendSeparator()
    frame._pane_menu_items = {}
    for name, key in frame._view_panes:
        item = _add_item(frame, view_menu, key,
                         lambda pane=name: frame.toggle_pane(pane), check=True)
        item.Check(frame._aui.GetPane(name).IsShown())
        frame._pane_menu_items[name] = item
    view_menu.AppendSeparator()
    _add_item(frame, view_menu, "action.reset_layout", frame.reset_layout)
    _add_item(frame, view_menu, "action.preferences", frame.show_preferences)
    help_menu = wx.Menu()
    _add_item(frame, help_menu, "action.about", frame.show_about)
    for menu, key in ((file_menu, "menu.file"), (edit_menu, "menu.edit"),
                      (lint_menu, "menu.lint"), (view_menu, "menu.view"),
                      (help_menu, "menu.help")):
        bar.Append(menu, i18n.text(key))
    frame.SetMenuBar(bar)
    frame._refresh_recent_menu()
