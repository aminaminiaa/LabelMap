import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gtk, Gdk


KEYPAD_DIGITS = {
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


def _extract_label_key(keyval):
    """Extract a single ASCII A-Z or 0-9 key from a GDK keyval."""
    if keyval in KEYPAD_DIGITS:
        return KEYPAD_DIGITS[keyval]

    uni = Gdk.keyval_to_unicode(keyval)
    if 0 < uni < 128:
        ch = chr(uni).upper()
        if ("A" <= ch <= "Z") or ("0" <= ch <= "9"):
            return ch
    return None


def prompt_for_label(parent_window, mode, item_count, existing_labels=None):
    """
    Open a lightweight modal dialog that captures a single A-Z / 0-9 keypress.
    Returns the uppercase label character, or None if cancelled.
    """
    is_add = mode == "add"
    title = "LabelMap — Add Label" if is_add else "LabelMap — Remove Label"
    action_verb = "add a label to" if is_add else "remove a label from"
    item_word = "item" if item_count == 1 else "items"

    dialog = Gtk.Dialog(
        title=title,
        transient_for=parent_window,
        modal=True,
        destroy_with_parent=True,
    )
    dialog.set_resizable(False)
    dialog.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    dialog.set_border_width(14)

    box = dialog.get_content_area()
    box.set_spacing(8)

    main_label = Gtk.Label()
    main_label.set_markup(
        f"<b>Press a letter (A–Z) or number (0–9)</b> to {action_verb} {item_count} selected {item_word}."
    )
    main_label.set_xalign(0)
    box.add(main_label)

    if existing_labels:
        current_label = Gtk.Label()
        current_label.set_markup(f"<small>Current labels: <b>{', '.join(existing_labels)}</b></small>")
        current_label.set_xalign(0)
        box.add(current_label)

    hint_label = Gtk.Label()
    hint_label.set_markup("<small>Press <b>Esc</b> to cancel.</small>")
    hint_label.set_xalign(0)
    box.add(hint_label)

    result = {"label": None}

    def on_key_press(_widget, event):
        if event.keyval == Gdk.KEY_Escape:
            dialog.response(Gtk.ResponseType.CANCEL)
            return True

        key = _extract_label_key(event.keyval)
        if key is not None:
            result["label"] = key
            dialog.response(Gtk.ResponseType.OK)
            return True
        return False

    dialog.connect("key-press-event", on_key_press)
    dialog.show_all()
    dialog.run()
    dialog.destroy()

    return result["label"]