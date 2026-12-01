#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_global_af
short_description: Configure the address-family settings of a SONiC BGP instance
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_GLOBALS_AF) table, keyed by VRF and address
    family, as read by C(frrcfgd) in FRR unified mode.
  - The module owns the whole entry. Options that are omitted are removed from
    CONFIG_DB, so pass every field that should remain configured.
  - The field names, types, ranges and choices follow the C(sonic-bgp-global.yang)
    model in U(https://github.com/sonic-net/sonic-buildimage/blob/master/src/sonic-yang-models/yang-models/sonic-bgp-global.yang).
  - Route-flap dampening is only valid for O(afi_safi=ipv4_unicast), as the
    YANG model requires.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  vrf:
    description: The VRF of the BGP instance (C(vrf_name)).
    type: str
    default: default
  afi_safi:
    description:
      - Address family and subsequent address family.
      - V(ipv4_unicast) and V(ipv6_unicast) carry unicast routing; V(l2vpn_evpn)
        carries EVPN and the VNI advertisement options.
    type: str
    choices: [ipv4_unicast, ipv6_unicast, l2vpn_evpn]
    required: true
  state:
    description: Whether the address-family entry should be present or absent.
    type: str
    choices: [present, absent]
    default: present
  max_ebgp_paths:
    description: Maximum equal-cost eBGP paths, 1-256 (C(max_ebgp_paths)).
    type: int
  max_ibgp_paths:
    description: Maximum equal-cost iBGP paths, 1-256 (C(max_ibgp_paths)).
    type: int
  import_vrf:
    description: Import routes from this VRF (C(import_vrf)).
    type: str
  import_vrf_route_map:
    description: Route map used when importing routes from another VRF.
    type: str
  route_download_filter:
    description: Route map applied to routes downloaded to the FIB.
    type: str
  ebgp_route_distance:
    description: Administrative distance for eBGP routes, 1-255.
    type: int
  ibgp_route_distance:
    description: Administrative distance for iBGP routes, 1-255.
    type: int
  local_route_distance:
    description: Administrative distance for local routes, 1-255.
    type: int
  ibgp_equal_cluster_length:
    description: Require matching cluster-list length for iBGP multipath.
    type: bool
  route_flap_dampen:
    description: Enable route-flap dampening (IPv4 unicast only).
    type: bool
  route_flap_dampen_half_life:
    description: Half-life of the dampening penalty in minutes, 1-45.
    type: int
  route_flap_dampen_reuse_threshold:
    description: Penalty below which a route is reused, 1-20000.
    type: int
  route_flap_dampen_suppress_threshold:
    description: Penalty above which a route is suppressed, 1-20000.
    type: int
  route_flap_dampen_max_suppress:
    description: Maximum minutes to suppress a stable route, 1-255.
    type: int
  autort:
    description: Derive EVPN route targets as described by RFC 8365.
    type: str
    choices: [rfc8365-compatible]
  advertise_all_vni:
    description: Advertise all VNIs (C(advertise-all-vni), L2VPN EVPN).
    type: bool
  advertise_svi_ip:
    description: Advertise the local SVI IP address (C(advertise-svi-ip), L2VPN EVPN).
    type: bool
notes:
  - The switch must run C(frrcfgd), which requires both
    C(frr_mgmt_framework_config=true) and C(docker_routing_config_mode=unified)
    (or V(split-unified)) in C(DEVICE_METADATA|localhost), plus a restart of the
    C(bgp) container. M(community.sonic.device_metadata) sets both fields.
  - The C(BGP_GLOBALS) entry referenced by O(vrf) is managed with
    M(community.sonic.bgp_global).
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Activate IPv4 unicast
  community.sonic.bgp_global_af:
    vrf: default
    afi_safi: ipv4_unicast
    max_ebgp_paths: 4

- name: Advertise all VNIs and the local SVI address for EVPN
  community.sonic.bgp_global_af:
    vrf: default
    afi_safi: l2vpn_evpn
    advertise_all_vni: true
    advertise_svi_ip: true

- name: Remove the EVPN address family
  community.sonic.bgp_global_af:
    vrf: default
    afi_safi: l2vpn_evpn
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF of the address-family entry.
  type: str
  returned: always
  sample: default
afi_safi:
  description: The address family that was managed.
  type: str
  returned: always
  sample: l2vpn_evpn
diff:
  description: The C(BGP_GLOBALS_AF) entry before and after the run.
  type: dict
  returned: always
  sample:
    before: {}
    after: {'advertise-all-vni': 'true'}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    AFI_SAFI_CHOICES, BGPValidationError, GLOBAL_AF_FIELDS, build_entry,
    field_argument_spec, validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDB, ConfigDBError, join_key)

TABLE = 'BGP_GLOBALS_AF'
ROUTE_FLAP_FIELDS = (
    'route_flap_dampen', 'route_flap_dampen_half_life',
    'route_flap_dampen_reuse_threshold', 'route_flap_dampen_suppress_threshold',
    'route_flap_dampen_max_suppress')


def build_bgp_global_af_entry(params):
    """Return the BGP_GLOBALS_AF key and entry, or ``(key, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    afi_safi = params['afi_safi']
    if afi_safi not in AFI_SAFI_CHOICES:
        raise BGPValidationError('afi_safi "%s" is not one of: %s' % (
            afi_safi, ', '.join(AFI_SAFI_CHOICES)))
    key = join_key(vrf, afi_safi)
    if params['state'] == 'absent':
        return key, None
    if afi_safi != 'ipv4_unicast' and any(params.get(f) is not None for f in ROUTE_FLAP_FIELDS):
        raise BGPValidationError('route-flap dampening is only supported for ipv4_unicast')
    return key, build_entry(GLOBAL_AF_FIELDS, params)


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        afi_safi=dict(type='str', required=True, choices=list(AFI_SAFI_CHOICES)),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(GLOBAL_AF_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    try:
        key, entry = build_bgp_global_af_entry(module.params)
    except BGPValidationError as e:
        module.fail_json(msg=str(e))

    db = ConfigDB(module).connect()
    try:
        change = db.ensure_entry(TABLE, key, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**change.result(vrf=module.params['vrf'], afi_safi=module.params['afi_safi']))


def main():
    run_module()


if __name__ == '__main__':
    main()
