# IPv4 Multicast Address Family

**IPv4 Multicast** is a BGP address family (AFI 1, SAFI 2) that enables BGP to carry multicast routing information for IPv4 networks. It allows BGP to signal multicast reachability (Multicast RPF - Reverse Path Forwarding) information across autonomous systems, supporting protocols like PIM (Protocol Independent Multicast) and MSDP (Multicast Source Discovery Protocol).

ExaBGP provides **full IPv4 Multicast (SAFI 2) support**, enabling applications to programmatically announce and receive IPv4 multicast routes for inter-domain multicast routing, content delivery networks, IPTV, and financial data distribution.

## Table of Contents

- [What is IPv4 Multicast (SAFI 2)?](#what-is-ipv4-multicast-safi-2)
- [Why Use BGP for Multicast?](#why-use-bgp-for-multicast)
- [ExaBGP IPv4 Multicast Capabilities](#exabgp-ipv4-multicast-capabilities)
- [Key Concepts](#key-concepts)
  - [Multicast vs Unicast](#multicast-vs-unicast)
  - [RPF (Reverse Path Forwarding)](#rpf-reverse-path-forwarding)
  - [MBGP (Multiprotocol BGP)](#mbgp-multiprotocol-bgp)
  - [PIM and BGP Integration](#pim-and-bgp-integration)
- [Configuration Examples](#configuration-examples)
- [API Examples](#api-examples)
- [Use Cases](#use-cases)
- [Common Errors and Solutions](#common-errors-and-solutions)
- [Important Considerations](#important-considerations)
- [See Also](#see-also)
- [References](#references)

---

## What is IPv4 Multicast (SAFI 2)?

**IPv4 Multicast (SAFI 2)** is a BGP Subsequent Address Family Identifier that enables BGP to carry multicast routing information. Unlike unicast routing (SAFI 1) which focuses on destination-based forwarding, multicast routing requires **source-based tree construction** and **Reverse Path Forwarding (RPF) checks**.

### How BGP Multicast Works

```
[Inter-Domain Multicast Architecture]

Multicast Source (192.0.2.10)
         │
         │ Streams: 239.1.1.1
         │
      ┌──▼──┐                               ┌──────┐
      │ AS  │       BGP Multicast           │ AS   │
      │65001│◄─────────────────────────────►│65002 │
      │     │    (SAFI 2 Routes)            │      │
      └─────┘                               └──┬───┘
         │                                     │
         │ PIM Join                            │ PIM Join
         │                                     │
      Receivers                             Receivers
    (239.1.1.1)                           (239.1.1.1)
```

**Process:**
1. **BGP Multicast Route Advertisement**: ASes advertise reachable multicast sources via BGP SAFI 2
2. **RPF Information**: BGP multicast routes provide RPF information for PIM
3. **PIM Tree Building**: PIM uses BGP routes to determine upstream direction toward source
4. **Traffic Flow**: Multicast traffic flows from source to receivers via PIM-constructed tree
5. **Inter-AS Coordination**: BGP coordinates multicast routing across AS boundaries

**Key Difference from Unicast**:
- **Unicast (SAFI 1)**: "How to reach destination 10.0.0.0/8?"
- **Multicast (SAFI 2)**: "Which path leads back to source 192.0.2.10?" (for RPF check)

---

## Why Use BGP for Multicast?

### Problems BGP Multicast Solves

**Without BGP Multicast**:
- PIM cannot determine correct RPF path across AS boundaries
- Multicast routing limited to single AS
- Manual static mroute configuration required
- No inter-domain multicast service coordination

**With BGP Multicast (SAFI 2)**:
- ✅ Automated inter-AS multicast routing
- ✅ RPF information distribution via BGP
- ✅ Policy-based multicast routing (BGP attributes)
- ✅ Scalable multicast across multiple ASes
- ✅ Separate unicast and multicast topologies (if needed)

### Common Use Cases

1. **IPTV and Video Delivery**: Inter-AS video multicast distribution
2. **Financial Data Distribution**: Market data feeds across multiple sites
3. **Content Delivery Networks (CDN)**: Multicast content distribution
4. **Service Provider Multicast**: Carrier-grade multicast services
5. **Data Center Replication**: Multicast-based data replication across DCs

---

## ExaBGP IPv4 Multicast Capabilities

ExaBGP provides **full IPv4 Multicast (AFI 1, SAFI 2) support**:

### Supported Features

✅ **IPv4 Multicast Routes (SAFI 2)**:
- Announce IPv4 prefixes with multicast SAFI
- Receive multicast routes from BGP peers
- Next-hop handling for multicast RPF

✅ **Standard BGP Attributes**:
- AS-PATH, MED, LOCAL_PREF, COMMUNITIES
- All standard BGP attributes apply to multicast routes
- Policy-based multicast route control

✅ **Multicast-Specific Handling**:
- Separate from unicast routing table
- Independent next-hop for multicast vs unicast
- RPF-aware route signaling

✅ **Integration with PIM**:
- Provides RPF information for PIM
- Coordinates inter-AS multicast tree building
- Supports both ASM (Any-Source Multicast) and SSM (Source-Specific Multicast)

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/inet.py` (IPv4 NLRI handling)
- `src/exabgp/protocol/family.py` (SAFI.multicast definition)

### RFC Support

- **RFC 4760**: Multiprotocol Extensions for BGP-4 - Fully Implemented
  - SAFI 2 (Multicast) support
  - MP_REACH_NLRI and MP_UNREACH_NLRI for multicast routes

- **RFC 2858**: Multiprotocol Extensions for BGP-4 (predecessor to RFC 4760) - Fully Implemented

---

## Key Concepts

### Multicast vs Unicast

| Feature | Unicast (SAFI 1) | Multicast (SAFI 2) |
|---------|------------------|-------------------|
| Purpose | Destination-based forwarding | Source-based tree building |
| Routing Question | "How to reach destination X?" | "Which path leads to source S?" |
| Forwarding | Longest prefix match | RPF check + multicast tree |
| Next-Hop Usage | Forward toward destination | RPF toward source |
| Traffic Pattern | One sender → one receiver | One sender → many receivers |
| Protocols | Standard IP routing | PIM, IGMP, MSDP |

### RPF (Reverse Path Forwarding)

**RPF Check** is the fundamental mechanism preventing multicast loops.

**How RPF Works**:
1. Router receives multicast packet from source S on interface I
2. Router checks: "If I were to send a packet to S, would it go out interface I?"
3. If YES: RPF check passes → forward multicast packet
4. If NO: RPF check fails → drop multicast packet (potential loop)

**BGP Multicast's Role in RPF**:
```
Without BGP Multicast:
  - Router uses unicast routing table for RPF check
  - Problem: Unicast and multicast topologies may differ

With BGP Multicast (SAFI 2):
  - Router uses multicast routing table for RPF check
  - Separate multicast topology possible
  - Inter-AS RPF coordination via BGP
```

**Example**:
```
Source: 192.0.2.10 (in AS 65001)
Receiver: 10.1.1.50 (in AS 65002)

BGP Multicast Route Advertisement (AS 65001 → AS 65002):
  Prefix: 192.0.2.0/24
  SAFI: 2 (Multicast)
  Next-Hop: 203.0.113.1 (border router)

AS 65002 uses this route for RPF:
  - Multicast packet from 192.0.2.10 arrives at 203.0.113.1
  - RPF check: "Route to 192.0.2.0/24 points to 203.0.113.1"
  - RPF PASS → forward packet to receivers
```

### MBGP (Multiprotocol BGP)

**MBGP** refers to BGP's ability to carry multiple address families simultaneously (RFC 4760).

**Key Benefit**: Independent unicast and multicast topologies.

**Example Scenario**:
```
Unicast Routing (SAFI 1):
  AS 65001 → AS 65002 → AS 65003
  (shortest AS-PATH)

Multicast Routing (SAFI 2):
  AS 65001 → AS 65004 → AS 65003
  (lower latency path for multicast traffic)
```

**ExaBGP Configuration**:
```ini
neighbor 192.0.2.1 {
    family {
        ipv4 unicast;     # SAFI 1
        ipv4 multicast;   # SAFI 2
    }
}
```

### PIM and BGP Integration

**PIM (Protocol Independent Multicast)** is the multicast routing protocol. BGP provides RPF information to PIM.

**Integration Flow**:
```
1. BGP advertises multicast routes (SAFI 2)
2. Router installs routes in multicast RIB (mRIB)
3. PIM uses mRIB for RPF checks
4. PIM builds multicast distribution tree
5. Multicast traffic flows along PIM tree
```

**PIM Modes**:
- **ASM (Any-Source Multicast)**: PIM-SM, uses RP (Rendezvous Point)
- **SSM (Source-Specific Multicast)**: PIM-SSM, no RP required

Both modes use BGP multicast routes for inter-AS RPF.

---

## Configuration Examples

### Basic IPv4 Multicast Configuration

```ini
# /etc/exabgp/multicast.conf

neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;

    # Enable IPv4 Multicast address family
    family {
        ipv4 multicast;   # SAFI 2
    }

    # API process for dynamic multicast route announcements
    api {
        processes [ multicast-controller ];
    }
}

process multicast-controller {
    run python3 /etc/exabgp/multicast-announce.py;
    encoder text;
}
```

### Dual Unicast and Multicast Configuration

```ini
# /etc/exabgp/dual-topology.conf

neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;

    # Enable both unicast and multicast
    family {
        ipv4 unicast;     # SAFI 1 (unicast routing)
        ipv4 multicast;   # SAFI 2 (multicast RPF)
    }

    api {
        processes [ route-controller ];
    }
}

process route-controller {
    run python3 /etc/exabgp/announce-routes.py;
    encoder text;
}
```

---

## API Examples

### Announce IPv4 Multicast Route (Text API)

A multicast route is announced with the family keywords `ipv4 multicast` in place of `route`. The command `announce route 192.0.2.0/24 ...` announces an IPv4 unicast (SAFI 1) route: ExaBGP only gives a `route` the multicast SAFI when its prefix is itself a multicast address (224.0.0.0/4), which is never the case for a network of sources.

**Basic multicast route announcement:**

```python
#!/usr/bin/env python3
# /etc/exabgp/multicast-announce.py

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

def announce_multicast_route(prefix, nexthop="self", med=None, local_pref=None):
    """Announce IPv4 multicast route for RPF"""
    cmd = f"announce ipv4 multicast {prefix} next-hop {nexthop}"

    if med:
        cmd += f" med {med}"
    if local_pref:
        cmd += f" local-preference {local_pref}"

    return send(cmd)

def withdraw_multicast_route(prefix, nexthop="self"):
    """Withdraw IPv4 multicast route"""
    return send(f"withdraw ipv4 multicast {prefix} next-hop {nexthop}")

# Announce multicast route for source network
announce_multicast_route(
    prefix="192.0.2.0/24",   # Network containing multicast sources
    nexthop="self",
    local_pref=200           # Prefer this path for multicast RPF
)

# Keep process running until ExaBGP closes the pipe
for line in sys.stdin:
    pass
```

The script reads ExaBGP's answer after each command, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

### Text API Format Examples

**Announce multicast route:**
```python
# Basic announcement
print("announce ipv4 multicast 192.0.2.0/24 next-hop self")
sys.stdout.flush()

# With BGP attributes for policy
print("announce ipv4 multicast 192.0.2.0/24 "
      "next-hop self "
      "local-preference 200 "
      "med 10 "
      "community [ 65001:100 ]")
sys.stdout.flush()
```

**Withdraw multicast route:**
```python
print("withdraw ipv4 multicast 192.0.2.0/24 next-hop self")
sys.stdout.flush()
```

### Conditional Announcement Based on Health Check

The health checker shipped with ExaBGP ([Healthcheck](Healthcheck-Module)) writes `announce route ...` commands, so it announces IPv4 unicast routes and cannot announce a multicast one. A small program does the same job for the multicast family:

```python
#!/usr/bin/env python3
import subprocess
import sys
import time

PREFIX = "192.0.2.0/24"   # network of the multicast sources
SOURCE = "192.0.2.10"     # source to check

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

def source_alive():
    return subprocess.run(["ping", "-c", "1", "-W", "1", SOURCE],
                          stdout=subprocess.DEVNULL).returncode == 0

announced = False
while True:
    alive = source_alive()
    if alive and not announced:
        announced = send(f"announce ipv4 multicast {PREFIX} next-hop self local-preference 200")
    elif not alive and announced:
        announced = not send(f"withdraw ipv4 multicast {PREFIX} next-hop self")
    time.sleep(5)
```

The program announces `192.0.2.0/24` while the multicast source answers to ping and withdraws it when the source stops answering.

### JSON API Format

**Received multicast route (JSON format from ExaBGP):**

```json
{
  "exabgp": "6.0.0",
  "time": 1790846517.1974556,
  "host": "router",
  "pid": 3170828,
  "ppid": 1,
  "counter": 1,
  "type": "update",
  "neighbor": {
    "address": {"local": "192.0.2.2", "peer": "192.0.2.1"},
    "asn": {"local": 65001, "peer": 65001},
    "router-id": "192.0.2.2",
    "direction": "in",
    "message": {
      "update": {
        "attribute": {
          "origin": "igp",
          "as-path": {"0": {"element": "as-sequence", "value": [65000]}},
          "med": 10,
          "local-preference": 200,
          "community": [[65001, 100]]
        },
        "announce": {
          "ipv4 multicast": {
            "203.0.113.1": [
              {"nlri": "192.0.2.0/24"}
            ]
          }
        }
      }
    }
  }
}
```

The attributes are under `attribute` and apply to every route of the UPDATE; `announce` is keyed by family, then by next-hop, and each route is a `{"nlri": ...}` object.

---

## Use Cases

### 1. IPTV Service Provider Network

**Scenario**: ISP delivering IPTV to customers across multiple ASes or regions.

**How IPv4 Multicast Helps**:
- Video streams sent once, replicated at routers
- BGP multicast routes coordinate inter-AS IPTV delivery
- PIM uses BGP routes for RPF checks
- Efficient bandwidth usage (no per-subscriber streams)

**ExaBGP Role**:
- Announce source networks containing IPTV encoders
- Policy-based multicast routing (prefer low-latency paths)
- Health-check-based announcements (withdraw if encoder fails)
- Integration with video head-end systems

**Example**:
```python
# Announce IPTV source network
print("announce ipv4 multicast 203.0.113.0/24 "  # Encoder network
      "next-hop self "
      "local-preference 200 "
      "community [ 65001:100 ]")  # 100 = IPTV
```

### 2. Financial Market Data Distribution

**Scenario**: Stock exchanges distributing market data to brokers and traders.

**How IPv4 Multicast Helps**:
- Real-time market data (quotes, trades) multicast to all subscribers
- Low-latency distribution (multicast avoids per-client TCP overhead)
- BGP multicast for inter-site distribution
- Efficient bandwidth usage

**ExaBGP Role**:
- Announce exchange data center networks
- Failover between primary/backup exchanges
- Traffic engineering for lowest latency
- Integration with market data platforms

**Example**:
```python
# Primary exchange
print("announce ipv4 multicast 10.1.0.0/16 "
      "next-hop self "
      "local-preference 300 "  # Primary
      "community [ 65001:300 ]")  # 300 = exchange primary

# Backup exchange (lower preference)
print("announce ipv4 multicast 10.2.0.0/16 "
      "next-hop self "
      "local-preference 100 "  # Backup
      "community [ 65001:301 ]")  # 301 = exchange backup
```

### 3. Content Delivery Network (CDN)

**Scenario**: CDN distributing live events (sports, concerts) via multicast.

**How IPv4 Multicast Helps**:
- Efficient live event distribution to edge caches
- Multicast from origin to all CDN nodes
- BGP multicast for inter-PoP coordination
- Reduced origin bandwidth

**ExaBGP Role**:
- Announce origin server networks
- Dynamic route updates during live events
- Failover between origin sites
- Policy-based path selection

### 4. Data Center Multicast Replication

**Scenario**: Database replication or distributed cache updates via multicast.

**How IPv4 Multicast Helps**:
- Efficient data replication (one send, many receivers)
- BGP multicast for inter-DC coordination
- Lower latency than TCP-based replication
- Reduced network bandwidth

**ExaBGP Role**:
- Announce data center source networks
- Health-based route management
- Integration with orchestration systems
- Policy-based multicast tree optimization

### 5. Service Provider Multicast VPN

**Scenario**: Enterprise requiring multicast connectivity across service provider WAN.

**How IPv4 Multicast Helps**:
- Multicast across VPN (multicast VPN/MVPN)
- BGP MCAST-VPN routes (SAFI 5, RFC 6514)
- Customer multicast isolation
- Inter-AS MVPN support

**ExaBGP Role**:
- Announce customer multicast routes
- Integration with MVPN infrastructure
- Policy-based VPN route distribution

---

## Common Errors and Solutions

### Error: "IPv4 Multicast family not enabled"

**Cause**: BGP session doesn't have `ipv4 multicast` family configured.

**Solution**: Enable multicast address family on both peers.

**ExaBGP**:
```ini
neighbor 192.0.2.1 {
    family {
        ipv4 multicast;  # Enable SAFI 2
    }
}
```

**Cisco IOS-XR**:
```
router bgp 65000
 neighbor 192.0.2.2
  address-family ipv4 multicast  ← Enable multicast
  !
 !
!
```

**Juniper Junos**:
```
protocols {
    bgp {
        group exabgp {
            family inet {
                multicast;  ← Enable multicast
            }
        }
    }
}
```

### Error: "Multicast routes announced but RPF checks failing"

**Cause**: PIM router not using multicast RIB (mRIB) for RPF checks.

**Solution**: Ensure PIM is configured to use multicast BGP routes for RPF.

**Cisco IOS-XR**:
```
router pim
 address-family ipv4
  rpf topology route-policy mcast-rpf  ← Use multicast RIB
 !
!
```

**Juniper Junos**:
```
protocols {
    pim {
        rib-group inet multicast-rib;  ← Use multicast RIB
    }
}
```

### Error: "Multicast and unicast next-hops differ, RPF confused"

**Cause**: Separate multicast topology with different next-hops than unicast.

**Solution**: This is expected with separate unicast/multicast topologies. Ensure PIM uses multicast RIB for RPF.

**Verify**:
```bash
# Cisco IOS-XR
show mrib route 192.0.2.10  # Check multicast RIB

# Juniper Junos
show multicast rpf 192.0.2.10  # Check RPF information
```

### Error: "Routes announced but multicast traffic not forwarding"

**Cause**: ExaBGP does NOT forward multicast traffic. It only provides BGP signaling.

**Solution**: ExaBGP provides RPF information via BGP. The router must:
- Run PIM (Protocol Independent Multicast)
- Have IGMP enabled on receiver interfaces
- Use BGP multicast routes in mRIB for RPF
- Have multicast forwarding enabled in kernel

**Remember**: ExaBGP announces routes for RPF but does NOT:
- Forward multicast packets
- Run PIM
- Handle IGMP
- Install multicast forwarding entries (mfib)

### Error: "Multicast route not imported"

**Cause**: BGP policy filtering multicast routes.

**Solution**: Check import policies and BGP attributes.

**Cisco IOS-XR**:
```
router bgp 65000
 neighbor 192.0.2.2
  address-family ipv4 multicast
   route-policy mcast-import in  ← Check this policy
  !
 !
!
```

---

## Important Considerations

### ExaBGP Does Not Manipulate RIB/FIB

⚠️ **CRITICAL**: ExaBGP is a BGP protocol engine. It **does NOT**:
- Forward multicast packets
- Run PIM (Protocol Independent Multicast)
- Handle IGMP (Internet Group Management Protocol)
- Install multicast forwarding entries (mfib)
- Perform RPF checks

**What ExaBGP DOES**:
- ✅ Send/receive IPv4 multicast routes via BGP (SAFI 2)
- ✅ Provide RPF information for PIM
- ✅ Coordinate inter-AS multicast routing via BGP signaling
- ✅ Support policy-based multicast route control

**External Infrastructure Required**:
- **Multicast-capable routers**: Cisco, Juniper, Arista with PIM support
- **PIM configuration**: PIM-SM or PIM-SSM must be configured
- **IGMP**: Receivers must send IGMP joins
- **Multicast forwarding**: Kernel multicast forwarding must be enabled

**Typical Architecture**:
```
[Your Application]
       │
       ├─→ [ExaBGP] ─── BGP Multicast ───→ [Routers]
       │      (RPF Signaling)                  │
       │                                       ├─ PIM (tree building)
       │                                       ├─ IGMP (receiver joins)
       │                                       └─ Multicast Forwarding
       │
   [Multicast Sources] ──────────────→ [Routers] ──→ [Receivers]
      (Traffic Flow)                 (PIM Tree)
```

### Multicast vs Unicast Topology

**Same Topology** (Common):
- Multicast uses same paths as unicast
- Simpler configuration
- Single BGP session carries both SAFI 1 and SAFI 2

**Separate Topology** (Advanced):
- Multicast uses different paths than unicast
- Optimize for multicast traffic characteristics (bandwidth, latency)
- Requires careful RPF configuration

**ExaBGP Configuration**:
```ini
# Same topology
family {
    ipv4 unicast;
    ipv4 multicast;
}

# Separate topology (different neighbors or attributes)
neighbor 192.0.2.1 {  # Unicast peer
    family { ipv4 unicast; }
}
neighbor 203.0.113.1 {  # Multicast peer (different path)
    family { ipv4 multicast; }
}
```

### RPF and Loop Prevention

**RPF is mandatory** for multicast to prevent loops.

**Why RPF is critical**:
- Multicast doesn't use TTL-based loop prevention (like unicast)
- Without RPF, multicast packets would loop indefinitely
- BGP multicast routes provide RPF information

**Best Practice**:
- Ensure consistent RPF paths
- Monitor RPF failures
- Use uRPF (Unicast Reverse Path Forwarding) for security

### Performance Considerations

- **Route Scale**: ExaBGP handles thousands of multicast routes
- **BGP Convergence**: Typically 1-5 seconds for route updates
- **RPF Impact**: RPF check adds minimal latency (microseconds)
- **Multicast Forwarding**: Line-rate forwarding (hardware-dependent)

**Best Practices**:
- Aggregate multicast source networks where possible
- Use route policies to control multicast route distribution
- Monitor PIM neighbor adjacencies
- Use SSM (Source-Specific Multicast) for better scalability

### Security Considerations

- **BGP Authentication**: Use MD5 or TCP-AO for BGP sessions
- **Multicast Access Control**: Filter multicast sources and groups
- **RPF Strict Mode**: Drop packets failing RPF check
- **Rate Limiting**: Limit multicast traffic to prevent abuse

---

## See Also

### ExaBGP Documentation

- [IPv6 Multicast](IPv6-Multicast) - IPv6 multicast address family
- [Text API Reference](Text-API-Reference#multicast) - API commands for multicast
- [JSON API Reference](JSON-API-Reference) - JSON message format
- [Configuration Syntax](Configuration-Syntax#address-families) - Family configuration

### Related Address Families

- [IPv4 Unicast](IPv4-Unicast) - IPv4 unicast routing
- [L3VPN](L3VPN-Overview) - Layer 3 VPN (VPNv4/VPNv6)

### Use Cases

- [Content Delivery](Use-Cases-Content-Delivery) - CDN multicast use cases
- [Financial Services](Use-Cases-Financial-Services) - Market data distribution

### Operations

- [Debugging](Debugging) - Troubleshooting multicast issues
- [Monitoring](Monitoring) - Monitoring multicast routes

### Getting Started

- [First BGP Session](First-BGP-Session) - Basic BGP setup
- [Quick Start](Quick-Start) - 5-minute tutorial

---

## References

### RFCs and Standards

- **RFC 4760**: Multiprotocol Extensions for BGP-4
  - SAFI 2 (Multicast) definition
  - MP_REACH_NLRI and MP_UNREACH_NLRI
  - [https://datatracker.ietf.org/doc/html/rfc4760](https://datatracker.ietf.org/doc/html/rfc4760)

- **RFC 2858**: Multiprotocol Extensions for BGP-4
  - Original multiprotocol BGP specification
  - Predecessor to RFC 4760
  - [https://datatracker.ietf.org/doc/html/rfc2858](https://datatracker.ietf.org/doc/html/rfc2858)

- **RFC 4271**: A Border Gateway Protocol 4 (BGP-4)
  - Core BGP protocol
  - [https://datatracker.ietf.org/doc/html/rfc4271](https://datatracker.ietf.org/doc/html/rfc4271)

- **RFC 7761**: Protocol Independent Multicast - Sparse Mode (PIM-SM)
  - PIM protocol using BGP for RPF
  - [https://datatracker.ietf.org/doc/html/rfc7761](https://datatracker.ietf.org/doc/html/rfc7761)

- **RFC 4607**: Source-Specific Multicast for IP
  - SSM model using BGP for RPF
  - [https://datatracker.ietf.org/doc/html/rfc4607](https://datatracker.ietf.org/doc/html/rfc4607)

### ExaBGP Resources

- **ExaBGP GitHub**: [https://github.com/Exa-Networks/exabgp](https://github.com/Exa-Networks/exabgp)
- **RFC Implementation**: [RFC-Information.md](RFC-Information)
- **Source Code**: `src/exabgp/protocol/family.py` (SAFI.multicast definition)

### Vendor Documentation

- **Cisco Multicast Configuration**: PIM and BGP multicast integration
- **Juniper Multicast Routing**: Junos multicast and MBGP configuration
- **Arista Multicast**: EOS multicast routing

### Books and Articles

- **IP Multicast, Volume I** (Josh Loveless, Ray Blair) - Comprehensive multicast guide
- **Developing IP Multicast Networks** (Beau Williamson) - Multicast design patterns

---

