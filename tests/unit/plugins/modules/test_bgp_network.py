# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_network

KEY = 'default|ipv4_unicast|10.0.0.1/32'


def test_build_entry():
    key, entry = bgp_network.build_bgp_network_entry(dict(
        vrf='default', afi_safi='ipv4_unicast', prefix='10.0.0.1/32',
        state='present', policy='SET-COMMUNITY', backdoor=False))
    assert key == KEY
    assert entry == {'policy': 'SET-COMMUNITY', 'backdoor': False}
    assert bgp_network.build_bgp_network_entry(dict(
        vrf='default', afi_safi='ipv4_unicast', prefix='10.0.0.1/32',
        state='absent')) == (KEY, None)


def test_prefix_is_normalised(fake_swsscommon, run_module):
    result = run_module(bgp_network, dict(
        afi_safi='ipv4_unicast', prefix='10.0.0.1/24', backdoor=True))
    assert result['changed'] is True
    assert result['prefix'] == '10.0.0.0/24'
    assert fake_swsscommon.get_entry('BGP_GLOBALS_AF_NETWORK', 'default|ipv4_unicast|10.0.0.0/24') == {
        'backdoor': 'true'}


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_network, dict(
        afi_safi='ipv4_unicast', prefix='10.0.0.1/32', backdoor=False), check_mode=check_mode)
    assert result['changed'] is True
    assert result['afi_safi'] == 'ipv4_unicast'
    assert result['prefix'] == '10.0.0.1/32'
    assert result['diff'] == {'before': {}, 'after': {'backdoor': 'false'}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_GLOBALS_AF_NETWORK', KEY) == {'backdoor': 'false'}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS_AF_NETWORK': {KEY: {'backdoor': 'false'}}})
    result = run_module(bgp_network, dict(
        afi_safi='ipv4_unicast', prefix='10.0.0.1/32', backdoor=False), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': {'backdoor': 'false'}, 'after': {'backdoor': 'false'}}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_GLOBALS_AF_NETWORK': {KEY: {'backdoor': 'false'}}})
    result = run_module(bgp_network, dict(
        afi_safi='ipv4_unicast', prefix='10.0.0.1/32', policy='SET-COMMUNITY'))
    assert result['changed'] is True
    assert result['diff'] == {
        'before': {'backdoor': 'false'}, 'after': {'policy': 'SET-COMMUNITY'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS_AF_NETWORK': {KEY: {'backdoor': 'false'}}})
    result = run_module(bgp_network, dict(
        afi_safi='ipv4_unicast', prefix='10.0.0.1/32', state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': {'backdoor': 'false'}, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_GLOBALS_AF_NETWORK') == {}


def test_absent_is_idempotent(fake_swsscommon, run_module):
    result = run_module(bgp_network, dict(
        vrf='blue', afi_safi='ipv6_unicast', prefix='2001:db8::1/128', state='absent'))
    assert result['changed'] is False
    assert fake_swsscommon.writes == []


def test_vrf_and_ipv6_key(fake_swsscommon, run_module):
    result = run_module(bgp_network, dict(
        vrf='blue', afi_safi='ipv6_unicast', prefix='2001:0DB8:0:0:0:0:0:1/128'))
    assert result['changed'] is True
    assert result['prefix'] == '2001:db8::1/128'
    assert fake_swsscommon.get_entry(
        'BGP_GLOBALS_AF_NETWORK', 'blue|ipv6_unicast|2001:db8::1/128') == {}


@pytest.mark.parametrize('params,match', (
    (dict(afi_safi='ipv4_unicast', prefix='not-a-prefix'), '"not-a-prefix" is not a valid IP prefix'),
    (dict(afi_safi='bogus', prefix='10.0.0.0/8'), 'must be one of'),
    (dict(vrf='bad|vrf', afi_safi='ipv4_unicast', prefix='10.0.0.0/8'),
     'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_network, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []
