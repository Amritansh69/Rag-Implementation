# Firewall Y Configuration Guide

## NAT Policy

Firewall Y uses ordered NAT rules. Create the source zone, destination zone, translated address, and service match before enabling the policy.

```bash
set nat policy source-zone trust destination-zone untrust
set nat policy source-address 10.0.0.0/24 translated-address 198.51.100.20
set nat policy service any
commit
```

Review translations with `show nat sessions`.

## Security Rule

Security rules are evaluated from top to bottom. Place specific application rules above broad deny rules and log session end events for troubleshooting.

