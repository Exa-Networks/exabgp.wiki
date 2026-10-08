# EVPN (Ethernet VPN) Overview

**EVPN (Ethernet VPN)** is a BGP-based Layer 2 VPN technology that enables data centers and service providers to extend Ethernet networks across IP/MPLS infrastructures. ExaBGP negotiates the EVPN family (RFC 7432) and decodes the EVPN routes it receives, handing them to programs as JSON, for instance to drive a VXLAN data plane from what the fabric announces.

> **Receive only.** ExaBGP 5.0 and 6.0 have no configuration statement and no API command to
> originate an EVPN route: `announce evpn ...` and `announce l2vpn evpn ...` are refused with
> `unknown announce type`. The family can be negotiated and the routes a peer sends are decoded.

## Table of Contents

- [What is EVPN?](#what-is-evpn)
- [Why Use EVPN?](#why-use-evpn)
- [ExaBGP EVPN Capabilities](#exabgp-evpn-capabilities)
- [EVPN Route Types](#evpn-route-types)
  - [Route Type 1: Ethernet Auto-Discovery (AD)](#route-type-1-ethernet-auto-discovery-ad)
  - [Route Type 2: MAC/IP Advertisement](#route-type-2-macip-advertisement)
  - [Route Type 3: Inclusive Multicast Ethernet Tag](#route-type-3-inclusive-multicast-ethernet-tag)
  - [Route Type 4: Ethernet Segment](#route-type-4-ethernet-segment)
  - [Route Type 5: IP Prefix](#route-type-5-ip-prefix)
- [Key Concepts](#key-concepts)
- [Configuration Examples](#configuration-examples)
- [API Examples](#api-examples)
- [Use Cases](#use-cases)
- [EVPN Attributes](#evpn-attributes)
- [Common Errors and Solutions](#common-errors-and-solutions)
- [Important Considerations](#important-considerations)
- [See Also](#see-also)
- [References](#references)

---

## What is EVPN?

**EVPN (Ethernet VPN)** is a standards-based BGP control plane for Layer 2 VPN services defined in **RFC 7432**. EVPN provides:

- **MAC address learning via BGP** instead of data plane flooding
- **Layer 2 and Layer 3 service integration** in a single protocol
- **Multi-homing and redundancy** for Ethernet segments
- **VXLAN control plane** for overlay networks (RFC 8365)
- **Traffic optimization** through optimal forwarding and reduced flooding

Unlike traditional VPLS (Virtual Private LAN Service) which relies on LDP or BGP for pseudowire signaling, EVPN uses MP-BGP to distribute MAC addresses, IP routes, and multicast information, enabling more efficient and scalable Layer 2 VPN deployments.

### How EVPN Works

```
[Data Center Fabric]

    ┌──────────────────────────────────────────────────┐
    │                  BGP Route Reflector              │
    │          (Distributes EVPN routes via MP-BGP)     │
    └──────────────────────────────────────────────────┘
              │                    │                │
              ▼                    ▼                ▼
        ┌─────────┐          ┌─────────┐      ┌─────────┐
        │ VTEP 1  │          │ VTEP 2  │      │ VTEP 3  │
        │ BGP     │          │ BGP     │      │ BGP     │
        └─────────┘          └─────────┘      └─────────┘
              │                    │                │
        [VM/Container]       [VM/Container]   [VM/Container]
         MAC: aa:bb:cc        MAC: dd:ee:ff    MAC: 11:22:33
         IP: 10.0.1.10        IP: 10.0.1.20    IP: 10.0.1.30
```

**Process:**
1. **MAC Learning**: VTEP learns MAC address locally (from VM/container traffic)
2. **BGP Advertisement**: The VTEP's BGP speaker announces EVPN Route Type 2 (MAC/IP)
3. **Route Distribution**: BGP Route Reflector distributes to all VTEPs
4. **Forwarding**: Remote VTEPs install MAC-to-VTEP mappings
5. **Traffic Flow**: Direct VXLAN tunnels without flooding

**Key Difference from Traditional L2VPN:**
- ✅ **Control plane MAC learning** (BGP) vs. data plane flooding
- ✅ **Integrated L2+L3** vs. separate protocols
- ✅ **Active-active multi-homing** vs. active-standby
- ✅ **Optimized BUM traffic** (Broadcast, Unknown unicast, Multicast)

---

## Why Use EVPN?

### Advantages Over Traditional L2VPN

| Feature | EVPN | Traditional VPLS |
|---------|------|------------------|
| MAC Learning | Control plane (BGP) | Data plane (flooding) |
| Scalability | High (10,000+ MACs) | Limited (flooding overhead) |
| Multi-homing | Active-active | Active-standby |
| ARP/ND Suppression | Yes | No |
| Integrated L2+L3 | Yes | Separate protocols |
| Traffic Optimization | Optimal forwarding | Flooding required |

### Common Use Cases

1. **Data Center Fabric**: VXLAN overlay with BGP EVPN control plane
2. **Multi-Tenant Environments**: Isolated Layer 2 domains per tenant
3. **VM/Container Networking**: Dynamic MAC/IP advertisement for workload mobility
4. **DCI (Data Center Interconnect)**: Layer 2 stretch across data centers
5. **Service Provider L2VPN**: Carrier Ethernet services with EVPN

---

## ExaBGP EVPN Capabilities

ExaBGP **receives and decodes** EVPN routes:

✅ **Negotiation**: `family { l2vpn evpn; }` (AFI 25, SAFI 70)

✅ **All 5 EVPN Route Types decoded**:
- Route Type 1: Ethernet Auto-Discovery
- Route Type 2: MAC/IP Advertisement
- Route Type 3: Inclusive Multicast Ethernet Tag
- Route Type 4: Ethernet Segment
- Route Type 5: IP Prefix

A route of another type is passed to the API undecoded, with `"parsed": false` and its octets in `raw`.

✅ **Fields and attributes in the JSON**:
- Ethernet Segment Identifier (ESI)
- Ethernet Tag ID
- MPLS label (or the VXLAN VNI carried in the label field)
- Route Distinguisher (RD)
- Route Target (RT), MAC Mobility, ESI Label and ES-Import extended communities

ExaBGP does not originate EVPN routes, so it takes no part in multi-homing, ARP/ND proxy or BUM handling: those are done by the VTEPs.

**Implementation**: `src/exabgp/bgp/message/update/nlri/evpn/` (ExaBGP source)

### RFC Support

- **RFC 7432**: BGP MPLS-Based Ethernet VPN (route types 1 to 5 decoded)
- **RFC 8365**: VXLAN with EVPN control plane
- **RFC 4360**: Extended Communities for EVPN attributes

---

## EVPN Route Types

EVPN defines 5 route types for different purposes. ExaBGP decodes all of them.

### Route Type 1: Ethernet Auto-Discovery (AD)

**Purpose**: Advertise Ethernet segment membership and enable fast convergence in multi-homed scenarios.

**When to Use**: Multi-homing scenarios where multiple VTEPs connect to the same Ethernet segment.

**Key Fields**:
- **ESI (Ethernet Segment Identifier)**: 10-byte identifier for the Ethernet segment
- **Ethernet Tag ID**: VLAN or service identifier
- **MPLS Label**: Label for the Ethernet segment

**Example Use Case**: Two VTEPs (VTEP-1, VTEP-2) both connect to the same server via LACP. Route Type 1 advertises this multi-homing relationship.

### Route Type 2: MAC/IP Advertisement

**Purpose**: Advertise MAC addresses and optionally IP addresses learned locally.

**When to Use**: Primary route type for data center EVPN deployments. Announce whenever a VM/container comes online or moves.

**Key Fields**:
- **MAC Address**: 6-byte MAC address
- **IP Address**: Optional IPv4/IPv6 address
- **Ethernet Tag ID**: VLAN or service identifier
- **MPLS Label/VNI**: Label or VXLAN Network Identifier
- **ESI**: For multi-homed hosts (optional)

**Example Use Case**: VXLAN VTEP learns VM MAC address `aa:bb:cc:dd:ee:ff` with IP `10.1.1.100` and announces it via BGP. ExaBGP, peering with the fabric, receives the route and hands it to a program (see [Receiving EVPN Routes](#receiving-evpn-routes)).

### Route Type 3: Inclusive Multicast Ethernet Tag

**Purpose**: Advertise VTEP's willingness to receive BUM (Broadcast, Unknown unicast, Multicast) traffic for a given VLAN/VNI.

**When to Use**: Required for all EVPN VTEPs to establish multicast tunnels or ingress replication for BUM traffic.

**Key Fields**:
- **Ethernet Tag ID**: VLAN or service identifier
- **Originating Router IP**: VTEP IP address
- **MPLS Label/VNI**: Label or VXLAN Network Identifier

**Example Use Case**: VTEP announces it can receive BUM traffic for VNI 10000 at IP address 192.0.2.1.

### Route Type 4: Ethernet Segment

**Purpose**: Advertise the IP address of the VTEP for a given Ethernet Segment (used in multi-homing).

**When to Use**: Multi-homing scenarios where multiple VTEPs share the same ESI.

**Key Fields**:
- **ESI (Ethernet Segment Identifier)**: 10-byte identifier
- **Originating Router IP**: VTEP IP address

**Example Use Case**: Two VTEPs in a redundant pair announce they both serve the same Ethernet segment.

### Route Type 5: IP Prefix

**Purpose**: Advertise IP prefixes (subnets) for routing between EVPN instances or to external networks.

**When to Use**: Inter-subnet routing (EVPN IRB - Integrated Routing and Bridging) or advertising external routes into EVPN.

**Key Fields**:
- **IP Prefix**: IPv4 or IPv6 subnet
- **Gateway IP**: Next-hop IP address
- **ESI**: For multi-homed gateways (optional)
- **MPLS Label/VNI**: Label or VXLAN Network Identifier

**Example Use Case**: EVPN gateway advertises subnet 10.1.1.0/24 for inter-VLAN routing.

---

## Key Concepts

### Route Distinguisher (RD)

The **Route Distinguisher** makes each EVPN route unique in the BGP routing table, similar to L3VPN.

**Format**: `ASN:Value` or `IP:Value`
- Example: `65001:100`, `192.0.2.1:100`

**Purpose**: Allows the same MAC address to exist in different VRFs or tenants without conflict.

### Route Target (RT)

The **Route Target** extended community controls route import/export between EVPN instances.

**Format**: `target:ASN:Value`
- Example: `target:65001:100`

**Purpose**: Multi-tenancy and VRF isolation. Only routes with matching RT are imported.

### Ethernet Segment Identifier (ESI)

The **ESI** uniquely identifies an Ethernet segment that is multi-homed to multiple VTEPs.

**Format**: 10-byte value (various types defined in RFC 7432)
- Type 0: Arbitrary 9-byte value
- Type 1: LACP-based (from LACP System ID)
- Type 3: MAC-based
- Type 5: AS-based

**Example**: `00:11:22:33:44:55:66:77:88:99`

**Purpose**: Enables all-active multi-homing, fast convergence, and loop prevention.

### MPLS Label vs. VXLAN VNI

EVPN can use either:
- **MPLS Labels**: In MPLS-based data centers
- **VXLAN VNI**: In VXLAN overlay networks (most common today)

ExaBGP decodes the field as an MPLS label. In the JSON, `label` is a list of `[ value, field ]` pairs: `value` is the 20 bit label and `field` the 24 bits as received. With VXLAN, the VNI is carried in the whole 24 bit field (RFC 8365 section 5.1.3), so read it from `field`.

### Ethernet Tag ID

The **Ethernet Tag ID** identifies a VLAN or broadcast domain within an EVPN instance.

**Common Values**:
- `0`: Default (VLAN-unaware/VLAN-bundle)
- `1-4094`: Specific VLAN ID (VLAN-aware)

---

## Configuration Examples

### Basic EVPN Configuration

```ini
# /etc/exabgp/evpn.conf

neighbor 192.0.2.2 {
    router-id 192.0.2.1;
    local-address 192.0.2.1;
    local-as 65001;
    peer-as 65001;

    # Enable EVPN address family
    family {
        l2vpn evpn;
    }

    # API process receiving the EVPN routes
    api {
        processes [ evpn-receiver ];
        receive {
            parsed;
            update;
        }
    }
}

process evpn-receiver {
    run python3 /etc/exabgp/evpn-receive.py;
    encoder json;
}
```

### EVPN Receiver Script

```python
#!/usr/bin/env python3
# /etc/exabgp/evpn-receive.py

import json
import sys

for line in sys.stdin:
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        continue
    if msg.get('type') != 'update':
        continue
    update = msg['neighbor']['message'].get('update', {})

    # announce: family -> next-hop -> list of routes
    for next_hop, routes in update.get('announce', {}).get('l2vpn evpn', {}).items():
        for route in routes:
            if route.get('name') == 'MAC/IP advertisement':
                vni = route['label'][0][1] if route.get('label') else None
                sys.stderr.write(f"MAC {route['mac']} IP {route.get('ip', '-')} "
                                 f"VNI/label field {vni} via VTEP {next_hop}\n")

    # withdraw: family -> list of routes
    for route in update.get('withdraw', {}).get('l2vpn evpn', []):
        if route.get('name') == 'MAC/IP advertisement':
            sys.stderr.write(f"MAC {route['mac']} withdrawn\n")
```

The program only reads: ExaBGP writes one JSON object per line on its standard input, and it writes nothing back.

---

## API Examples

### Receiving EVPN Routes

A MAC/IP Advertisement (Route Type 2) received from a peer, as the JSON encoder writes it:

```json
{
  "exabgp": "6.0.0",
  "time": 1790847159.7112472,
  "host": "server",
  "pid": 3292834,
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
          "local-preference": 100,
          "extended-community": [{"value": 842127122628708, "string": "target:65001:100"}]
        },
        "announce": {
          "l2vpn evpn": {
            "192.0.2.1": [
              {
                "code": 2,
                "parsed": true,
                "raw": "02250000FDE900000064000000000000000000000000000030AABBCCDDEEFF200A010164027101",
                "name": "MAC/IP advertisement",
                "rd": "65001:100",
                "esi": "-",
                "ethernet-tag": 0,
                "mac": "AA:BB:CC:DD:EE:FF",
                "label": [[10000, 160001]],
                "ip": "10.1.1.100"
              }
            ]
          }
        }
      }
    }
  }
}
```

- the attributes are under `attribute`, and apply to every route of the UPDATE
- `announce` is keyed by family (`l2vpn evpn`), then by next-hop (the VTEP)
- `code` is the route type and `name` its name; `ip` is present only when the route carries one
- a withdrawal is `"withdraw": { "l2vpn evpn": [ { ... } ] }`, a list of routes without next-hop

---

## Use Cases

### 1. VXLAN Data Plane Driven by the Fabric

**Scenario**: Data center fabric with VXLAN overlay, using BGP EVPN for control plane.

**Architecture**:
```
[Spine Switches - BGP Route Reflectors]
          │
    ┌─────┴─────┬──────────┬─────────┐
    ▼           ▼          ▼         ▼
[VTEP 1]    [VTEP 2]   [VTEP 3]  [Server]
                                  ExaBGP + program
                                     │
                              [Linux VXLAN / OVS]
```

**How ExaBGP Helps**:
- Receives the MAC/IP routes (Route Type 2) and inclusive multicast routes (Route Type 3) the VTEPs announce
- Hands them as JSON to a program, which programs the local VXLAN forwarding (FDB entries, flood lists)
- Reports withdrawals when VMs are deleted or move

### 2. Multi-Tenant Data Centers

**Scenario**: Cloud provider with multiple tenants requiring isolated Layer 2 networks.

**How EVPN Helps**:
- Each tenant gets unique Route Distinguisher (RD)
- Route Targets (RT) control route import/export
- Complete isolation between tenants
- Efficient MAC learning without flooding

**ExaBGP Role**:
- Receives the tenants' MAC/IP routes with their RD and RT
- Lets a program sort them per tenant from the RD and the route-target extended communities

### 3. VM/Container Mobility

**Scenario**: VMs or containers migrate between hosts, requiring MAC/IP to follow.

**Traditional Problem**: Layer 2 flooding, ARP storms, slow convergence.

**EVPN Solution**:
- Old VTEP withdraws MAC/IP route
- New VTEP announces MAC/IP route
- MAC Mobility extended community tracks moves

**ExaBGP Role**:
- Reports the withdrawal and the new announcement to the program
- Decodes the MAC Mobility extended community, so the program sees the sequence number, and
  `:sticky` after it when the sticky/static flag (the low-order bit of the flags octet, RFC 7432
  section 7.7) is set

### 4. Monitoring an EVPN Fabric

**Scenario**: Keep a record of which MAC and IP addresses are behind which VTEP.

**ExaBGP Role**:
- Peers with a route reflector as a passive listener
- Every MAC/IP, Ethernet Segment and IP Prefix route is written to the program as JSON

---

## EVPN Attributes

### What a Received Route Carries

In the JSON of an EVPN route:

1. **Route Distinguisher (RD)**: `rd`, makes the route unique in the BGP table
2. **Next-Hop**: the key the route is filed under in `announce`, typically the VTEP IP
3. **Route Target**: in `attribute` / `extended-community`, controls route import/export

### Other Fields and Attributes

- **MPLS Label/VNI**: `label`, a list of `[ value, field ]` pairs
- **ESI (Ethernet Segment Identifier)**: `esi`, `-` when it is zero
- **MAC Mobility**: an extended community tracking MAC moves
- **Communities**: standard BGP communities, in `attribute` / `community`

---

## Common Errors and Solutions

### Error: "No EVPN routes received"

**Cause**: The family was not negotiated: one side does not have EVPN enabled.

**Solution**: Ensure the neighbor has `family { l2vpn evpn; }` configured, and the peer enables the L2VPN EVPN family too.

```ini
neighbor 192.0.2.2 {
    family {
        l2vpn evpn;  # Enable EVPN address family
    }
}
```

### Error: "EVPN routes received but the program sees nothing"

**Cause**: The neighbor does not send the UPDATEs to the process.

**Solution**: Name the process in the neighbor's `api` block with `receive { parsed; update; }`, as in the [configuration above](#basic-evpn-configuration).

### Error: "announce evpn" refused

**Cause**: ExaBGP cannot originate EVPN routes; the command is answered with `error` and `unknown announce type`.

**Solution**: Announce EVPN routes from the VTEPs themselves; use ExaBGP to receive them.

### Error: "Routes received but not forwarding traffic"

**Cause**: ExaBGP does NOT install EVPN routes in the FIB. External software must handle VXLAN/MPLS encapsulation.

**Solution**: Use ExaBGP only for BGP control plane. Pair with:
- Linux kernel VXLAN + bridge
- Open vSwitch (OVS) with VXLAN
- Hardware VTEP
- Custom forwarding software

**Remember**: ExaBGP receives routes via BGP but does NOT create VXLAN tunnels or forward traffic.

---

## Important Considerations

### ExaBGP Does Not Manipulate RIB/FIB

⚠️ **CRITICAL**: ExaBGP is a BGP protocol engine. It **does NOT**:
- Install EVPN routes in the Linux kernel
- Create VXLAN tunnels
- Configure bridge interfaces
- Forward EVPN traffic

**What ExaBGP DOES**:
- ✅ Receive and decode EVPN routes via BGP
- ✅ Hand them to external applications as JSON through the API
- ✅ Handle BGP session management

**External Software Required**:
- **VXLAN Forwarding**: Linux kernel VXLAN, Open vSwitch, hardware VTEP
- **Route Installation**: Your application must parse ExaBGP JSON/text output and configure forwarding plane
- **Traffic Handling**: Separate software handles VXLAN encapsulation/decapsulation

**Typical Architecture**:
```
[Your Application]
       │
       ├─→ [ExaBGP] ─── BGP ───→ [Network]
       │      (Control Plane)
       │
       └─→ [VXLAN/OVS] ────────→ [Traffic Forwarding]
              (Data Plane)
```

### EVPN vs. L3VPN

| Feature | EVPN | L3VPN |
|---------|------|-------|
| Layer | Layer 2 (MAC learning) | Layer 3 (IP routing) |
| Use Case | VXLAN, L2 stretch | MPLS VPN, IP VPN |
| Learning | MAC addresses via BGP | IP prefixes via BGP |
| Multi-homing | Active-active (ESI) | Active-standby |
| Address Family | EVPN (AFI 25, SAFI 70) | IPv4/IPv6 VPN (SAFI 128) |

**When to Use EVPN**: Data center fabrics, VXLAN overlays, VM mobility, Layer 2 services.

**When to Use L3VPN**: MPLS-based IP VPNs, service provider networks, Layer 3 isolation.

### Performance Considerations

- **MAC Scale**: EVPN can support 10,000+ MACs per VNI (hardware-dependent)
- **Route Updates**: ExaBGP handles thousands of updates per second
- **BGP Convergence**: Typically < 1 second for MAC/IP route updates
- **BUM Traffic**: Use ingress replication or multicast tunnels (Route Type 3)

**Best Practices**:
- Use Route Reflectors for large fabrics (avoid full mesh)
- Implement ARP suppression to reduce BUM traffic
- Configure BGP timers for fast convergence (hold-time 9, keepalive 3)
- Monitor BGP session stability

---

## See Also

### ExaBGP Documentation

- [EVPN Configuration](Configuration-Syntax#evpn) - Detailed configuration syntax
- [Text API Reference](Text-API-Reference#evpn) - Text API commands for EVPN
- [JSON API Reference](JSON-API-Reference) - JSON message format
- [L3VPN Overview](L3VPN-Overview) - Layer 3 VPN comparison

### Use Cases

- [Data Center Fabrics](Use-Cases-Data-Center-Fabrics) - VXLAN with EVPN control plane
- [Multi-Tenant Networking](Use-Cases-Multi-Tenant) - Tenant isolation with EVPN

### Operations

- [Debugging](Debugging) - Troubleshooting EVPN issues
- [Monitoring](Monitoring) - Monitoring EVPN routes

### Getting Started

- [First BGP Session](First-BGP-Session) - Basic BGP setup
- [Quick Start](Quick-Start) - 5-minute tutorial

---

## References

### RFCs and Standards

- **RFC 7432**: BGP MPLS-Based Ethernet VPN
  - Full EVPN specification
  - Route types 1-5 definitions
  - ESI, multi-homing, MAC mobility
  - [https://datatracker.ietf.org/doc/html/rfc7432](https://datatracker.ietf.org/doc/html/rfc7432)

- **RFC 8365**: A Network Virtualization Overlay Solution Using Ethernet VPN (EVPN)
  - VXLAN with EVPN control plane
  - Integration with NVO3 architectures
  - [https://datatracker.ietf.org/doc/html/rfc8365](https://datatracker.ietf.org/doc/html/rfc8365)

- **RFC 4360**: BGP Extended Communities Attribute
  - Route Target and extended community format
  - [https://datatracker.ietf.org/doc/html/rfc4360](https://datatracker.ietf.org/doc/html/rfc4360)

- **RFC 4761**: Virtual Private LAN Service (VPLS) Using BGP
  - Predecessor to EVPN for L2VPN
  - [https://datatracker.ietf.org/doc/html/rfc4761](https://datatracker.ietf.org/doc/html/rfc4761)

### ExaBGP Resources

- **ExaBGP GitHub**: [https://github.com/Exa-Networks/exabgp](https://github.com/Exa-Networks/exabgp)
- **RFC Implementation**: [RFC-Information.md](RFC-Information)
- **Source Code**: `src/exabgp/bgp/message/update/nlri/evpn/` (route type implementations)

### External Articles

- **EVPN Introduction**: [https://www.juniper.net/documentation/evpn](https://www.juniper.net/documentation/evpn)
- **VXLAN EVPN**: Data center fabric architectures with VXLAN and EVPN

---

