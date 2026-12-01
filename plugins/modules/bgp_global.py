#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_global
short_description: Configure the global BGP settings of a SONiC VRF
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_GLOBALS) table, keyed by VRF name, as read by
    C(frrcfgd) in FRR unified mode.
  - The module owns the whole entry. Options that are omitted are removed from
    CONFIG_DB, so pass every field that should remain configured.
  - The field names, types and ranges follow the C(sonic-bgp-global.yang)
    model in U(https://github.com/sonic-net/sonic-buildimage/blob/master/src/sonic-yang-models/yang-models/sonic-bgp-global.yang).
  - The VRF must already exist, unless O(vrf=default) is used. Use
    M(community.sonic.mgmt_vrf) for the management VRF.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  vrf:
    description:
      - The VRF whose BGP instance is managed (C(vrf_name)).
      - V(default) is the global routing table.
    type: str
    default: default
  state:
    description: Whether the BGP instance should be present or absent.
    type: str
    choices: [present, absent]
    default: present
  local_asn:
    description:
      - Local autonomous system number. Required when O(state=present).
      - C(sonic-bgp-global.yang) allows 1-4294967295.
    type: int
  router_id:
    description: BGP router identifier as an IPv4 address.
    type: str
  always_compare_med:
    description: Compare MED from different neighbors.
    type: bool
  load_balance_mp_relax:
    description: Allow load sharing over paths with different AS paths of the same length.
    type: bool
  graceful_restart_enable:
    description: Enable graceful restart.
    type: bool
  gr_preserve_fw_state:
    description: Set the graceful-restart forwarding-state-preserved bit.
    type: bool
  gr_restart_time:
    description: Seconds to wait for a restarting peer, 1-3600.
    type: int
  gr_stale_routes_time:
    description: Seconds to hold stale paths from a restarting peer, 1-3600.
    type: int
  external_compare_router_id:
    description: Compare router IDs for identical eBGP paths.
    type: bool
  ignore_as_path_length:
    description: Ignore AS path length in best-path selection.
    type: bool
  log_nbr_state_changes:
    description: Log neighbor state changes.
    type: bool
  rr_cluster_id:
    description: Route reflector cluster ID.
    type: str
  rr_allow_out_policy:
    description: Allow outbound route-map changes on reflected routes.
    type: bool
  disable_ebgp_connected_rt_check:
    description: Disable the eBGP connected-route check.
    type: bool
  fast_external_failover:
    description: Reset a session immediately when a directly connected eBGP link goes down.
    type: bool
  network_import_check:
    description: Check that the BGP network route exists in the IGP.
    type: bool
  graceful_shutdown:
    description: Enable graceful shutdown.
    type: bool
  rr_clnt_to_clnt_reflection:
    description: Reflect routes between route reflector clients.
    type: bool
  max_dynamic_neighbors:
    description: Maximum number of dynamic neighbors, 1-5000.
    type: int
  read_quanta:
    description: Packets read per I/O cycle, 1-10.
    type: int
  write_quanta:
    description: Packets written per I/O cycle, 1-10.
    type: int
  coalesce_time:
    description: Subgroup coalesce timer in milliseconds.
    type: int
  route_map_process_delay:
    description: Seconds before route-map changes are processed, 0-600.
    type: int
  deterministic_med:
    description: Pick the best-MED path among paths from the neighboring AS.
    type: bool
  med_confed:
    description: Compare MED among confederation paths.
    type: bool
  med_missing_as_worst:
    description: Treat a missing MED as the least preferred value.
    type: bool
  compare_confed_as_path:
    description: Compare confederation sets and sequences in AS path selection.
    type: bool
  as_path_mp_as_set:
    description: Include an AS_SET in multipath aggregate advertisements.
    type: bool
  default_ipv4_unicast:
    description: Activate IPv4 unicast for peers by default.
    type: bool
  default_local_preference:
    description: Default local preference for received routes.
    type: int
  default_show_hostname:
    description: Show host names in BGP dumps.
    type: bool
  default_shutdown:
    description: Administratively shut down newly configured peers by default.
    type: bool
  default_subgroup_pkt_queue_max:
    description: Maximum packets in a subgroup update queue, 20-100.
    type: int
  max_med_time:
    description: Seconds to advertise the maximum MED after startup, 5-86400.
    type: int
  max_med_val:
    description: MED value advertised during the startup max-MED period.
    type: int
  max_med_admin:
    description: Administratively enable indefinite max-MED advertisement.
    type: bool
  max_med_admin_val:
    description: MED value used when administrative max-MED is enabled.
    type: int
  max_delay:
    description: Maximum delay in seconds for the initial best-path calculation, 0-3600.
    type: int
  establish_wait:
    description: Seconds to wait for peers to establish during update-delay, 0-3600.
    type: int
  confed_id:
    description: BGP confederation AS number, 1-4294967295.
    type: int
  confed_peers:
    description: Peer AS numbers in the BGP confederation.
    type: list
    elements: int
  keepalive:
    description: Global BGP keepalive interval in seconds.
    type: int
  holdtime:
    description: Global BGP hold time in seconds.
    type: int
notes:
  - The switch must run C(frrcfgd), which requires both
    C(frr_mgmt_framework_config=true) and C(docker_routing_config_mode=unified)
    (or V(split-unified)) in C(DEVICE_METADATA|localhost), plus a restart of the
    C(bgp) container. M(community.sonic.device_metadata) sets both fields.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Configure the default BGP instance
  community.sonic.bgp_global:
    vrf: default
    local_asn: 65001
    router_id: 10.0.0.1
    log_nbr_state_changes: true

- name: Configure a VRF BGP instance
  community.sonic.bgp_global:
    vrf: blue
    local_asn: 65002
    router_id: 10.0.0.2

- name: Remove the BGP instance of a VRF
  community.sonic.bgp_global:
    vrf: blue
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF whose BGP instance was managed.
  type: str
  returned: always
  sample: default
diff:
  description: The C(BGP_GLOBALS) entry before and after the run.
  type: dict
  returned: always
  sample:
    before: {}
    after: {local_asn: '65001', router_id: '10.0.0.1'}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    BGPValidationError, GLOBAL_FIELDS, build_entry, field_argument_spec, validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDB, ConfigDBError

TABLE = 'BGP_GLOBALS'


def build_bgp_global_entry(params):
    """Return the BGP_GLOBALS key and entry for the parameters, or ``(vrf, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    if params['state'] == 'absent':
        return vrf, None
    return vrf, build_entry(GLOBAL_FIELDS, params)


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(GLOBAL_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
        required_if=(('state', 'present', ('local_asn',)),),
    )

    try:
        vrf, entry = build_bgp_global_entry(module.params)
    except BGPValidationError as e:
        module.fail_json(msg=str(e))

    db = ConfigDB(module).connect()
    try:
        change = db.ensure_entry(TABLE, vrf, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**change.result(vrf=vrf))


def main():
    run_module()


if __name__ == '__main__':
    main()
