# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_global

DEFAULT_ENTRY = {'local_asn': '65001', 'router_id': '10.0.0.1'}


def test_build_entry():
    vrf, entry = bgp_global.build_bgp_global_entry(dict(
        vrf='default', state='present', local_asn=65001, router_id='10.0.0.1',
        always_compare_med=True, gr_restart_time=120, confed_peers=[65002, 65003]))
    assert vrf == 'default'
    assert entry == {
        'local_asn': 65001, 'router_id': '10.0.0.1', 'always_compare_med': True,
        'gr_restart_time': 120, 'confed_peers': [65002, 65003]}
    assert bgp_global.build_bgp_global_entry(dict(vrf='blue', state='absent')) == ('blue', None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_global, dict(local_asn=65001, router_id='10.0.0.1'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['vrf'] == 'default'
    assert result['diff'] == {'before': {}, 'after': DEFAULT_ENTRY}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.writes == [('set_entry', 'BGP_GLOBALS', 'default', DEFAULT_ENTRY)]
        assert fake_swsscommon.get_entry('BGP_GLOBALS', 'default') == DEFAULT_ENTRY


def test_create_with_boolean_and_list_fields(fake_swsscommon, run_module):
    result = run_module(bgp_global, dict(
        local_asn=65001, router_id='10.0.0.1', always_compare_med=True,
        graceful_restart_enable=False, confed_peers=[65002, 65003]))
    assert result['changed'] is True
    assert result['diff']['after'] == {
        'local_asn': '65001', 'router_id': '10.0.0.1', 'always_compare_med': 'true',
        'graceful_restart_enable': 'false', 'confed_peers': ['65002', '65003']}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS': {'default': DEFAULT_ENTRY}})
    result = run_module(bgp_global, dict(local_asn=65001, router_id='10.0.0.1'), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': DEFAULT_ENTRY, 'after': DEFAULT_ENTRY}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_GLOBALS': {'default': DEFAULT_ENTRY}})
    result = run_module(bgp_global, dict(local_asn=65001, router_id='10.0.0.2', log_nbr_state_changes=True))
    assert result['changed'] is True
    assert result['diff'] == {
        'before': DEFAULT_ENTRY,
        'after': {'local_asn': '65001', 'router_id': '10.0.0.2', 'log_nbr_state_changes': 'true'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS': {'default': DEFAULT_ENTRY}})
    result = run_module(bgp_global, dict(state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': DEFAULT_ENTRY, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.writes == [('set_entry', 'BGP_GLOBALS', 'default', None)]
        assert fake_swsscommon.get_table('BGP_GLOBALS') == {}


def test_absent_is_idempotent(fake_swsscommon, run_module):
    result = run_module(bgp_global, dict(vrf='blue', state='absent'))
    assert result['changed'] is False
    assert fake_swsscommon.writes == []


def test_vrf_key(fake_swsscommon, run_module):
    result = run_module(bgp_global, dict(vrf='blue', local_asn=65002, router_id='10.0.0.2'))
    assert result['changed'] is True
    assert result['vrf'] == 'blue'
    assert fake_swsscommon.get_entry('BGP_GLOBALS', 'blue') == {'local_asn': '65002', 'router_id': '10.0.0.2'}
    assert fake_swsscommon.get_entry('BGP_GLOBALS', 'default') == {}


@pytest.mark.parametrize('params,match', (
    (dict(local_asn=0), 'local_asn 0 is below the minimum 1'),
    (dict(local_asn=4294967296), 'local_asn 4294967296 is above the maximum 4294967295'),
    (dict(local_asn=65001, router_id='not-an-ip'), '"not-an-ip" is not a valid IP address'),
    (dict(local_asn=65001, router_id='2001:db8::1'), '"2001:db8::1" is not an IPv4 address'),
    (dict(local_asn=65001, gr_restart_time=0), 'gr_restart_time 0 is below the minimum 1'),
    (dict(vrf='bad|vrf', local_asn=65001), 'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_global, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []


def test_local_asn_required_for_present(fake_swsscommon, run_module):
    result = run_module(bgp_global, dict(router_id='10.0.0.1'), expect_failure=True)
    assert 'state is present but all of the following are missing: local_asn' in result['msg']
    assert fake_swsscommon.writes == []
