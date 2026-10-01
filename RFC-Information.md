# ExaBGP RFC Implementation

This document lists all RFC (Request for Comments) specifications implemented in ExaBGP, organized by functional area, and points at where each one lives in the source.

**Last Updated**: 2026-10-01

## Table of Contents
- [Where the Answer Comes From](#where-the-answer-comes-from)
- [Core BGP Protocol](#core-bgp-protocol)
- [BGP Capabilities](#bgp-capabilities)
- [Multiprotocol Extensions](#multiprotocol-extensions)
- [Communities](#communities)
- [VPN and MPLS](#vpn-and-mpls)
- [EVPN (Ethernet VPN)](#evpn-ethernet-vpn)
- [FlowSpec](#flowspec)
- [BGP-LS (Link State)](#bgp-ls-link-state)
- [Segment Routing](#segment-routing)
- [Error Handling and Administrative](#error-handling-and-administrative)
- [Operational Features](#operational-features)
- [Internet Drafts](#internet-drafts)

---

## Where the Answer Comes From

**For the thirty-one RFCs in the ledger, this page is no longer the best source. Read
[doc/RFC_COMPLIANCE.md](https://github.com/Exa-Networks/exabgp/blob/main/doc/RFC_COMPLIANCE.md)
instead, and where the two disagree, believe that one.**

The ledger is a concept taken from [Ze](https://github.com/ze-software/ze), the successor of ExaBGP, and backported
here in a simpler form.

"ExaBGP implements RFC 4271" is a claim about a few hundred separate sentences, and a
passing test suite says nothing about which of them are covered. So the repository now
carries `qa/rfc/`: one entry per normative sentence of an RFC, quoted verbatim, with its
section, its RFC 2119 level, and what ExaBGP does about it. The RFCs themselves are checked
into `qa/rfc/text/`, and every quote is verified against the published text on every test
run, so a requirement which is not in the document cannot be recorded as one. Tests carry a
marker naming the requirements they prove. `./qa/bin/check_rfc_compliance` joins the two and
fails the build when they disagree.

It currently covers 31 RFCs and one Internet Draft, and all 288 of their binding requirements
are proven by a named test. What is still owed is not hidden: the ten gaps left, all in the
multisession draft, are each listed with the reason they are not met, and a gap can be
demonstrated by a test which is expected to fail, so the day the behaviour arrives the suite
says so. A requirement which never applied to ExaBGP at all,
because it does not touch the FIB and re-advertises nothing, is recorded separately from
one we owe and do not meet.

What that buys you as an operator is a straight answer to "does ExaBGP do X", per sentence
of the RFC, which you can check yourself rather than take on trust. The
`Status: Fully Implemented` lines below predate it and are coarser: they were written by
reading the code rather than the document, and several were wrong. The ones the ledger
contradicts have been corrected, but treat the rest as a rough guide.

In the ledger today: RFC 1997, 4271, 4360, 4364, 4456, 4486, 4659, 4684, 4724, 4760, 5065,
5082, 5492, 5668, 6514, 6793, 7313, 7432, 7606, 7911, 8092, 8277, 8669, 8955, 8956, 9003,
9012, 9234, 9552, 9774 and 9830, and draft-ietf-idr-bgp-multisession-07. The
coverage figures are deliberately not copied here, because a second copy drifts and this
page has already done that once.

The rest of this page stays useful for what the generated table does not carry: which
module implements what, the RFCs outside the ledger, and the Internet Drafts.

---

## Core BGP Protocol

### <a name="rfc-4271-bgp-4"></a>RFC 4271 - A Border Gateway Protocol 4 (BGP-4)
**Status**: Fully Implemented

The foundational BGP-4 specification defining:
- BGP finite state machine (FSM)
- Message types (OPEN, UPDATE, NOTIFICATION, KEEPALIVE)
- Path attributes
- Route selection process
- Hold time and keepalive mechanisms

**Changed in 6.0.0, visible to an unchanged peer:**

- Four NOTIFICATION subcodes were wrong and are corrected. An unrecognised message type now
  answers 1/3 Bad Message Type rather than 1/0 Unspecific; a Bad Message Length carries the
  offending length in the Data field rather than an English sentence; an unrecognised OPEN
  Optional Parameter answers 2/4 rather than 2/0, which is what makes 2/0 mean "recognised
  but malformed" again. If you log NOTIFICATION codes or alert on them, the numbers you see
  from ExaBGP will change.
- An attribute arriving with a reserved flag bit set no longer loses its route. The
  attribute registry was keyed on type code and flags, so an ORIGIN arriving with flags
  0x41 missed the lookup, was treated as unrecognised, and the route was withdrawn. Section
  4.3 says the low four bits of the flags octet MUST be ignored on receipt. A peer which set
  one of them used to lose routes for it.

**Implementation**: Core protocol implementation across all modules.

### RFC 5065 - Autonomous System Confederations for BGP
**Status**: Implemented since 6.0.0 (issue #96), on the ledger

A neighbor `confederation { identifier; members; }` block makes ExaBGP a member of a
confederation, with `local-as` as its Member-AS. The OPEN carries the identifier to a peer
outside and the Member-AS to a peer inside; a route with no AS_PATH gets the one section 4.1
gives an originated route; LOCAL_PREF is sent to the other members; confederation segments
never reach a peer outside; and confederation segments from outside, or a path from another
member not starting with an AS_CONFED_SEQUENCE, are treated as withdrawn. The rules for
propagating learned routes, path selection, loop detection and aggregation do not apply,
ExaBGP does none of those. Before 6.0.0 ExaBGP decoded the confederation segments but had no
confederation configuration. See [Confederations](Neighbor-Configuration#confederations-600).

**Implementation**: `src/exabgp/configuration/grammar/tree/session.py`, `src/exabgp/bgp/neighbor/session.py`

### RFC 9774 - Deprecation of AS_SET and AS_CONFED_SET in BGP
**Status**: Implemented since 6.0.0, on the ledger

A route received with an AS_SET or AS_CONFED_SET in its AS_PATH, or in the AS4_PATH of a two
octet peer, is treated as withdrawn. `as-set accept;` on a neighbor keeps passing them on,
the operator configuration section 3 allows, for route collectors. ExaBGP never builds a set
itself, and sends one only when a route was written with it. It replaces RFC 6472 (BCP 172).

**Implementation**: `src/exabgp/bgp/message/update/collection.py`

---

## BGP Capabilities

### RFC 2918 - Route Refresh Capability for BGP-4
**Status**: Fully Implemented

Allows BGP speakers to request re-advertisement of routes without tearing down the session.

**Implementation**: `src/exabgp/bgp/message/refresh.py`

### RFC 4724 - Graceful Restart Mechanism for BGP
**Status**: Implemented, on the ledger

Enables BGP sessions to maintain forwarding state during control plane restarts.

ExaBGP advertises the capability, accepts it from a peer, and sends and parses the
End-of-RIB marker. Since 6.0.0 it also has the receiving half of section 4.2. When the TCP
session of a peer which advertised Graceful Restart is lost, the routes of each family the
peer named are kept in the adj-RIB-in, marked stale, and a timer of the peer's Restart Time
starts. The new session keeps them for each family its OPEN still names with the Forwarding
State bit set and removes the others at once; the End-of-RIB of a family removes what is
still stale in it, and the Restart Time passing without a new session removes every stale
route. Each removal reaches the API as a withdrawal. A session ended by a NOTIFICATION keeps
nothing. Before 6.0.0, an API client watching a peer restart saw a withdrawal of every route
followed by a re-announcement of the same prefixes.

One more thing changed in 6.0.0. The Restart State bit used to be set on every OPEN for the
life of the process, telling every peer on every reconnection that our speaker had
restarted. It is now cleared once a session has been established, so a TCP reset or an
expired hold timer no longer claims a restart. The first OPEN of a process still sets it,
deliberately: nothing on the box can tell a fresh start from a restart, and the cheap way
to be wrong is the one which does not cost a peer the routes it was holding.

**Implementation**: `src/exabgp/bgp/message/open/capability/graceful.py`

### RFC 4893 - BGP Support for Four-octet AS Number Space
**Status**: Fully Implemented

Obsoleted by **RFC 6793**, which is what the ledger tracks. AS path reconstruction was
corrected in 6.0.0 to count segments the way RFC 6793 counts them, and an AS4_PATH holding
only an AS_SET no longer deletes the AS_PATH it was merged into.

Support for 4-byte Autonomous System Numbers (ASNs), extending the 2-byte ASN space.

**Implementation**:
- `src/exabgp/bgp/message/open/capability/capability.py`
- AS4_PATH attribute support

### RFC 5492 - Capabilities Advertisement with BGP-4
**Status**: Fully Implemented

Framework for advertising optional capabilities during BGP session establishment.

**Changed in 6.0.0:** the OPEN now carries a single Capabilities Optional Parameter holding
every capability TLV, which is what section 4 asks for. ExaBGP used to wrap each capability
in a parameter of its own, so a two-family neighbour with asn4 and route-refresh sent six
parameters. The capabilities and their order are unchanged, only the framing. This is
visible in a packet capture and to a peer which counts parameters, and no interoperability
problem with it is known.

**Implementation**: `src/exabgp/bgp/message/open/capability/`

### RFC 6286 - Autonomous-System-Wide Unique BGP Identifier for BGP-4
**Status**: Fully Implemented

Relaxes BGP identifier requirements for AS-wide uniqueness.

**Implementation**: `src/exabgp/bgp/message/open/capability/negotiated.py`

### RFC 7313 - Enhanced Route Refresh Capability for BGP-4
**Status**: Fully Implemented

Adds Beginning-of-Route-Refresh (BoRR) and End-of-Route-Refresh (EoRR) markers.

**Implementation**: `src/exabgp/bgp/message/refresh.py`

### RFC 7911 - Advertisement of Multiple Paths in BGP (ADD-PATH)
**Status**: Implemented for six families, on the ledger

Allows BGP to advertise multiple paths for the same address prefix without new sessions.

**Supported Address Families** (the families ExaBGP offers in the capability):
- IPv4 and IPv6 Unicast
- IPv4 and IPv6 Labelled Unicast
- VPNv4 and VPNv6

**Not Supported**: Multicast, FlowSpec, VPLS, EVPN, MVPN, MUP, SR-Policy, RT Constraint,
BGP-LS. An earlier version of this page listed multicast, FlowSpec and VPLS as supported.
They were never offered in the capability. MUP was offered and has been removed, because
its encoder writes no Path Identifier and a peer expecting four octets in front of every
MUP NLRI mis-framed the whole field.

**Closed in 6.0.0**: a route received from a peer and sent on to another goes out under a
Path Identifier the outgoing RIB allocates itself, kept for as long as the route is in the
RIB. Routes from the configuration and the API are sent with the identifier written for
them.

**Fixed in 6.0.0:** eight families decoded the Path Identifier wrongly when ADD-PATH was
negotiated, reading their first field out of the identifier and then finishing in the wrong
place, which corrupted every NLRI after the first in the same UPDATE. A live session could
not reach it, because none of those families is offered in the capability, but the offline
tools (`exabgp decode`, configuration checking) could.

**Implementation**:
- `src/exabgp/bgp/message/open/capability/addpath.py`
- Path information encoding/decoding in NLRI modules
- `src/exabgp/bgp/neighbor/neighbor.py` (addpath configuration)

### RFC 9072 - Extended Optional Parameters Length for BGP OPEN Message
**Status**: Fully Implemented

Extends BGP OPEN message to support longer optional parameters (>255 bytes).

**Implementation**: `src/exabgp/bgp/message/open/capability/capabilities.py`

### RFC 9234 - Route Leak Prevention and Detection Using Roles in UPDATE and OPEN Messages
**Status**: Implemented, on the ledger

The BGP Role capability and the Only-to-Customer (OTC) attribute. Configure a role with:

```ini
role {
    local provider;   # or customer, peer, rs, rs-client
}
```

`role` requires explicit `local-as` and `peer-as`. With `strict enable` ExaBGP requires the
peer to advertise the capability too; otherwise a complementary role is inferred. Received
unicast leaks are logged and, unless `add-meta disable`, annotated on the affected
announcement under `meta.route-leak`. Since 6.0.0 ExaBGP also adds the OTC attribute, set to
the peer's AS, to an IPv4 or IPv6 unicast route received without one from a Provider, Peer or RS
neighbour, as the
ingress procedure of section 5 asks.

> ⚠️ **Removed in 6.0.0, with no deprecation period:** `role { otc disable; }` and the
> per-route `otc none`. RFC 9234 section 5 says "The operator MUST NOT have the ability to
> modify the procedures defined in this section", and those two options were exactly that
> ability. A configuration using either is now refused at load with a message naming the
> RFC. Delete the line. Egress OTC marking is unconditional for IPv4 and IPv6 unicast, and
> untouched for every other family, as the same section requires. Explicit OTC values you
> set on a route are preserved. See
> [5.x to 6.0.0 Migration](From-5.x-to-6.x#only-to-customer-otc-options-removed).

**Implementation**:
- `src/exabgp/bgp/message/open/capability/role.py`
- `src/exabgp/bgp/message/update/attribute/otc.py`
- `src/exabgp/configuration/grammar/tree/session.py`

---

## Multiprotocol Extensions

### RFC 2545 - Use of BGP-4 Multiprotocol Extensions for IPv6 Inter-Domain Routing
**Status**: Fully Implemented

Enables BGP to carry IPv6 routing information.

**Fixed in 6.0.0:** the link-local half of a 32 octet next hop was decoded and then thrown
away, so the JSON for a 32 octet next hop was indistinguishable from the JSON for a plain 16
octet one. It now appears as `link-local-next-hop` beside the existing `next-hop`, which
keeps meaning the global address. RFC 8950 pairs report theirs the same way. See
[JSON API Reference](JSON-API-Reference#new-keys-in-600).

**Implementation**: IPv6 address family support

### RFC 4760 - Multiprotocol Extensions for BGP-4
**Status**: Fully Implemented

Core multiprotocol BGP (MP-BGP) specification enabling BGP to carry multiple address families:
- IPv4/IPv6 Unicast and Multicast
- VPNv4/VPNv6
- EVPN
- BGP-LS
- FlowSpec

**Changed in 6.0.0, visible to an unchanged peer:**

- MP_REACH_NLRI is now the first path attribute in the UPDATE, as RFC 7606 section 5.1
  requires. ExaBGP used to emit ORIGIN and AS_PATH ahead of it.
- An announcement and a withdrawal of the same family no longer share one UPDATE. RFC 7606
  section 5.1 forbids it. Withdrawals go first, so the withdraw-before-reannounce ordering
  the shared message used to give is preserved, and batching is unchanged: 200 prefixes are
  still two messages.
- A non-zero reserved octet in MP_REACH no longer ends the session. Section 3 says it
  "SHOULD be ignored upon receipt" and ExaBGP answered with a NOTIFICATION, which cost the
  peer every route in every family over one byte a future document may give meaning to.
- The remaining MP attribute errors answer 3/9 Optional Attribute Error rather than 3/0
  Unspecific, which is what section 7 asks for.

**Implementation**:
- `src/exabgp/bgp/message/update/attribute/mprnlri.py` (MP_REACH_NLRI)
- `src/exabgp/bgp/message/update/attribute/mpurnlri.py` (MP_UNREACH_NLRI)
- `src/exabgp/protocol/family.py` (AFI/SAFI definitions)

### RFC 5549 - Advertising IPv4 Network Layer Reachability Information with an IPv6 Next Hop
**Status**: Fully Implemented

Allows IPv4 prefixes to be advertised with IPv6 next hops (extended next-hop capability).

**Implementation**: `src/exabgp/bgp/message/open/capability/capability.py`

---

## Communities

### RFC 1997 - BGP Communities Attribute
**Status**: Implemented, on the ledger

Standard 32-bit BGP communities for route tagging and policy application.

**Format**: AS:Value (16-bit:16-bit)

ExaBGP parses, stores, renders and re-encodes the well-known values (NO_EXPORT,
NO_ADVERTISE, NO_EXPORT_SUBCONFED). Since 6.0.0 the outgoing RIB honours them on a route
received from a peer: such a route carrying NO_ADVERTISE is sent to no neighbour, NO_EXPORT
keeps it inside the AS and the confederation, and NO_EXPORT_SUBCONFED inside the Member-AS.
A route from the configuration or the API is sent whatever it carries, because the RFC
binds routes received, and `community no-export` on a route announced to a transit is how
an operator asks that transit not to propagate it.

**Fixed in 6.0.0:** each half of `<asn>:<value>` is now bounded at 16 bits. `community
1:65536` used to be accepted, overflow out of the value into the AS field, and announce
`2:0` to every peer: a community belonging to an AS you never named, with nothing saying a
number had been changed. `community 65536:1` came out of the parser as a Python traceback
rather than an error naming the line. The same fix applies to Large Communities, where each
of the three fields was checked against the 96 bit total instead of its own 32 bits.

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/`

### RFC 3765 - NOPEER Community for Border Gateway Protocol (BGP) Route Scope Control
**Status**: Fully Implemented

Well-known community (0xFFFFFF04) indicating routes should not be advertised to peers.

**Implementation**: Community attribute support

### RFC 4360 - BGP Extended Communities Attribute
**Status**: Fully Implemented

64-bit extended communities providing additional route tagging capabilities:
- Route Target (RT)
- Route Origin (RO)
- Traffic engineering
- Layer 2 attributes
- Encapsulation

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/extended/`

### RFC 5668 - 4-Octet AS Specific BGP Extended Community
**Status**: Fully Implemented

Extended communities supporting 4-byte ASNs.

**Implementation**: Extended community modules

### RFC 5701 - IPv6 Address Specific BGP Extended Community Attribute
**Status**: Fully Implemented

Extended communities using IPv6 addresses instead of IPv4.

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/extended/`

### RFC 7153 - IANA Registries for BGP Extended Communities
**Status**: Nothing to implement

The document contains no RFC 2119 keyword anywhere and binds IANA and the people requesting
codepoints, not implementations. It gets no ledger for that reason: recording its lowercase
"must" as a requirement level would be inventing normativity. ExaBGP follows its type
allocations.

**Implementation**: Extended community type definitions

### RFC 7999 - BLACKHOLE Community
**Status**: Fully Implemented

Well-known community (0xFFFF029A) for blackhole filtering, commonly used in DDoS mitigation.

**Implementation**: Community attribute support

### RFC 8092 - BGP Large Communities Attribute
**Status**: Fully Implemented

96-bit (12-byte) communities supporting large ASN values and flexible policy application.

**Format**: ASN:Value1:Value2 (32-bit:32-bit:32-bit)

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/large/`

---

## VPN and MPLS

### RFC 2385 - Protection of BGP Sessions via the TCP MD5 Signature Option
**Status**: Fully Implemented

TCP MD5 authentication for BGP sessions (80-byte password limit).

**Implementation**: `src/exabgp/reactor/network/tcp.py`, `src/exabgp/configuration/grammar/tree/neighbor.py`

### RFC 3107 - Carrying Label Information in BGP-4
**Status**: Fully Implemented

Obsoleted by **RFC 8277**, which is what the ledger tracks.

Enables BGP to carry MPLS label information for labeled unicast routes.

**Fixed in 6.0.0:** a conforming peer's withdraw could reset the session. RFC 8277 section
2.4 says the Compatibility field "MUST be ignored" on reception, and ExaBGP read those three
octets as a label, stopping only on the bottom-of-stack bit or on two specific sentinel
values. A withdraw carrying any other Compatibility value fell out of the label loop and got
a NOTIFICATION. The stack is now bounded by the NLRI length instead. This affected both
labelled unicast (SAFI 4) and VPN (SAFI 128). If you saw unexplained resets on a labelled
session with Cisco or Juniper kit, this is a likely cause.

**Implementation**: NLRI MPLS label support

### RFC 4364 - BGP/MPLS IP Virtual Private Networks (VPNs)
**Status**: Fully Implemented

Core L3VPN specification including:
- VPNv4/VPNv6 address families
- Route Distinguisher (RD) types: Type 0, Type 1, Type 2
- Route Target extended communities

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/ipvpn.py`
- `src/exabgp/protocol/family.py` (MPLS_VPN SAFI)

### RFC 4659 - BGP-MPLS IP Virtual Private Network (VPN) Extension for IPv6 VPN
**Status**: Fully Implemented

Extends L3VPN to support IPv6 (VPNv6).

**Implementation**: IPv6 VPN NLRI support

### RFC 4761 - Virtual Private LAN Service (VPLS) Using BGP for Auto-Discovery and Signaling
**Status**: Fully Implemented

BGP-based VPLS for Layer 2 VPN services.

**Implementation**:
- `src/exabgp/protocol/family.py` (VPLS SAFI)
- `src/exabgp/bgp/message/update/attribute/community/extended/l2info.py`

### RFC 4762 - Virtual Private LAN Service (VPLS) Using Label Distribution Protocol (LDP) Signaling
**Status**: Documented

LDP-based VPLS (related to BGP VPLS implementation).

### RFC 5512 - The BGP Encapsulation Subsequent Address Family Identifier (SAFI) and the BGP Tunnel Encapsulation Attribute
**Status**: Fully Implemented

Tunnel encapsulation for BGP routes (GRE, IPsec, etc.).

Obsoleted by **RFC 9012**, which is what the ledger tracks.

**Fixed in 6.0.0:** five bytes from a peer could end the session, and a tunnel TLV's framing
was only checked where a decoder for that tunnel type happened to exist, so for every tunnel
type but 15 the rule that a TLV ends where its last sub-TLV ends was unenforced. Both are
answered now, and an unrecognised sub-TLV is still carried through as section 13 requires.

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/extended/encapsulation.py`

### RFC 6514 - BGP Encodings and Procedures for Multicast in MPLS/BGP IP VPNs
**Status**: Fully Implemented

Multicast VPN (MVPN) support including:
- MVPN NLRI types
- PMSI (Provider Multicast Service Interface) tunnel attribute

**Implementation**:
- `src/exabgp/protocol/family.py` (MCAST_VPN SAFI)
- `src/exabgp/bgp/message/update/attribute/pmsi.py`

---

## EVPN (Ethernet VPN)

### RFC 7432 - BGP MPLS-Based Ethernet VPN
**Status**: Implemented, on the ledger

Several MUST-level requirements of RFC 7432 are about what a PE does when it originates a
route: setting the next hop to the advertising PE, carrying the ES-Import Route Target,
including the ESI Label extended community, using a Type 1 RD. ExaBGP announces what you tell
it to announce and derives none of these. Since 6.0.0 it knows the ESI Label and ES-Import
Route Target extended communities, and refuses to build an Ethernet Segment route whose RD is not of
type 1. The next hop rule is recorded as not applicable, because ExaBGP injects routes with
the next hop the operator writes. If you are driving EVPN through ExaBGP, your program
supplies these values.

EVPN encoding and decoding for Layer 2 VPN services:
- EVPN route types (1-5)
- Ethernet Segment Identifier (ESI)
- MAC/IP advertisement
- Inclusive multicast
- Ethernet auto-discovery

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/evpn/`
- `src/exabgp/bgp/message/update/attribute/community/extended/mac_mobility.py`

---

## FlowSpec

### RFC 5575 - Dissemination of Flow Specification Rules
**Status**: Fully Implemented

Obsoleted by **RFC 8955** (IPv4) and **RFC 8956** (IPv6), which are what the ledger tracks.
The fragment bitmask is now split per family, because RFC 8956 has no Don't Fragment bit and
the shared implementation reported IPv6 flows as carrying one.

BGP FlowSpec for distributing traffic filtering rules:
- IPv4/IPv6 FlowSpec
- Flow component matching (destination, source, protocol, port, etc.)
- Traffic filtering actions (rate-limit, redirect, mark, discard)

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/flow.py`
- `src/exabgp/protocol/family.py` (FLOW_IP, FLOW_VPN SAFIs)
- `src/exabgp/bgp/message/update/attribute/community/extended/traffic.py`

### RFC 7674 - Clarification of the Flowspec Redirect Extended Community
**Status**: Fully Implemented

Redirect to VRF using 4-octet AS numbers for FlowSpec.

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/extended/traffic.py`

---

## BGP-LS (Link State)

### RFC 7752 - North-Bound Distribution of Link-State and Traffic Engineering Information Using BGP
**Status**: Fully Implemented

BGP-LS for distributing IGP topology and TE information:
- Node descriptors and attributes
- Link descriptors and attributes
- Prefix descriptors and attributes
- OSPF and IS-IS topology information

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/bgpls/`
- `src/exabgp/bgp/message/update/attribute/bgpls/`
- `src/exabgp/protocol/family.py` (BGPLS, BGPLS_VPN SAFIs)

**Note**: Current implementation supports receive-only mode for BGP-LS advertisements.

Obsoleted by **RFC 9552**, which is what the ledger tracks. 6.0.0 adds the two Node
Descriptor checks section 5.2.1 asks for, no more than one instance of a sub-TLV and
ascending sub-TLV order, and stops refusing legal input the old validation rejected. An
ordering violation discards the NLRI, as section 8.2.2 asks, rather than resetting the
session.

**Related Support RFCs** (via BGP-LS):
- **RFC 2328** - OSPF Version 2
- **RFC 4915** - Multi-Topology Routing in OSPF
- **RFC 5120** - M-ISIS: Multi Topology (MT) Routing in Intermediate System to Intermediate Systems (IS-IS)
- **RFC 5130** - A Policy Control Mechanism in IS-IS Using Administrative Tags
- **RFC 5305** - IS-IS Extensions for Traffic Engineering
- **RFC 5307** - IS-IS Extensions in Support of Generalized Multi-Protocol Label Switching (GMPLS)
- **RFC 5340** - OSPF for IPv6
- **RFC 6119** - IPv6 Traffic Engineering in IS-IS
- **RFC 7794** - IS-IS Prefix Attributes for Extended IPv4 and IPv6 Reachability

---

## Segment Routing

### RFC 9514 - Border Gateway Protocol - Link State (BGP-LS) Extensions for Segment Routing over IPv6 (SRv6)
**Status**: Fully Implemented

Comprehensive SRv6 support via BGP-LS including:
- SRv6 SID Information TLV
- SRv6 Capabilities TLV
- SRv6 End.X SID TLV
- SRv6 LAN End.X SID TLV
- SRv6 Locator TLV
- SRv6 Endpoint Behavior
- SRv6 SID Structure

**Implementation**: `src/exabgp/bgp/message/update/attribute/bgpls/link/srv6*.py` and related SRv6 modules

**Related Support** (via Segment Routing):
- **RFC 3209** - RSVP-TE: Extensions to RSVP for LSP Tunnels (MPLS protocol mask)
- **RFC 5036** - LDP Specification (MPLS protocol mask)

---

## Error Handling and Administrative

### RFC 4456 - BGP Route Reflection: An Alternative to Full Mesh Internal BGP (IBGP)
**Status**: Fully Implemented

Route reflection for scalable iBGP deployments.

**Implementation**: `src/exabgp/bgp/message/update/attribute/` (ORIGINATOR_ID, CLUSTER_LIST)

### RFC 4486 - Subcodes for BGP Cease Notification Message
**Status**: Fully Implemented

Detailed subcodes for BGP Cease notifications.

**Implementation**: `src/exabgp/bgp/message/notification.py`

### RFC 6608 - Subcodes for BGP Finite State Machine Error
**Status**: Fully Implemented

Specific error subcodes for BGP FSM errors.

**Implementation**: `src/exabgp/bgp/message/notification.py`

### RFC 7606 - Revised Error Handling for BGP UPDATE Messages
**Status**: Implemented, on the ledger

Improved error handling using "treat-as-withdraw" approach instead of session reset.

This is the largest ledger in the tree, 51 binding requirements, and it is where most of
the 6.0.0 error handling work landed. A long list of malformed inputs which used to end the
session, costing the peer every route in every family, now withdraw the affected route
instead: a malformed community, a malformed BGP Prefix-SID, an MP_REACH with the wrong
attribute flags, a non-zero reserved octet in MP_REACH, a truncated tunnel encapsulation
TLV, a FlowSpec NLRI ExaBGP could not read back, two octets which crashed the MVPN decoder.
An empty FlowSpec NLRI used to decode to a filter with no component, which matches every
packet; it is treated as a withdrawal now.

**Implementation**: UPDATE message processing

### RFC 8203 - BGP Administrative Shutdown Communication
**Status**: Fully Implemented

Allows graceful shutdown with human-readable reason (128-byte limit for legacy).

**Implementation**:
- `src/exabgp/bgp/message/notification.py`

### RFC 9003 - Extended BGP Administrative Shutdown Communication
**Status**: Fully Implemented

Extended shutdown communication supporting 255-byte messages (UTF-8 multibyte characters).

**Implementation**: `src/exabgp/bgp/message/notification.py`

---

## Operational Features

### RFC 5396 - Textual Representation of Autonomous System (AS) Numbers
**Status**: Fully Implemented

Standard textual format for AS numbers (asplain and asdot formats).

**Implementation**: AS number parsing and display

### RFC 7311 - The Accumulated IGP Metric Attribute for BGP
**Status**: Fully Implemented

AIGP (Accumulated IGP) metric attribute for maintaining IGP metrics across AS boundaries.

**Implementation**: `src/exabgp/bgp/message/update/attribute/aigp.py`

---

## Internet Drafts

### draft-ietf-idr-operational-message-00 - BGP OPERATIONAL Message
**Status**: Partially Implemented

Experimental operational messages for BGP state and statistics exchange.

**Implementation**: `src/exabgp/bgp/message/open/capability/operational.py`

### draft-walton-bgp-hostname-capability - BGP Hostname Capability
**Status**: Implemented

Allows BGP speakers to exchange hostname information (capability code 0x49).

**Implementation**: `src/exabgp/bgp/message/open/capability/hostname.py`

### draft-abraitis-bgp-version-capability - BGP Software Version Capability
**Status**: Implemented

Allows BGP speakers to exchange software version information (capability code 0x4B).

**Implementation**: `src/exabgp/bgp/message/open/capability/software.py`

### draft-ietf-idr-bgp-extended-messages - Extended Message Support for BGP
**Status**: Implemented

Support for BGP messages larger than 4096 bytes (capability code 0x06).

**Implementation**: `src/exabgp/bgp/message/open/capability/capability.py`

### draft-mpmz-bess-mup-safi - BGP Extensions for MUP
**Status**: Implemented

Mobile User Plane (MUP) SAFI support for 5G networks (SAFI 85).

**Implementation**: `src/exabgp/protocol/family.py`

---

## Implementation Statistics

The counts below are of the RFCs listed on this page, which is a count of documents ExaBGP
has code for. It is not a compliance measure and never was. For a measure, read
[doc/RFC_COMPLIANCE.md](https://github.com/Exa-Networks/exabgp/blob/main/doc/RFC_COMPLIANCE.md),
which counts sentences and names the ones that fail.

- **Total RFCs with implementation**: 55+
- **Of those, with a checked requirement ledger**: 31, and one Internet Draft
- **Core BGP RFCs**: 8
- **Capability RFCs**: 9
- **Community RFCs**: 7
- **VPN/MPLS RFCs**: 9
- **Advanced Features**: EVPN, FlowSpec, BGP-LS, SRv6, MVPN
- **Internet Drafts**: 5+

---

## Implementation Notes

### Key Design Features

1. **No FIB Manipulation**: ExaBGP implements the BGP protocol and provides APIs for external process communication, but does not manipulate the Forwarding Information Base.

2. **Comprehensive Address Family Support**:
   - IPv4/IPv6 Unicast and Multicast
   - VPNv4/VPNv6 (L3VPN)
   - EVPN (Layer 2 VPN)
   - FlowSpec (IPv4/IPv6/VPN variants)
   - BGP-LS (topology distribution)
   - VPLS
   - MVPN
   - MUP

3. **Modern BGP Extensions**:
   - 4-byte ASN support
   - ADD-PATH capability
   - Graceful restart
   - Enhanced route refresh
   - Extended message support
   - SRv6 for segment routing

4. **Production-Ready Error Handling**:
   - RFC 7606 treat-as-withdraw
   - Detailed notification subcodes
   - Graceful shutdown with communication

### Testing and Validation

ExaBGP's RFC compliance is validated through:
- The requirement ledger, `qa/rfc/` plus `./qa/bin/check_rfc_compliance`, which is the only
  one of these that tells you which sentence of which RFC a test proves. Every quoted
  requirement is checked against the RFC as published, and the number of untested binding
  requirements per RFC is ratcheted: it may fall and may not rise
- Functional tests for BGP message encoding/decoding (`qa/bin/functional`), which run real
  sessions against recorded wire captures
- Configuration parsing tests (`qa/bin/parsing`)
- Unit tests with coverage (`pytest`)
- Real-world deployments in production networks

### Future Enhancements

The ExaBGP team continues to track and implement new BGP specifications as they are standardized by the IETF. For the latest developments, see the [CHANGELOG](https://github.com/Exa-Networks/exabgp/blob/main/doc/CHANGELOG.rst), and for what is owed rather than what is done, the gap entries in [doc/RFC_COMPLIANCE.md](https://github.com/Exa-Networks/exabgp/blob/main/doc/RFC_COMPLIANCE.md).

---

## Contributing

Found an RFC that should be listed or noticed incorrect information? Please open an issue or pull request on the [ExaBGP GitHub repository](https://github.com/Exa-Networks/exabgp).

## References

- [IETF BGP Working Group](https://datatracker.ietf.org/wg/idr/)
- [BGP Parameters - IANA Registry](https://www.iana.org/assignments/bgp-parameters/)
- [ExaBGP Documentation](https://github.com/Exa-Networks/exabgp/wiki)

---

