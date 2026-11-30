# -*- coding: utf-8 -*-
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

"""Field definitions and validation shared by the BGP modules.

The modules in ``plugins/modules/bgp_*.py`` manage the FRR unified-mode
CONFIG_DB tables. Their option types, ranges and choices follow the
``sonic-bgp-*.yang`` models in ``sonic-buildimage``; this module keeps that
mapping in one place so neighbor, peer group and address-family options stay
consistent.

Field names are the CONFIG_DB field names. The few fields whose option name
differs are mapped with ``field`` (``enabled`` to ``admin_status``,
``advertise_all_vni`` to ``advertise-all-vni`` and so on).
"""

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import ipaddress
import re

from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDBError, bool_to_up_down)


class BGPValidationError(ConfigDBError):
    """Raised when an option value is not accepted by SONiC's BGP YANG models."""


DEFAULT_VRF = 'default'
AFI_SAFI_CHOICES = ('ipv4_unicast', 'ipv6_unicast', 'l2vpn_evpn')

ASN_MIN = 1
ASN_MAX = 4294967295

_SECRET_FIELDS = frozenset(('auth_password',))

_INTERFACE_RE = re.compile(
    r'^(Ethernet|Eth|PortChannel|Po|Vlan|Loopback)\d+([./]\d+)*$')

#: Option definitions. ``arg_type`` is the Ansible option type, ``type`` is the
#: conversion used when building the CONFIG_DB entry. ``min``/``max`` are
#: inclusive YANG ranges, ``choices`` are enumerations.
FIELD_SPECS = {
    # -- sonic-bgp-global.yang: BGP_GLOBALS --------------------------------
    'local_asn': dict(arg_type='int', type='int', min=ASN_MIN, max=ASN_MAX),
    'router_id': dict(arg_type='str', type='ipv4'),
    'always_compare_med': dict(arg_type='bool', type='bool'),
    'load_balance_mp_relax': dict(arg_type='bool', type='bool'),
    'graceful_restart_enable': dict(arg_type='bool', type='bool'),
    'gr_preserve_fw_state': dict(arg_type='bool', type='bool'),
    'gr_restart_time': dict(arg_type='int', type='int', min=1, max=3600),
    'gr_stale_routes_time': dict(arg_type='int', type='int', min=1, max=3600),
    'external_compare_router_id': dict(arg_type='bool', type='bool'),
    'ignore_as_path_length': dict(arg_type='bool', type='bool'),
    'log_nbr_state_changes': dict(arg_type='bool', type='bool'),
    'rr_cluster_id': dict(arg_type='str', type='str'),
    'rr_allow_out_policy': dict(arg_type='bool', type='bool'),
    'disable_ebgp_connected_rt_check': dict(arg_type='bool', type='bool'),
    'fast_external_failover': dict(arg_type='bool', type='bool'),
    'network_import_check': dict(arg_type='bool', type='bool'),
    'graceful_shutdown': dict(arg_type='bool', type='bool'),
    'rr_clnt_to_clnt_reflection': dict(arg_type='bool', type='bool'),
    'max_dynamic_neighbors': dict(arg_type='int', type='int', min=1, max=5000),
    'read_quanta': dict(arg_type='int', type='int', min=1, max=10),
    'write_quanta': dict(arg_type='int', type='int', min=1, max=10),
    'coalesce_time': dict(arg_type='int', type='int', min=0, max=4294967295),
    'route_map_process_delay': dict(arg_type='int', type='int', min=0, max=600),
    'deterministic_med': dict(arg_type='bool', type='bool'),
    'med_confed': dict(arg_type='bool', type='bool'),
    'med_missing_as_worst': dict(arg_type='bool', type='bool'),
    'compare_confed_as_path': dict(arg_type='bool', type='bool'),
    'as_path_mp_as_set': dict(arg_type='bool', type='bool'),
    'default_ipv4_unicast': dict(arg_type='bool', type='bool'),
    'default_local_preference': dict(arg_type='int', type='int', min=0, max=4294967295),
    'default_show_hostname': dict(arg_type='bool', type='bool'),
    'default_shutdown': dict(arg_type='bool', type='bool'),
    'default_subgroup_pkt_queue_max': dict(arg_type='int', type='int', min=20, max=100),
    'max_med_time': dict(arg_type='int', type='int', min=5, max=86400),
    'max_med_val': dict(arg_type='int', type='int', min=0, max=4294967295),
    'max_med_admin': dict(arg_type='bool', type='bool'),
    'max_med_admin_val': dict(arg_type='int', type='int', min=0, max=4294967295),
    'max_delay': dict(arg_type='int', type='int', min=0, max=3600),
    'establish_wait': dict(arg_type='int', type='int', min=0, max=3600),
    'confed_id': dict(arg_type='int', type='int', min=ASN_MIN, max=ASN_MAX),
    'confed_peers': dict(arg_type='list', elements='int', type='list_int',
                         min=ASN_MIN, max=ASN_MAX),
    'keepalive': dict(arg_type='int', type='int', min=0, max=65535),
    'holdtime': dict(arg_type='int', type='int', min=0, max=65535),

    # -- sonic-bgp-global.yang: BGP_GLOBALS_AF -----------------------------
    'max_ebgp_paths': dict(arg_type='int', type='int', min=1, max=256),
    'max_ibgp_paths': dict(arg_type='int', type='int', min=1, max=256),
    'import_vrf': dict(arg_type='str', type='name'),
    'import_vrf_route_map': dict(arg_type='str', type='str'),
    'route_download_filter': dict(arg_type='str', type='str'),
    'ebgp_route_distance': dict(arg_type='int', type='int', min=1, max=255),
    'ibgp_route_distance': dict(arg_type='int', type='int', min=1, max=255),
    'local_route_distance': dict(arg_type='int', type='int', min=1, max=255),
    'ibgp_equal_cluster_length': dict(arg_type='bool', type='bool'),
    'route_flap_dampen': dict(arg_type='bool', type='bool'),
    'route_flap_dampen_half_life': dict(arg_type='int', type='int', min=1, max=45),
    'route_flap_dampen_reuse_threshold': dict(arg_type='int', type='int', min=1, max=20000),
    'route_flap_dampen_suppress_threshold': dict(arg_type='int', type='int', min=1, max=20000),
    'route_flap_dampen_max_suppress': dict(arg_type='int', type='int', min=1, max=255),
    'autort': dict(arg_type='str', type='str', choices=('rfc8365-compatible',)),
    'advertise_all_vni': dict(arg_type='bool', type='bool', field='advertise-all-vni'),
    'advertise_svi_ip': dict(arg_type='bool', type='bool', field='advertise-svi-ip'),
    'policy': dict(arg_type='str', type='str'),
    'backdoor': dict(arg_type='bool', type='bool'),

    # -- sonic-bgp-common.yang: sonic-bgp-cmn ------------------------------
    'name': dict(arg_type='str', type='text'),
    'peer_group_name': dict(arg_type='str', type='name'),
    'asn': dict(arg_type='int', type='int', min=ASN_MIN, max=ASN_MAX),
    'peer_type': dict(arg_type='str', type='str', choices=('internal', 'external')),
    'ebgp_multihop': dict(arg_type='bool', type='bool'),
    'ebgp_multihop_ttl': dict(arg_type='int', type='int', min=1, max=255),
    'auth_password': dict(arg_type='str', type='str', no_log=True),
    'conn_retry': dict(arg_type='int', type='int', min=1, max=65535),
    'min_adv_interval': dict(arg_type='int', type='int', min=0, max=600),
    'local_addr': dict(arg_type='str', type='neighbor'),
    'passive_mode': dict(arg_type='bool', type='bool'),
    'capability_ext_nexthop': dict(arg_type='bool', type='bool'),
    'disable_ebgp_connected_route_check': dict(arg_type='bool', type='bool'),
    'enforce_first_as': dict(arg_type='bool', type='bool'),
    'solo_peer': dict(arg_type='bool', type='bool'),
    'ttl_security_hops': dict(arg_type='int', type='int', min=1, max=254),
    'bfd': dict(arg_type='bool', type='bool'),
    'bfd_check_ctrl_plane_failure': dict(arg_type='bool', type='bool'),
    'capability_dynamic': dict(arg_type='bool', type='bool'),
    'dont_negotiate_capability': dict(arg_type='bool', type='bool'),
    'enforce_multihop': dict(arg_type='bool', type='bool'),
    'override_capability': dict(arg_type='bool', type='bool'),
    'peer_port': dict(arg_type='int', type='int', min=0, max=65535),
    'shutdown_message': dict(arg_type='str', type='str', min_length=1, max_length=127),
    'strict_capability_match': dict(arg_type='bool', type='bool'),
    'enabled': dict(arg_type='bool', type='bool_up_down', field='admin_status'),
    'local_as_no_prepend': dict(arg_type='bool', type='bool'),
    'local_as_replace_as': dict(arg_type='bool', type='bool'),

    # -- sonic-bgp-common.yang: sonic-bgp-cmn-af ---------------------------
    'send_default_route': dict(arg_type='bool', type='bool'),
    'default_rmap': dict(arg_type='str', type='str'),
    'max_prefix_limit': dict(arg_type='int', type='int', min=0, max=4294967295),
    'max_prefix_warning_only': dict(arg_type='bool', type='bool'),
    'max_prefix_warning_threshold': dict(arg_type='int', type='int', min=1, max=100),
    'max_prefix_restart_interval': dict(arg_type='int', type='int', min=1, max=65535),
    'route_map_in': dict(arg_type='list', elements='str', type='list', max_elements=1),
    'route_map_out': dict(arg_type='list', elements='str', type='list', max_elements=1),
    'soft_reconfiguration_in': dict(arg_type='bool', type='bool'),
    'unsuppress_map_name': dict(arg_type='str', type='str'),
    'rrclient': dict(arg_type='bool', type='bool'),
    'weight': dict(arg_type='int', type='int', min=0, max=65535),
    'as_override': dict(arg_type='bool', type='bool'),
    'send_community': dict(arg_type='str', type='str',
                           choices=('standard', 'extended', 'both', 'large', 'all', 'none')),
    'tx_add_paths': dict(arg_type='str', type='str',
                         choices=('tx_all_paths', 'tx_best_path_per_as')),
    'unchanged_as_path': dict(arg_type='bool', type='bool'),
    'unchanged_med': dict(arg_type='bool', type='bool'),
    'unchanged_nexthop': dict(arg_type='bool', type='bool'),
    'filter_list_in': dict(arg_type='str', type='str'),
    'filter_list_out': dict(arg_type='str', type='str'),
    'nhself': dict(arg_type='bool', type='bool'),
    'nexthop_self_force': dict(arg_type='bool', type='bool'),
    'prefix_list_in': dict(arg_type='str', type='str'),
    'prefix_list_out': dict(arg_type='str', type='str'),
    'remove_private_as_enabled': dict(arg_type='bool', type='bool'),
    'replace_private_as': dict(arg_type='bool', type='bool'),
    'remove_private_as_all': dict(arg_type='bool', type='bool'),
    'allow_as_in': dict(arg_type='bool', type='bool'),
    'allow_as_count': dict(arg_type='int', type='int', min=0, max=255),
    'allow_as_origin': dict(arg_type='bool', type='bool'),
    'cap_orf': dict(arg_type='str', type='str', choices=('send', 'receive', 'both')),
    'route_server_client': dict(arg_type='bool', type='bool'),

    # -- sonic-bgp-peerrange.yang ------------------------------------------
    'peer_range_name': dict(arg_type='str', type='name'),
    'description': dict(arg_type='str', type='text', field='name'),
    'ip_range': dict(arg_type='list', elements='str', type='list_prefix'),
    'peer_asn': dict(arg_type='int', type='int', min=ASN_MIN, max=ASN_MAX),
    'src_address': dict(arg_type='str', type='ip'),
}

#: Fields of BGP_GLOBALS (sonic-bgp-global.yang).
GLOBAL_FIELDS = (
    'local_asn', 'router_id', 'always_compare_med', 'load_balance_mp_relax',
    'graceful_restart_enable', 'gr_preserve_fw_state', 'gr_restart_time',
    'gr_stale_routes_time', 'external_compare_router_id', 'ignore_as_path_length',
    'log_nbr_state_changes', 'rr_cluster_id', 'rr_allow_out_policy',
    'disable_ebgp_connected_rt_check', 'fast_external_failover',
    'network_import_check', 'graceful_shutdown', 'rr_clnt_to_clnt_reflection',
    'max_dynamic_neighbors', 'read_quanta', 'write_quanta', 'coalesce_time',
    'route_map_process_delay', 'deterministic_med', 'med_confed',
    'med_missing_as_worst', 'compare_confed_as_path', 'as_path_mp_as_set',
    'default_ipv4_unicast', 'default_local_preference', 'default_show_hostname',
    'default_shutdown', 'default_subgroup_pkt_queue_max', 'max_med_time',
    'max_med_val', 'max_med_admin', 'max_med_admin_val', 'max_delay',
    'establish_wait', 'confed_id', 'confed_peers', 'keepalive', 'holdtime',
)

#: Fields of BGP_GLOBALS_AF (sonic-bgp-global.yang).
GLOBAL_AF_FIELDS = (
    'max_ebgp_paths', 'max_ibgp_paths', 'import_vrf', 'import_vrf_route_map',
    'route_download_filter', 'ebgp_route_distance', 'ibgp_route_distance',
    'local_route_distance', 'ibgp_equal_cluster_length', 'route_flap_dampen',
    'route_flap_dampen_half_life', 'route_flap_dampen_reuse_threshold',
    'route_flap_dampen_suppress_threshold', 'route_flap_dampen_max_suppress',
    'autort', 'advertise_all_vni', 'advertise_svi_ip',
)

#: Fields shared by BGP_NEIGHBOR and BGP_PEER_GROUP (sonic-bgp-common.yang).
NEIGHBOR_COMMON_FIELDS = (
    'local_asn', 'asn', 'peer_type', 'ebgp_multihop', 'ebgp_multihop_ttl',
    'auth_password', 'keepalive', 'holdtime', 'conn_retry', 'min_adv_interval',
    'local_addr', 'passive_mode', 'capability_ext_nexthop',
    'disable_ebgp_connected_route_check', 'enforce_first_as', 'solo_peer',
    'ttl_security_hops', 'bfd', 'bfd_check_ctrl_plane_failure',
    'capability_dynamic', 'dont_negotiate_capability', 'enforce_multihop',
    'override_capability', 'peer_port', 'shutdown_message',
    'strict_capability_match', 'enabled', 'local_as_no_prepend',
    'local_as_replace_as',
)

#: Fields of BGP_NEIGHBOR in addition to the common fields.
NEIGHBOR_FIELDS = ('peer_group_name', 'name') + NEIGHBOR_COMMON_FIELDS

#: Fields of BGP_NEIGHBOR_AF (sonic-bgp-common.yang: sonic-bgp-cmn-af).
NEIGHBOR_AF_FIELDS = (
    'enabled', 'send_default_route', 'default_rmap', 'max_prefix_limit',
    'max_prefix_warning_only', 'max_prefix_warning_threshold',
    'max_prefix_restart_interval', 'route_map_in', 'route_map_out',
    'soft_reconfiguration_in', 'unsuppress_map_name', 'rrclient', 'weight',
    'as_override', 'send_community', 'tx_add_paths', 'unchanged_as_path',
    'unchanged_med', 'unchanged_nexthop', 'filter_list_in', 'filter_list_out',
    'nhself', 'nexthop_self_force', 'prefix_list_in', 'prefix_list_out',
    'remove_private_as_enabled', 'replace_private_as', 'remove_private_as_all',
    'allow_as_in', 'allow_as_count', 'allow_as_origin', 'cap_orf',
    'route_server_client',
)


def field_argument_spec(field_names):
    """Return an ``AnsibleModule`` argument spec for the named option definitions."""
    spec = {}
    for option in field_names:
        definition = FIELD_SPECS[option]
        argument = dict(type=definition['arg_type'])
        if 'elements' in definition:
            argument['elements'] = definition['elements']
        if 'choices' in definition:
            argument['choices'] = list(definition['choices'])
        if definition.get('no_log'):
            argument['no_log'] = True
        spec[option] = argument
    return spec


def validate_name(value, what='name'):
    """Return a single-line CONFIG_DB key component, or raise :class:`BGPValidationError`."""
    text = str(value)
    if not text or '|' in text or '\n' in text or '\r' in text:
        raise BGPValidationError(
            '%s "%s" must be non-empty, single-line and must not contain "|"' % (what, value))
    return text


def validate_vrf(value):
    """Return a VRF name, or raise :class:`BGPValidationError`."""
    return validate_name(value, 'vrf')


def canonical_address(value, version=None):
    """Return the canonical form of an IPv4/IPv6 address, or raise :class:`BGPValidationError`."""
    try:
        address = ipaddress.ip_address(str(value).strip())
    except ValueError:
        raise BGPValidationError('"%s" is not a valid IP address' % value)
    if version == 4 and address.version != 4:
        raise BGPValidationError('"%s" is not an IPv4 address' % value)
    if version == 6 and address.version != 6:
        raise BGPValidationError('"%s" is not an IPv6 address' % value)
    return str(address)


def canonical_prefix(value):
    """Return the canonical form of an IP prefix, or raise :class:`BGPValidationError`."""
    try:
        return str(ipaddress.ip_network(str(value).strip(), strict=False))
    except ValueError:
        raise BGPValidationError('"%s" is not a valid IP prefix' % value)


def is_interface_name(value):
    """Return ``True`` if ``value`` looks like a SONiC interface name."""
    return _INTERFACE_RE.match(str(value)) is not None


def canonical_neighbor(value):
    """Return an IP address or an interface name usable as a BGP neighbor/local address."""
    text = str(value).strip()
    try:
        return canonical_address(text)
    except BGPValidationError:
        if is_interface_name(text):
            return text
        raise BGPValidationError(
            '"%s" is not a valid IP address or interface name' % value)


def _convert(option, value, definition):
    kind = definition['type']
    if kind == 'bool':
        return bool(value)
    if kind == 'bool_up_down':
        return bool_to_up_down(value)
    if kind == 'int':
        number = int(value)
        if definition.get('min') is not None and number < definition['min']:
            raise BGPValidationError('%s %s is below the minimum %s' % (option, number, definition['min']))
        if definition.get('max') is not None and number > definition['max']:
            raise BGPValidationError('%s %s is above the maximum %s' % (option, number, definition['max']))
        return number
    if kind == 'list_int':
        result = []
        for item in value:
            number = int(item)
            if definition.get('min') is not None and number < definition['min']:
                raise BGPValidationError('%s %s is below the minimum %s' % (option, number, definition['min']))
            if definition.get('max') is not None and number > definition['max']:
                raise BGPValidationError('%s %s is above the maximum %s' % (option, number, definition['max']))
            result.append(number)
        return result
    if kind == 'list':
        result = [str(item) for item in value]
        if definition.get('max_elements') is not None and len(result) > definition['max_elements']:
            raise BGPValidationError(
                '%s accepts at most %d element(s)' % (option, definition['max_elements']))
        return result
    if kind == 'list_prefix':
        result = []
        for item in value:
            prefix = canonical_prefix(item)
            if prefix not in result:
                result.append(prefix)
        return result
    if kind == 'ip':
        return canonical_address(value)
    if kind == 'ipv4':
        return canonical_address(value, version=4)
    if kind == 'neighbor':
        return canonical_neighbor(value)
    if kind == 'name':
        return validate_name(value, option)
    if kind == 'text':
        text = str(value)
        if '\n' in text or '\r' in text:
            raise BGPValidationError('%s "%s" must be single-line' % (option, value))
        return text
    text = str(value)
    if definition.get('min_length') is not None and len(text) < definition['min_length']:
        raise BGPValidationError('%s is shorter than %d characters' % (option, definition['min_length']))
    if definition.get('max_length') is not None and len(text) > definition['max_length']:
        raise BGPValidationError('%s is longer than %d characters' % (option, definition['max_length']))
    if definition.get('choices') is not None and text not in definition['choices']:
        raise BGPValidationError('%s "%s" is not one of: %s' % (
            option, text, ', '.join(definition['choices'])))
    return text


def build_entry(field_names, params):
    """Build a CONFIG_DB entry from the named fields present in ``params``.

    ``None`` values are omitted, so an option that was not given is not written.
    Raises :class:`BGPValidationError` for an invalid value.
    """
    desired = {}
    for option in field_names:
        value = params.get(option)
        if value is None:
            continue
        definition = FIELD_SPECS[option]
        desired[definition.get('field', option)] = _convert(option, value, definition)
    return desired


def sanitize_entry(entry):
    """Return a copy of a CONFIG_DB entry with secret fields removed from results and diffs."""
    return dict((key, value) for key, value in entry.items() if key not in _SECRET_FIELDS)
