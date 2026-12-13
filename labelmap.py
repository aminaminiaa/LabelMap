import os
import sys

# Ensure the local extension directory is importable
EXTENSION_DIR = os.path.dirname(os.path.abspath(__file__))
if EXTENSION_DIR not in sys.path:
    sys.path.insert(0, EXTENSION_DIR)

import gi
gi.require_version("Nemo", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import GObject, Nemo, Gtk, Gdk

from labelmap_app.db import LabelDatabase
from labelmap_app.ui import prompt_for_label


class LabelMapExtension(
    GObject.GObject,
    Nemo.MenuProvider,
    Nemo.LocationWidgetProvider,
    Nemo.ColumnProvider,
    Nemo.InfoProvider,
):
    """Nemo extension for tagging files and folders with single-key labels."""

    def __init__(self):
        super().__init__()
        self.db = LabelDatabase()
        self._connected_windows = set()
        self._window_selection = {}

    # ------------------------------------------------------------------
    # Window & keyboard shortcut hooks
    # ------------------------------------------------------------------

    def _attach_window(self, window):
        if window is None or window in self._connected_windows:
            return
        window.connect("key-press-event", self._on_key_press)
        window.connect("destroy", self._on_window_destroy)
        self._connected_windows.add(window)

    def _on_window_destroy(self, window):
        self._connected_windows.discard(window)
        self._window_selection.pop(window, None)

    def _on_key_press(self, window, event):
        # Do not hijack shortcuts while typing in rename boxes or search bars
        focused = window.get_focus()
        if isinstance(focused, (Gtk.Editable, Gtk.TextView)):
            return False

        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        ctrl_shift = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
        if mods != ctrl_shift:
            return False

        if event.keyval in (Gdk.KEY_A, Gdk.KEY_a):
            self._handle_label_action(window, mode="add")
            return True

        if event.keyval in (Gdk.KEY_Q, Gdk.KEY_q):
            self._handle_label_action(window, mode="remove")
            return True

        return False

    # ------------------------------------------------------------------
    # Nemo.LocationWidgetProvider (ensures shortcut hook on every window)
    # ------------------------------------------------------------------

    def get_widget(self, uri, window):
        self._attach_window(window)
        return None

    # ------------------------------------------------------------------
    # Nemo.MenuProvider (tracks selection & adds context menu fallback)
    # ------------------------------------------------------------------

    def get_file_items(self, window, files):
        self._attach_window(window)
        local_files = [f for f in files if f.get_uri_scheme() == "file"]
        self._window_selection[window] = local_files

        if not local_files:
            return []

        add_item = Nemo.MenuItem(
            name="LabelMap::AddLabel",
            label="LabelMap: Add Label (Ctrl+Shift+A)",
            tip="Assign a single-key label to selected item(s)",
        )
        add_item.connect(
            "activate",
            lambda _item, w=window, f=local_files: self._handle_label_action(w, "add", f),
        )

        remove_item = Nemo.MenuItem(
            name="LabelMap::RemoveLabel",
            label="LabelMap: Remove Label (Ctrl+Shift+Q)",
            tip="Remove a single-key label from selected item(s)",
        )
        remove_item.connect(
            "activate",
            lambda _item, w=window, f=local_files: self._handle_label_action(w, "remove", f),
        )

        return [add_item, remove_item]

    def get_background_items(self, window, current_folder):
        self._attach_window(window)
        self._window_selection[window] = []
        return []

    # ------------------------------------------------------------------
    # Nemo.ColumnProvider & Nemo.InfoProvider (shows labels in List View)
    # ------------------------------------------------------------------

    def get_columns(self):
        return [
            Nemo.Column(
                name="LabelMap::labels_column",
                attribute="labelmap_labels",
                label="LabelMap",
                description="Labels assigned by LabelMap",
            )
        ]

    def update_file_info(self, file_info):
        if file_info.get_uri_scheme() != "file":
            return
        location = file_info.get_location()
        if location is None:
            return
        path = location.get_path()
        if not path:
            return

        labels = self.db.get_labels_for_path(path)
        file_info.add_string_attribute("labelmap_labels", ", ".join(labels))

    # ------------------------------------------------------------------
    # Core action handler
    # ------------------------------------------------------------------

    def _handle_label_action(self, window, mode, files=None):
        selected_files = files if files is not None else self._window_selection.get(window, [])
        paths = []
        for f in selected_files:
            loc = f.get_location()
            if loc is not None:
                p = loc.get_path()
                if p:
                    paths.append(p)

        if not paths:
            return

        existing_labels = set()
        for p in paths:
            existing_labels.update(self.db.get_labels_for_path(p))

        label = prompt_for_label(
            parent_window=window,
            mode=mode,
            item_count=len(paths),
            existing_labels=sorted(existing_labels),
        )
        if not label:
            return

        if mode == "add":
            self.db.add_label(label, paths)
        elif mode == "remove":
            self.db.remove_label(label, paths)

        # Refresh file metadata in Nemo so the LabelMap column updates immediately
        for f in selected_files:
            f.invalidate_extension_info()