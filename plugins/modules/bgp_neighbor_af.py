#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_neighbor_af
short_description: Configure a BGP neighbor address family on SONiC
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_NEIGHBOR_AF) table, keyed by VRF, neighbor
    and address family, as read by C(frrcfgd) in FRR unified mode.
  - The module owns the whole entry. Options that are omitted are removed from
    CONFIG_DB, so pass every field that should remain configured.
  - The field names, types, ranges and choices follow the C(sonic-bgp-common.yang)
    model in U(https://github.com/sonic-net/sonic-buildimage/blob/master/src/sonic-yang-models/yang-models/sonic-bgp-common.yang).
  - C(admin_status) is exposed as the boolean O(enabled), following the
    collection convention.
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
  neighbor:
    description:
      - Neighbor IP address or interface name, matching a C(BGP_NEIGHBOR) entry.
      - Port aliases are resolved to their canonical interface name.
    type: str
    required: true
  afi_safi:
    description: Address family and subsequent address family.
    type: str
    choices: [ipv4_unicast, ipv6_unicast, l2vpn_evpn]
    required: true
  state:
    description: Whether the neighbor address-family entry should be present or absent.
    type: str
    choices: [present, absent]
    default: present
  enabled:
    description: Administrative state of the address family, written as C(admin_status) V(up)/V(down).
    type: bool
  send_default_route:
    description: Originate a default route to this neighbor (C(send_default_route)).
    type: bool
  default_rmap:
    description: Route map used when originating the default route (C(default_rmap)).
    type: str
  max_prefix_limit:
    description: Maximum prefixes accepted from the neighbor (C(max_prefix_limit)).
    type: int
  max_prefix_warning_only:
    description: Warn instead of resetting when the prefix limit is exceeded.
    type: bool
  max_prefix_warning_threshold:
    description: Percentage of the prefix limit that triggers a warning, 1-100.
    type: int
  max_prefix_restart_interval:
    description: Seconds before re-establishing after a prefix-limit shutdown, 1-65535.
    type: int
  route_map_in:
    description:
      - Inbound route map (C(route_map_in)).
      - The YANG model allows at most one element.
    type: list
    elements: str
  route_map_out:
    description:
      - Outbound route map (C(route_map_out)).
      - The YANG model allows at most one element.
    type: list
    elements: str
  soft_reconfiguration_in:
    description: Store inbound updates for route refresh (C(soft_reconfiguration_in)).
    type: bool
  unsuppress_map_name:
    description: Route map used to unsuppress routes (C(unsuppress_map_name)).
    type: str
  rrclient:
    description: Configure the neighbor as a route reflector client (C(rrclient)).
    type: bool
  weight:
    description: Default route weight, 0-65535 (C(weight)).
    type: int
  as_override:
    description: Replace the peer AS with the local AS in outbound updates (C(as_override)).
    type: bool
  send_community:
    description: Which community attributes are sent to this neighbor (C(send_community)).
    type: str
    choices: [standard, extended, both, large, all, none]
  tx_add_paths:
    description: Add-path advertisement method (C(tx_add_paths)).
    type: str
    choices: [tx_all_paths, tx_best_path_per_as]
  unchanged_as_path:
    description: Propagate the AS path unchanged (C(unchanged_as_path)).
    type: bool
  unchanged_med:
    description: Propagate MED unchanged (C(unchanged_med)).
    type: bool
  unchanged_nexthop:
    description: Propagate the nexthop unchanged (C(unchanged_nexthop)).
    type: bool
  filter_list_in:
    description: Inbound AS-path filter list (C(filter_list_in)).
    type: str
  filter_list_out:
    description: Outbound AS-path filter list (C(filter_list_out)).
    type: str
  nhself:
    description: Nexthop is self, no nexthop calculation (C(nhself)).
    type: bool
  nexthop_self_force:
    description: Force the nexthop to be self for reflected routes (C(nexthop_self_force)).
    type: bool
  prefix_list_in:
    description: Inbound prefix list (C(prefix_list_in)).
    type: str
  prefix_list_out:
    description: Outbound prefix list (C(prefix_list_out)).
    type: str
  remove_private_as_enabled:
    description: Remove private AS numbers from outbound updates.
    type: bool
  replace_private_as:
    description: Replace private AS numbers with the local AS in outbound updates.
    type: bool
  remove_private_as_all:
    description: Remove all private AS numbers from outbound updates.
    type: bool
  allow_as_in:
    description: Accept routes that contain the local AS (C(allow_as_in)).
    type: bool
  allow_as_count:
    description: Maximum occurrences of the local AS in a received path, 0-255.
    type: int
  allow_as_origin:
    description: Accept routes originated by the local AS (C(allow_as_origin)).
    type: bool
  cap_orf:
    description: Outbound route filtering capability to negotiate (C(cap_orf)).
    type: str
    choices: [send, receive, both]
  route_server_client:
    description: Configure the neighbor as a route server client (C(route_server_client)).
    type: bool
notes:
  - The switch must run C(frrcfgd), which requires both
    C(frr_mgmt_framework_config=true) and C(docker_routing_config_mode=unified)
    (or V(split-unified)) in C(DEVICE_METADATA|localhost), plus a restart of the
    C(bgp) container. M(community.sonic.device_metadata) sets both fields.
  - The C(BGP_NEIGHBOR) entry referenced by O(vrf) and O(neighbor) is managed
    with M(community.sonic.bgp_neighbor).
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Activate IPv4 unicast with a prefix limit
  community.sonic.bgp_neighbor_af:
    vrf: default
    neighbor: 10.0.0.2
    afi_safi: ipv4_unicast
    enabled: true
    max_prefix_limit: 100000
    max_prefix_warning_only: true

- name: Keep EVPN nexthops unchanged
  community.sonic.bgp_neighbor_af:
    vrf: default
    neighbor: 10.0.0.2
    afi_safi: l2vpn_evpn
    enabled: true
    unchanged_nexthop: true
    route_map_in: [EVPN-IN]

- name: Deactivate the IPv4 address family
  community.sonic.bgp_neighbor_af:
    vrf: default
    neighbor: 10.0.0.2
    afi_safi: ipv4_unicast
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF of the neighbor address family.
  type: str
  returned: always
  sample: default
neighbor:
  description: The canonical neighbor address or interface name.
  type: str
  returned: always
  sample: 10.0.0.2
afi_safi:
  description: The address family that was managed.
  type: str
  returned: always
  sample: l2vpn_evpn
diff:
  description: The C(BGP_NEIGHBOR_AF) entry before and after the run.
  type: dict
  returned: always
  sample:
    before: {}
    after: {'admin_status': 'up', 'unchanged_nexthop': 'true'}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    AFI_SAFI_CHOICES, BGPValidationError, NEIGHBOR_AF_FIELDS, build_entry,
    canonical_address, canonical_neighbor, field_argument_spec, is_interface_name,
    validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDB, ConfigDBError, build_result, join_key)

TABLE = 'BGP_NEIGHBOR_AF'


def resolve_neighbor(db, value):
    """Resolve an IP address, interface or port alias to its canonical neighbor key form."""
    try:
        return canonical_address(value)
    except BGPValidationError:
        if is_interface_name(value):
            return value
        return canonical_neighbor(db.resolve_interface(value))


def build_bgp_neighbor_af_entry(params):
    """Return the BGP_NEIGHBOR_AF key and entry, or ``(key, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    neighbor = canonical_neighbor(params['neighbor'])
    afi_safi = params['afi_safi']
    if afi_safi not in AFI_SAFI_CHOICES:
        raise BGPValidationError('afi_safi "%s" is not one of: %s' % (
            afi_safi, ', '.join(AFI_SAFI_CHOICES)))
    key = join_key(vrf, neighbor, afi_safi)
    if params['state'] == 'absent':
        return key, None
    return key, build_entry(NEIGHBOR_AF_FIELDS, params)


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        neighbor=dict(type='str', required=True),
        afi_safi=dict(type='str', required=True, choices=list(AFI_SAFI_CHOICES)),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(NEIGHBOR_AF_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    params = dict(module.params)
    db = ConfigDB(module).connect()
    try:
        params['neighbor'] = resolve_neighbor(db, params['neighbor'])
        key, entry = build_bgp_neighbor_af_entry(params)
        change = db.ensure_entry(TABLE, key, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**build_result(
        change.changed, change.before, change.after,
        vrf=params['vrf'], neighbor=params['neighbor'], afi_safi=params['afi_safi']))


def main():
    run_module()


if __name__ == '__main__':
    main()
