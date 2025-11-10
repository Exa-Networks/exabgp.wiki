# BGP Communities - RFC Fundamentals

**Understanding How BGP Communities Affect Routing**

BGP Communities are optional transitive path attributes that enable policy-based routing and traffic engineering. This document explains **what communities are**, **how they work in BGP**, and **how they affect routing decisions** - independent of ExaBGP implementation.

> 💡 **For ExaBGP Usage**: See [Features: Communities](Features-Communities) for ExaBGP configuration, API commands, and examples.

---

## Table of Contents

- [What Are BGP Communities?](#what-are-bgp-communities)
- [Why Communities Exist](#why-communities-exist)
- [How Communities Affect BGP](#how-communities-affect-bgp)
- [Community Types](#community-types)
- [Standard Communities (RFC 1997)](#standard-communities-rfc-1997)
- [Extended Communities (RFC 4360)](#extended-communities-rfc-4360)
- [Large Communities (RFC 8092)](#large-communities-rfc-8092)
- [Well-Known Communities](#well-known-communities)
- [Community Propagation](#community-propagation)
- [Common Use Cases](#common-use-cases)
- [Community Processing in BGP Routers](#community-processing-in-bgp-routers)
- [See Also](#see-also)
- [References](#references)

---

## What Are BGP Communities?

**BGP Communities** (Path Attribute Type Code 8) are **optional transitive attributes** that tag BGP routes with metadata. Unlike other BGP attributes that directly influence best path selection, communities serve as **signals** for policy-based routing decisions.

### Key Characteristics

- **Optional Transitive**: Not required for BGP operation, but preserved across AS boundaries
- **Multiple Values**: A route can carry multiple community tags
- **No Inherent Meaning**: Community semantics are defined by network operators
- **Policy Tool**: Used in import/export filters, route-maps, and policy scripts
- **Non-Deterministic**: Do not directly affect best path algorithm (unless configured to do so)

### BGP Attribute Properties

```
┌─────────────────────────────────────────────┐
│ BGP Communities (Type Code 8)               │
├─────────────────────────────────────────────┤
│ Category:     Optional Transitive           │
│ Carried:      Within UPDATE messages        │
│ Preserved:    Across AS boundaries (default)│
│ Manipulation: Can be added/removed by policy│
└─────────────────────────────────────────────┘
```

---

## Why Communities Exist

### Problem: Limited Policy Granularity

Before communities, BGP policy was based on:
- **Prefix matching**: `permit 192.0.2.0/24`
- **AS-path matching**: `as-path access-list 10 permit _65001_`
- **Attribute manipulation**: Setting LOCAL_PREF, MED, AS-PATH prepending

**Limitations:**
- Requires explicit prefix lists (doesn't scale)
- AS-path filtering is coarse-grained
- No way to signal **intent** or **characteristics** of routes

### Solution: Communities as Metadata Tags

Communities enable:
- **Grouping routes** by business relationship (customer, peer, transit)
- **Signaling route properties** (primary path, backup path, geolocation)
- **Implementing scalable policies** (apply same policy to all routes with tag X)
- **Multi-party cooperation** (upstream provides communities for downstream to use)

**Example:**
```
Route 203.0.113.0/24 tagged with:
- Community 65001:100  (customer route)
- Community 65001:200  (primary path)
- Community 65001:301  (North America region)

Policy: "Set LOCAL_PREF 200 for all routes with 65001:100"
```

---

## How Communities Affect BGP

### Communities and Best Path Selection

**Communities do NOT directly affect BGP best path algorithm** (RFC 4271 Section 9.1.2):

1. Weight (Cisco-specific, not BGP attribute)
2. LOCAL_PREF
3. Locally originated
4. AS_PATH length
5. ORIGIN
6. MED
7. eBGP over iBGP
8. IGP cost to NEXT_HOP
9. Oldest route
10. Lowest Router ID

**Communities are not in this list!**

### Indirect Influence via Policy

Communities **trigger policies** that manipulate other attributes:

```
┌─────────────┐      ┌────────────────┐      ┌──────────────────┐
│   Route     │ ───> │  Match         │ ───> │ Set LOCAL_PREF   │
│   tagged    │      │  community     │      │ (affects best    │
│  65001:100  │      │  65001:100     │      │  path selection) │
└─────────────┘      └────────────────┘      └──────────────────┘
```

**Example BGP Policy:**
```
route-map CUSTOMER-IN permit 10
  match community 100
  set local-preference 200
!
route-map PEER-IN permit 10
  match community 200
  set local-preference 150
!
route-map TRANSIT-IN permit 10
  match community 300
  set local-preference 100
```

Now routes with community `65001:100` get LOCAL_PREF 200 and **win** best path selection.

---

## Community Types

### Evolution of Communities

| Generation | RFC | Year | Size | Format | Reason |
|------------|-----|------|------|--------|--------|
| **Standard** | RFC 1997 | 1996 | 32-bit | AS:Value (16:16) | Original community design |
| **Extended** | RFC 4360 | 2006 | 64-bit | Type:AS:Value | VPN, MPLS, FlowSpec needs |
| **Large** | RFC 8092 | 2017 | 96-bit | ASN:Val1:Val2 (32:32:32) | Support 4-byte ASNs |

**Why Multiple Types?**
1. **Standard**: Proven, universal support, but limited to 16-bit ASN
2. **Extended**: Specialized use (VPNs, EVPN, FlowSpec), structured typing
3. **Large**: Future-proof for large ASNs (4-byte ASN in community itself)

---

## Standard Communities (RFC 1997)

### Structure

**32-bit value** divided into:
- **High 16 bits**: Typically AS number (administrative domain)
- **Low 16 bits**: Locally significant value (policy identifier)

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|        AS Number (16 bits)    |       Value (16 bits)         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

Example: 65001:100
         └───┬───┘└─┬─┘
           AS    Value
```

### Representation

**Decimal (common):**
- `65001:100`
- `64512:200`

**Hexadecimal:**
- `0xFDE90064` (65001:100)

**32-bit integer:**
- `4259905636` (65001:100)

### Semantics (Convention, not Standard)

| High 16 bits | Low 16 bits | Common Use |
|--------------|-------------|------------|
| Your ASN | 100-199 | Customer routes |
| Your ASN | 200-299 | Peer routes |
| Your ASN | 300-399 | Transit routes |
| Your ASN | 1000-1999 | Geographic tags (1000=US, 1001=EU, etc.) |
| Your ASN | 2000-2999 | Traffic engineering (2000=primary, 2001=backup) |
| Peer's ASN | X | Received from peer ASN, value X |

**Note**: These are conventions, not RFC requirements. Each network defines its own scheme.

---

## Extended Communities (RFC 4360)

### Purpose

Extended Communities were created for **structured** use cases:
- **MPLS VPNs**: Route Target (RT), Route Origin (RO)
- **Traffic Engineering**: Link Bandwidth, Traffic Rate
- **QoS Marking**: QoS Marking
- **FlowSpec**: Traffic filtering actions (ExaBGP!)
- **EVPN**: MAC Mobility, ESI Label

### Structure

**64-bit value** with **type-based encoding**:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|   Type (8)    |   Sub-Type (8)|       Value (48 bits)         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Value (continued)                       |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### Common Extended Community Types

| Type | Sub-Type | Name | Use Case |
|------|----------|------|----------|
| 0x00 | 0x02 | Route Target (2-octet AS) | VPN route import/export |
| 0x01 | 0x02 | Route Target (IPv4) | VPN route import/export |
| 0x02 | 0x02 | Route Target (4-octet AS) | VPN route import/export (large AS) |
| 0x00 | 0x03 | Route Origin (2-octet AS) | VPN route origin |
| 0x01 | 0x03 | Route Origin (IPv4) | VPN route origin |
| 0x80 | 0x06 | Traffic Rate (FlowSpec) | ExaBGP FlowSpec rate-limit! |
| 0x80 | 0x07 | Traffic Action (FlowSpec) | ExaBGP FlowSpec actions! |

### Route Target Example

**Route Target (RT)**: `65001:100`

```
Type:     0x00 (2-octet AS specific)
Sub-Type: 0x02 (Route Target)
AS:       65001 (0xFDE9)
Value:    100 (0x64)

Binary: 0x00 02 FDE9 0000 0064
```

**Purpose:**
- VPN routes tagged with RT `65001:100`
- VRFs configured to **import** routes with RT `65001:100`
- Enables **route leaking** between VRFs

---

## Large Communities (RFC 8092)

### Motivation

**Problem with Standard Communities:**
- Limited to 16-bit ASN (max 65535)
- With 4-byte ASNs (RFC 6793), cannot encode ASN in community

**Solution: Large Communities**
- **96-bit** (three 32-bit fields)
- Full 4-byte ASN support
- More flexible value encoding

### Structure

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                  Global Administrator (32 bits)               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                  Local Data Part 1 (32 bits)                  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                  Local Data Part 2 (32 bits)                  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

Format: GA:LD1:LD2
Example: 4200000000:100:200
```

**Fields:**
- **Global Administrator (GA)**: Usually the AS number (4-byte)
- **Local Data Part 1**: Operator-defined value
- **Local Data Part 2**: Operator-defined value

### Example: Large ASN Support

```
Large Community: 4200000000:100:1

GA:   4200000000 (4-byte ASN)
LD1:  100 (customer tag)
LD2:  1 (region tag)
```

**Advantage**: Can now tag routes with ASN > 65535 in the community itself.

---

## Well-Known Communities

### Reserved Standard Communities

**RFC 1997** defines well-known communities with special meanings:

| Community | Value | Hex | Meaning |
|-----------|-------|-----|---------|
| **NO_EXPORT** | 65535:65281 | 0xFFFFFF01 | Do not advertise to eBGP peers |
| **NO_ADVERTISE** | 65535:65282 | 0xFFFFFF02 | Do not advertise to any peer |
| **NO_EXPORT_SUBCONFED** | 65535:65283 | 0xFFFFFF03 | Do not advertise outside sub-confederation |
| **NOPEER** (RFC 3765) | 65535:65284 | 0xFFFFFF04 | Do not advertise to bilateral peers |

### NO_EXPORT Behavior

**Purpose**: Limit route propagation scope

```
┌──────────┐   NO_EXPORT   ┌──────────┐           ┌──────────┐
│ Router A │─────────────>│ Router B │     X     │ Router C │
│ AS 65001 │   (eBGP)      │ AS 65002 │   (eBGP)  │ AS 65003 │
└──────────┘               └──────────┘           └──────────┘
                                │
                                │ (iBGP - OK!)
                                v
                           ┌──────────┐
                           │ Router D │
                           │ AS 65002 │
                           └──────────┘
```

Router B:
- ✅ Accepts route from Router A
- ✅ Advertises to Router D (iBGP)
- ❌ Does NOT advertise to Router C (eBGP)

### BLACKHOLE Community (Informational)

**RFC 7999** defines **BLACKHOLE** community: `65535:666` (0xFFFF029A)

**Purpose**: Request upstream to discard traffic (DDoS mitigation)

```
Victim ──> Upstream: "Route 203.0.113.0/32 with BLACKHOLE community"
Upstream: Installs route to Null0 (discards traffic)
Result: DDoS traffic dropped at upstream, victim's bandwidth saved
```

**Note**: Not all providers support BLACKHOLE. Check with your upstream.

---

## Community Propagation

### Default Behavior

**Standard and Large Communities:**
- **Optional Transitive** attribute
- **Preserved across AS boundaries** by default
- Carried in UPDATE messages

```
AS 65001 ──────> AS 65002 ──────> AS 65003
  Route             Route             Route
  + 65001:100       + 65001:100       + 65001:100
```

**Extended Communities:**
- **Optional Transitive** (most types)
- Some Extended Communities are **non-transitive** (Type high bit set)

### Stripping Communities

**Operators can remove communities:**

**Cisco IOS:**
```
route-map STRIP-COMMUNITIES permit 10
  set community none
```

**Juniper:**
```
policy-statement STRIP-COMMUNITIES {
  then {
    community delete ALL;
  }
}
```

**Common Practice:**
- **Strip customer communities** on ingress (prevent community spoofing)
- **Add own communities** based on business relationship
- **Preserve provider communities** (for signaling back upstream)

---

## Common Use Cases

### 1. Customer/Peer/Transit Tagging

```
Customer routes:  AS 65001:100
Peer routes:      AS 65001:200
Transit routes:   AS 65001:300

Policy:
  IF community 65001:100 THEN set LOCAL_PREF 200
  IF community 65001:200 THEN set LOCAL_PREF 150
  IF community 65001:300 THEN set LOCAL_PREF 100
```

### 2. Geographic Tagging

```
North America:  AS 65001:1000
Europe:         AS 65001:1001
Asia-Pacific:   AS 65001:1002

Policy: Prefer routes from same region (lower latency)
```

### 3. Traffic Engineering (Primary/Backup Paths)

```
Primary path:   AS 65001:2000 → Set LOCAL_PREF 200
Backup path:    AS 65001:2001 → Set LOCAL_PREF 100

Result: Traffic uses primary unless it fails
```

### 4. DDoS Mitigation (RTBH - Remotely Triggered Black Hole)

```
Victim announces: 203.0.113.5/32 with BLACKHOLE community
Upstream: Routes traffic to Null0 (discards)
Result: Attack traffic dropped at edge
```

### 5. BGP FlowSpec (Extended Communities)

```
FlowSpec rule with Extended Communities:
  - Traffic Rate: 0x8006 (rate-limit)
  - Traffic Action: 0x8007 (redirect, sample, terminate)

ExaBGP sends FlowSpec UPDATE with Extended Communities
Router applies traffic filtering based on Extended Communities
```

---

## Community Processing in BGP Routers

### Import Policy (Receiving Routes)

```
┌─────────────┐
│ BGP UPDATE  │
│ Prefix:     │  192.0.2.0/24
│ Communities:│  65001:100, 65001:1000
└─────────────┘
       │
       v
┌─────────────────────────┐
│  Import Policy          │
│  Match community 65001:100 │
│  Set LOCAL_PREF 200     │
└─────────────────────────┘
       │
       v
┌─────────────┐
│ RIB Entry   │
│ Prefix:     │  192.0.2.0/24
│ LOCAL_PREF: │  200
│ Communities:│  65001:100, 65001:1000
└─────────────┘
```

### Export Policy (Sending Routes)

```
┌─────────────┐
│ RIB Entry   │
│ Prefix:     │  203.0.113.0/24
│ Communities:│  65002:200
└─────────────┘
       │
       v
┌─────────────────────────┐
│  Export Policy          │
│  Add community 65001:500│
│  (marking egress point) │
└─────────────────────────┘
       │
       v
┌─────────────┐
│ BGP UPDATE  │
│ Prefix:     │  203.0.113.0/24
│ Communities:│  65002:200, 65001:500
└─────────────┘
```

---

## See Also

- [Features: Communities](Features-Communities) - **ExaBGP community configuration and API usage**
- [Reference: Extended Communities](Reference-Extended-Communities) - Extended community RFC specifications
- [Address Families: FlowSpec](Address-Families-FlowSpec-FlowSpec-Overview) - FlowSpec uses Extended Communities
- [Use Cases: Traffic Engineering](Use-Cases-Traffic-Engineering) - Traffic engineering with communities

---

## References

- **[RFC 1997](https://tools.ietf.org/html/rfc1997)** - BGP Communities Attribute (1996)
- **[RFC 4360](https://tools.ietf.org/html/rfc4360)** - BGP Extended Communities Attribute (2006)
- **[RFC 5668](https://tools.ietf.org/html/rfc5668)** - 4-Octet AS Specific BGP Extended Community (2009)
- **[RFC 8092](https://tools.ietf.org/html/rfc8092)** - BGP Large Communities Attribute (2017)
- **[RFC 7999](https://tools.ietf.org/html/rfc7999)** - BLACKHOLE Community (2016)
- **[RFC 3765](https://tools.ietf.org/html/rfc3765)** - NOPEER Community (2004)
- **[RFC 4271](https://tools.ietf.org/html/rfc4271)** - BGP-4 (Section 9.1.2 - Best Path Selection)

---

**👻 Ghost written by Claude (Anthropic AI)**
