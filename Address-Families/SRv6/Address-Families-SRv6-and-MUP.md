# SRv6 and Mobile User Plane (MUP)

Segment Routing over IPv6 (SRv6) and Mobile User Plane (MUP) enable advanced traffic engineering and 5G mobile network integration using IPv6-based segment routing.

## Table of Contents

- [Overview](#overview)
- [SRv6 Basics](#srv6-basics)
- [Mobile User Plane (MUP)](#mobile-user-plane-mup)
- [Use Cases](#use-cases)
- [Configuration](#configuration)
- [API Integration](#api-integration)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

### What is SRv6?

Segment Routing over IPv6 (SRv6) is a source routing paradigm that leverages IPv6 as the underlying data plane. It allows network operators to encode a packet's path as a list of IPv6 addresses (segments) in the IPv6 extension header.

**Key characteristics:**
- Uses IPv6 addresses to represent network segments
- Encodes forwarding instructions in the packet header
- Provides fine-grained traffic engineering without per-flow state in the network core
- Supports service chaining and network programming

### What is MUP?

Mobile User Plane (MUP) extends SRv6 to support 5G mobile networks by providing segment routing for mobile user plane traffic. It enables:

- Integration of 5G User Plane Functions (UPF) with SRv6
- Mobile session anchoring and mobility
- Service function chaining for mobile traffic
- Efficient mobile backhaul and fronthaul

### RFCs and Standards

- **RFC 8986**: SRv6 Network Programming
- **RFC 9514**: Border Gateway Protocol - Link State (BGP-LS) Extensions for Segment Routing over IPv6 (SRv6)
- **RFC 9252**: BGP Overlay Services Based on Segment Routing over IPv6 (SRv6), the SRv6 services of the BGP Prefix-SID
- **RFC 9830**: Advertising Segment Routing Policies in BGP
- **draft-mpmz-bess-mup-safi-05**: the BGP MUP SAFI, the encoding ExaBGP follows for MUP routes
- **draft-ietf-dmm-srv6-mobile-uplane**: SRv6 for Mobile User Plane (work in progress)

### ExaBGP Support

ExaBGP supports SRv6 and MUP through:
- SR Policy routes (SAFI 73, RFC 9830), with SRv6 segment lists and binding SIDs (ExaBGP 6.0)
- The SRv6 services of the BGP Prefix-SID attribute (`bgp-prefix-sid-srv6`) on VPN and MUP routes
- MUP routes (SAFI 85, `ipv4 mup` and `ipv6 mup`): `mup-isd`, `mup-dsd`, `mup-t1st` and `mup-t2st`

**Important**: ExaBGP announces SRv6/MUP routes via BGP but does NOT install them into the kernel routing table or perform packet forwarding. Your external application must handle route installation and traffic steering.

## SRv6 Basics

### Segment Routing Architecture

SRv6 uses three key components:

1. **Segment Identifier (SID)**: An IPv6 address representing a network function or path segment
2. **Segment List**: An ordered list of SIDs encoding the packet's path
3. **Segment Routing Header (SRH)**: An IPv6 extension header carrying the segment list

### SID Types

Common SRv6 SID types:

| SID Type | Description | Example Use |
|----------|-------------|-------------|
| End | Endpoint function | Node segment |
| End.X | Endpoint with cross-connect | Adjacency segment |
| End.DT4/DT6 | Decapsulation and IPv4/IPv6 table lookup | VPN termination |
| End.DX4/DX6 | Decapsulation and IPv4/IPv6 cross-connect | L3VPN PE |
| End.T | Transit behavior with table lookup | VRF routing |
| End.B6.Encaps | Binding SID with encapsulation | SR policy head-end |

### SRv6 vs SR-MPLS

| Feature | SRv6 | SR-MPLS |
|---------|------|---------|
| Data plane | IPv6 | MPLS |
| Segment encoding | IPv6 addresses | MPLS labels |
| Header | SRH (IPv6 extension) | MPLS label stack |
| Address space | 128-bit IPv6 | 20-bit MPLS label |
| Network programming | Rich (End, End.X, End.DT, etc.) | Limited (PHP, UHP) |
| Deployment | IPv6 infrastructure required | MPLS infrastructure required |

## Mobile User Plane (MUP)

### 5G Network Architecture

MUP integrates SRv6 with 5G mobile networks:

```
[UE] <---> [gNB] <---> [5G Core Network]
              |              |
              +---[UPF]------+
                    |
                  [SRv6 Network]
                    |
                [Data Network]
```

**Components:**
- **UE**: User Equipment (mobile device)
- **gNB**: 5G base station
- **UPF**: User Plane Function (packet processing)
- **SRv6 Network**: Transport network using segment routing

### MUP Use Cases

1. **Mobile Session Anchoring**: Anchor mobile sessions at specific UPF nodes
2. **Session Mobility**: Seamlessly move sessions between UPFs
3. **Service Function Chaining**: Insert security, NAT, or firewall functions
4. **Multi-Access Edge Computing (MEC)**: Route traffic to edge compute resources
5. **Network Slicing**: Isolate traffic for different service types (eMBB, URLLC, mMTC)

### MUP SID Types

Mobile User Plane specific SIDs:

- **End.M.GTP4.E**: GTPv1-U encapsulation for IPv4
- **End.M.GTP6.E**: GTPv1-U encapsulation for IPv6
- **End.M.GTP4.D**: GTPv1-U decapsulation for IPv4
- **End.M.GTP6.D**: GTPv1-U decapsulation for IPv6

## Use Cases

### 1. 5G Mobile Backhaul/Fronthaul

Use SRv6 to transport mobile traffic between radio access network and core:

```
[gNB] --SRv6--> [UPF] --SRv6--> [5G Core]
```

**Benefits:**
- No MPLS required
- Simplified network operations
- Fine-grained traffic steering
- Support for network slicing

### 2. Mobile Edge Computing

Route mobile user traffic to edge compute nodes:

```
[UE] --> [gNB] --> [UPF] --SRv6--> [MEC Node] --> [Application]
```

**Benefits:**
- Low latency for edge applications
- Dynamic traffic steering based on user location
- Service chaining for security/optimization

### 3. Network Slicing

Isolate different service types using SRv6:

```
[eMBB Traffic] --SRv6 Path 1--> [High Bandwidth Path]
[URLLC Traffic] --SRv6 Path 2--> [Low Latency Path]
[mMTC Traffic] --SRv6 Path 3--> [IoT Backend]
```

**Benefits:**
- Service-level isolation
- Different QoS per slice
- Flexible resource allocation

### 4. Cross-Domain Traffic Engineering

Steer mobile traffic across multiple network domains:

```
[Mobile Network] --SRv6--> [Transit Network] --SRv6--> [Data Center]
```

**Benefits:**
- End-to-end path control
- Multi-domain visibility
- SLA enforcement

## Configuration

### SR Policy Neighbor (6.0)

```ini
neighbor 2001:db8::1 {
    router-id 10.0.0.1;
    local-address 2001:db8::2;
    local-as 65001;
    peer-as 65002;

    family {
        ipv6 sr-policy;
    }

    announce {
        ipv6 {
            # Color 100 towards 2001:db8::1, through two SRv6 SIDs
            sr-policy distinguisher 0 color 100 endpoint 2001:db8::1 next-hop 2001:db8::2 preference 100 segment-list weight 1 segment type-b srv6 2001:db8:100::1 segment type-b srv6 2001:db8:200::1 community [ no-advertise ];
        }
    }
}
```

The `sr-policy` line also takes `priority`, `enlp`, `binding-sid mpls <label>`, `srv6-binding-sid <ipv6>`, `policy-name` and `candidate-path-name`; `etc/exabgp/conf-sr-policy*.conf` in the source show every form. SR Policy is not available in ExaBGP 5.0.

RFC 9830 section 4.2.1 has a receiver treat an SR Policy update as withdrawn unless it carries the NO_ADVERTISE community or a Route Target in IPv4-address format, and a Tunnel Encapsulation attribute with at least one sub-TLV. ExaBGP refuses such a route in the configuration and on the API, so every `sr-policy` line needs `community [ no-advertise ]`, `extended-community [ target:<ipv4>:<number> ]`, or both, and a `preference`, binding SID or segment list to put in the attribute. Without them the configuration does not load:

```
an SR Policy update with neither the NO_ADVERTISE community nor a Route Target in IPv4-address format (RFC 9830 4.2.1): an sr-policy route needs at least one sub-TLV, and community [ no-advertise ] or extended-community [ target:<ipv4>:<number> ]
```

The next hop of either family may be 4, 16 or 32 octets (RFC 9830 2.1): an `ipv6 sr-policy` route with an IPv4 next hop is sent with a 4 octet one.

RFC 9830 allows several sub-TLVs once in a policy, so a line with a second `preference`, `binding-sid`, `enlp`, `priority`, `policy-name` or `candidate-path-name` is refused, where only `enlp` used to be. A `binding-sid mpls` label from 0 to 15 is refused, as those labels are reserved (RFC 9830 2.4.2), and so is an `endpoint-behavior` whose four lengths add up to more than the 128 bits of an SRv6 SID (RFC 9830 2.4.4.2.4):

```
Preference sub-TLV may appear only once
binding-sid mpls 15 is not a label for a binding SID, it is 16 to 1048575 (0-15 are reserved)
endpoint-behavior lengths 64 32 32 16 total 144 bits, an SRv6 SID structure is at most 128
```

### MUP-Enabled Configuration

```ini
neighbor 2001:db8:5000::1 {
    router-id 10.0.0.1;
    local-address 2001:db8:5000::2;
    local-as 65001;
    peer-as 65001;  # iBGP for 5G network

    family {
        ipv4 mup;
        ipv6 mup;
    }

    announce {
        ipv4 {
            mup mup-isd 10.0.1.0/24 rd 100:100 next-hop 2001:db8:5000::2 extended-community [ target:10:10 ] bgp-prefix-sid-srv6 ( l3-service 2001:db8:1:1:: 0x48 [64,24,16,0,0,0] );
            mup mup-t1st 192.168.0.1/32 rd 100:100 teid 12345 qfi 9 endpoint 10.0.0.1 next-hop 10.0.0.2 extended-community [ target:10:10 ];
        }
    }
}
```

`etc/exabgp/conf-srv6-mup.conf` in the source shows the four MUP route types for both address families.

MUP routes are encoded as draft-mpmz-bess-mup-safi-05 describes. A Type 1 Session Transformed route (`mup-t1st`) is always sent with its Source Address Length octet, 0 when the route has no source; the earlier -02 form without that octet is still accepted on receipt. The draft makes a TEID of 0 malformed, so a `mup-t1st` with `teid 0`, and a `mup-t2st` whose TEID is 0 with a non-zero length, are refused (`teid 0/0` is accepted).

The prefix of a `mup-isd` or `mup-t1st` route must be of the family of the route, and no longer than its address: 32 bits for `ipv4 mup`, 128 for `ipv6 mup` (draft sections 3.1.1 and 3.1.3). Both used to be sent as written, `mup-isd 10.0.1.0/255` included, and are now refused:

```
prefix length 255 is past the 32 bits of an ipv4 address
'2001:db8::' is not an ipv4 address, which the family of the route needs
```

On receipt, a route type or architecture type the draft does not define is ignored and not passed to the API. A malformed MUP route is skipped, or withdrawn when its key could still be read, and the session stays up; a Direct Segment Discovery route of the wrong size is one of those.

### SRv6 Services on VPN Routes

```ini
    static {
        route 10.1.0.0/24 {
            rd 4:100;
            next-hop 2001:db8::1;
            extended-community [ target:4:100 ];
            label 3;
            bgp-prefix-sid-srv6 ( l3-service 2001:db8:1:: );
        }
    }
```

On receipt, a malformed SRv6 Service TLV makes the route a withdrawal (RFC 9252 section 7), a second SRv6 Service TLV of the same kind is ignored, and a SID Structure sub-sub-TLV of the wrong size no longer discards the whole Prefix-SID attribute.

## API Integration

A program announces the same routes with one command per line. In ExaBGP 6.0 each command takes a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```
announce ipv6 sr-policy distinguisher 0 color 100 endpoint 2001:db8::1 next-hop 2001:db8::2 preference 100 segment-list weight 1 segment type-b srv6 2001:db8:100::1 segment type-b srv6 2001:db8:200::1 community [ no-advertise ]
withdraw ipv6 sr-policy distinguisher 0 color 100 endpoint 2001:db8::1 next-hop 2001:db8::2
announce ipv4 mup mup-isd 10.0.1.0/24 rd 100:100 next-hop 2001:db8::1 extended-community [ target:10:10 ] bgp-prefix-sid-srv6 ( l3-service 2001:db8:1:1:: 0x48 [64,24,16,0,0,0] )
withdraw ipv4 mup mup-isd 10.0.1.0/24 rd 100:100 next-hop 2001:db8::1
announce route 10.1.0.0/24 rd 4:100 next-hop 2001:db8::1 extended-community [ target:4:100 ] label 3 bgp-prefix-sid-srv6 ( l3-service 2001:db8:1:: )
```

ExaBGP reads text commands only: writing a JSON object to it is not a command, and is answered with `error`. An `sr-policy` command without `community [ no-advertise ]` or an IPv4-address route target is answered with `error` too, as the configuration refuses it.

### Python Example: SR Policy Injection

```python
#!/usr/bin/env python3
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

def announce_sr_policy(color, endpoint, next_hop, segment_list):
    """Announce an SRv6 SR Policy with an explicit segment list"""
    segments = ' '.join(f'segment type-b srv6 {sid}' for sid in segment_list)
    return send(f"announce ipv6 sr-policy distinguisher 0 color {color} "
                f"endpoint {endpoint} next-hop {next_hop} preference 100 "
                f"segment-list weight 1 {segments} community [ no-advertise ]")

announce_sr_policy(
    color=100,
    endpoint="2001:db8::1",
    next_hop="2001:db8::2",
    segment_list=["2001:db8:100::1", "2001:db8:200::1", "2001:db8:300::1"],
)

# Keep running until ExaBGP closes the pipe
for line in sys.stdin:
    pass
```

### Receiving SR Policy Routes (JSON)

An SR Policy route received from a peer, as the JSON encoder writes the `message` part. A received SR Policy update without NO_ADVERTISE or an IPv4-address route target, or without a Tunnel Encapsulation attribute, is treated as withdrawn. From an EBGP neighbour the default `tunnel-encapsulation auto;` removes the Tunnel Encapsulation attribute on receipt (RFC 9012 section 11), which leaves every SR Policy route without one: set `tunnel-encapsulation accept;` on a neighbour which sends SR Policy over EBGP.

```json
{
  "update": {
    "attribute": {
      "origin": "igp",
      "local-preference": 100,
      "community": [ [ 65535, 65282 ] ],
      "tunnel-encap": {
        "sr-policy": {
          "preference": 100,
          "segment-lists": [
            {
              "weight": 1,
              "segments": [
                {"type": "B", "sid": "2001:db8:100::1"},
                {"type": "B", "sid": "2001:db8:200::1"}
              ]
            }
          ]
        }
      }
    },
    "announce": {
      "ipv6 sr-policy": {
        "2001:db8::2": [
          {"distinguisher": 0, "color": 100, "endpoint": "2001:db8::1"}
        ]
      }
    }
  }
}
```

## Troubleshooting

### Common Issues

#### 1. SRv6 Capability Not Negotiated

**Problem**: BGP session established but SRv6 routes not exchanged

**Solution**:
```bash
# Check BGP capabilities
exabgp run show neighbor summary

# Verify family configuration
grep "sr-policy" /etc/exabgp/*.conf

# Check peer supports SRv6
tcpdump -i eth0 -vv tcp port 179
```

#### 2. Invalid Segment List

**Problem**: SRv6 routes rejected by peer

**Debugging**:
```bash
# Enable debug logging
env exabgp.log.level=DEBUG exabgp /etc/exabgp/srv6.conf

# Check for malformed SID encoding
# SIDs must be valid IPv6 addresses
```

**Solution**:
- Ensure all SIDs are valid IPv6 addresses
- Check SID format matches peer expectations
- Verify segment list order (must be traversable)

#### 3. MUP Routes Not Working

**Problem**: Mobile user plane traffic not routed correctly

**Debugging**:
```bash
# Check the extended communities configured
grep "extended-community" /etc/exabgp/*.conf

# Verify MUP-specific attributes
exabgp run show adj-rib in
```

**Solution**:
- Check the routes carry the route-target and mup extended communities the peer imports
- Verify UPF SIDs are reachable
- Check GTP tunnel endpoints

### Debug Commands

```bash
# Show SRv6 routes received from peer
exabgp run show adj-rib in 2001:db8::1

# Show SRv6 routes announced to peer
exabgp run show adj-rib out 2001:db8::1

# Debug mode for SRv6 processing
env exabgp.log.level=DEBUG \
    exabgp.log.routes=true \
    exabgp /etc/exabgp/srv6.conf
```

### Validation

Verify SRv6/MUP deployment:

```bash
# On ExaBGP host - check BGP session
exabgp run show neighbor summary

# On router - check SRv6 routes received
# Cisco IOS-XR
show bgp ipv6 sr-policy

# Nokia SR OS
show router bgp routes sr-policy

# Juniper
show route protocol bgp table inet6.3
```

## See Also

### Address Families
- [Address Families Overview](Address-Families-Overview)
- [IPv6 Unicast](IPv6-Unicast)
- [Segment Routing Feature](Segment-Routing)

### Use Cases
- [Traffic Engineering](Traffic-Engineering)
- [SDN Integration](SDN-Integration)
- [Service Provider VPN](Use-Cases-Service-Provider-VPN)

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### API
- [API Overview](API-Overview)
- [JSON API Reference](JSON-API-Reference)
- [Text API Reference](Text-API-Reference)

### Reference
- [RFC Support](RFC-Information)
- RFC 8986 - SRv6 Network Programming
- RFC 9514 - BGP-LS Extensions for SRv6
- [Attribute Reference](Attribute-Reference)

---

