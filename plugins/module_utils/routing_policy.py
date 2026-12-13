# SPDX-License-Identifier: GPL-3.0-or-later
"""CONFIG_DB encoding for unified-mode routing policy."""

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import ipaddress
import re

from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDBError, join_key

EVPN_ROUTE_TYPES = ('ead', 'macip', 'multicast', 'es', 'prefix')
_MAC = re.compile(r'[0-9a-f]{2}(?::[0-9a-f]{2}){5}\Z')
_ACTIONS = ('permit', 'deny')
_POLICY_NAME = re.compile(r'[A-Za-z0-9_.-]+\Z')
_RANGE = re.compile(r'(\d+)\.\.(\d+)\Z')


def policy_name(name):
    if not isinstance(name, str) or not _POLICY_NAME.match(name):
        raise ConfigDBError('policy name must contain only letters, digits, underscores, dots or hyphens')
    return name


def _sequence(value, maximum):
    if not re.fullmatch(r'[0-9]+', str(value)) or not 1 <= int(value) <= maximum:
        raise ConfigDBError('sequence must be an integer from 1 to %d' % maximum)
    return int(value)


def _action(value):
    if value not in _ACTIONS:
        raise ConfigDBError('action must be permit or deny')
    return value


def route_map_entry(name, sequence, action=None, match_prefix_set=None, state='present',
                    match_ext_community=None, match_evpn_route_type=None, match_mac_address=None, set_src=None):
    key = join_key(policy_name(name), str(_sequence(sequence, 65535)))
    if state == 'absent':
        return key, None
    entry = {'route_operation': _action(action)}
    if match_prefix_set is not None:
        # frrcfgd selects the IPv4 or IPv6 match from PREFIX_SET.mode.
        entry['match_prefix_set'] = policy_name(match_prefix_set)
    if match_ext_community is not None:
        entry['match_ext_community'] = policy_name(match_ext_community)
    if match_evpn_route_type is not None:
        if match_evpn_route_type not in EVPN_ROUTE_TYPES:
            raise ConfigDBError('invalid EVPN route type')
        entry['match_evpn_route_type'] = match_evpn_route_type
    if match_mac_address is not None:
        entry['match_mac_address'] = policy_name(match_mac_address)
    if set_src is not None:
        try:
            if not isinstance(set_src, str) or '%' in set_src:
                raise ValueError
            entry['set_src'] = str(ipaddress.ip_address(set_src))
        except ValueError:
            raise ConfigDBError('set_src must be an IPv4 or IPv6 address without a zone')
    return key, entry


def prefix_set_entries(name, mode, prefixes):
    policy_name(name)
    if mode not in ('IPv4', 'IPv6'):
        raise ConfigDBError('mode must be IPv4 or IPv6')
    if not isinstance(prefixes, list):
        raise ConfigDBError('prefixes must be a list of dictionaries')
    expected_version = 4 if mode == 'IPv4' else 6
    entries = {}
    sequences = set()
    matches = set()
    for item in prefixes:
        if not isinstance(item, dict) or set(item) - {'sequence', 'prefix', 'masklength_range', 'action'}:
            raise ConfigDBError('each prefix accepts sequence, prefix, masklength_range and action')
        sequence = _sequence(item.get('sequence'), 4294967295)
        if sequence in sequences:
            raise ConfigDBError('duplicate prefix sequence %d' % sequence)
        sequences.add(sequence)
        prefix = item.get('prefix')
        try:
            if not isinstance(prefix, str) or '/' not in prefix:
                raise ValueError()
            network = ipaddress.ip_network(prefix)
        except ValueError:
            raise ConfigDBError('prefix must be a network in CIDR notation: %r' % prefix)
        if network.version != expected_version:
            raise ConfigDBError('prefix %s does not match mode %s' % (network, mode))
        length_range = item.get('masklength_range', 'exact')
        if length_range != 'exact':
            match = _RANGE.fullmatch(str(length_range))
            if not match:
                raise ConfigDBError('masklength_range must be exact or minimum..maximum')
            low, high = map(int, match.groups())
            if not network.prefixlen <= low <= high <= network.max_prefixlen:
                raise ConfigDBError('masklength_range is outside the lengths allowed by %s' % network)
            length_range = 'exact' if low == high == network.prefixlen else '%d..%d' % (low, high)
        match_key = (str(network), length_range)
        if match_key in matches:
            raise ConfigDBError('duplicate match for %s with range %s' % match_key)
        matches.add(match_key)
        entries[join_key(name, str(sequence), *match_key)] = {'action': _action(item.get('action', 'permit'))}
    return entries


def route_target_set_entry(route_targets):
    """Build a standard extended community set that matches any listed route target."""
    if not isinstance(route_targets, list) or not route_targets:
        raise ConfigDBError('route_targets must be a non-empty list')
    members = []
    for value in route_targets:
        match = re.fullmatch(r'([0-9]{1,10}):([0-9]{1,10})', str(value))
        if not match:
            raise ConfigDBError('route target %r must have the form ASN:number' % value)
        asn, local = map(int, match.groups())
        local_max = 4294967295 if asn <= 65535 else 65535
        if not 1 <= asn <= 4294967295 or local > local_max:
            raise ConfigDBError('route target %r is out of range' % value)
        member = 'route-target:%d:%d' % (asn, local)
        if member not in members:
            members.append(member)
    return {'set_type': 'STANDARD', 'match_action': 'ANY', 'community_member': members}


def mac_access_list_entry(mac_addresses):
    if not isinstance(mac_addresses, list) or not mac_addresses:
        raise ConfigDBError('mac_addresses must be a non-empty list')
    if any(not isinstance(mac, str) or not _MAC.fullmatch(mac.lower()) for mac in mac_addresses):
        raise ConfigDBError('each MAC address must have six colon-separated hexadecimal bytes')
    return {'mac_addresses': sorted({mac.lower() for mac in mac_addresses})}
