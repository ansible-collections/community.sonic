#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

DOCUMENTATION = r'''
---
module: extended_community_set
short_description: Configure a SONiC route-target set
version_added: "0.6.0"
description:
  - Manages a standard C(EXTENDED_COMMUNITY_SET) containing BGP route targets.
  - The set matches a route that carries any of the listed targets.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  name:
    description: Extended community set name.
    type: str
    required: true
  route_targets:
    description:
      - List of route targets in ASN:number notation.
      - Required with O(state=present).
    type: list
    elements: str
  state:
    description: Whether the set should exist.
    type: str
    choices: [present, absent]
    default: present
notes:
  - The switch must run C(frrcfgd) in unified routing mode.
  - Remove references from route-map statements before deleting a set.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Match EVPN routes with a specific route target
  community.sonic.extended_community_set:
    name: EVPN-IMPORT-RT
    route_targets: ['64496:100']
'''

RETURN = r'''
diff:
  description: The C(EXTENDED_COMMUNITY_SET) entry before and after the operation.
  type: dict
  returned: always
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDB, ConfigDBError, build_result
from ansible_collections.community.sonic.plugins.module_utils.routing_policy import policy_name, route_target_set_entry

TABLE = 'EXTENDED_COMMUNITY_SET'


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            route_targets=dict(type='list', elements='str'),
            state=dict(type='str', choices=['present', 'absent'], default='present'),
        ),
        required_if=[('state', 'present', ['route_targets'])],
        supports_check_mode=True,
    )
    try:
        name = policy_name(module.params['name'])
        present = module.params['state'] == 'present'
        entry = route_target_set_entry(module.params['route_targets']) if present else None
        db = ConfigDB(module).connect()
        change = db.ensure_entry(TABLE, name, entry)
    except ConfigDBError as exc:
        module.fail_json(msg=str(exc))

    module.exit_json(**build_result(change.changed, change.before, change.after))


def main():
    run_module()


if __name__ == '__main__':
    main()
