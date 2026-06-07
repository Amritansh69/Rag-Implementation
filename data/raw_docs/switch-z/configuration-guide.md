# Switch Z Configuration Guide

## Interface Configuration

Switch Z interfaces can be configured as access or trunk ports. For an access port, set the port mode and VLAN membership.

```bash
configure terminal
interface ethernet 1/3
description user-access
switchport mode access
switchport access vlan 20
commit
```

Use `show interface ethernet 1/3 switchport` to verify operational mode and VLAN membership.

