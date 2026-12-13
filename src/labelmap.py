import os
import sys
import weakref
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GObject, Gtk, Nemo


EXTENSION_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(EXTENSION_DIR, "LabelMap")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from database import LabelDatabase
from ui import LabelKeyDialog, extract_latin_alnum, show_status_toast


class LabelMapExtension(
    GObject.GObject,
    Nemo.MenuProvider,
    Nemo.LocationWidgetProvider,
    Nemo.ColumnProvider,
    Nemo.InfoProvider,
):
    """Nemo extension for tagging local files and folders with single-key labels."""

    def __init__(self):
        super().__init__()
        db_path = os.path.join(APP_DIR, "labelmap.db")
        self.db = LabelDatabase(db_path)
        self._attached_windows = weakref.WeakSet()
        self._selection_by_window = weakref.WeakKeyDictionary()

    def _attach_window(self, window) -> None:
        if window is None or window in self._attached_windows:
            return
        window.connect("key-press-event", self._on_window_key_press)
        self._attached_windows.add(window)

    # --- Nemo.LocationWidgetProvider ---
    def get_widget(self, uri, window):
        self._attach_window(window)
        # Clear cached selection when navigating to a different folder
        if window is not None:
            self._selection_by_window[window] = []
        return None

    # --- Nemo.ColumnProvider ---
    def get_columns(self):
        return [
            Nemo.Column(
                name="LabelMap::labels_column",
                attribute="labelmap_labels",
                label="Labels",
                description="Labels assigned with LabelMap",
            )
        ]

    # --- Nemo.InfoProvider ---
    def update_file_info(self, file_info):
        location = file_info.get_location()
        if location is None:
            return
        path = location.get_path()
        if not path:
            return
        labels = self.db.get_labels_for_path(path)
        file_info.add_string_attribute("labelmap_labels", ", ".join(labels))

    # --- Nemo.MenuProvider ---
    def get_file_items(self, window, files):
        self._attach_window(window)
        if window is not None:
            self._selection_by_window[window] = list(files)

        if not files:
            return []

        top_item = Nemo.MenuItem(
            name="LabelMap::Menu",
            label="LabelMap",
            tip="Manage file and folder labels",
        )
        submenu = Nemo.Menu()
        top_item.set_submenu(submenu)

        add_item = Nemo.MenuItem(
            name="LabelMap::AddLabel",
            label="Add Label... (Ctrl+Shift+A)",
            tip="Assign a letter or number label to selected items",
        )
        add_item.connect("activate", self._on_menu_action, window, list(files), "add")
        submenu.append_item(add_item)

        remove_item = Nemo.MenuItem(
            name="LabelMap::RemoveLabel",
            label="Remove Label... (Ctrl+Shift+Q)",
            tip="Remove a label from selected items",
        )
        remove_item.connect("activate", self._on_menu_action, window, list(files), "remove")
        submenu.append_item(remove_item)

        return [top_item]

    def _on_menu_action(self, menu_item, window, files, mode):
        self._prompt_and_apply(window, mode, files)

    def _on_window_key_press(self, window, event):
        # Ignore shortcuts while user is typing in rename box, search bar, or address bar
        focus = window.get_focus()
        if isinstance(focus, (Gtk.Editable, Gtk.TextView)):
            return False

        modifiers = event.state & Gtk.accelerator_get_default_mod_mask()
        ctrl_shift = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
        if modifiers != ctrl_shift:
            return False

        key = extract_latin_alnum(event, window)
        if key == "A":
            self._prompt_and_apply(window, "add")
            return True
        if key == "Q":
            self._prompt_and_apply(window, "remove")
            return True

        return False

    def _extract_local_files(self, files):
        valid_files = []
        valid_paths = []
        for item in files:
            location = item.get_location()
            if location is None:
                continue
            path = location.get_path()
            if path:
                valid_files.append(item)
                valid_paths.append(path)
        return valid_files, valid_paths

    def _prompt_and_apply(self, window, mode: str, files=None):
        if files is None:
            files = self._selection_by_window.get(window, [])

        valid_files, paths = self._extract_local_files(files)
        if not paths:
            show_status_toast(window, "LabelMap: Select one or more local files or folders first.")
            return

        current_labels = self.db.get_labels_for_paths(paths)
        dialog = LabelKeyDialog(window, mode=mode, paths=paths, current_labels=current_labels)
        response = dialog.run()
        chosen_label = dialog.selected_label
        dialog.destroy()

        if response != Gtk.ResponseType.OK or not chosen_label:
            return

        if mode == "add":
            added = self.db.add_label(chosen_label, paths)
            if added > 0:
                msg = f"Label [{chosen_label}] added to {added} item(s)."
            else:
                msg = f"Selected item(s) already have label [{chosen_label}]."
        else:
            removed = self.db.remove_label(chosen_label, paths)
            if removed > 0:
                msg = f"Label [{chosen_label}] removed from {removed} item(s)."
            else:
                msg = f"Label [{chosen_label}] was not assigned to selected item(s)."

        for item in valid_files:
            item.invalidate_extension_info()

        show_status_toast(window, msg)