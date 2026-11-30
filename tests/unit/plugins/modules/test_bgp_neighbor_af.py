# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_neighbor_af

NEIGHBOR = '10.0.0.2'
KEY = 'default|10.0.0.2|l2vpn_evpn'
BASE = {'admin_status': 'up', 'unchanged_nexthop': 'true'}


def test_build_entry():
    key, entry = bgp_neighbor_af.build_bgp_neighbor_af_entry(dict(
        vrf='default', neighbor=NEIGHBOR, afi_safi='l2vpn_evpn', state='present',
        enabled=True, unchanged_nexthop=True))
    assert key == KEY
    assert entry == {'admin_status': 'up', 'unchanged_nexthop': True}
    assert bgp_neighbor_af.build_bgp_neighbor_af_entry(dict(
        vrf='default', neighbor=NEIGHBOR, afi_safi='l2vpn_evpn', state='absent')) == (KEY, None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_neighbor_af, dict(
        neighbor=NEIGHBOR, afi_safi='l2vpn_evpn', enabled=True,
        unchanged_nexthop=True), check_mode=check_mode)
    assert result['changed'] is True
    assert result['neighbor'] == NEIGHBOR
    assert result['afi_safi'] == 'l2vpn_evpn'
    assert result['diff'] == {'before': {}, 'after': BASE}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_NEIGHBOR_AF', KEY) == BASE


def test_route_maps_and_communities(fake_swsscommon, run_module):
    result = run_module(bgp_neighbor_af, dict(
        neighbor=NEIGHBOR, afi_safi='ipv4_unicast', route_map_in=['EVPN-IN'],
        send_community='all', max_prefix_limit=100000, max_prefix_warning_only=False))
    assert result['changed'] is True
    assert result['diff']['after'] == {
        'route_map_in': ['EVPN-IN'], 'send_community': 'all',
        'max_prefix_limit': '100000', 'max_prefix_warning_only': 'false'}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_NEIGHBOR_AF': {KEY: BASE}})
    result = run_module(bgp_neighbor_af, dict(
        neighbor=NEIGHBOR, afi_safi='l2vpn_evpn', enabled=True,
        unchanged_nexthop=True), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': BASE, 'after': BASE}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_NEIGHBOR_AF': {'default|10.0.0.2|ipv4_unicast': {'max_prefix_limit': '1000'}}})
    result = run_module(bgp_neighbor_af, dict(
        neighbor=NEIGHBOR, afi_safi='ipv4_unicast', max_prefix_limit=2000))
    assert result['changed'] is True
    assert result['diff'] == {
        'before': {'max_prefix_limit': '1000'}, 'after': {'max_prefix_limit': '2000'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_NEIGHBOR_AF': {KEY: BASE}})
    result = run_module(bgp_neighbor_af, dict(
        neighbor=NEIGHBOR, afi_safi='l2vpn_evpn', state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': BASE, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_NEIGHBOR_AF') == {}


def test_vrf_key_and_interface_neighbor(fake_swsscommon, run_module):
    fake_swsscommon.seed({'PORT': {'Ethernet0': {'alias': 'QSFP1'}}})
    result = run_module(bgp_neighbor_af, dict(
        vrf='blue', neighbor='QSFP1', afi_safi='ipv6_unicast', rrclient=True))
    assert result['changed'] is True
    assert result['neighbor'] == 'Ethernet0'
    assert fake_swsscommon.get_entry(
        'BGP_NEIGHBOR_AF', 'blue|Ethernet0|ipv6_unicast') == {'rrclient': 'true'}


@pytest.mark.parametrize('params,match', (
    (dict(neighbor=NEIGHBOR, afi_safi='ipv4_unicast', route_map_in=['A', 'B']),
     'route_map_in accepts at most 1 element(s)'),
    (dict(neighbor=NEIGHBOR, afi_safi='ipv4_unicast', weight=65536),
     'weight 65536 is above the maximum 65535'),
    (dict(neighbor=NEIGHBOR, afi_safi='bogus'), 'must be one of'),
    (dict(vrf='bad|vrf', neighbor=NEIGHBOR, afi_safi='ipv4_unicast'),
     'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_neighbor_af, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []
