import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import RequestFactory
from django.urls import resolve, reverse

from hordak.forms import AccountForm, SimpleTransactionForm
from hordak.models import Account
from hordak.views.accounts import (
    AccountAutocompleteView,
    AccountCreateView,
    AccountUpdateView,
)
from hordak.views.transactions import TransactionCreateView


def test_parent_field_renders_search_input_instead_of_all_account_options():
    form = AccountForm(instance=Account(pk=1))

    rendered = str(form["parent"])

    assert 'type="text"' in rendered
    assert 'name="parent"' in rendered
    assert "<option" not in rendered
    assert 'class="form-control"' in rendered


def test_parent_field_shows_the_current_parent_on_account_edit():
    current_parent = Account(pk=42, name="Cash", full_code="01")
    form = AccountForm(instance=Account(pk=1, parent=current_parent))
    account_query = MagicMock()
    selected_account = SimpleNamespace(
        name="Cash",
        full_code="01",
        is_leaf_node=lambda: True,
        balance="GBP 0.00",
    )
    account_query.with_balances.return_value.first.return_value = selected_account

    with patch.object(Account.objects, "filter", return_value=account_query):
        rendered = str(form["parent"])

    assert 'value="01 Cash [GBP 0.00]"' in rendered


def test_account_search_returns_at_most_twenty_accounts():
    accounts = MagicMock()
    accounts.__getitem__.return_value = [
        SimpleNamespace(
            pk=42,
            uuid="account-uuid",
            name="Cash",
            full_code="01",
            is_leaf_node=lambda: True,
            balance="GBP 0.00",
        ),
        SimpleNamespace(
            pk=43,
            uuid="parent-uuid",
            name="Assets",
            full_code="00",
            is_leaf_node=lambda: False,
            balance="GBP 100.00",
        ),
    ]
    filtered_accounts = MagicMock()
    filtered_accounts.with_balances.return_value.order_by.return_value = accounts
    request = RequestFactory().get(
        "/hordak/accounts/search/autocomplete", {"q": "cash"}
    )
    request.user = SimpleNamespace(is_authenticated=True)

    with patch.object(
        Account.objects, "filter", return_value=filtered_accounts
    ) as account_filter:
        response = AccountAutocompleteView.as_view()(request)

    assert response.status_code == 200
    assert json.loads(response.content) == {
        "results": [
            {"id": "42", "uuid": "account-uuid", "text": "01 Cash [GBP 0.00]"},
            {"id": "43", "uuid": "parent-uuid", "text": "Assets"},
        ]
    }
    accounts.__getitem__.assert_called_once_with(slice(None, 20, None))
    account_filter.assert_called_once()


def test_account_search_skips_short_queries():
    request = RequestFactory().get("/hordak/accounts/search/autocomplete", {"q": "a"})
    request.user = SimpleNamespace(is_authenticated=True)

    with patch.object(Account.objects, "filter") as account_filter:
        response = AccountAutocompleteView.as_view()(request)

    assert response.status_code == 200
    assert json.loads(response.content) == {"results": []}
    account_filter.assert_not_called()


def test_account_create_and_update_routes_render__parent_fields():
    request_factory = RequestFactory()
    create_url = reverse("hordak:accounts_create")
    create_request = request_factory.get(create_url)
    create_request.user = SimpleNamespace(is_authenticated=True)

    with patch.object(Account.objects, "latest", side_effect=Account.DoesNotExist):
        create_response = AccountCreateView.as_view()(create_request)

    update_url = reverse("hordak:accounts_update", kwargs={"uuid": "account-uuid"})
    update_request = request_factory.get(update_url)
    update_request.user = SimpleNamespace(is_authenticated=True)

    with patch.object(AccountUpdateView, "get_object", return_value=Account(pk=1)):
        update_response = AccountUpdateView.as_view()(
            update_request, uuid="account-uuid"
        )

    assert resolve(create_url).func.view_class is AccountCreateView
    assert resolve(update_url).func.view_class is AccountUpdateView
    for response in (create_response, update_response):
        response.render()
        assert response.status_code == 200
        assert b"data-account-autocomplete" in response.content
        assert b'type="text"' in response.content
        assert b'class="col-lg-6"' in response.content


def test_transaction_create_form_uses__uuid_account_fields():
    form = SimpleTransactionForm()

    debit_account = str(form["debit_account"])
    credit_account = str(form["credit_account"])
    amount = str(form["amount"])

    assert form.fields["debit_account"].to_field_name == "uuid"
    assert form.fields["credit_account"].to_field_name == "uuid"
    assert 'name="debit_account"' in debit_account
    assert 'name="credit_account"' in credit_account
    assert 'data-value-field="uuid"' in debit_account
    assert 'data-value-field="uuid"' in credit_account
    assert 'data-clear-style="icon"' in debit_account
    assert 'data-clear-style="icon"' in credit_account
    assert 'class="btn-close position-absolute' in debit_account
    assert 'class="btn-close position-absolute' in credit_account
    assert "<option" not in debit_account
    assert "<option" not in credit_account
    assert "required" in debit_account
    assert "required" in credit_account
    assert 'class="form-control w-auto flex-grow-1"' in amount
    assert 'class="form-select w-auto flex-shrink-0"' in amount


def test_transaction_create_route_renders_two__accounts():
    request = RequestFactory().get("/hordak/transactions/create/")
    request.user = SimpleNamespace(is_authenticated=True)

    response = TransactionCreateView.as_view()(request)
    response.render()

    assert response.status_code == 200
    assert response.content.count(b"data-account-query") == 2
    assert response.content.count(b'class="col-12 col-md-6"') == 5
    assert b"Create transaction" in response.content
