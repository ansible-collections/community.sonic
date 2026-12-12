#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

DOCUMENTATION = r'''
---
module: route_map
short_description: Configure a SONiC route-map statement
version_added: "0.6.0"
description:
  - Manages one statement in C(ROUTE_MAP) and its parent in C(ROUTE_MAP_SET).
  - The parent is removed when the last statement is removed.
  - Statements can match a prefix list or an extended community set. Other statements of the same map are managed separately.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  name:
    description: Route-map name.
    type: str
    required: true
  sequence:
    description: Statement number from 1 to 65535.
    type: int
    required: true
  action:
    description: Statement operation. Required with O(state=present).
    type: str
    choices: [permit, deny]
  match_prefix_set:
    description:
      - Prefix set to match. frrcfgd uses the set's mode to select IPv4 or IPv6.
      - Create the set with M(community.sonic.prefix_set) before referencing it.
      - Check mode permits a set that another task would create.
    type: str
  match_ext_community:
    description:
      - Name of an extended community set to match.
      - Create the set with M(community.sonic.extended_community_set) before referencing it.
      - Check mode permits a set that another task would create.
    type: str
  match_evpn_route_type:
    description:
      - Match the EVPN route type.
      - Requires a switch image with frrcfgd support for EVPN route-type matches.
    type: str
    choices: [ead, macip, multicast, es, prefix]
    version_added: "0.6.0"
  match_mac_address:
    description:
      - Name of an exact MAC allowlist to match against an EVPN MAC/IP route.
      - Create it with M(community.sonic.mac_access_list).
      - Requires a switch image with frrcfgd support for MAC matches.
    type: str
    version_added: "0.6.0"
  set_src:
    description:
      - Set the preferred source address for routes installed by zebra.
      - Accepts an IPv4 or IPv6 address without a zone.
      - Requires a switch image with frrcfgd support for the C(set_src) field.
      - To apply the statement to BGP routes in the default VRF, reference its map in C(ZEBRA_IP_PROTOCOL).
    type: str
    version_added: "0.6.0"
  state:
    description: Whether the statement should exist.
    type: str
    choices: [present, absent]
    default: present
notes:
  - The switch must run C(frrcfgd) in unified routing mode.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Permit routes in the loopback prefix set
  community.sonic.route_map:
    name: UNDERLAY-OUT
    sequence: 10
    action: permit
    match_prefix_set: LOCAL-LOOPBACKS

- name: Deny other routes
  community.sonic.route_map:
    name: UNDERLAY-OUT
    sequence: 100
    action: deny
'''

RETURN = r'''
diff:
  description: Route-map and parent CONFIG_DB entries before and after the operation.
  type: dict
  returned: always
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDB, ConfigDBError, build_result
from ansible_collections.community.sonic.plugins.module_utils.routing_policy import EVPN_ROUTE_TYPES, route_map_entry

TABLE = 'ROUTE_MAP'
PARENT = 'ROUTE_MAP_SET'


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            sequence=dict(type='int', required=True),
            action=dict(type='str', choices=['permit', 'deny']),
            match_prefix_set=dict(type='str'),
            match_ext_community=dict(type='str'),
            match_evpn_route_type=dict(type='str', choices=list(EVPN_ROUTE_TYPES)),
            match_mac_address=dict(type='str'),
            set_src=dict(type='str'),
            state=dict(type='str', choices=['present', 'absent'], default='present'),
        ),
        required_if=[('state', 'present', ['action'])],
        supports_check_mode=True,
    )
    params = module.params
    name = params['name']
    try:
        key, entry = route_map_entry(**params)
        db = ConfigDB(module).connect()
        if entry and not module.check_mode:
            for field, table, label in (
                ('match_prefix_set', 'PREFIX_SET', 'prefix set'),
                ('match_ext_community', 'EXTENDED_COMMUNITY_SET', 'extended community set'),
                ('match_mac_address', 'MAC_ACCESS_LIST', 'MAC access list'),
            ):
                if field in entry and not db.has_entry(table, entry[field]):
                    raise ConfigDBError('%s "%s" does not exist' % (label, entry[field]))
        parent_before = db.has_entry(PARENT, name)
        parent_after = parent_before
        if entry is not None and not parent_before:
            db.set_entry(PARENT, name, {})
            parent_after = True
        change = db.ensure_entry(TABLE, key, entry)
        if entry is None and parent_before and not any(
            row != key and row.startswith(name + '|') for row in db.get_keys(TABLE)
        ):
            db.delete_entry(PARENT, name)
            parent_after = False
    except ConfigDBError as exc:
        module.fail_json(msg=str(exc))

    before = {TABLE: {key: change.before} if change.before else {}, PARENT: {name: {}} if parent_before else {}}
    after = {TABLE: {key: change.after} if change.after else {}, PARENT: {name: {}} if parent_after else {}}
    module.exit_json(**build_result(change.changed or parent_before != parent_after, before, after))


def main():
    run_module()


if __name__ == '__main__':
    main()
