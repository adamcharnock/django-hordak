from django import forms
from django.urls import reverse

from hordak.models import Account


def format_account_label(account):
    name = account.name or "Unnamed Account"
    if not account.is_leaf_node():
        return name

    label = f"{name} [{account.balance}]"
    if account.full_code:
        return f"{account.full_code} {label}"
    return label


class AccountAutocompleteWidget(forms.Widget):
    template_name = "hordak/widgets/account_autocomplete.html"

    def __init__(self, attrs=None, value_field="id", clear_style="link"):
        if value_field not in {"id", "uuid"}:
            raise ValueError("value_field must be 'id' or 'uuid'")
        if clear_style not in {"link", "icon"}:
            raise ValueError("clear_style must be 'link' or 'icon'")
        self.value_field = value_field
        self.clear_style = clear_style
        super().__init__(attrs)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        selected_label = ""

        if value not in (None, ""):
            try:
                selected = (
                    Account.objects.filter(**{self.value_field: value})
                    .with_balances()
                    .first()
                )
            except (TypeError, ValueError):
                selected = None

            if selected:
                selected_label = format_account_label(selected)

        context["widget"]["selected_label"] = selected_label
        context["widget"]["search_url"] = reverse("hordak:account_autocomplete")
        context["widget"]["value_field"] = self.value_field
        context["widget"]["clear_style"] = self.clear_style
        return context
