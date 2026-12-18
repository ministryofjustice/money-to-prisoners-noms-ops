import logging

from django import forms
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from mtp_common.auth.api_client import get_api_session
from mtp_common.auth.exceptions import Unauthorized
from requests.exceptions import RequestException

from security.forms.check import SecurityFormWithMyListCount

logger = logging.getLogger('mtp')


class AddressRuleListForm(SecurityFormWithMyListCount):
    """
    List of rules that hold credits because of the billing address
    """

    def get_object_list_endpoint_path(self):
        return '/security/address-rules/'


class AddressRuleSwitchForm(forms.Form):
    """
    Turn an address rule on or off
    """
    active = forms.ChoiceField(choices=[
        ('on', _('Turn on')),
        ('off', _('Turn off')),
    ])

    def __init__(self, request, address_rule_id, **kwargs):
        super().__init__(**kwargs)
        self.request = request
        self.address_rule_id = address_rule_id

    @cached_property
    def session(self):
        return get_api_session(self.request)

    def get_endpoint_path(self):
        return f'/security/address-rules/{self.address_rule_id}/'

    def switch(self):
        """
        Returns the updated address rule or None if it could not be changed
        """
        try:
            response = self.session.patch(
                self.get_endpoint_path(),
                json={'active': self.cleaned_data['active'] == 'on'},
            )
            response.raise_for_status()
            return response.json()
        except Unauthorized:
            raise  # handled by authentication middleware
        except RequestException:
            logger.exception('Address rule %(address_rule_id)s could not be changed', {
                'address_rule_id': self.address_rule_id,
            })
            return None
