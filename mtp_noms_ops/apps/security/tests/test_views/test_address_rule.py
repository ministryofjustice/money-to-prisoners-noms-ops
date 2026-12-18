from django.urls import reverse
from mtp_common.test_utils import silence_logger
import responses
from responses.matchers import json_params_matcher

from security import required_permissions
from security.tests import api_url, mock_empty_response
from security.tests.test_views.test_checks import BaseCheckViewTestCase


class AddressRuleListViewTestCase(BaseCheckViewTestCase):
    list_url = reverse('security:address_rules')

    def get_list(self, results):
        with responses.RequestsMock() as rsps:
            self.login(rsps)
            self.mock_my_list_count(rsps)
            rsps.add(
                rsps.GET,
                api_url('/security/address-rules/'),
                json={'count': len(results), 'results': results},
            )
            return self.client.get(self.list_url)

    def test_cannot_access_view(self):
        user_data = self.get_user_data(permissions=required_permissions)
        with responses.RequestsMock() as rsps:
            self.login(rsps=rsps, user_data=user_data)
            response = self.client.get(self.list_url, follow=True)
            self.assertRedirects(response, reverse('security:dashboard'))

    def test_no_rules(self):
        response = self.get_list([])
        self.assertContains(response, 'There are no address rules')

    def test_api_error_is_not_shown_as_no_rules(self):
        with responses.RequestsMock() as rsps, silence_logger():
            self.login(rsps)
            self.mock_my_list_count(rsps)
            rsps.add(rsps.GET, api_url('/security/address-rules/'), status=500)
            response = self.client.get(self.list_url)
        self.assertContains(response, 'This service is currently unavailable')
        self.assertNotContains(response, 'There are no address rules')

    def test_rule_that_is_on_can_be_turned_off(self):
        response = self.get_list([
            {'id': 5, 'name': 'PO boxes', 'prison': 'AAI', 'prison_name': 'HMP A & B', 'active': True},
        ])
        self.assertContains(response, 'PO boxes')
        self.assertContains(response, 'HMP A &amp; B')
        self.assertContains(response, reverse('security:switch_address_rule', kwargs={'address_rule_id': 5}))
        self.assertContains(response, 'value="off"')
        self.assertNotContains(response, 'value="on"')

    def test_rule_that_is_off_can_be_turned_on(self):
        response = self.get_list([
            {'id': 5, 'name': 'PO boxes', 'prison': 'AAI', 'prison_name': 'HMP A', 'active': False},
        ])
        self.assertContains(response, 'value="on"')
        self.assertNotContains(response, 'value="off"')


class AddressRuleSwitchViewTestCase(BaseCheckViewTestCase):
    switch_url = reverse('security:switch_address_rule', kwargs={'address_rule_id': 5})

    def post_switch(self, active, api_response):
        with responses.RequestsMock() as rsps:
            self.login(rsps)
            if api_response:
                rsps.add(rsps.PATCH, api_url('/security/address-rules/5/'), **api_response)

            # for rule list after redirect:
            mock_empty_response(rsps, '/security/address-rules/')
            self.mock_my_list_count(rsps)

            with silence_logger():
                return self.client.post(self.switch_url, data={'active': active}, follow=True)

    def test_cannot_access_view(self):
        user_data = self.get_user_data(permissions=required_permissions)
        with responses.RequestsMock() as rsps:
            self.login(rsps=rsps, user_data=user_data)
            response = self.client.post(self.switch_url, data={'active': 'off'}, follow=True)
            self.assertRedirects(response, reverse('security:dashboard'))

    def test_get_redirects_to_list(self):
        with responses.RequestsMock() as rsps:
            self.login(rsps)
            response = self.client.get(self.switch_url)
        self.assertRedirects(response, reverse('security:address_rules'), fetch_redirect_response=False)

    def assertSwitched(self, choice, active, message):  # noqa: N802
        response = self.post_switch(choice, {
            'match': [json_params_matcher({'active': active})],
            'json': {'id': 5, 'name': 'PO boxes', 'active': active},
        })
        self.assertContains(response, message)

    def test_turn_off(self):
        self.assertSwitched('off', False, '“PO boxes” is now off')

    def test_turn_on(self):
        self.assertSwitched('on', True, '“PO boxes” is now on')

    def test_api_error(self):
        response = self.post_switch('off', {'status': 500})
        self.assertContains(response, 'The rule could not be changed')

    def test_invalid_choice(self):
        response = self.post_switch('maybe', None)
        self.assertContains(response, 'The rule could not be changed')
