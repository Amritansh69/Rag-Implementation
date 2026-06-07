# Router X Configuration Guide

## VLAN Setup

To configure VLANs on Router X, enter global configuration mode, create the VLAN ID, name the VLAN, and assign the relevant interface to that VLAN.

```bash
configure terminal
vlan 10
name SALES
interface gigabitEthernet 0/1
switchport mode access
switchport access vlan 10
commit
```

Verify the VLAN assignment with `show vlan brief` and confirm that the interface appears under the expected VLAN ID.

## BGP Setup

Router X supports external BGP neighbors. Configure the local autonomous system, define the neighbor address, and activate the target network.

```bash
router bgp 65001
neighbor 192.0.2.10 remote-as 65002
network 10.10.0.0/16
commit
```

Use `show bgp summary` to confirm that the neighbor session is established.

