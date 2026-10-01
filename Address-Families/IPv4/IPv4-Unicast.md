# IPv4 Unicast

**IPv4 Unicast** is the most fundamental BGP address family, used for advertising IPv4 prefixes for unicast (one-to-one) traffic forwarding. ExaBGP provides full support for IPv4 unicast route announcements, withdrawals, and reception, enabling applications to programmatically control IPv4 routing.

## Table of Contents

- [Overview](#overview)
- [When to Use IPv4 Unicast](#when-to-use-ipv4-unicast)
- [Configuration](#configuration)
- [API Examples](#api-examples)
  - [Announce Routes](#announce-routes)
  - [Withdraw Routes](#withdraw-routes)
  - [Receive Routes](#receive-routes)
- [BGP Attributes](#bgp-attributes)
- [Use Cases](#use-cases)
- [Common Errors and Solutions](#common-errors-and-solutions)
- [Best Practices](#best-practices)
- [Important Considerations](#important-considerations)
- [See Also](#see-also)
- [References](#references)

---

## Overview

**IPv4 Unicast** is the original BGP address family (AFI 1, SAFI 1), used to advertise IPv4 prefixes for standard unicast routing.

**Key Characteristics**:
- **Address Family Identifier (AFI)**: 1 (IPv4)
- **Subsequent Address Family Identifier (SAFI)**: 1 (Unicast)
- **Prefix Format**: IPv4 CIDR notation (e.g., `192.0.2.0/24`)
- **Next-Hop**: IPv4 address indicating where to forward traffic

**What IPv4 Unicast Routes Carry**:
- IPv4 prefix (network + mask length)
- Next-hop IP address
- BGP path attributes (AS-PATH, MED, LOCAL_PREF, COMMUNITY, etc.)

---

## When to Use IPv4 Unicast

Use IPv4 unicast for:

✅ **Internet Routing**: Default-free zone (DFZ) routing, ISP peering
✅ **Enterprise BGP**: Branch office connectivity, data center routing
✅ **Anycast Services**: Announcing same IP from multiple locations (DNS, CDN, load balancers)
✅ **High Availability**: Service IP announcements with health checks
✅ **Traffic Engineering**: Controlling ingress/egress traffic with BGP attributes
✅ **Load Balancing**: Distributing traffic across multiple servers using BGP metrics
✅ **Network Automation**: Programmatic route injection for cloud, containers, VMs

**Not for**:
- ❌ L2 VPN services (use EVPN)
- ❌ L3 VPN services (use VPNv4)
- ❌ Multicast routing (use IPv4 Multicast SAFI)
- ❌ Traffic filtering (use FlowSpec)

---

## Configuration

### Basic IPv4 Unicast Configuration

```ini
# /etc/exabgp/ipv4-unicast.conf

neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;

    # Without a family block, every family ExaBGP knows is negotiated
    family {
        ipv4 unicast;
    }

    # API process for dynamic route announcements
    api {
        processes [ route-injector ];
    }
}

process route-injector {
    run python3 /etc/exabgp/announce-routes.py;
    encoder text;
}
```

### Route Announcement Script

```python
#!/usr/bin/env python3
# /etc/exabgp/announce-routes.py

import sys

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

def announce_route(prefix, nexthop="self", **attributes):
    """Announce IPv4 unicast route"""
    cmd = f"announce route {prefix} next-hop {nexthop}"

    # Add optional attributes
    if 'local_preference' in attributes:
        cmd += f" local-preference {attributes['local_preference']}"
    if 'med' in attributes:
        cmd += f" med {attributes['med']}"
    if 'community' in attributes:
        communities = ' '.join(attributes['community'])
        cmd += f" community [ {communities} ]"
    if 'as_path' in attributes:
        as_path = ' '.join(map(str, attributes['as_path']))
        cmd += f" as-path [ {as_path} ]"

    return send(cmd)

def withdraw_route(prefix, nexthop="self"):
    """Withdraw IPv4 unicast route"""
    return send(f"withdraw route {prefix} next-hop {nexthop}")

# Example: Announce service IP
announce_route(
    "100.64.1.1/32",
    nexthop="self",
    local_preference=200,
    community=["65001:100", "65001:200"]
)

# Keep process running until ExaBGP closes the pipe
for line in sys.stdin:
    pass
```

The script reads ExaBGP's answer after each command, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

---

## API Examples

### Announce Routes

#### Basic Route Announcement

```python
# Simplest form
print("announce route 100.64.1.0/24 next-hop self")
sys.stdout.flush()

# Explicit next-hop
print("announce route 100.64.1.0/24 next-hop 192.0.2.2")
sys.stdout.flush()

# /32 host route (anycast service IP)
print("announce route 100.64.1.1/32 next-hop self")
sys.stdout.flush()
```

#### Route with Attributes

```python
# With LOCAL_PREF and MED
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "local-preference 200 "
      "med 50")
sys.stdout.flush()

# With communities
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "community [ 65001:100 65001:200 ]")
sys.stdout.flush()

# With AS-PATH prepending
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "as-path [ 65001 65001 65001 ]")  # Prepend own AS 3 times
sys.stdout.flush()
```

#### Advanced Attributes

```python
# With large communities
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "large-community [ 65001:100:200 ]")
sys.stdout.flush()

# With extended communities
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "extended-community [ origin:65001:100 ]")
sys.stdout.flush()

# Complete example with all common attributes
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "local-preference 200 "
      "med 50 "
      "community [ 65001:100 ] "
      "as-path [ 65001 ] "
      "origin igp")
sys.stdout.flush()
```

### Withdraw Routes

```python
# Withdraw route (must match announcement exactly)
print("withdraw route 100.64.1.0/24 next-hop self")
sys.stdout.flush()

# Withdraw with explicit next-hop
print("withdraw route 100.64.1.0/24 next-hop 192.0.2.2")
sys.stdout.flush()
```

### Receive Routes

Configure ExaBGP to receive routes from peer:

```ini
neighbor 192.0.2.1 {
    # ... basic config ...

    api {
        processes [ route-receiver ];
        receive {
            parsed;      # Receive routes in structured format
            update;      # Receive UPDATE messages
        }
    }
}

process route-receiver {
    run python3 /etc/exabgp/receive-routes.py;
    encoder json;  # Use JSON for easier parsing
}
```

**Receiver Script:**

```python
#!/usr/bin/env python3
import sys
import json

while True:
    line = sys.stdin.readline()
    if not line:
        break

    try:
        msg = json.loads(line)

        if msg.get('type') != 'update':
            continue

        update = msg.get('neighbor', {}).get('message', {}).get('update', {})
        # The attributes apply to every route of the UPDATE
        attributes = update.get('attribute', {})

        # Process announced routes: family -> next-hop -> list of {"nlri": prefix}
        if 'announce' in update:
            if 'ipv4 unicast' in update['announce']:
                routes = update['announce']['ipv4 unicast']
                for next_hop, nlris in routes.items():
                    for nlri in nlris:
                        med = attributes.get('med', 'N/A')
                        local_pref = attributes.get('local-preference', 'N/A')
                        print(f"[ANNOUNCE] {nlri['nlri']} via {next_hop} "
                              f"(LP: {local_pref}, MED: {med})",
                              file=sys.stderr)

        # Process withdrawn routes: family -> list of {"nlri": prefix}
        if 'withdraw' in update:
            if 'ipv4 unicast' in update['withdraw']:
                for nlri in update['withdraw']['ipv4 unicast']:
                    print(f"[WITHDRAW] {nlri['nlri']}", file=sys.stderr)

    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}", file=sys.stderr)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
```

---

## BGP Attributes

### Mandatory Attributes

**ORIGIN**: Route origin (IGP, EGP, INCOMPLETE)
```python
origin igp         # Learned from IGP (default)
origin egp         # Learned from EGP
origin incomplete  # Learned by other means
```

**AS-PATH**: AS path the route has traversed
```python
as-path [ 65001 65002 65003 ]  # Route passed through these ASes
```

**NEXT-HOP**: IPv4 address to forward traffic to
```python
next-hop self           # Use local router's IP
next-hop 192.0.2.2      # Explicit next-hop
```

### Well-Known Discretionary Attributes

**LOCAL_PREF** (iBGP only): Preference for exit point (higher = better)
```python
local-preference 200  # Prefer this route over LOCAL_PREF 100
```

**ATOMIC_AGGREGATE**: Indicates route aggregation with information loss
```python
atomic-aggregate
```

### Optional Transitive Attributes

**AGGREGATOR**: AS and router ID that performed aggregation
```python
aggregator ( 65001:192.0.2.1 )
```

**COMMUNITY**: 32-bit route tags for policy application
```python
community [ 65001:100 65001:200 ]
```

### Optional Non-Transitive Attributes

**MED (Multi-Exit Discriminator)**: Hint to external AS for entry point (lower = better)
```python
med 50  # Prefer this entry point over MED 100
```

**ORIGINATOR_ID** (iBGP Route Reflection): Original route injector
```python
originator-id 192.0.2.1
```

**CLUSTER_LIST** (iBGP Route Reflection): Route reflector path
```python
cluster-list [ 192.0.2.1 192.0.2.2 ]
```

---

## Use Cases

### 1. Anycast Service Announcement

**Scenario**: Multiple servers announce the same service IP; traffic routed to nearest server.

```ini
process watch-service {
    run exabgp healthcheck --cmd "curl -sf http://localhost/health" --ip 100.64.1.1/32 --withdraw-on-down;
    encoder text;
}

neighbor 192.0.2.1 {
    # ... basic config ...

    api {
        processes [ watch-service ];
    }
}
```

Each server announces `100.64.1.1/32` while its health URL answers, and withdraws it once the URL has failed three checks in a row. The health checker shipped with ExaBGP does this without a script of your own, and the [Healthcheck](Healthcheck-Module) page describes all its options.

### 2. Dynamic Load Balancing with MED

**Scenario**: Steer traffic to the least loaded server using BGP MED. A router prefers the lowest MED and sends all the traffic for the prefix to that one server (unless it does ECMP between equal paths), so the traffic follows whichever server announces the lowest MED.

```python
#!/usr/bin/env python3
import sys
import psutil
import time

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            return False

def get_load_metric():
    """Calculate MED based on CPU load (higher load = higher MED)"""
    cpu_percent = psutil.cpu_percent(interval=1)
    # MED 100-500 based on 0-100% CPU
    return int(100 + (cpu_percent * 4))

def announce_with_load():
    med = get_load_metric()
    if send(f"announce route 100.64.1.100/32 "
            f"next-hop self "
            f"med {med}"):
        print(f"[INFO] Announced with MED {med}", file=sys.stderr)

while True:
    announce_with_load()
    time.sleep(10)  # Update every 10 seconds
```

### 3. Traffic Engineering with Communities

**Scenario**: Control BGP propagation using communities.

```python
# Announce route with NO_EXPORT community (don't advertise to eBGP peers)
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "community [ no-export ]")  # 0xFFFFFF01
sys.stdout.flush()

# Announce route with NO_ADVERTISE (don't advertise to any peer)
print("announce route 100.64.2.0/24 "
      "next-hop self "
      "community [ no-advertise ]")  # 0xFFFFFF02
sys.stdout.flush()

# Announce with custom community for policy (e.g., "announce to customers only")
print("announce route 100.64.3.0/24 "
      "next-hop self "
      "community [ 65001:100 ]")  # Custom policy
sys.stdout.flush()
```

### 4. Prefix Aggregation

**Scenario**: Announce aggregate prefix to reduce routing table size.

```python
# Announce aggregate
print("announce route 100.64.0.0/16 "
      "next-hop self "
      "atomic-aggregate "
      "aggregator ( 65001:192.0.2.2 )")
sys.stdout.flush()

# Suppress more-specific prefixes with NO_ADVERTISE
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "community [ no-advertise ]")
sys.stdout.flush()
```

### 5. AS-PATH Prepending for Traffic Engineering

**Scenario**: Make path less attractive for inbound traffic.

```python
# Normal announcement
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "as-path [ 65001 ]")  # Single AS in path
sys.stdout.flush()

# Prepend AS to make path longer (less attractive)
print("announce route 100.64.2.0/24 "
      "next-hop self "
      "as-path [ 65001 65001 65001 65001 ]")  # Prepend 3 extra times
sys.stdout.flush()
```

---

## Common Errors and Solutions

### Problem: The peer does not use the route because of its next-hop

**Cause**: Next-hop IP address is unreachable from the peer. ExaBGP does not check the next-hop: the peer does, when it decides whether the route is usable.

**Solution**: Use `next-hop self` or ensure the next-hop IP is reachable.

```python
# Incorrect (if 203.0.113.1 is not local)
print("announce route 100.64.1.0/24 next-hop 203.0.113.1")

# Correct
print("announce route 100.64.1.0/24 next-hop self")
```

### Error: "Route not accepted by peer"

**Cause**: Peer has import filters blocking the prefix or AS-PATH.

**Solution**: Verify peer's BGP import policy. Check for:
- Prefix filters (e.g., only accepting RFC1918 or specific ranges)
- AS-PATH filters
- Community-based filtering

### Error: "Route announced but not in peer's RIB"

**Cause**: Route may be rejected due to BGP decision process (better path exists).

**Solution**: Check BGP attributes. Increase LOCAL_PREF (iBGP) or decrease MED (eBGP).

### Error: "Multiple announcements of same prefix"

**Cause**: Announcing same prefix multiple times without withdrawing.

**Solution**: ExaBGP allows updates, but ensure intent is to update, not duplicate.

```python
# First announcement
print("announce route 100.64.1.0/24 next-hop self med 100")
sys.stdout.flush()

# Update (change MED)
print("announce route 100.64.1.0/24 next-hop self med 50")  # Updates existing route
sys.stdout.flush()
```

### Error: "Routes announced but traffic not flowing"

**Cause**: ExaBGP does NOT install routes in FIB.

**Solution**: ExaBGP only announces via BGP. The receiving router must:
- Accept the route (no import filters)
- Install route in RIB/FIB
- Have reachable next-hop

**Remember**: ExaBGP is BGP protocol only, not a router.

---

## Best Practices

### 1. Use Health Checks Before Announcing

Always verify service is healthy before announcing routes:

```python
# BAD: Announce without health check
print("announce route 100.64.1.1/32 next-hop self")

# GOOD: Health check first
if check_service_health():
    print("announce route 100.64.1.1/32 next-hop self")
```

### 2. Implement Dampening for Health Checks

Avoid route flapping due to transient failures:

```ini
process watch-service {
    run exabgp healthcheck --cmd "curl -sf http://localhost/health" --ip 100.64.1.1/32 --withdraw-on-down --rise 3 --fall 2;
    encoder text;
}
```

The health checker announces the address after three consecutive passes and withdraws it after two consecutive failures, as described on the [Healthcheck](Healthcheck-Module) page.

### 3. Flush stdout After Every Command

ExaBGP reads the program's standard output line by line. Always flush:

```python
print("announce route 100.64.1.0/24 next-hop self")
sys.stdout.flush()  # Required!
```

### 4. Use Communities for Policy Control

Tag routes with communities for flexible policy:

```python
# Tag routes by source
print("announce route 100.64.1.0/24 "
      "next-hop self "
      "community [ 65001:100 ]")  # e.g., 100 = datacenter-1

# Tag by purpose
print("announce route 100.64.2.0/24 "
      "next-hop self "
      "community [ 65001:200 ]")  # e.g., 200 = customer-facing
```

### 5. Log All Route Changes

Always log announcements and withdrawals for troubleshooting:

```python
import logging
logging.basicConfig(level=logging.INFO)

def announce_route(prefix):
    print(f"announce route {prefix} next-hop self")
    sys.stdout.flush()
    logging.info(f"Announced: {prefix}")

def withdraw_route(prefix):
    print(f"withdraw route {prefix} next-hop self")
    sys.stdout.flush()
    logging.warning(f"Withdrew: {prefix}")
```

---

## Important Considerations

### ExaBGP Does Not Manipulate RIB/FIB

⚠️ **CRITICAL**: ExaBGP is a BGP protocol engine. It **does NOT**:
- Install routes in the Linux kernel routing table
- Configure network interfaces
- Forward IPv4 traffic
- Act as a router

**What ExaBGP DOES**:
- ✅ Send/receive BGP UPDATE messages with IPv4 unicast routes
- ✅ Provide API for applications to control BGP announcements
- ✅ Handle BGP session management (OPEN, KEEPALIVE, NOTIFICATION)

**To Forward Traffic**:
1. ExaBGP announces route via BGP → Router receives route
2. Router installs route in RIB/FIB (if best path)
3. Router forwards traffic based on its routing table

**Common Mistake**:
```python
# This announces the route via BGP
print("announce route 100.64.1.1/32 next-hop self")

# ExaBGP does NOT:
# - Configure 100.64.1.1 on a local interface
# - Install route in kernel routing table
# - Handle traffic to 100.64.1.1
```

**Correct Usage**:
- Use ExaBGP to announce service IPs that exist on loopback interfaces
- Ensure announced next-hop is reachable
- Service must actually be running locally

### BGP Decision Process

Routes announced by ExaBGP compete with other routes. BGP selects best path based on:

1. **Highest LOCAL_PREF** (iBGP)
2. **Shortest AS-PATH**
3. **Lowest ORIGIN** (IGP < EGP < INCOMPLETE)
4. **Lowest MED** (same AS only)
5. **eBGP over iBGP**
6. **Lowest IGP metric to next-hop**
7. **Lowest router ID**

**Implication**: Even if ExaBGP announces a route, peer may not use it if a better path exists.

### Configure the Family Explicitly

If no `family` block is given, ExaBGP negotiates every family it knows (in 6.0, all of them except RT-Constraint). To negotiate only IPv4 unicast, name it:

```ini
neighbor 192.0.2.1 {
    family {
        ipv4 unicast;
    }
}
```

---

## See Also

### ExaBGP Documentation

- [IPv6 Unicast](IPv6-Unicast) - IPv6 routing
- [Configuration Syntax](Configuration-Syntax) - Configuration reference
- [Text API Reference](Text-API-Reference#ipv4ipv6-unicast) - API commands
- [JSON API Reference](JSON-API-Reference) - JSON message format

### Use Cases

- [Anycast Management](Anycast-Management) - Anycast service IPs
- [Service High Availability](Service-High-Availability) - HA with health checks
- [Load Balancing](Load-Balancing) - BGP-based load distribution
- [Traffic Engineering](Traffic-Engineering) - AS-PATH, MED, communities

### Operations

- [Debugging](Debugging) - Troubleshooting BGP issues
- [Monitoring](Monitoring) - Monitoring BGP sessions and routes

### Getting Started

- [First BGP Session](First-BGP-Session) - Basic BGP setup
- [Quick Start](Quick-Start) - 5-minute tutorial

---

## References

### RFCs

- **RFC 4271**: A Border Gateway Protocol 4 (BGP-4)
  - Core BGP specification
  - IPv4 unicast routing
  - [https://datatracker.ietf.org/doc/html/rfc4271](https://datatracker.ietf.org/doc/html/rfc4271)

- **RFC 1997**: BGP Communities Attribute
  - Standard communities for policy
  - [https://datatracker.ietf.org/doc/html/rfc1997](https://datatracker.ietf.org/doc/html/rfc1997)

- **RFC 8092**: BGP Large Communities Attribute
  - 96-bit communities
  - [https://datatracker.ietf.org/doc/html/rfc8092](https://datatracker.ietf.org/doc/html/rfc8092)

### ExaBGP Resources

- **ExaBGP GitHub**: [https://github.com/Exa-Networks/exabgp](https://github.com/Exa-Networks/exabgp)
- **RFC Implementation**: [RFC-Information.md](RFC-Information)

---

