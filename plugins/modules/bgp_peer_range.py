#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_peer_range
short_description: Configure a dynamic BGP peer range on SONiC
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_PEER_RANGE) table, keyed by VRF and peer-range
    name. This table is consumed by C(bgpcfgd), not by C(frrcfgd).
  - A peer range creates BGP dynamic neighbors from an IP prefix. FRR attaches
    the listen range to a peer group whose name is the C(peer_range_name) key.
    O(peer_group) is therefore accepted as an alias for O(name); when both are
    given they must be equal.
  - The module owns the whole entry. Options that are omitted are removed from
    CONFIG_DB, so pass every field that should remain configured.
  - The field names, types and ranges follow the C(sonic-bgp-peerrange.yang)
    model in U(https://github.com/sonic-net/sonic-buildimage/blob/master/src/sonic-yang-models/yang-models/sonic-bgp-peerrange.yang).
  - The C(name) field is written with the same value as the C(peer_range_name)
    key, as the YANG model requires.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  vrf:
    description: The VRF or VNET of the peer range (C(vrf_name)).
    type: str
    default: default
  name:
    description:
      - Peer-range name, stored as C(peer_range_name).
      - Required unless O(peer_group) is given.
    type: str
  peer_group:
    description:
      - Name of the dynamic peer group. This is the same value as O(name); the
        C(BGP_PEER_RANGE) YANG key is the listen peer-group name.
      - Mutually exclusive with O(name) only when the two differ.
    type: str
  ip_range:
    description:
      - IP prefixes from which dynamic neighbors are accepted (C(ip_range)).
      - Prefixes are normalised and duplicates are removed.
    type: list
    elements: str
  peer_asn:
    description: Peer AS number, 1-4294967295 (C(peer_asn)).
    type: int
  src_address:
    description: Source address used for outgoing connections (C(src_address)).
    type: str
  state:
    description: Whether the peer range should be present or absent.
    type: str
    choices: [present, absent]
    default: present
notes:
  - The C(BGP_PEER_RANGE) table is consumed by C(bgpcfgd). It is not read by
    C(frrcfgd), which uses C(BGP_GLOBALS_LISTEN_PREFIX) for dynamic listen
    ranges; this collection does not manage that table yet.
  - The referenced C(BGP_PEER_GROUP) should already exist on the device.
  - The YANG model has no separate C(peer_group) field; its C(peer_range_name)
    key is the peer group that FRR uses for the listen range.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Accept dynamic peers from a /24
  community.sonic.bgp_peer_range:
    vrf: default
    name: dynamic-peers
    ip_range:
      - 192.0.2.0/24
    peer_asn: 65001
    src_address: 10.0.0.1

- name: Use the peer group alias
  community.sonic.bgp_peer_range:
    vrf: default
    peer_group: dynamic-peers
    ip_range:
      - 2001:db8::/64
    peer_asn: 65001

- name: Remove the peer range
  community.sonic.bgp_peer_range:
    vrf: default
    name: dynamic-peers
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF or VNET of the peer range.
  type: str
  returned: always
  sample: default
name:
  description: The peer-range name that was managed.
  type: str
  returned: always
  sample: dynamic-peers
diff:
  description: The C(BGP_PEER_RANGE) entry before and after the run.
  type: dict
  returned: always
  sample:
    before: {}
    after: {name: dynamic-peers, ip_range: ['192.0.2.0/24'], peer_asn: '65001'}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    BGPValidationError, build_entry, canonical_prefix, field_argument_spec,
    validate_name, validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDB, ConfigDBError, join_key)

TABLE = 'BGP_PEER_RANGE'
PEER_RANGE_FIELDS = ('ip_range', 'peer_asn', 'src_address')


def peer_range_name(params):
    """Return the validated peer-range name from O(name) or its O(peer_group) alias."""
    name = params.get('name')
    peer_group = params.get('peer_group')
    if name is not None and peer_group is not None and name != peer_group:
        raise BGPValidationError(
            'name "%s" and peer_group "%s" must be equal; the peer range key is the listen peer group' % (
                name, peer_group))
    return validate_name(name if name is not None else peer_group, 'peer range name')


def build_bgp_peer_range_entry(params):
    """Return the BGP_PEER_RANGE key and entry, or ``(key, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    name = peer_range_name(params)
    key = join_key(vrf, name)
    if params['state'] == 'absent':
        return key, None
    entry = {'name': name}
    entry.update(build_entry(PEER_RANGE_FIELDS, params))
    return key, entry


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        name=dict(type='str'),
        peer_group=dict(type='str'),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(PEER_RANGE_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
        required_one_of=(('name', 'peer_group'),),
    )

    try:
        key, entry = build_bgp_peer_range_entry(module.params)
        name = peer_range_name(module.params)
        if entry is not None and entry.get('ip_range'):
            for prefix in entry['ip_range']:
                canonical_prefix(prefix)
    except BGPValidationError as e:
        module.fail_json(msg=str(e))

    db = ConfigDB(module).connect()
    try:
        change = db.ensure_entry(TABLE, key, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**change.result(vrf=module.params['vrf'], name=name))


def main():
    run_module()


if __name__ == '__main__':
    main()
