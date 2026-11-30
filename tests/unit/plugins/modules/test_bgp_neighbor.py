# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_neighbor

NEIGHBOR = '10.0.0.2'
KEY = 'default|10.0.0.2'
BASE = {'asn': '65002', 'local_addr': 'Loopback0', 'ebgp_multihop_ttl': '5', 'name': 'peering-example'}
PORT_TABLE = {'Ethernet0': {'alias': 'QSFP1'}, 'Ethernet4': {'alias': 'QSFP2'}}


def test_build_entry():
    key, entry = bgp_neighbor.build_bgp_neighbor_entry(dict(
        vrf='default', neighbor=NEIGHBOR, state='present', asn=65002,
        local_addr='Loopback0', ebgp_multihop_ttl=5, name='peering-example'))
    assert key == KEY
    assert entry == {'asn': 65002, 'local_addr': 'Loopback0', 'ebgp_multihop_ttl': 5, 'name': 'peering-example'}
    assert bgp_neighbor.build_bgp_neighbor_entry(dict(
        vrf='default', neighbor=NEIGHBOR, state='absent')) == (KEY, None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_neighbor, dict(
        neighbor=NEIGHBOR, asn=65002, local_addr='Loopback0',
        ebgp_multihop_ttl=5, name='peering-example'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['neighbor'] == NEIGHBOR
    assert result['diff'] == {'before': {}, 'after': BASE}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_NEIGHBOR', KEY) == BASE


def test_enabled_uses_admin_status(fake_swsscommon, run_module):
    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, asn=65002, enabled=False))
    assert result['diff']['after'] == {'asn': '65002', 'admin_status': 'down'}

    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, asn=65002, enabled=True))
    assert result['changed'] is True
    assert result['diff']['after'] == {'asn': '65002', 'admin_status': 'up'}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_NEIGHBOR': {KEY: BASE}})
    result = run_module(bgp_neighbor, dict(
        neighbor=NEIGHBOR, asn=65002, local_addr='Loopback0',
        ebgp_multihop_ttl=5, name='peering-example'), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': BASE, 'after': BASE}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_NEIGHBOR': {KEY: BASE}})
    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, asn=65003))
    assert result['changed'] is True
    assert result['diff'] == {'before': BASE, 'after': {'asn': '65003'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_NEIGHBOR': {KEY: BASE}})
    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': BASE, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_NEIGHBOR') == {}


def test_vrf_key(fake_swsscommon, run_module):
    result = run_module(bgp_neighbor, dict(vrf='blue', neighbor='2001:db8::2', asn=65002))
    assert result['changed'] is True
    assert result['neighbor'] == '2001:db8::2'
    assert fake_swsscommon.get_entry('BGP_NEIGHBOR', 'blue|2001:db8::2') == {'asn': '65002'}


def test_unnumbered_neighbor_interface_and_alias(fake_swsscommon, run_module):
    fake_swsscommon.seed({'PORT': PORT_TABLE})
    result = run_module(bgp_neighbor, dict(neighbor='QSFP1', asn=65002, local_addr='QSFP2'))
    assert result['changed'] is True
    assert result['neighbor'] == 'Ethernet0'
    assert fake_swsscommon.get_entry('BGP_NEIGHBOR', 'default|Ethernet0') == {
        'asn': '65002', 'local_addr': 'Ethernet4'}


def test_auth_password_is_not_in_diff(fake_swsscommon, run_module):
    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, asn=65002, auth_password='secret'))
    assert result['changed'] is True
    assert result['diff'] == {'before': {}, 'after': {'asn': '65002'}}
    assert fake_swsscommon.get_entry('BGP_NEIGHBOR', KEY)['auth_password'] == 'secret'

    result = run_module(bgp_neighbor, dict(neighbor=NEIGHBOR, asn=65002, auth_password='other-secret'))
    assert result['changed'] is True
    assert result['diff'] == {'before': {'asn': '65002'}, 'after': {'asn': '65002'}}
    assert fake_swsscommon.get_entry('BGP_NEIGHBOR', KEY)['auth_password'] == 'other-secret'


@pytest.mark.parametrize('params,match', (
    (dict(neighbor=NEIGHBOR, asn=0), 'asn 0 is below the minimum 1'),
    (dict(neighbor=NEIGHBOR, asn=4294967296), 'asn 4294967296 is above the maximum 4294967295'),
    (dict(neighbor=NEIGHBOR, asn=65002, ebgp_multihop_ttl=0), 'ebgp_multihop_ttl 0 is below the minimum 1'),
    (dict(neighbor=NEIGHBOR, asn=65002, local_addr='not an interface'),
     'could not find interface "not an interface"'),
    (dict(vrf='bad|vrf', neighbor=NEIGHBOR, asn=65002),
     'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_neighbor, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []
