# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import bgp_peer_group

KEY = 'default|underlay'
BASE = {'asn': '65001', 'name': 'Underlay peers', 'admin_status': 'up'}


def test_build_entry():
    key, entry = bgp_peer_group.build_bgp_peer_group_entry(dict(
        vrf='default', name='underlay', state='present', asn=65001,
        description='Underlay peers', enabled=True))
    assert key == KEY
    assert entry == {'asn': 65001, 'name': 'Underlay peers', 'admin_status': 'up'}
    assert bgp_peer_group.build_bgp_peer_group_entry(dict(
        vrf='default', name='underlay', state='absent')) == (KEY, None)


@pytest.mark.parametrize('check_mode', (True, False))
def test_create(fake_swsscommon, run_module, check_mode):
    result = run_module(bgp_peer_group, dict(
        name='underlay', asn=65001, description='Underlay peers', enabled=True), check_mode=check_mode)
    assert result['changed'] is True
    assert result['name'] == 'underlay'
    assert result['diff'] == {'before': {}, 'after': BASE}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_entry('BGP_PEER_GROUP', KEY) == BASE


@pytest.mark.parametrize('check_mode', (True, False))
def test_idempotent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_PEER_GROUP': {KEY: BASE}})
    result = run_module(bgp_peer_group, dict(
        name='underlay', asn=65001, description='Underlay peers', enabled=True), check_mode=check_mode)
    assert result['changed'] is False
    assert result['diff'] == {'before': BASE, 'after': BASE}
    assert fake_swsscommon.writes == []


def test_modify(fake_swsscommon, run_module):
    fake_swsscommon.seed({'BGP_PEER_GROUP': {KEY: BASE}})
    result = run_module(bgp_peer_group, dict(name='underlay', asn=65002, peer_type='external'))
    assert result['changed'] is True
    assert result['diff'] == {
        'before': BASE, 'after': {'asn': '65002', 'peer_type': 'external'}}


@pytest.mark.parametrize('check_mode', (True, False))
def test_absent(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'BGP_PEER_GROUP': {KEY: BASE}})
    result = run_module(bgp_peer_group, dict(name='underlay', state='absent'), check_mode=check_mode)
    assert result['changed'] is True
    assert result['diff'] == {'before': BASE, 'after': {}}
    if check_mode:
        assert fake_swsscommon.writes == []
    else:
        assert fake_swsscommon.get_table('BGP_PEER_GROUP') == {}


def test_vrf_key(fake_swsscommon, run_module):
    result = run_module(bgp_peer_group, dict(vrf='blue', name='rr-clients', asn=65001))
    assert result['changed'] is True
    assert fake_swsscommon.get_entry('BGP_PEER_GROUP', 'blue|rr-clients') == {'asn': '65001'}


def test_auth_password_is_not_in_diff(fake_swsscommon, run_module):
    result = run_module(bgp_peer_group, dict(name='underlay', asn=65001, auth_password='secret'))
    assert result['changed'] is True
    assert result['diff'] == {'before': {}, 'after': {'asn': '65001'}}
    assert fake_swsscommon.get_entry('BGP_PEER_GROUP', KEY)['auth_password'] == 'secret'


@pytest.mark.parametrize('params,match', (
    (dict(name='bad|name'), 'peer group name "bad|name" must be non-empty, single-line and must not contain "|"'),
    (dict(name='underlay', asn=0), 'asn 0 is below the minimum 1'),
    (dict(name='underlay', asn=65001, shutdown_message='x' * 128),
     'shutdown_message is longer than 127 characters'),
    (dict(vrf='bad|vrf', name='underlay'), 'vrf "bad|vrf" must be non-empty, single-line and must not contain "|"'),
))
def test_validation_errors(fake_swsscommon, run_module, params, match):
    result = run_module(bgp_peer_group, params, expect_failure=True)
    assert match in result['msg']
    assert fake_swsscommon.writes == []
