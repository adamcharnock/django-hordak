from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.urls.base import reverse_lazy
from django.views import View
from django.views.generic.detail import SingleObjectMixin
from django.views.generic.edit import CreateView, UpdateView
from django.views.generic.list import ListView

from hordak.defaults import RECORDS_PER_PAGE
from hordak.forms import accounts as account_forms
from hordak.models import Account, Leg
from hordak.widgets import format_account_label


class AccountListView(LoginRequiredMixin, ListView):
    """View for listing accounts

    Examples:

        .. code-block:: python

            urlpatterns = [
                ...
                url(r'^accounts/$', AccountListView.as_view(), name='accounts_list'),
            ]

    """

    model = Account
    template_name = "hordak/accounts/account_list.html"
    context_object_name = "accounts"
    paginate_by = RECORDS_PER_PAGE


class AccountCreateView(LoginRequiredMixin, CreateView):
    """View for creating accounts

    Examples:

        .. code-block:: python

            urlpatterns = [
                ...
                url(r'^accounts/create/$',
                    AccountCreateView.as_view(success_url=reverse_lazy('accounts_list')),
                    name='accounts_create'),
            ]

    """

    form_class = account_forms.AccountForm
    template_name = "hordak/accounts/account_create.html"
    success_url = reverse_lazy("hordak:accounts_list")


class AccountUpdateView(LoginRequiredMixin, UpdateView):
    """View for updating accounts

    Note that :class:`hordak.forms.AccountForm` prevents updating of the ``currency``
    and ``type`` fields. Also note that this view expects to receive the Account's
    ``uuid`` field in the URL (see example below).

    Examples:

        .. code-block:: python

            urlpatterns = [
                ...
                url(r'^accounts/update/(?P<uuid>.+)/$',
                    AccountUpdateView.as_view(success_url=reverse_lazy('accounts_list')),
                    name='accounts_update'),
            ]

    """

    model = Account
    form_class = account_forms.AccountForm
    template_name = "hordak/accounts/account_update.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"
    context_object_name = "account"
    success_url = reverse_lazy("hordak:accounts_list")


# TODO: remove ignore comment once https://github.com/typeddjango/django-stubs/issues/873 is fixed
class AccountTransactionsView(LoginRequiredMixin, SingleObjectMixin, ListView):  # type: ignore
    template_name = "hordak/accounts/account_transactions.html"
    model = Leg
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super(AccountTransactionsView, self).get(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = Account.objects.all()
        return super(AccountTransactionsView, self).get_object(queryset)

    def get_context_object_name(self, obj):
        return "legs" if hasattr(obj, "__iter__") else "account"

    def get_queryset(self):
        queryset = super(AccountTransactionsView, self).get_queryset()
        queryset = (
            Leg.objects.filter(account=self.object)
            .order_by("-transaction__date", "-pk")
            .select_related("transaction")
        )
        return queryset


class AccountAutocompleteView(LoginRequiredMixin, View):
    result_limit = 20

    def get(self, request, *args, **kwargs):
        query = request.GET.get("q", "").strip()
        results = []

        if len(query) >= 2:
            accounts = (
                Account.objects.filter(
                    Q(name__icontains=query) | Q(full_code__icontains=query)
                )
                .with_balances()
                .order_by("name", "pk")[: self.result_limit]
            )
            results = [
                {
                    "id": str(account.pk),
                    "uuid": str(account.uuid),
                    "text": format_account_label(account),
                }
                for account in accounts
            ]

        return JsonResponse({"results": results})
