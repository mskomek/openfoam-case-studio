"""OpenFOAM StyledTextCtrl with severity markers and dictionary syntax colours."""

from __future__ import annotations

import wx
import wx.stc as stc

from . import i18n

MARKERS = {"error": 1, "warning": 2, "info": 3}
INDICATORS = {"error": 8, "warning": 9, "info": 10}


class CaseEditor(stc.StyledTextCtrl):
    def __init__(self, parent, on_change=None, on_cursor=None, on_font_size=None,
                 font_size=11, theme="system"):
        super().__init__(parent, style=wx.BORDER_NONE)
        self.SetName(i18n.text("access.editor"))
        self._on_change, self._on_cursor = on_change, on_cursor
        self._on_font_size = on_font_size
        self.font_size, self.theme = int(font_size), theme
        self.file_encoding = "utf-8"
        self.file_eol = "LF"
        self.read_only = False
        self.encoding_reason = ""
        self.SetEOLMode(stc.STC_EOL_LF)
        self._messages: dict[int, list[str]] = {}
        self.SetMarginType(0, stc.STC_MARGIN_NUMBER)
        self.SetMarginType(1, stc.STC_MARGIN_SYMBOL)
        self.SetMarginMask(1, sum(1 << value for value in MARKERS.values()))
        self.SetMarginWidth(1, self.FromDIP(16))
        self.SetTabWidth(4)
        self.SetUseTabs(False)
        self.SetLexer(stc.STC_LEX_CPP)
        self.SetKeyWords(0, "FoamFile version format ascii class dictionary volScalarField "
                         "volVectorField surfaceScalarField application startFrom stopAt "
                         "endTime deltaT writeControl writeInterval boundaryField dimensions "
                         "internalField uniform inletOutlet fixedValue zeroGradient pressureInletOutletVelocity")
        for style in (stc.STC_C_COMMENT, stc.STC_C_COMMENTLINE, stc.STC_C_COMMENTDOC):
            self.StyleSetForeground(style, self._syntax_colour("comment"))
        for style in (stc.STC_C_WORD, stc.STC_C_WORD2):
            self.StyleSetForeground(style, self._syntax_colour("keyword"))
            self.StyleSetBold(style, True)
        for style in (stc.STC_C_STRING, stc.STC_C_STRINGEOL, stc.STC_C_STRINGRAW):
            self.StyleSetForeground(style, self._syntax_colour("string"))
        self.StyleSetForeground(stc.STC_C_NUMBER, self._syntax_colour("number"))
        self.StyleSetForeground(stc.STC_C_OPERATOR, self._syntax_colour("operator"))
        self.SetCaretLineVisible(True)
        self.SetWrapMode(stc.STC_WRAP_NONE)
        self._configure_font()
        self._configure_markers()
        self.apply_theme(theme)
        self.Bind(stc.EVT_STC_CHANGE, self._changed)
        self.Bind(stc.EVT_STC_UPDATEUI, self._update_ui)
        self.Bind(stc.EVT_STC_DWELLSTART, self._dwell_start)
        self.Bind(stc.EVT_STC_DWELLEND, lambda _event: self.CallTipCancel())
        self.Bind(wx.EVT_KEY_DOWN, self._key_down)

    def _syntax_colour(self, role):
        dark = self.theme == "dark" or (self.theme == "system" and _is_dark(
            wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)))
        values = {"comment": ((145, 190, 150), (86, 125, 96)),
                  "keyword": ((132, 175, 255), (40, 82, 168)),
                  "string": ((255, 183, 115), (153, 82, 39)),
                  "number": ((210, 160, 245), (126, 67, 152)),
                  "operator": ((215, 215, 215), (75, 75, 75))}
        return wx.Colour(*(values[role][0 if dark else 1]))

    def _configure_font(self):
        font = wx.Font(wx.FontInfo(self.font_size).Family(wx.FONTFAMILY_TELETYPE))
        self.StyleSetFont(stc.STC_STYLE_DEFAULT, font)
        self.StyleSetFont(stc.STC_STYLE_LINENUMBER, font)
        self.StyleClearAll()
        self._resize_line_margin()

    def _resize_line_margin(self):
        digits = max(2, len(str(max(1, self.GetLineCount()))))
        width = self.TextWidth(stc.STC_STYLE_LINENUMBER, "9" * digits)
        self.SetMarginWidth(0, width + self.FromDIP(12))

    def _configure_markers(self):
        for severity, shape in (("error", stc.STC_MARK_CIRCLE),
                                ("warning", stc.STC_MARK_SHORTARROW),
                                ("info", stc.STC_MARK_SMALLRECT)):
            color = _severity_colour(severity, self.theme)
            self.MarkerDefine(MARKERS[severity], shape, wx.Colour(255, 255, 255), color)
            self.IndicatorSetStyle(INDICATORS[severity], stc.STC_INDIC_SQUIGGLE)
            self.IndicatorSetForeground(INDICATORS[severity], color)

    def apply_theme(self, theme="system"):
        self.theme = theme
        if theme == "dark":
            background, foreground = wx.Colour(32, 34, 38), wx.Colour(230, 232, 236)
        elif theme == "light":
            background, foreground = wx.Colour(250, 250, 250), wx.Colour(32, 34, 38)
        else:
            background = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)
            foreground = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        self.StyleSetBackground(stc.STC_STYLE_DEFAULT, background)
        self.StyleSetForeground(stc.STC_STYLE_DEFAULT, foreground)
        self.SetCaretForeground(foreground)
        self.SetCaretLineBackground(wx.Colour(48, 52, 58) if _is_dark(background)
                                    else wx.Colour(238, 241, 245))
        self.SetSelBackground(True, wx.SystemSettings.GetColour(wx.SYS_COLOUR_HIGHLIGHT))
        self._configure_font()
        self._configure_markers()
        for style, role in ((stc.STC_C_COMMENT, "comment"),
                            (stc.STC_C_COMMENTLINE, "comment"),
                            (stc.STC_C_COMMENTDOC, "comment"),
                            (stc.STC_C_WORD, "keyword"), (stc.STC_C_WORD2, "keyword"),
                            (stc.STC_C_STRING, "string"), (stc.STC_C_STRINGEOL, "string"),
                            (stc.STC_C_STRINGRAW, "string"), (stc.STC_C_NUMBER, "number"),
                            (stc.STC_C_OPERATOR, "operator")):
            self.StyleSetForeground(style, self._syntax_colour(role))

    def set_font_size(self, size):
        self.font_size = max(8, min(28, int(size)))
        self._configure_font()
        if self._on_font_size:
            self._on_font_size(self.font_size)

    def apply_text_info(self, info):
        """Load decoded bytes with their encoding/EOL and lock unsafe files."""
        self.file_encoding = info.encoding
        self.file_eol = info.eol
        self.read_only = info.read_only
        self.encoding_reason = info.reason
        from openfoam_case_studio.core.text_encoding import convert_eol
        self.SetEOLMode(stc.STC_EOL_LF)
        self.SetText(convert_eol(info.text, "LF"))
        self.SetReadOnly(info.read_only)
        self.GotoPos(self.GetTextLength())
        self.SetSavePoint()

    def apply_conversion(self, encoding: str, eol: str):
        """Change the in-memory encoding/EOL style for the next save."""
        from openfoam_case_studio.core.text_encoding import DISPLAY_NAMES, EOL_STYLES
        if encoding not in DISPLAY_NAMES or eol not in EOL_STYLES:
            raise ValueError("unsupported conversion target")
        self.file_encoding, self.file_eol = encoding, eol

    def clear_diagnostics(self):
        for severity in MARKERS:
            self.MarkerDeleteAll(MARKERS[severity])
            self.SetIndicatorCurrent(INDICATORS[severity])
            self.IndicatorClearRange(0, self.GetTextLength())
        self._messages.clear()

    def mark_diagnostic(self, line: int, column=1, end_column=None,
                        severity="error", message=""):
        index = max(0, int(line) - 1)
        severity = severity if severity in MARKERS else "info"
        self.MarkerAdd(index, MARKERS[severity])
        start = self.PositionFromLine(index) + max(0, int(column or 1) - 1)
        end = self.GetLineEndPosition(index) if end_column is None else (
            self.PositionFromLine(index) + int(end_column))
        self.SetIndicatorCurrent(INDICATORS[severity])
        self.IndicatorFillRange(start, max(1, end - start))
        if message:
            self._messages.setdefault(index, []).append(str(message))

    def goto_line(self, line: int):
        self.GotoLine(max(0, min(self.GetLineCount() - 1, int(line) - 1)))
        self.SetFocus()

    def _changed(self, event):
        self._resize_line_margin()
        if self._on_change:
            self._on_change()
        event.Skip()

    def _update_ui(self, event):
        self._resize_line_margin()
        self._match_brace()
        if self._on_cursor:
            position = self.GetCurrentPos()
            self._on_cursor(self.LineFromPosition(position) + 1, self.GetColumn(position) + 1)
        event.Skip()

    def _match_brace(self):
        position = self.GetCurrentPos()
        candidate = position if self.GetCharAt(position) in b"{}[]()" else position - 1
        if candidate < 0 or self.GetCharAt(candidate) not in b"{}[]()":
            self.BraceBadLight(-1)
            return
        match = self.BraceMatch(candidate)
        self.BraceHighlight(candidate, match) if match >= 0 else self.BraceBadLight(candidate)

    def _dwell_start(self, event):
        position = event.GetPosition()
        messages = self._messages.get(self.LineFromPosition(position), [])
        if messages:
            self.CallTipShow(position, "\n".join(messages))
        event.Skip()

    def _key_down(self, event):
        key = event.GetKeyCode()
        if event.ControlDown() and key in (ord("="), ord("+"), wx.WXK_ADD):
            self.set_font_size(self.font_size + 1)
        elif event.ControlDown() and key in (ord("-"), wx.WXK_SUBTRACT):
            self.set_font_size(self.font_size - 1)
        else:
            event.Skip()


def _is_dark(colour):
    return colour.Red() + colour.Green() + colour.Blue() < 384


def _severity_colour(severity, theme):
    dark = theme == "dark" or (theme == "system" and _is_dark(
        wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)))
    colours = {"error": ((255, 125, 120), (185, 40, 40)),
               "warning": ((255, 205, 100), (170, 110, 0)),
               "info": ((135, 185, 255), (35, 90, 175))}
    return wx.Colour(*(colours[severity][0 if dark else 1]))
