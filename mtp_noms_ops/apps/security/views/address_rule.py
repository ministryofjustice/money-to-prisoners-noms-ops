from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic.edit import BaseFormView

from security.forms.address_rule import AddressRuleListForm, AddressRuleSwitchForm
from security.views.object_base import SecurityView


class AddressRuleListView(SecurityView):
    """
    View list of rules that hold credits because of the billing address
    """
    title = _('Address rules')
    template_name = 'security/address-rule-list.html'
    form_class = AddressRuleListForm


class AddressRuleSwitchView(BaseFormView):
    """
    Turn an address rule on or off
    """
    form_class = AddressRuleSwitchForm
    success_url = reverse_lazy('security:address_rules')

    def get_form_kwargs(self):
        form_kwargs = super().get_form_kwargs()
        form_kwargs.update(
            request=self.request,
            address_rule_id=self.kwargs['address_rule_id'],
        )
        return form_kwargs

    def get(self, request, *args, **kwargs):
        return HttpResponseRedirect(self.get_success_url())

    def form_valid(self, form: AddressRuleSwitchForm):
        address_rule = form.switch()
        if not address_rule:
            messages.error(self.request, _('The rule could not be changed. Try again.'))
        elif address_rule['active']:
            messages.success(self.request, _('“%(name)s” is now on') % {'name': address_rule['name']})
        else:
            messages.success(self.request, _('“%(name)s” is now off') % {'name': address_rule['name']})
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, _('The rule could not be changed. Try again.'))
        return HttpResponseRedirect(self.get_success_url())
