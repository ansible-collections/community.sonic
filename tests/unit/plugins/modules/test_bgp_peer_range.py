# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_peer_range

KEY = 'default|dynamic-peers'
BASE = {
    'name': 'dynamic-peers',
    'ip_range': ['192.0.2.0/24'],
    'peer_asn': '65001',
    'src_address': '10.0.0.1',
}


def test_build_entry():
    key, entry = bgp_peer_range.build_bgp_peer_range_entry(dict(
        vrf='default', name='dynamic-peers', peer_group=None, state='present',
        ip_range=['192.0.2.0/24'], peer_asn=65001, src_address='10.0.0.1'))
    assert key == KEY
    assert entry == {'name': 'dynamic-peers', 'ip_range': ['192.0.2.0/24'],
                     'peer_asn': 65001, 'src_address': '10.0.0.1'}
    assert bgp_peer_range.build_bgp_peer_range_entry(dict(
        vrf='default', name='dynamic-peers', peer_group=None, state='absent')) == (KEY, None)
    assert bgp_peer_range.build_bgp_peer_range_entry(dict(
        vrf='default', name=None, peer_group='dynamic-peers', state='absent')) == (KEY, None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_peer_range, dict(
        name='dynamic-peers', ip_range=['192.0.2.0/24'], peer_asn=65001,
        src_address='10.0.0.1'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['name'] == 'dynamic-peers'
    assert result['diff'] == {'before': {}, 'after': BASE}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_PEER_RANGE', KEY) == BASE


def test_peer_group_alias(fake_swsscommon, run_module):
    result = run_module(bgp_peer_range, dict(
        peer_group='dynamic-peers', ip_range=['192.0.2.0/24'], peer_asn=65001))
    assert result['changed'] is True
    assert result['name'] == 'dynamic-peers'
    assert fake_swsscommon.get_entry('BGP_PEER_RANGE', KEY)['name'] == 'dynamic-peers'


def test_ip_range_is_normalised_and_deduplicated(fake_swsscommon, run_module):
    result = run_module(bgp_peer_range, dict(
        name='dynamic-peers', ip_range=['2001:0DB8::/64', '2001:db8::/64', '192.0.2.1/24']))
    assert result['changed'] is True
    assert result['diff']['after'] == {
        'name': 'dynamic-peers', 'ip_range': ['2001:db8::/64', '192.0.2.0/24']}


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_PEER_RANGE': {KEY: BASE}})
    result = run_module(bgp_peer_range, dict(
        name='dynamic-peers', ip_range=['192.0.2.0/24'], peer_asn=65001,
        src_address='10.0.0.1'), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': BASE, 'after': BASE}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_PEER_RANGE': {KEY: BASE}})
    result = run_module(bgp_peer_range, dict(
        name='dynamic-peers', ip_range=['192.0.2.0/25', '198.51.100.0/24']))
    assert result['changed'] is True
    assert result['diff'] == {
        'before': BASE,
        'after': {'name': 'dynamic-peers', 'ip_range': ['192.0.2.0/25', '198.51.100.0/24']}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_PEER_RANGE': {KEY: BASE}})
    result = run_module(bgp_peer_range, dict(name='dynamic-peers', state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': BASE, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_PEER_RANGE') == {}


def test_absent_is_idempotent(fake_swsscommon, run_module):
    result = run_module(bgp_peer_range, dict(vrf='blue', name='dynamic-peers', state='absent'))
    assert result['changed'] is False
    assert fake_swsscommon.writes == []


def test_vrf_key(fake_swsscommon, run_module):
    result = run_module(bgp_peer_range, dict(
        vrf='Vnet1', name='dynamic-peers', ip_range=['10.10.0.0/24']))
    assert result['changed'] is True
    assert fake_swsscommon.get_entry('BGP_PEER_RANGE', 'Vnet1|dynamic-peers') == {
        'name': 'dynamic-peers', 'ip_range': ['10.10.0.0/24']}


@pytest.mark.parametrize('params,match', (
    (dict(name='dynamic-peers', ip_range=['not-a-prefix']), '"not-a-prefix" is not a valid IP prefix'),
    (dict(name='dynamic-peers', peer_asn=0), 'peer_asn 0 is below the minimum 1'),
    (dict(name='dynamic-peers', src_address='nope'), '"nope" is not a valid IP address'),
    (dict(name='dynamic-peers', peer_group='other-peers'),
     'name "dynamic-peers" and peer_group "other-peers" must be equal'),
    (dict(name='bad|name'), 'peer range name "bad|name" must be non-empty, single-line and must not contain "|"'),
    (dict(name='bad\nname'), 'peer range name "bad\nname" must be non-empty, single-line and must not contain "|"'),
    (dict(vrf='bad|vrf', name='dynamic-peers'),
     'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_peer_range, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []


def test_requires_name_or_peer_group(fake_swsscommon, run_module):
    result = run_module(bgp_peer_range, dict(ip_range=['192.0.2.0/24']), expect_failure=True)
    assert 'one of the following is required' in result['msg']
    assert fake_swsscommon.writes == []
