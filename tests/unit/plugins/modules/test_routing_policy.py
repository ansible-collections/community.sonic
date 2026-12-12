# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from ansible_collections.community.sonic.plugins.modules import (
    extended_community_set, interface_ip, mac_access_list, prefix_set, route_map,
)


@pytest.mark.parametrize('check_mode', [False, True])
def test_prefix_set_create_and_repeat(fake_swsscommon, run_module, check_mode):
    args = dict(name='LOOPBACKS', mode='IPv6', prefixes=[
        dict(sequence=10, prefix='2001:0db8::/64'),
        dict(sequence=20, prefix='2001:db8:1::/64', masklength_range='65..128', action='deny'),
    ])
    wanted = {
        'PREFIX_SET': {'LOOPBACKS': {'mode': 'IPv6'}},
        'PREFIX': {
            'LOOPBACKS|10|2001:db8::/64|exact': {'action': 'permit'},
            'LOOPBACKS|20|2001:db8:1::/64|65..128': {'action': 'deny'},
        },
    }
    result = run_module(prefix_set, args, check_mode=check_mode)
    assert result['changed']
    assert result['diff']['after'] == wanted
    if check_mode:
        assert not fake_swsscommon.writes
    else:
        assert fake_swsscommon.writes[0][1] == 'PREFIX_SET'
        result = run_module(prefix_set, args)
        assert not result['changed']


def test_prefix_set_replaces_members_then_deletes_children_first(fake_swsscommon, run_module):
    old_key = 'LOOPBACKS|10|192.0.2.0/24|exact'
    new_key = 'LOOPBACKS|10|192.0.2.11/32|exact'
    foreign = 'OTHER|10|192.0.2.12/32|exact'
    fake_swsscommon.seed({
        'PREFIX_SET': {'LOOPBACKS': {'mode': 'IPv4'}},
        'PREFIX': {old_key: {'action': 'permit'}, foreign: {'action': 'permit'}},
    })
    result = run_module(prefix_set, dict(name='LOOPBACKS', mode='IPv4', prefixes=[
        dict(sequence=10, prefix='192.0.2.11/32'),
    ]))
    assert result['changed']
    assert fake_swsscommon.writes[0][1:4] == ('PREFIX', old_key, None)
    assert fake_swsscommon.get_table('PREFIX') == {new_key: {'action': 'permit'}, foreign: {'action': 'permit'}}
    result = run_module(prefix_set, dict(name='LOOPBACKS', state='absent'))
    assert result['changed']
    assert [row[1:4] for row in fake_swsscommon.writes[-2:]] == [
        ('PREFIX', new_key, None), ('PREFIX_SET', 'LOOPBACKS', None)]
    assert not run_module(prefix_set, dict(name='LOOPBACKS', state='absent'))['changed']


@pytest.mark.parametrize('prefixes', [
    [dict(sequence=10, prefix='2001:db8::/64')],
    [dict(sequence=10, prefix='192.0.2.0/24', masklength_range='23..32')],
    [dict(sequence=10, prefix='192.0.2.1/32'), dict(sequence=10, prefix='192.0.2.2/32')],
    [dict(sequence=10, prefix='192.0.2.1/32'), dict(sequence=20, prefix='192.0.2.1/32')],
])
def test_invalid_prefix_set_never_writes(fake_swsscommon, run_module, prefixes):
    result = run_module(prefix_set, dict(name='FILTER', mode='IPv4', prefixes=prefixes), expect_failure=True)
    assert result['failed']
    assert not fake_swsscommon.writes


@pytest.mark.parametrize('check_mode', [False, True])
def test_route_map_statement_and_parent(fake_swsscommon, run_module, check_mode):
    if not check_mode:
        fake_swsscommon.seed({'PREFIX_SET': {'LOOPBACKS': {'mode': 'IPv4'}}})
    args = dict(name='ONLY-LOOPBACKS', sequence=10, action='permit', match_prefix_set='LOOPBACKS')
    result = run_module(route_map, args, check_mode=check_mode)
    assert result['changed']
    assert result['diff']['after'] == {
        'ROUTE_MAP': {'ONLY-LOOPBACKS|10': {'route_operation': 'permit', 'match_prefix_set': 'LOOPBACKS'}},
        'ROUTE_MAP_SET': {'ONLY-LOOPBACKS': {}},
    }
    if check_mode:
        assert not fake_swsscommon.writes
    else:
        assert [row[1] for row in fake_swsscommon.writes] == ['ROUTE_MAP_SET', 'ROUTE_MAP']
        assert not run_module(route_map, args)['changed']


def test_route_map_rejects_missing_prefix_set_before_writing(fake_swsscommon, run_module):
    args = dict(name='MAP', sequence=10, action='permit', match_prefix_set='MISSING')
    result = run_module(route_map, args, expect_failure=True)
    assert 'prefix set "MISSING" does not exist' in result['msg']
    assert not fake_swsscommon.writes


def test_removing_route_map_statement_keeps_parent_until_last(fake_swsscommon, run_module):
    fake_swsscommon.seed({
        'ROUTE_MAP_SET': {'MAP': {}},
        'ROUTE_MAP': {'MAP|10': {'route_operation': 'permit'}, 'MAP|20': {'route_operation': 'deny'}},
    })
    run_module(route_map, dict(name='MAP', sequence=10, state='absent'))
    assert 'MAP' in fake_swsscommon.get_table('ROUTE_MAP_SET')
    run_module(route_map, dict(name='MAP', sequence=20, state='absent'))
    assert fake_swsscommon.get_table('ROUTE_MAP_SET') == {}


@pytest.mark.parametrize('check_mode', [True, False])
def test_link_local_without_address(fake_swsscommon, run_module, check_mode):
    fake_swsscommon.seed({'PORT': {'Ethernet24': {'alias': 'QSFP1'}}})
    args = dict(interface='QSFP1', ipv6_link_local_only=True, remove_parent=True)
    result = run_module(interface_ip, args, check_mode=check_mode)
    wanted = {'Ethernet24': {'ipv6_use_link_local_only': 'enable'}}
    assert result['changed'] and result['diff']['after'] == wanted
    if check_mode:
        assert not fake_swsscommon.writes
    else:
        assert fake_swsscommon.get_table('INTERFACE') == wanted
        assert not run_module(interface_ip, args)['changed']
        assert run_module(interface_ip, dict(args, state='absent'))['parent_removed']
        assert fake_swsscommon.get_table('INTERFACE') == {}


def test_link_local_rejects_numbered_port_and_preserves_other_parent_fields(fake_swsscommon, run_module):
    fake_swsscommon.seed({
        'PORT': {'Ethernet24': {}},
        'INTERFACE': {'Ethernet24': {'vrf_name': 'VrfBlue'}, 'Ethernet24|192.0.2.1/24': {}},
    })
    args = dict(interface='Ethernet24', ipv6_link_local_only=True, remove_parent=True)
    assert run_module(interface_ip, args, expect_failure=True)['failed']
    assert not fake_swsscommon.writes

    args['ipv6_link_local_only'] = False
    run_module(interface_ip, args)
    assert fake_swsscommon.get_entry('INTERFACE', 'Ethernet24') == {
        'vrf_name': 'VrfBlue', 'ipv6_use_link_local_only': 'disable'}
    run_module(interface_ip, dict(args, state='absent'))
    assert fake_swsscommon.get_entry('INTERFACE', 'Ethernet24') == {'vrf_name': 'VrfBlue'}
    assert 'Ethernet24|192.0.2.1/24' in fake_swsscommon.get_table('INTERFACE')


@pytest.mark.parametrize('check_mode', [False, True])
def test_extended_community_set(fake_swsscommon, run_module, check_mode):
    args = dict(name='EVPN-RT', route_targets=['65021:10999'])
    result = run_module(extended_community_set, args, check_mode=check_mode)
    assert result['changed']
    assert result['diff']['after'] == {
        'set_type': 'STANDARD', 'match_action': 'ANY', 'community_member': ['route-target:65021:10999'],
    }
    if check_mode:
        assert not fake_swsscommon.writes
    else:
        assert not run_module(extended_community_set, args)['changed']
        assert run_module(extended_community_set, dict(name='EVPN-RT', state='absent'))['changed']


@pytest.mark.parametrize('targets', [[], ['65021'], ['65536:65536'], ['65021:4294967296']])
def test_bad_route_targets_never_write(fake_swsscommon, run_module, targets):
    result = run_module(extended_community_set, dict(name='EVPN-RT', route_targets=targets), expect_failure=True)
    assert result['failed']
    assert not fake_swsscommon.writes


def test_route_map_matches_extended_community_set(fake_swsscommon, run_module):
    args = dict(name='EVPN-MAP', sequence=10, action='permit', match_ext_community='EVPN-RT')
    result = run_module(route_map, args, expect_failure=True)
    assert 'extended community set "EVPN-RT" does not exist' in result['msg']
    assert not fake_swsscommon.writes
    run_module(extended_community_set, dict(name='EVPN-RT', route_targets=['65021:10999']))
    run_module(route_map, args)
    assert fake_swsscommon.get_entry('ROUTE_MAP', 'EVPN-MAP|10') == {
        'route_operation': 'permit', 'match_ext_community': 'EVPN-RT',
    }


@pytest.mark.parametrize('check_mode', [False, True])
def test_mac_access_list_normalizes_and_replaces(fake_swsscommon, run_module, check_mode):
    args = dict(name='EVPN-MACS', mac_addresses=['02:00:00:00:00:BB', '02:00:00:00:00:01',
                                                '02:00:00:00:00:bb'])
    result = run_module(mac_access_list, args, check_mode=check_mode)
    assert result['changed']
    assert result['diff']['after'] == {'mac_addresses': ['02:00:00:00:00:01', '02:00:00:00:00:bb']}
    if check_mode:
        assert not fake_swsscommon.writes
    else:
        assert not run_module(mac_access_list, args)['changed']
        args['mac_addresses'] = ['02:00:00:00:00:bb']
        assert run_module(mac_access_list, args)['changed']
        assert fake_swsscommon.get_entry('MAC_ACCESS_LIST', 'EVPN-MACS') == dict(mac_addresses=args['mac_addresses'])
        assert run_module(mac_access_list, dict(name='EVPN-MACS', state='absent'))['changed']
        assert not run_module(mac_access_list, dict(name='EVPN-MACS', state='absent'))['changed']


@pytest.mark.parametrize('mac_addresses', [[], ['02:00:00:00:00'], ['02:00:00:00:00:01 any']])
def test_mac_access_list_rejects_malformed_input(fake_swsscommon, run_module, mac_addresses):
    assert run_module(mac_access_list, dict(name='EVPN-MACS', mac_addresses=mac_addresses),
                      expect_failure=True)['failed']
    assert not fake_swsscommon.writes


def test_route_map_evpn_matches_require_mac_list(fake_swsscommon, run_module):
    args = dict(name='EVPN-OUT', sequence=20, action='permit', match_evpn_route_type='macip',
                match_mac_address='EVPN-MACS')
    assert run_module(route_map, args, expect_failure=True)['failed']
    assert not fake_swsscommon.writes
    run_module(mac_access_list, dict(name='EVPN-MACS', mac_addresses=['02:00:00:00:00:01']))
    assert run_module(route_map, args)['changed']
    assert fake_swsscommon.get_entry('ROUTE_MAP', 'EVPN-OUT|20') == {
        'route_operation': 'permit', 'match_evpn_route_type': 'macip', 'match_mac_address': 'EVPN-MACS',
    }


@pytest.mark.parametrize(('address', 'canonical'), [('192.0.2.1', '192.0.2.1'), ('2001:0db8::1', '2001:db8::1')])
def test_route_map_set_src(fake_swsscommon, run_module, address, canonical):
    args = dict(name='BGP-SRC', sequence=10, action='permit', set_src=address)
    assert run_module(route_map, args)['changed']
    assert fake_swsscommon.get_entry('ROUTE_MAP', 'BGP-SRC|10') == {'route_operation': 'permit', 'set_src': canonical}
    assert not run_module(route_map, args)['changed']


@pytest.mark.parametrize('address', ['192.0.2.1/32', 'fe80::1%eth0', 'invalid'])
def test_route_map_rejects_invalid_set_src(fake_swsscommon, run_module, address):
    args = dict(name='BGP-SRC', sequence=10, action='permit', set_src=address)
    assert run_module(route_map, args, expect_failure=True)['failed']
    assert not fake_swsscommon.writes
