import os
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk


KP_DIGITS = {
    Gdk.KEY_KP_0: "0",
    Gdk.KEY_KP_1: "1",
    Gdk.KEY_KP_2: "2",
    Gdk.KEY_KP_3: "3",
    Gdk.KEY_KP_4: "4",
    Gdk.KEY_KP_5: "5",
    Gdk.KEY_KP_6: "6",
    Gdk.KEY_KP_7: "7",
    Gdk.KEY_KP_8: "8",
    Gdk.KEY_KP_9: "9",
}

MODIFIER_KEYS = {
    Gdk.KEY_Shift_L,
    Gdk.KEY_Shift_R,
    Gdk.KEY_Control_L,
    Gdk.KEY_Control_R,
    Gdk.KEY_Alt_L,
    Gdk.KEY_Alt_R,
    Gdk.KEY_Super_L,
    Gdk.KEY_Super_R,
    Gdk.KEY_Caps_Lock,
    Gdk.KEY_Num_Lock,
}


def extract_latin_alnum(event, widget=None):
    """Return an uppercase A-Z or 0-9 character regardless of active keyboard layout."""
    if event.keyval in MODIFIER_KEYS:
        return None

    if event.keyval in KP_DIGITS:
        return KP_DIGITS[event.keyval]

    # Translate using base Latin keyboard group (group 0) so shortcuts & labels work even on non-English layouts
    display = widget.get_display() if widget is not None else Gdk.Display.get_default()
    if display is not None:
        keymap = Gdk.Keymap.get_for_display(display)
        ok, keyval, _, _, _ = keymap.translate_keyboard_state(
            event.hardware_keycode, Gdk.ModifierType(0), 0
        )
        if ok:
            char = chr(Gdk.keyval_to_unicode(keyval))
            if char.isascii() and char.isalnum():
                return char.upper()

    char = chr(Gdk.keyval_to_unicode(event.keyval))
    if char.isascii() and char.isalnum():
        return char.upper()

    return None


class LabelKeyDialog(Gtk.Dialog):
    """Lightweight modal dialog that captures a single alphanumeric label key."""

    def __init__(self, parent, mode: str, paths: list, current_labels: list):
        is_add = mode == "add"
        title = "LabelMap - Add Label" if is_add else "LabelMap - Remove Label"
        super().__init__(title=title, transient_for=parent, modal=True, destroy_with_parent=True)

        self.selected_label = None
        self.set_resizable(False)
        self.set_default_size(360, -1)
        self.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)

        content = self.get_content_area()
        content.set_spacing(10)
        content.set_margin_top(16)
        content.set_margin_bottom(16)
        content.set_margin_start(20)
        content.set_margin_end(20)

        header = Gtk.Label()
        action_text = "Add Label" if is_add else "Remove Label"
        header.set_markup(f"<span size='large' weight='bold'>{action_text}</span>")
        header.set_xalign(0)
        content.pack_start(header, False, False, 0)

        if len(paths) == 1:
            target_text = f"Target: {os.path.basename(paths[0]) or paths[0]}"
        else:
            target_text = f"Target: {len(paths)} selected items"

        target_label = Gtk.Label(label=target_text)
        target_label.set_xalign(0)
        target_label.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
        content.pack_start(target_label, False, False, 0)

        existing_text = ", ".join(current_labels) if current_labels else "None"
        existing_label = Gtk.Label(label=f"Current labels: {existing_text}")
        existing_label.set_xalign(0)
        content.pack_start(existing_label, False, False, 0)

        prompt = Gtk.Label()
        prompt.set_markup(
            "Press a key (<b>A-Z</b> or <b>0-9</b>) on your keyboard.\n"
            "<span size='small' alpha='70%'>Press Esc to cancel</span>"
        )
        prompt.set_xalign(0)
        content.pack_start(prompt, False, False, 6)

        self.connect("key-press-event", self._on_key_press)
        self.show_all()

    def _on_key_press(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.response(Gtk.ResponseType.CANCEL)
            return True

        char = extract_latin_alnum(event, self)
        if char:
            self.selected_label = char
            self.response(Gtk.ResponseType.OK)
            return True

        return False


def show_status_toast(parent_window, message: str, duration_ms: int = 2000) -> None:
    """Display a non-blocking temporary status notification without external dependencies."""
    popup = Gtk.Window(type=Gtk.WindowType.POPUP)
    popup.set_decorated(False)
    popup.set_skip_taskbar_hint(True)
    popup.set_skip_pager_hint(True)
    if parent_window is not None:
        popup.set_transient_for(parent_window)
        popup.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    else:
        popup.set_position(Gtk.WindowPosition.CENTER)

    css = b"""
    window {
        background-color: #2b2b2b;
        border: 1px solid #4a4a4a;
        border-radius: 6px;
    }
    label {
        color: #ffffff;
        font-size: 13px;
        padding: 10px 18px;
    }
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css)

    label = Gtk.Label(label=message)
    popup.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    label.get_style_context().add_provider(provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    popup.add(label)
    popup.show_all()

    GLib.timeout_add(duration_ms, lambda: popup.destroy() or False)