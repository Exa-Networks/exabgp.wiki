# BGP Extended Communities - RFC Specification

**RFC 4360 Extended Communities Attribute**

BGP Extended Communities are 64-bit values that provide structured, typed community attributes for specialized use cases like MPLS VPNs, Traffic Engineering, FlowSpec, and EVPN. This document covers the **RFC specifications and encoding** of Extended Communities.

> 💡 **For ExaBGP Usage**: See [Features: Communities](Communities) for ExaBGP configuration and API syntax.

---

## Table of Contents

- [Overview](#overview)
- [Why Extended Communities?](#why-extended-communities)
- [Structure and Encoding](#structure-and-encoding)
- [Extended Community Types](#extended-community-types)
- [Route Target Extended Community](#route-target-extended-community)
- [Route Origin Extended Community](#route-origin-extended-community)
- [Traffic Engineering Extended Communities](#traffic-engineering-extended-communities)
- [FlowSpec Extended Communities](#flowspec-extended-communities)
- [EVPN Extended Communities](#evpn-extended-communities)
- [Transitive vs Non-Transitive](#transitive-vs-non-transitive)
- [IPv6 Extended Communities](#ipv6-extended-communities)
- [Layer 2 Info Extended Community](#layer-2-info-extended-community)
- [See Also](#see-also)
- [References](#references)

---

## Overview

**Extended Communities** (Type Code 16) are an extension to standard BGP communities (RFC 1997) that provide:
- **64-bit values** (vs 32-bit standard communities)
- **Structured typing** (Type + Sub-Type fields)
- **Specialized use cases** (VPNs, MPLS, Traffic Engineering, FlowSpec)

### Key Differences from Standard Communities

| Feature | Standard Communities | Extended Communities |
|---------|---------------------|---------------------|
| **Size** | 32 bits | 64 bits |
| **Structure** | Untyped (AS:Value) | Typed (Type:Sub-Type:Value) |
| **Use Cases** | General tagging | VPN RT/RO, FlowSpec, EVPN, TE |
| **RFC** | RFC 1997 (1996) | RFC 4360 (2006) |
| **Attribute Code** | 8 | 16 |

---

## Why Extended Communities?

### Problem with Standard Communities

Standard communities (32-bit) were insufficient for:
1. **MPLS VPNs**: Need structured Route Target (RT) and Route Origin (RO)
2. **Traffic Engineering**: Need to encode bandwidth, QoS, traffic rate
3. **FlowSpec**: Need action encoding (rate-limit, redirect, traffic-action)
4. **EVPN**: Need MAC Mobility, ESI Label, Router's MAC

### Solution: Typed 64-bit Communities

Extended Communities provide:
- **Type field** (8 bits): Identifies community category
- **Sub-Type field** (8 bits): Identifies specific use within type
- **Value field** (48 bits): Payload data

---

## Structure and Encoding

### Basic Structure

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|   Type (8)    | Sub-Type (8)  |         Value (48 bits)       |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Value (continued)                       |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### Type Field Encoding

The **second-highest bit** (bit 1, 0x40) determines transitivity, as RFC 4360 section 2
describes:

```
Type Field (8 bits):
┌─┬─┬───────┐
│I│T│ Type  │
└─┴─┴───────┘
 │ │    │
 │ │    └─ Type Code
 │ └─ T, Transitive bit (0x40): 0=Transitive, 1=Non-Transitive
 └─ I, IANA authority bit (0x80)
```

**Common Type Values:**

| Type | T-bit | Category | Use Case |
|------|-------|----------|----------|
| 0x00 | 0 | Transitive Two-Octet AS Specific | RT, RO (16-bit AS) |
| 0x01 | 0 | Transitive IPv4 Address Specific | RT, RO (IPv4 admin) |
| 0x02 | 0 | Transitive Four-Octet AS Specific | RT, RO (32-bit AS) |
| 0x03 | 0 | Transitive Opaque | Generic use |
| 0x06 | 0 | Transitive EVPN | EVPN-specific |
| 0x08 | 0 | Transitive Flow Specification | FlowSpec redirect to IP next-hop (draft-simpson) |
| 0x40 | 1 | Non-Transitive Two-Octet AS Specific | Link Bandwidth |
| 0x80 | 0 | Transitive Experimental Use | **FlowSpec actions (ExaBGP!)** |
| 0x81 | 0 | Generic Transitive Experimental Use, part 2 | FlowSpec redirect, IPv4 address form |
| 0x82 | 0 | Generic Transitive Experimental Use, part 3 | FlowSpec redirect, four octet AS form |

### How ExaBGP Recognises a Type

ExaBGP picks the decoder for a community from its whole type and sub-type. Below 0x80 the
IANA registries pair each transitive type with the non-transitive one differing only by the T
bit, and some implementations set T on a Route Target or Route Origin, so the T bit is ignored
there. From 0x80 the type is matched exactly, because 0x80 starts the FlowSpec family in its
own right. Before 6.0.0 only the low four bits of the type were compared, so a
community of an unrelated type which shared them (Source AS, BGP Data Collection, L2VPN
Identifier, Route Aggregation) was read as a traffic mark, a redirect or a rate, and one whose
value that decoder could not read withdrew the route (RFC 7606 7.14). Those communities are now
shown in hexadecimal and the route is kept.

### Sub-Type Field

**Sub-Type** (8 bits) specifies the specific community within a Type:

| Type | Sub-Type | Name | RFC |
|------|----------|------|-----|
| 0x00/0x01/0x02 | 0x02 | Route Target | RFC 4360 |
| 0x00/0x01/0x02 | 0x03 | Route Origin | RFC 4360 |
| 0x00 | 0x05 | OSPF Domain Identifier | RFC 4577 |
| 0x01 | 0x0A | L2VPN Identifier | RFC 6074 |
| 0x06 | 0x00-0x08 | EVPN (MAC Mobility, ESI Label, etc.) | RFC 7432 |
| 0x80 | 0x06 | Traffic Rate (Flow) | RFC 5575 |
| 0x80 | 0x07 | Traffic Action (Flow) | RFC 5575 |
| 0x80 | 0x08 | Redirect (Flow), two octet AS | RFC 5575 |
| 0x81 | 0x08 | Redirect (Flow), IPv4 address | RFC 8955 |
| 0x82 | 0x08 | Redirect (Flow), four octet AS | RFC 8955 |
| 0x80 | 0x09 | Traffic Marking (Flow) | RFC 5575 |
| 0x80 | 0x0A | Layer2 Info (VPLS) | RFC 4761 |

---

## Extended Community Types

### Type 0x00: Two-Octet AS Specific

**Format (16-bit AS):**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x00   | Sub-Type      |    AS Number (16 bits)        |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Local Administrator (32 bits)              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Example: Route Target 65001:100**
```
Type:     0x00
Sub-Type: 0x02 (Route Target)
AS:       65001 (0xFDE9)
Value:    100 (0x00000064)

Hex: 00 02 FDE9 0000 0064
```

### Type 0x01: IPv4 Address Specific

**Format:**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x01   | Sub-Type      |    IPv4 Address (32 bits)     |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Local Administrator (16 bits)              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Example: Route Target 192.0.2.1:100**
```
Type:     0x01
Sub-Type: 0x02
IPv4:     192.0.2.1 (0xC0000201)
Value:    100 (0x0064)

Hex: 01 02 C000 0201 0064
```

### Type 0x02: Four-Octet AS Specific

**Format (32-bit AS):**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x02   | Sub-Type      |    AS Number (32 bits)        |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Local Administrator (16 bits)              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Example: Route Target 4200000000:100**
```
Type:     0x02
Sub-Type: 0x02
AS:       4200000000 (0xFA56EA00)
Value:    100 (0x0064)

Hex: 02 02 FA56 EA00 0064
```

---

## Route Target Extended Community

**Purpose**: Control route import/export in MPLS L3VPNs and EVPN

### How Route Targets Work

```
┌─────────────────────────────────────────────────┐
│ VRF "Customer-A"                                │
│ Route Target Import: 65001:100                  │
│ Route Target Export: 65001:100                  │
└─────────────────────────────────────────────────┘
          │                             ^
          │ (Export with RT 65001:100)  │ (Import routes with RT 65001:100)
          v                             │
┌─────────────────────────────────────────────────┐
│ BGP VPNv4 Table                                 │
│ - Route 10.1.1.0/24 RT 65001:100                │
│ - Route 10.2.2.0/24 RT 65001:200                │
│ - Route 10.3.3.0/24 RT 65001:100                │
└─────────────────────────────────────────────────┘
          │
          │ (Routes 10.1.1.0/24 and 10.3.3.0/24 imported)
          v
┌─────────────────────────────────────────────────┐
│ VRF "Customer-A" Routing Table                  │
│ - 10.1.1.0/24                                   │
│ - 10.3.3.0/24                                   │
└─────────────────────────────────────────────────┘
```

### Route Target Formats

**Sub-Type: 0x02 (Route Target)**

| Format | Type | Example | Use Case |
|--------|------|---------|----------|
| `AS:Value` | 0x00 | `65001:100` | 16-bit AS |
| `IPv4:Value` | 0x01 | `192.0.2.1:100` | IPv4 admin |
| `AS4:Value` | 0x02 | `4200000000:100` | 32-bit AS |

---

## Route Origin Extended Community

**Purpose**: Identify the origin of a VPN route (which site/VRF originated it)

### Format

**Sub-Type: 0x03 (Route Origin)**

Same encoding as Route Target, but semantics differ:
- **Route Target**: Controls import/export (policy)
- **Route Origin**: Identifies route source (informational)

**Example:**
```
Route Origin: 65001:1
  Indicates: Route originated from site with identifier 65001:1
```

---

## Traffic Engineering Extended Communities

### Link Bandwidth Extended Community

**Purpose**: Advertise link bandwidth for unequal-cost multipath (UCMP)

**draft-ietf-idr-link-bandwidth, Type/Sub-Type: 0x40/0x04** (what ExaBGP sends)

```
Type:     0x40 (Non-Transitive Two-Octet AS)
Sub-Type: 0x04 (Link Bandwidth)
AS:       AS number (16 bits)
BW:       Bandwidth in bytes/sec (32 bits, IEEE floating point)
```

**Use Case:**
- DMZ-Link-Bandwidth for BGP multipath
- Unequal cost load balancing across multiple paths

---

## FlowSpec Extended Communities

**RFC 5575** (now RFC 8955): Flow Specification (FlowSpec) uses Extended Communities to encode **traffic filtering actions**.

### FlowSpec Type: 0x80 (Transitive)

**Key FlowSpec Sub-Types:**

| Sub-Type | Name | Purpose | ExaBGP Support |
|----------|------|---------|----------------|
| 0x06 | Traffic Rate | Rate-limit matching traffic | ✅ Yes |
| 0x07 | Traffic Action | Sample, terminate | ✅ Yes |
| 0x08 | Redirect | Redirect to VRF (also types 0x81 and 0x82) | ✅ Yes |
| 0x09 | Traffic Marking | DSCP remarking | ✅ Yes |

### Traffic Rate (Sub-Type 0x06)

**Format:**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x80   | Sub = 0x06    |    AS (16 bits, informative)  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|        Rate (32 bits, IEEE floating point, bytes/sec)         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**ExaBGP Usage:**
```
# Rate-limit to 1 MB/sec (RFC 5575: bytes/sec)
rate-limit 1000000
```

> ⚠️ **Vendor Differences**: RFC 5575 specifies bytes/sec, but Juniper converts to bits/sec (×8). See [FlowSpec: Actions Reference](Actions-Reference).

### Traffic Action (Sub-Type 0x07)

**Format:**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x80   | Sub = 0x07    |    Reserved                   |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Reserved                            |S|T|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Bits:**
- **S (Sample)**: Sample matching traffic
- **T (Terminal)**: Stop evaluating FlowSpec rules

**ExaBGP Usage:**
```
# Sample traffic for analysis
then {
    action sample;
}
```

### Redirect (Sub-Type 0x08)

**Purpose**: Redirect traffic to VRF

**Format (Route Target):**

The value is laid out like the three Route Target types, with the type's high bit set:

| Type/Sub-Type | Global administrator | Local administrator | ExaBGP text |
|---------------|----------------------|---------------------|-------------|
| 0x8008 | two octet AS | 32 bits | `redirect:65001:100` |
| 0x8108 | IPv4 address | 16 bits | `redirect:192.0.2.1:100` |
| 0x8208 | four octet AS | 16 bits | `redirect:4200000000:100`, or `redirect:65001L:100` for an AS below 65536 |

ExaBGP decodes all three and prints them in that text, which the configuration reads back.
Before 6.0.0 the 0x8108 form was not decoded. RFC 8955 7.4 makes 0x8008 and 0x8208 two
encodings, so a 0x8208 whose AS is below 65536 is printed, and given to the API, with the
trailing `L` which asks for it, `redirect:65001L:100`. It used to be printed `redirect:65001:100`,
which reads back as 0x8008.

**ExaBGP Usage:**
```
# Redirect to VRF with RT 65001:100 (0x8008); an AS above 65535, or a trailing L
# as in 65001L:100, gives 0x8208
then {
    redirect 65001:100;
}

# any of the three as an extended community, the IPv4 form included
then {
    extended-community [ redirect:192.0.2.1:100 ];
}
```

---

## Layer 2 Info Extended Community

**RFC 4761 section 3.2.4**: type 0x80, sub-type 0x0A, carried with VPLS routes. It holds the
encapsulation type, the control flags, the MTU and a reserved field, written
`l2info:<encapsulation>:<control>:<mtu>:<reserved>`.

The control flags define two bits, C (2, a control word is required) and S (1, sequenced
delivery), and the other six must be zero. ExaBGP refuses an `l2info` whose control value sets
any other bit, and on receipt reports C and S only, ignoring the rest as the RFC asks.

```
extended-community [ l2info:19:2:1500:0 ];   # Ethernet, control word, MTU 1500
```

---

## EVPN Extended Communities

**RFC 7432**: EVPN uses Extended Communities for MAC Mobility, ESI Label, Router's MAC, etc.

### EVPN Type: 0x06

**Common EVPN Sub-Types:**

| Sub-Type | Name | Purpose |
|----------|------|---------|
| 0x00 | MAC Mobility | Track MAC address moves |
| 0x01 | ESI Label | Label for Ethernet Segment Identifier |
| 0x02 | ES-Import Route Target | Ethernet Segment import RT |
| 0x03 | EVPN Router's MAC | PE router's MAC address |
| 0x04 | EVPN Layer 2 Attributes | MTU, control flags |
| 0x05 | E-Tree | Root/Leaf indication |
| 0x06 | DF Election | Designated Forwarder election |

**Example: MAC Mobility**
```
Type:     0x06
Sub-Type: 0x00 (MAC Mobility)
Flags:    Sticky/static MAC is the low-order bit (0x01)
Sequence: Move sequence number (32 bits)
```

RFC 7432 section 7.7 defines only the low-order bit of the flags octet. ExaBGP reads the sticky
flag from that bit alone, where it used to require the whole octet to be 1, so a community with
another flag bit set as well was not shown as sticky.

---

## Transitive vs Non-Transitive

### Transitive Extended Communities

**Transitive bit (0x40) = 0** (Types 0x00-0x3F and 0x80-0xBF)

**Behavior:**
- Preserved across AS boundaries
- Carried in UPDATE messages to all peers
- Used for VPN RT/RO, EVPN, etc.

**Examples:**
- Route Target (0x00/0x02)
- Route Origin (0x00/0x03)
- EVPN communities (0x06/*)
- FlowSpec actions (0x80/0x06, 0x80/0x07, 0x80/0x08, 0x80/0x09)

### Non-Transitive Extended Communities

**Transitive bit (0x40) = 1** (Types 0x40-0x7F and 0xC0-0xFF)

**Behavior:**
- **Should NOT** be propagated across AS boundaries
- Typically stripped on eBGP export
- Used for local policies

ExaBGP removes them from a route it received and passes on to an external peer (RFC 4360
section 6), in attribute 16 and in the IPv6 Address Specific attribute 25 alike.
A non-transitive community set on a route from the configuration or the API is sent as written,
since the operator meant it for that peer.

**Examples:**
- Link Bandwidth (0x40/0x04)

---

## IPv6 Extended Communities

**RFC 5701**: IPv6 Address Specific Extended Community

### Type 0x00 with IPv6 Sub-Type

**160-bit (20 octet) Extended Community, carried in its own attribute, IPv6 Address Specific
Extended Community (attribute type 25):**
```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
| Type = 0x00   | Sub-Type      |    IPv6 Address (128 bits)    |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    IPv6 Address (continued)                   |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    IPv6 Address (continued)                   |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    IPv6 Address (continued)                   |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Local Administrator (16 bits)              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Sub-Types:**
- 0x02: Route Target
- 0x03: Route Origin
- 0x0B: VRF Route Import
- 0x10: Cisco VPN-Identifier

---

## See Also

- [Reference: Communities](Communities) - BGP communities fundamentals
- [Features: Communities](Communities) - **ExaBGP community configuration**
- [Address Families: FlowSpec](FlowSpec-Overview) - FlowSpec uses Extended Communities for actions
- [Address Families: EVPN](EVPN-Overview) - EVPN Extended Communities
- [Address Families: L3VPN](L3VPN-Overview) - Route Targets in L3VPN

---

## References

- **[RFC 4360](https://tools.ietf.org/html/rfc4360)** - BGP Extended Communities Attribute (2006)
- **[RFC 5668](https://tools.ietf.org/html/rfc5668)** - 4-Octet AS Specific BGP Extended Community (2009)
- **[RFC 5575](https://tools.ietf.org/html/rfc5575)** - Dissemination of Flow Specification Rules (FlowSpec)
- **[RFC 8955](https://tools.ietf.org/html/rfc8955)** - Dissemination of Flow Specification Rules, which obsoletes RFC 5575
- **[RFC 4761](https://tools.ietf.org/html/rfc4761)** - VPLS Using BGP for Auto-Discovery and Signaling (Layer2 Info)
- **[RFC 5701](https://tools.ietf.org/html/rfc5701)** - IPv6 Address Specific BGP Extended Community (2009)
- **[RFC 7153](https://tools.ietf.org/html/rfc7153)** - IANA Registries for BGP Extended Communities (2014)
- **[RFC 7432](https://tools.ietf.org/html/rfc7432)** - BGP MPLS-Based Ethernet VPN (EVPN)
- **[RFC 4577](https://tools.ietf.org/html/rfc4577)** - OSPF as PE-CE Protocol
- **[RFC 6074](https://tools.ietf.org/html/rfc6074)** - Provisioning, Auto-Discovery, and Signaling in L2VPNs

---

