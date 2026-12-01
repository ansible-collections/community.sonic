#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_peer_group
short_description: Configure a BGP peer group on SONiC
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_PEER_GROUP) table, keyed by VRF and peer group
    name, as read by C(frrcfgd) in FRR unified mode.
  - The module owns the whole entry. Options that are omitted are removed from
    CONFIG_DB, so pass every field that should remain configured.
  - The field names, types, ranges and choices follow the C(sonic-bgp-peergroup.yang)
    and C(sonic-bgp-common.yang) models in
    U(https://github.com/sonic-net/sonic-buildimage/tree/master/src/sonic-yang-models/yang-models).
  - O(description) is written to the C(name) field of the YANG model. The peer
    group key is O(name), stored as C(peer_group_name).
  - C(admin_status) is exposed as the boolean O(enabled).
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
  name:
    description: Peer group name, stored as C(peer_group_name).
    type: str
    required: true
  state:
    description: Whether the peer group should be present or absent.
    type: str
    choices: [present, absent]
    default: present
  description:
    description: Peer group description, stored in the C(name) field.
    type: str
  local_asn:
    description: Local AS number for the group, 1-4294967295.
    type: int
  asn:
    description: Peer AS number, 1-4294967295 (C(asn)).
    type: int
  peer_type:
    description: Whether the group peers are internal or external (C(peer_type)).
    type: str
    choices: [internal, external]
  ebgp_multihop:
    description: Enable eBGP multihop (C(ebgp_multihop)).
    type: bool
  ebgp_multihop_ttl:
    description: Maximum eBGP multihop TTL, 1-255 (C(ebgp_multihop_ttl)).
    type: int
  auth_password:
    description: MD5 authentication password for the group (C(auth_password)).
    type: str
  keepalive:
    description: BGP keepalive interval in seconds (C(keepalive)).
    type: int
  holdtime:
    description: BGP hold time in seconds (C(holdtime)).
    type: int
  conn_retry:
    description: Connect retry timer in seconds, 1-65535 (C(conn_retry)).
    type: int
  min_adv_interval:
    description: Minimum seconds between route updates, 0-600 (C(min_adv_interval)).
    type: int
  local_addr:
    description: Local source IP address or interface for the group (C(local_addr)).
    type: str
  passive_mode:
    description: Wait for peers to initiate sessions (C(passive_mode)).
    type: bool
  capability_ext_nexthop:
    description: Advertise the extended nexthop capability (C(capability_ext_nexthop)).
    type: bool
  disable_ebgp_connected_route_check:
    description: Disable the eBGP connected-route check (C(disable_ebgp_connected_route_check)).
    type: bool
  enforce_first_as:
    description: Require the first AS in the AS path to be the peer AS (C(enforce_first_as)).
    type: bool
  solo_peer:
    description: Put each group member in its own update group (C(solo_peer)).
    type: bool
  ttl_security_hops:
    description: Maximum hops for TTL security, 1-254 (C(ttl_security_hops)).
    type: int
  bfd:
    description: Enable BFD for the group (C(bfd)).
    type: bool
  bfd_check_ctrl_plane_failure:
    description: Reset sessions on a BFD control-plane failure (C(bfd_check_ctrl_plane_failure)).
    type: bool
  capability_dynamic:
    description: Advertise the dynamic capability (C(capability_dynamic)).
    type: bool
  dont_negotiate_capability:
    description: Do not perform capability negotiation (C(dont_negotiate_capability)).
    type: bool
  enforce_multihop:
    description: Enforce eBGP multihop (C(enforce_multihop)).
    type: bool
  override_capability:
    description: Override the capability negotiation result (C(override_capability)).
    type: bool
  peer_port:
    description: Peer TCP port, 0-65535 (C(peer_port)).
    type: int
  shutdown_message:
    description: Message sent in the BGP NOTIFICATION when a peer is shut down, 1-127 characters.
    type: str
  strict_capability_match:
    description: Require an exact capability match (C(strict_capability_match)).
    type: bool
  enabled:
    description: Administrative state of the group, written as C(admin_status) V(up)/V(down).
    type: bool
  local_as_no_prepend:
    description: Do not prepend the local AS to eBGP updates (C(local_as_no_prepend)).
    type: bool
  local_as_replace_as:
    description: Replace the real AS with the local AS in outbound updates (C(local_as_replace_as)).
    type: bool
notes:
  - The switch must run C(frrcfgd), which requires both
    C(frr_mgmt_framework_config=true) and C(docker_routing_config_mode=unified)
    (or V(split-unified)) in C(DEVICE_METADATA|localhost), plus a restart of the
    C(bgp) container. M(community.sonic.device_metadata) sets both fields.
  - The referenced C(BGP_GLOBALS) entry must already exist on the device.
  - O(auth_password) is marked C(no_log) and is removed from the returned diff.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Create an eBGP peer group
  community.sonic.bgp_peer_group:
    vrf: default
    name: underlay
    asn: 65001
    description: Underlay peers
    enabled: true

- name: Create an iBGP route reflector peer group
  community.sonic.bgp_peer_group:
    vrf: default
    name: rr-clients
    asn: 65001
    peer_type: internal

- name: Remove a peer group
  community.sonic.bgp_peer_group:
    vrf: default
    name: underlay
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF of the peer group.
  type: str
  returned: always
  sample: default
name:
  description: The peer group name.
  type: str
  returned: always
  sample: underlay
diff:
  description: The C(BGP_PEER_GROUP) entry before and after the run, without O(auth_password).
  type: dict
  returned: always
  sample:
    before: {}
    after: {asn: '65001', name: Underlay peers}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    BGPValidationError, NEIGHBOR_COMMON_FIELDS, build_entry, field_argument_spec,
    sanitize_entry, validate_name, validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDB, ConfigDBError, build_result, join_key)

TABLE = 'BGP_PEER_GROUP'
PEER_GROUP_FIELDS = ('description',) + NEIGHBOR_COMMON_FIELDS


def build_bgp_peer_group_entry(params):
    """Return the BGP_PEER_GROUP key and entry, or ``(key, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    name = validate_name(params['name'], 'peer group name')
    key = join_key(vrf, name)
    if params['state'] == 'absent':
        return key, None
    return key, build_entry(PEER_GROUP_FIELDS, params)


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        name=dict(type='str', required=True),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(PEER_GROUP_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    try:
        key, entry = build_bgp_peer_group_entry(module.params)
    except BGPValidationError as e:
        module.fail_json(msg=str(e))

    db = ConfigDB(module).connect()
    try:
        change = db.ensure_entry(TABLE, key, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**build_result(
        change.changed, sanitize_entry(change.before), sanitize_entry(change.after),
        vrf=module.params['vrf'], name=module.params['name']))


def main():
    run_module()


if __name__ == '__main__':
    main()
