# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_global_af

EVPN_KEY = 'default|l2vpn_evpn'
EVPN_ENTRY = {'advertise-all-vni': 'true', 'advertise-svi-ip': 'true'}


def test_build_entry():
    key, entry = bgp_global_af.build_bgp_global_af_entry(dict(
        vrf='default', afi_safi='l2vpn_evpn', state='present',
        advertise_all_vni=True, advertise_svi_ip=True))
    assert key == EVPN_KEY
    assert entry == {'advertise-all-vni': True, 'advertise-svi-ip': True}
    assert bgp_global_af.build_bgp_global_af_entry(dict(
        vrf='blue', afi_safi='ipv4_unicast', state='absent')) == ('blue|ipv4_unicast', None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create_evpn(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_global_af, dict(
        afi_safi='l2vpn_evpn', advertise_all_vni=True, advertise_svi_ip=True), check_mode=check_mode)
    assert result['changed'] is True
    assert result['afi_safi'] == 'l2vpn_evpn'
    assert result['diff'] == {'before': {}, 'after': EVPN_ENTRY}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_GLOBALS_AF', EVPN_KEY) == EVPN_ENTRY


def test_route_flap_fields(fake_swsscommon, run_module):
    result = run_module(bgp_global_af, dict(
        afi_safi='ipv4_unicast', max_ebgp_paths=4, route_flap_dampen=True,
        route_flap_dampen_half_life=15, autort='rfc8365-compatible'))
    assert result['changed'] is True
    assert result['diff']['after'] == {
        'max_ebgp_paths': '4', 'route_flap_dampen': 'true',
        'route_flap_dampen_half_life': '15', 'autort': 'rfc8365-compatible'}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS_AF': {EVPN_KEY: EVPN_ENTRY}})
    result = run_module(bgp_global_af, dict(
        afi_safi='l2vpn_evpn', advertise_all_vni=True, advertise_svi_ip=True), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': EVPN_ENTRY, 'after': EVPN_ENTRY}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_GLOBALS_AF': {'default|ipv4_unicast': {'max_ebgp_paths': '1'}}})
    result = run_module(bgp_global_af, dict(afi_safi='ipv4_unicast', max_ebgp_paths=8))
    assert result['changed'] is True
    assert result['diff'] == {'before': {'max_ebgp_paths': '1'}, 'after': {'max_ebgp_paths': '8'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_GLOBALS_AF': {EVPN_KEY: EVPN_ENTRY}})
    result = run_module(bgp_global_af, dict(afi_safi='l2vpn_evpn', state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': EVPN_ENTRY, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_GLOBALS_AF') == {}


def test_vrf_key(fake_swsscommon, run_module):
    result = run_module(bgp_global_af, dict(vrf='blue', afi_safi='ipv6_unicast', max_ibgp_paths=2))
    assert result['changed'] is True
    assert fake_swsscommon.get_entry('BGP_GLOBALS_AF', 'blue|ipv6_unicast') == {'max_ibgp_paths': '2'}
    assert fake_swsscommon.get_table('BGP_GLOBALS_AF') == {'blue|ipv6_unicast': {'max_ibgp_paths': '2'}}


@pytest.mark.parametrize('params,match', (
    (dict(afi_safi='ipv6_unicast', route_flap_dampen=True), 'route-flap dampening is only supported for ipv4_unicast'),
    (dict(afi_safi='ipv4_unicast', max_ebgp_paths=0), 'max_ebgp_paths 0 is below the minimum 1'),
    (dict(afi_safi='ipv4_unicast', autort='rfc1'), 'must be one of'),
    (dict(afi_safi='ipv4_unicast', import_vrf='a|b'),
     'import_vrf "a|b" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_global_af, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []
