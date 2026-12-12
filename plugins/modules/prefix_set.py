#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

DOCUMENTATION = r'''
---
module: prefix_set
short_description: Configure a SONiC routing policy prefix set
version_added: "0.6.0"
description:
  - Manages a C(PREFIX_SET) and its complete list of C(PREFIX) entries.
  - Prefix entries omitted from the desired list are removed. A set's address family cannot be changed in place.
extends_documentation_fragment:
  - community.sonic.attributes
attributes:
  check_mode:
    support: full
  diff_mode:
    support: full
options:
  name:
    description: Prefix set name.
    type: str
    required: true
  mode:
    description: Address family of every prefix. Required with O(state=present).
    type: str
    choices: [IPv4, IPv6]
  prefixes:
    description: Desired list of ordered prefix entries.
    type: list
    elements: dict
    default: []
    suboptions:
      sequence:
        description: Order of the entry, from 1 to 4294967295. Each sequence must be unique within the set.
        type: int
        required: true
      prefix:
        description: IPv4 or IPv6 network in CIDR notation.
        type: str
        required: true
      masklength_range:
        description: Match the exact prefix length or an inclusive range in V(minimum..maximum) notation.
        type: str
        default: exact
      action:
        description: Action when this prefix entry matches.
        type: str
        choices: [permit, deny]
        default: permit
  state:
    description: Whether the prefix set and its entries should exist.
    type: str
    choices: [present, absent]
    default: present
notes:
  - The switch must run C(frrcfgd) in unified routing mode.
  - Remove references from route-map statements before deleting a prefix set.
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Allow only an exact IPv4 loopback
  community.sonic.prefix_set:
    name: LOCAL-LOOPBACKS
    mode: IPv4
    prefixes:
      - sequence: 10
        prefix: 192.0.2.11/32
'''

RETURN = r'''
diff:
  description: Prefix set and prefix entries before and after the operation.
  type: dict
  returned: always
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.config_db import ConfigDB, ConfigDBError, build_result
from ansible_collections.community.sonic.plugins.module_utils.routing_policy import policy_name, prefix_set_entries

PARENT = 'PREFIX_SET'
TABLE = 'PREFIX'


def run_module():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            mode=dict(type='str', choices=['IPv4', 'IPv6']),
            prefixes=dict(type='list', elements='dict', default=[], options=dict(
                sequence=dict(type='int', required=True),
                prefix=dict(type='str', required=True),
                masklength_range=dict(type='str', default='exact'),
                action=dict(type='str', choices=['permit', 'deny'], default='permit'),
            )),
            state=dict(type='str', choices=['present', 'absent'], default='present'),
        ),
        required_if=[('state', 'present', ['mode'])],
        supports_check_mode=True,
    )
    try:
        name = policy_name(module.params['name'])
        present = module.params['state'] == 'present'
        mode = module.params['mode']
        desired = prefix_set_entries(name, mode, module.params['prefixes']) if present else {}
        db = ConfigDB(module).connect()
        current = {key: value for key, value in db.get_table(TABLE).items() if key.startswith(name + '|')}
        parent = db.get_entry(PARENT, name)
        if present and parent.get('mode', mode) != mode:
            raise ConfigDBError('remove the prefix set before changing its mode')
        changed = False
        if present:
            parent_change = db.ensure_entry(PARENT, name, {'mode': mode})
            changed = parent_change.changed
        for key in sorted(current.keys() - desired.keys()):
            changed |= db.ensure_absent(TABLE, key).changed
        for key in sorted(desired, key=lambda row: int(row.split('|')[1])):
            changed |= db.ensure_entry(TABLE, key, desired[key]).changed
        if not present:
            parent_change = db.ensure_absent(PARENT, name)
            changed |= parent_change.changed
    except ConfigDBError as exc:
        module.fail_json(msg=str(exc))

    before = {PARENT: {name: parent_change.before} if parent_change.before else {}, TABLE: current}
    after = {PARENT: {name: parent_change.after} if present else {}, TABLE: desired}
    module.exit_json(**build_result(changed, before, after))


def main():
    run_module()


if __name__ == '__main__':
    main()
