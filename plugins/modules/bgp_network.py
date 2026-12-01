#!/usr/bin/python
#
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type


DOCUMENTATION = r'''
---
module: bgp_network
short_description: Originate a network from a SONiC BGP address family
version_added: "0.5.0"
description:
  - Manage one entry of the C(BGP_GLOBALS_AF_NETWORK) table, keyed by VRF,
    address family and IP prefix, as read by C(frrcfgd) in FRR unified mode.
  - The equivalent of FRR's C(network) statement under an address family.
  - The field names and key layout follow the C(sonic-bgp-global.yang) model in
    U(https://github.com/sonic-net/sonic-buildimage/blob/master/src/sonic-yang-models/yang-models/sonic-bgp-global.yang).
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
    description: Address family and subsequent address family.
    type: str
    choices: [ipv4_unicast, ipv6_unicast, l2vpn_evpn]
    required: true
  prefix:
    description:
      - The network to originate (C(ip_prefix)), in CIDR notation.
      - The prefix is normalised, for example V(10.0.0.1/24) becomes
        V(10.0.0.0/24).
    type: str
    required: true
  policy:
    description: Route map that modifies the attributes of the originated network.
    type: str
  backdoor:
    description: Mark the network as a backdoor route (C(backdoor)).
    type: bool
  state:
    description: Whether the network should be originated or removed.
    type: str
    choices: [present, absent]
    default: present
notes:
  - The switch must run C(frrcfgd), which requires both
    C(frr_mgmt_framework_config=true) and C(docker_routing_config_mode=unified)
    (or V(split-unified)) in C(DEVICE_METADATA|localhost), plus a restart of the
    C(bgp) container. M(community.sonic.device_metadata) sets both fields.
  - The C(BGP_GLOBALS_AF) entry referenced by O(vrf) and O(afi_safi) is managed
    with M(community.sonic.bgp_global_af).
author:
  - Christian Svensson (@bluecmd)
'''

EXAMPLES = r'''
- name: Originate a loopback /32 in IPv4 unicast
  community.sonic.bgp_network:
    vrf: default
    afi_safi: ipv4_unicast
    prefix: 10.0.0.1/32

- name: Originate a summary with a route map
  community.sonic.bgp_network:
    vrf: default
    afi_safi: ipv4_unicast
    prefix: 192.0.2.0/24
    policy: SET-COMMUNITY

- name: Stop originating a prefix
  community.sonic.bgp_network:
    vrf: default
    afi_safi: ipv4_unicast
    prefix: 192.0.2.0/24
    state: absent
'''

RETURN = r'''
vrf:
  description: The VRF of the network entry.
  type: str
  returned: always
  sample: default
afi_safi:
  description: The address family of the network entry.
  type: str
  returned: always
  sample: ipv4_unicast
prefix:
  description: The canonical prefix that was managed.
  type: str
  returned: always
  sample: 10.0.0.1/32
diff:
  description: The C(BGP_GLOBALS_AF_NETWORK) entry before and after the run.
  type: dict
  returned: always
  sample:
    before: {}
    after: {backdoor: 'false'}
'''

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.community.sonic.plugins.module_utils.bgp import (
    AFI_SAFI_CHOICES, BGPValidationError, build_entry, canonical_prefix,
    field_argument_spec, validate_vrf)
from ansible_collections.community.sonic.plugins.module_utils.config_db import (
    ConfigDB, ConfigDBError, join_key)

TABLE = 'BGP_GLOBALS_AF_NETWORK'
NETWORK_FIELDS = ('policy', 'backdoor')


def build_bgp_network_entry(params):
    """Return the BGP_GLOBALS_AF_NETWORK key and entry, or ``(key, None)`` for state=absent."""
    vrf = validate_vrf(params['vrf'])
    afi_safi = params['afi_safi']
    if afi_safi not in AFI_SAFI_CHOICES:
        raise BGPValidationError('afi_safi "%s" is not one of: %s' % (
            afi_safi, ', '.join(AFI_SAFI_CHOICES)))
    prefix = canonical_prefix(params['prefix'])
    key = join_key(vrf, afi_safi, prefix)
    if params['state'] == 'absent':
        return key, None
    return key, build_entry(NETWORK_FIELDS, params)


def run_module():
    module_args = dict(
        vrf=dict(type='str', default='default'),
        afi_safi=dict(type='str', required=True, choices=list(AFI_SAFI_CHOICES)),
        prefix=dict(type='str', required=True),
        state=dict(type='str', default='present', choices=['present', 'absent']),
    )
    module_args.update(field_argument_spec(NETWORK_FIELDS))

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    try:
        key, entry = build_bgp_network_entry(module.params)
    except BGPValidationError as e:
        module.fail_json(msg=str(e))

    db = ConfigDB(module).connect()
    try:
        change = db.ensure_entry(TABLE, key, entry, exclusive=True)
    except ConfigDBError as e:
        module.fail_json(msg=str(e))

    module.exit_json(**change.result(
        vrf=module.params['vrf'], afi_safi=module.params['afi_safi'],
        prefix=canonical_prefix(module.params['prefix'])))


def main():
    run_module()


if __name__ == '__main__':
    main()
