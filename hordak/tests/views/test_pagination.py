from types import SimpleNamespace

import pytest
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.urls import resolve, reverse

from hordak.views.transactions import TransactionsListView


@pytest.mark.parametrize(
    ("template_name", "context_name"),
    [
        ("hordak/accounts/account_list.html", "accounts"),
        ("hordak/transactions/transaction_list.html", "transactions"),
    ],
)
def test_list_templates_render_pagination_controls(template_name, context_name):
    context = {
        context_name: [],
        "is_paginated": True,
        "page_obj": Paginator(range(10), 5).page(1),
    }

    rendered = render_to_string(template_name, context)

    assert "Page 1 of 2" in rendered
    assert 'href="?page=2"' in rendered
    assert 'class="pagination justify-content-center"' in rendered
    assert "bootstrap/5.1.3/css/bootstrap.min.css" in rendered


def test_transaction_list_route_uses_paginated_view():
    url = reverse("hordak:transactions_list")

    assert url == "/transactions/list/"
    assert resolve(url).func.view_class is TransactionsListView
    assert TransactionsListView.paginate_by == 25


def test_account_actions_render_as_bootstrap_buttons():
    account = SimpleNamespace(
        uuid="account-uuid",
        get_level=lambda: 0,
        is_child_node=False,
        name="Cash",
        get_type_display="Asset",
        get_balance="USD 1.00",
        currencies=["USD"],
        is_leaf_node=True,
    )

    rendered = render_to_string(
        "hordak/accounts/account_list.html",
        {
            "accounts": [account],
            "is_paginated": False,
            "page_obj": Paginator([account], 5).page(1),
        },
    )

    assert 'class="d-flex align-items-center gap-4"' in rendered
    assert 'class="btn btn-primary btn-sm">Transactions</a>' in rendered
    assert 'class="btn btn-outline-secondary btn-sm">Edit</a>' in rendered
