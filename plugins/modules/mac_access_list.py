#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

DOCUMENTATION = r'''
---
module: mac_access_list
short_description: Configure a SONiC MAC allowlist
version_added: "0.6.0"
description:
  - Manages an exact MAC allowlist in C(MAC_ACCESS_LIST).
  - Use it to match MAC addresses on EVPN MAC/IP routes.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  name:
    description: MAC access list name.
    type: str
    required: true
  mac_addresses:
    description:
      - List of MAC addresses with six colon-separated hexadecimal bytes.
      - Required with O(state=present).
    type: list
    elements: str
  state:
    description: Whether the set should exist.
    type: str
    choices: [present, absent]
    default: present
notes:
  - Requires a switch image with C(MAC_ACCESS_LIST) support in unified-mode C(frrcfgd).
  - Remove references from route-map statements before deleting a set.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Permit specific MAC addresses on EVPN MAC/IP routes
  community.sonic.mac_access_list:
    name: EVPN-EXPORT-MACS
    mac_addresses: ['02:00:00:00:00:01']
'''

RETURN = r'''
diff:
  description: The C(MAC_ACCESS_LIST) entry before and after the operation.
  type: dict
  returned: always
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDB, ConfigDBError, build_result
from ansible_collections.community.sonic.plugins.module_utils.routing_policy import policy_name, mac_access_list_entry

TABLE = 'MAC_ACCESS_LIST'


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            mac_addresses=dict(type='list', elements='str'),
            state=dict(type='str', choices=['present', 'absent'], default='present'),
        ),
        required_if=[('state', 'present', ['mac_addresses'])],
        supports_check_mode=True,
    )
    try:
        name = policy_name(module.params['name'])
        present = module.params['state'] == 'present'
        entry = mac_access_list_entry(module.params['mac_addresses']) if present else None
        db = ConfigDB(module).connect()
        change = db.ensure_entry(TABLE, name, entry)
    except ConfigDBError as exc:
        module.fail_json(msg=str(exc))

    module.exit_json(**build_result(change.changed, change.before, change.after))


def main():
    run_module()


if __name__ == '__main__':
    main()
