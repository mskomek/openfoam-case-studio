"""Shared right-click actions and expansion-state preservation for wx trees."""

from __future__ import annotations

import wx

from . import i18n


def tree_path(tree: wx.TreeCtrl, item: wx.TreeItemId) -> tuple[str, ...]:
    """Stable path of labels from the root to an item (empty tuple for the root)."""
    parts: list[str] = []
    while item.IsOk():
        parent = tree.GetItemParent(item)
        if not parent.IsOk():
            break
        parts.append(tree.GetItemText(item))
        item = parent
    return tuple(reversed(parts))


def _walk(tree: wx.TreeCtrl, item: wx.TreeItemId):
    if not item.IsOk():
        return
    yield item
    child, cookie = tree.GetFirstChild(item)
    while child.IsOk():
        yield from _walk(tree, child)
        child, cookie = tree.GetNextChild(item, cookie)


def expanded_keys(tree: wx.TreeCtrl) -> set[tuple[str, ...]]:
    root = tree.GetRootItem()
    return {tree_path(tree, item) for item in _walk(tree, root) if tree.IsExpanded(item)}


def restore_expanded(tree: wx.TreeCtrl, keys: set[tuple[str, ...]]) -> None:
    root = tree.GetRootItem()
    for item in _walk(tree, root):
        if tree_path(tree, item) in keys:
            tree.Expand(item)


class TreeExpansionMemory:
    """Remember expanded keys even when filtering temporarily hides a branch."""

    def __init__(self, tree: wx.TreeCtrl):
        self.tree = tree
        self.keys: set[tuple[str, ...]] = set()
        tree.Bind(wx.EVT_TREE_ITEM_EXPANDED, self._on_expanded)
        tree.Bind(wx.EVT_TREE_ITEM_COLLAPSED, self._on_collapsed)

    def _on_expanded(self, event):
        if event.GetItem().IsOk():
            self.keys.add(tree_path(self.tree, event.GetItem()))
        event.Skip()

    def _on_collapsed(self, event):
        if event.GetItem().IsOk():
            self.keys.discard(tree_path(self.tree, event.GetItem()))
        event.Skip()

    def capture(self) -> set[tuple[str, ...]]:
        self.keys |= expanded_keys(self.tree)
        return set(self.keys)

    def apply(self, keys: set[tuple[str, ...]]) -> None:
        self.keys = set(keys)
        restore_expanded(self.tree, self.keys)


class TreeContextMenu:
    """Expand All, Collapse All, and node-level expand/collapse for any wx.TreeCtrl."""

    def __init__(self, tree: wx.TreeCtrl):
        self.tree = tree
        self._bindings: list[tuple[int, str]] = []
        tree.Bind(wx.EVT_TREE_ITEM_MENU, self._on_menu)

    def build_menu(self, item: wx.TreeItemId):
        keys = ["action.expand_all", "action.collapse_all",
                "action.collapse_node" if self.tree.IsExpanded(item) else "action.expand_node"]
        menu = wx.Menu()
        ids: dict[str, int] = {}
        for key in keys:
            entry = menu.Append(wx.ID_ANY, i18n.text(key))
            ids[key] = entry.GetId()
        self._bindings = [(ident, key) for key, ident in ids.items()]
        for ident, key in self._bindings:
            self.tree.Bind(wx.EVT_MENU, lambda _event, k=key, target=item: self.run(k, target),
                           id=ident)
        return menu, ids

    def _on_menu(self, event):
        item = event.GetItem()
        if item.IsOk():
            self.popup(item)
        else:
            event.Skip()

    def popup(self, item: wx.TreeItemId, position=None):
        menu, _identifiers = self.build_menu(item)
        try:
            if position is None or position == wx.DefaultPosition:
                self.tree.PopupMenu(menu)
            else:
                self.tree.PopupMenu(menu, position)
        finally:
            for ident, _key in self._bindings:
                self.tree.Unbind(wx.EVT_MENU, id=ident)
            self._bindings.clear()
            menu.Destroy()

    def run(self, action: str, item: wx.TreeItemId) -> None:
        if not item.IsOk():
            return
        if action == "action.expand_all":
            for node in _walk(self.tree, self.tree.GetRootItem()):
                self.tree.Expand(node)
        elif action == "action.collapse_all":
            for node in reversed(list(_walk(self.tree, self.tree.GetRootItem()))):
                self.tree.Collapse(node)
        elif action == "action.expand_node":
            self.tree.Expand(item)
        elif action == "action.collapse_node":
            self.tree.Collapse(item)
