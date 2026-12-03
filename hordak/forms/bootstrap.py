from django import forms


def apply_bootstrap_classes(form, skip=()):
    """Add Bootstrap 5 CSS classes to the widgets of ``form``

    Fields named in ``skip`` are left untouched (e.g. fields with custom widgets).
    """
    for name, field in form.fields.items():
        if name in skip:
            continue
        widget = field.widget
        if isinstance(widget, forms.HiddenInput):
            continue
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs["class"] = "form-check-input"
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs["class"] = "form-select"
        elif isinstance(widget, forms.MultiWidget):
            for sub_widget in widget.widgets:
                if isinstance(sub_widget, (forms.Select, forms.SelectMultiple)):
                    sub_widget.attrs["class"] = "form-select w-auto flex-shrink-0"
                else:
                    sub_widget.attrs["class"] = "form-control w-auto flex-grow-1"
        else:
            widget.attrs["class"] = "form-control"
