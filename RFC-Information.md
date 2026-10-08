# ExaBGP RFC Implementation

This document lists all RFC (Request for Comments) specifications implemented in ExaBGP, organized by functional area, and points at where each one lives in the source.

**Last Updated**: 2026-10-08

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

**For the forty-nine RFCs and five Internet Drafts in the ledger, this page is no longer the best source. Read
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

It currently covers 49 RFCs and five Internet Drafts, and all 393 of their binding
requirements are proven by a named test. What is still owed is not hidden: each gap left is
listed with the reason it is not met, most of them in the multisession draft and the others
in the link-local next hop draft and RFC 4271, 6515, 7607, 9085 and 9136, and a gap can be demonstrated by a test which is
expected to fail, so the day the behaviour arrives the suite says so. A requirement which never applied to ExaBGP at all,
because it does not touch the FIB and re-advertises nothing, is recorded separately from
one we owe and do not meet.

What that buys you as an operator is a straight answer to "does ExaBGP do X", per sentence
of the RFC, which you can check yourself rather than take on trust. The
`Status: Fully Implemented` lines below predate it and are coarser: they were written by
reading the code rather than the document, and several were wrong. The ones the ledger
contradicts have been corrected, but treat the rest as a rough guide.

In the ledger today: RFC 1997, 2545, 2918, 4271, 4360, 4364, 4456, 4486, 4659, 4684, 4724,
4760, 4761, 4798, 5065, 5082, 5307, 5492, 5668, 6074, 6286, 6514, 6515, 6608, 6793, 7311,
7313, 7432, 7606, 7607, 7911, 8092, 8277, 8654, 8669, 8950, 8955, 8956, 9003, 9012, 9072,
9085, 9136, 9234, 9252, 9514, 9552, 9774 and 9830, and draft-abraitis-bgp-version-capability-18,
draft-ietf-idr-bgp-multisession-07, draft-ietf-idr-linklocal-capability-06,
draft-ietf-idr-operational-message-00 and draft-mpmz-bess-mup-safi-05. The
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
  one of them used to lose routes for it. The Partial bit is ignored on receipt too, as RFC
  7606 3(c) asks: an ORIGIN with it set was treated as withdrawn.
- Path attributes are sent in ascending type order (section 5), MP_REACH_NLRI and
  MP_UNREACH_NLRI first, AS4_PATH, AS4_AGGREGATOR and OTC included, and no attribute goes
  out twice. `attribute [ ... ]` refuses the codes ExaBGP builds itself, 14, 15, 17 and 18,
  because a raw copy was sent beside the real one.
- A route whose next hop is an address of the peer it is sent to is refused by the
  configuration (section 5.1.3). From the API that peer is skipped with a warning, and the
  other peers selected still get the route.
- A connection collision in OpenSent is decided once the OPEN of the new connection is read
  (section 6.8), comparing BGP Identifiers and then AS numbers (RFC 6286). Every new
  connection used to replace ours.
- The keepalive interval and the connection retry delay are jittered by a factor between
  0.75 and 1 (section 10), and sending an UPDATE restarts the keepalive timer as a KEEPALIVE
  does (section 8.2.2), where a KEEPALIVE used to go out every interval whatever was sent.
- An OPEN with octets after its Optional Parameters is refused with 2/0 OPEN Message Error
  (section 4.1 allows no padding after the message). They were ignored.
- The withdrawn routes of an UPDATE are processed before its NLRI (section 9), so a peer at
  its `prefix-limit` which replaces one prefix by another in one UPDATE is not cut off.
- Routes which differ only by their Path Identifier are one route to a peer which did not
  negotiate ADD-PATH for the family (section 9.2): the first is sent, another takes its place
  when it is withdrawn, and the prefix is withdrawn only with the last.
- A peer of a passive range is not sent a route whose next hop is its own address, with a
  warning (section 5.1.3). Earlier 6.0.0 snapshots only checked the first address of the
  range.

**Recorded gap:** section 5.1.2 wants the AS_PATH sent to an external peer to start with our
own AS. ExaBGP sends the AS_PATH it is given, and since 6.0.0 logs a warning when it does not
start with our AS (`as-path [ ]` included). A strict-xfail test demonstrates the gap.

**Implementation**: Core protocol implementation across all modules.

### RFC 5065 - Autonomous System Confederations for BGP
**Status**: Implemented since 6.0.0 (issue #96), on the ledger

A neighbor `confederation { identifier; members; }` block makes ExaBGP a member of a
confederation, with `local-as` as its Member-AS. The OPEN carries the identifier to a peer
outside and the Member-AS to a peer inside; a route with no AS_PATH gets the one section 4.1
gives an originated route; LOCAL_PREF is sent to the other members; confederation segments
never reach a peer outside; and confederation segments from outside, or a path from another
member not starting with an AS_CONFED_SEQUENCE, are treated as withdrawn. Confederation
segments from an external neighbour are treated as withdrawn without a `confederation` block
too (section 5), where earlier 6.0.0 snapshots accepted them. The rules for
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
**Status**: Implemented, on the ledger

Allows BGP speakers to request re-advertisement of routes without tearing down the session.

**Changed in 6.0.0:** a ROUTE-REFRESH is sent only to a peer which advertised the
capability, and only for the families the session negotiated. ExaBGP used to send one once
its own configuration enabled route refresh, whatever the peer had said. The API answers
error when no selected peer can take the request. A ROUTE-REFRESH, BoRR or EoRR received for
a family the session did not negotiate is logged and ignored.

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
route. Each removal reaches the API as a withdrawal. A family the new session did not
negotiate loses its stale routes once it is established, as the End-of-RIB which would remove
them is ignored for such a family. A session ended by a NOTIFICATION keeps nothing. Before 6.0.0, an API client watching a peer restart saw a withdrawal of every route
followed by a re-announcement of the same prefixes.

One more thing changed in 6.0.0. The Restart State bit used to be set on every OPEN for the
life of the process, telling every peer on every reconnection that our speaker had
restarted. It is now cleared once a session has been established, so a TCP reset or an
expired hold timer no longer claims a restart. The first OPEN of a process still sets it,
deliberately: nothing on the box can tell a fresh start from a restart, and the cheap way
to be wrong is the one which does not cost a peer the routes it was holding.

A peer which advertised Graceful Restart and connects again while its session is still
established now replaces that session (section 4.2), where the new connection used to be
refused. The new connection is held until it has sent an OPEN the session would accept:
only then is the old session closed, without a NOTIFICATION, and its routes kept as stale.
A connection which never sends a valid OPEN changes nothing, so a TCP handshake from the
peer's address cannot reset the session; the ledger records this wait as a deliberate
deviation from section 5. Our OPEN is sent first on such a connection, so a peer waiting
for it does reconnect. On consecutive restarts, routes still stale from the previous one are
deleted rather than marked again, and the End-of-RIB is recognised from the message as sent,
so an UPDATE left empty by discarded content no longer ends a restart early.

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
**Status**: Implemented, on the ledger

Relaxes BGP identifier requirements for AS-wide uniqueness.

**Fixed in 6.0.0:** a connection collision between two speakers with the same BGP Identifier
is decided by AS number, as section 2.3 asks. Until then equal identifiers always kept the
peer's connection.

**Implementation**: `src/exabgp/bgp/message/open/capability/negotiated.py`

### RFC 7313 - Enhanced Route Refresh Capability for BGP-4
**Status**: Implemented, on the ledger

Adds Beginning-of-Route-Refresh (BoRR) and End-of-Route-Refresh (EoRR) markers.

A BoRR marks the peer's routes of that family stale and the EoRR removes those not sent
again; since 6.0.0 each route an EoRR removes reaches the API as a withdrawal. Routes kept
stale for a Graceful Restart and routes marked by a BoRR are tracked apart, so neither end
marker removes the other's. When ExaBGP keeps no Adj-RIB-Out it has nothing to replay, and
sends no BoRR and no EoRR.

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

### RFC 8654 - Extended Message Support for BGP
**Status**: Implemented, on the ledger

Support for BGP messages larger than 4096 bytes, up to 65535 (capability code 6).

**Fixed in 6.0.0:** the size ExaBGP accepts follows its own advertisement, as section 4
asks. It used to rise only when both sides had advertised the capability, and a session
with no `local-as` (mirroring the peer's AS) kept 4096 octets for its whole life.

**Implementation**: `src/exabgp/bgp/message/open/capability/extended.py`

### RFC 9072 - Extended Optional Parameters Length for BGP OPEN Message
**Status**: Implemented, on the ledger

Extends BGP OPEN message to support longer optional parameters (>255 bytes).

**Fixed in 6.0.0:** the extended encoding is recognised by the parameter type of 255, whatever
the length octet before it. Only a length octet of 255 used to be looked at, so a peer using
another value had its OPEN refused with 2/4.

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
ingress procedure of section 5 asks. An OTC naming a Member-AS of our confederation is sent
as the confederation identifier to a peer outside it. A Role value RFC 9234 does not assign
is a mismatch only when ExaBGP advertises a role itself; it used to close the session
whatever the configuration.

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

**Changed in 6.0.0:** the `local-link-local` address is added after a global next hop only when
that next hop is the session's own local address (`next-hop self`, or written out) and the
session is one hop away. Section 3 includes it only when the speaker shares a subnet with the
next hop and the peer, which ExaBGP knows of its own address alone; earlier 6.0.0 snapshots
added it to a third party's next hop as well.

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
  Unspecific, which is what section 7 asks for. An empty MP_REACH_NLRI or MP_UNREACH_NLRI,
  one whose length runs past the attributes, and one whose header is cut short are among
  them (RFC 7606 3(j) and 5.3): earlier 6.0.0 snapshots treated one sent beside an IPv4 NLRI
  field as withdraw, and answered one alone with 3/1.
- A malformed NEXT_HOP attribute in an UPDATE whose only routes are in MP_REACH_NLRI is
  ignored (section 3): those routes carry their own next hop, and earlier 6.0.0 snapshots
  withdrew them.

**Implementation**:
- `src/exabgp/bgp/message/update/attribute/mprnlri.py` (MP_REACH_NLRI)
- `src/exabgp/bgp/message/update/attribute/mpurnlri.py` (MP_UNREACH_NLRI)
- `src/exabgp/protocol/family.py` (AFI/SAFI definitions)

### RFC 5549 - Advertising IPv4 Network Layer Reachability Information with an IPv6 Next Hop
**Status**: Fully Implemented

Allows IPv4 prefixes to be advertised with IPv6 next hops (extended next-hop capability).
Obsoleted by **RFC 8950**, which is what the ledger tracks.

**Changed in 6.0.0:** each entry of the capability says what its sender accepts (RFC 8950
section 4). ExaBGP accepts an IPv6 next hop for every family its own OPEN offered, whatever
the peer's says, where it needed both and refused the route with a NOTIFICATION otherwise;
what it sends still needs both. The capability is not sent when it has no family to list,
where it went out empty. See
[IPv6 Next-Hop for IPv4 Routes](IPv6-Unicast#ipv6-next-hop-for-ipv4-routes-rfc-5549).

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

**Changed in 6.0.0:** extended communities are decoded by their whole type, ignoring only the
transitive bit. Types which shared a class with an unrelated one (Source AS, BGP Data
Collection, L2VPN Identifier, Route Aggregation) are shown as hex instead of as a traffic
mark, redirect or rate, and a value those classes could not read no longer withdraws the
route. Redirect to an IPv4 address (0x8108) is decoded, and `redirect:<ipv4>:<n>` and
`redirect:<large asn>:<n>` (or `redirect:<asn>L:<n>`) build the 0x8108 and 0x8208 forms.

**Implementation**: `src/exabgp/bgp/message/update/attribute/community/extended/`

### RFC 5668 - 4-Octet AS Specific BGP Extended Community
**Status**: Fully Implemented

Extended communities supporting 4-byte ASNs.

**Implementation**: Extended community modules

### RFC 5701 - IPv6 Address Specific BGP Extended Community Attribute
**Status**: Fully Implemented

Extended communities using IPv6 addresses instead of IPv4.

Since 6.0.0 the non-transitive ones (attribute 25) are removed towards external peers, as
non-transitive extended communities of attribute 16 already were.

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

**Changed in 6.0.0:** a labelled unicast or VPN route is withdrawn with one Compatibility field
of 0x800000 in place of its labels, whatever the Multiple Labels Capability says (RFC 8277
2.4). It was withdrawn with its label stack, which a receiver reads as part of the prefix once
there is more than one label.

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
**Status**: Implemented, on the ledger

BGP-based VPLS for Layer 2 VPN services.

**Changed in 6.0.0:** only the C and S control flags of an l2info extended community may be
set, as section 3.2.4 asks of the other bits. The configuration and the API refuse an l2info
with any other control bit, and a received one is reported with the two defined flags only.
The raw `0x800A...` form is still sent as written, and so is a community passed on from a
peer.

**Implementation**:
- `src/exabgp/protocol/family.py` (VPLS SAFI)
- `src/exabgp/bgp/message/update/attribute/community/extended/l2info.py`

### RFC 6074 - Provisioning, Auto-Discovery, and Signaling in Layer 2 Virtual Private Networks (L2VPNs)
**Status**: Not implemented, on the ledger for one rule

ExaBGP does not implement BGP-AD. Since 6.0.0 a 12 octet VPLS NLRI, which is a BGP-AD NLRI
(an RD and a four octet VSI-ID), is logged and skipped, and the NLRI after it in the same
MP_REACH_NLRI is decoded, using the length to tell the two apart as section 7 suggests. It
used to reset the session, so a peer running BGP-AD alongside VPLS could not keep one up.
Only the 12 octet length is skipped: any other VPLS NLRI shorter than 17 octets resets the
session with 3/10 (RFC 7606 5.3), where earlier 6.0.0 snapshots skipped every length below 17.

**Implementation**: `src/exabgp/bgp/message/update/nlri/vpls.py`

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

**Changed in 6.0.0:** a PMSI Tunnel attribute with an undefined tunnel type, or an identifier
of the wrong size for its type, makes the route treat-as-withdraw.

**Implementation**:
- `src/exabgp/protocol/family.py` (MCAST_VPN SAFI)
- `src/exabgp/bgp/message/update/attribute/pmsi.py`

### RFC 6515 - IPv4 and IPv6 Infrastructure Addresses in BGP Updates for Multicast VPN
**Status**: Implemented, on the ledger, with one gap

Either MCAST-VPN AFI takes a next hop of 4 or 16 octets, and the length decides the
protocol: IPv4 MCAST-VPN accepts an IPv6 next hop since 6.0.0, and an IPv4 next hop under
AFI 2 is sent as four octets. An announced Intra-AS I-PMSI, S-PMSI or Leaf A-D route whose
Originating Router's IP is neither 4 nor 16 octets is refused; it used to be kept as opaque
bytes.

**Recorded gap:** section 4.2 wants the tunnel identifier of the PMSI Tunnel attribute to be
of the same family as the next hop. The attribute is decoded without the next hop, so this
is not checked, and a strict-xfail test demonstrates it.

**Implementation**: `src/exabgp/bgp/message/update/nlri/mvpn/`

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

**Fixed in 6.0.0:** the sticky flag of the MAC Mobility extended community is its low-order
bit, as section 7.7 defines it.

**Implementation**:
- `src/exabgp/bgp/message/update/nlri/evpn/`
- `src/exabgp/bgp/message/update/attribute/community/extended/mac_mobility.py`

---

## FlowSpec

### RFC 5575 - Dissemination of Flow Specification Rules
**Status**: Fully Implemented

Obsoleted by **RFC 8955** (IPv4) and **RFC 8956** (IPv6), which are what the ledger tracks.
The fragment bitmask is now split per family, because RFC 8956 has no Don't Fragment bit and
the shared implementation reported IPv6 flows as carrying one. A `fragment` given as a number
which sets a bit the family does not define is refused (RFC 8955 4.2.2.12, RFC 8956 3.6), and
flags joined with `+` are OR-ed: `syn+syn` used to be sent as `rst`. With `flow-validation`, a
flow route sent again which is not feasible replaces the one received before it (RFC 4271 9).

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

**Changed in 6.0.0:** a 0x8208 redirect whose AS is below 65536 is printed, and given to the
API, as `redirect:<asn>L:<number>`, and the flow `redirect <asn>L:<number>` action builds it
(RFC 8955 7.4). It was printed as the two octet AS form, which reads back as 0x8008.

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
session. The TLV order is checked in every NLRI type ExaBGP decodes, and a malformed NLRI
inside a correctly framed one is dropped on its own, in MP_REACH_NLRI and MP_UNREACH_NLRI
alike. Protocol-ID 4 is Direct and 5 Static, as RFC 9552 assigns them; 227, which
ExaBGP used to call Static, is kept for freertr. The SRv6 SID NLRI keeps its Route
Distinguisher.

### RFC 9085 - BGP-LS Extensions for Segment Routing
**Status**: On the ledger, with recorded gaps

Every requirement of this RFC ExaBGP's decoder meets is a SHOULD, so the ledger has no
binding entry. Since 6.0.0 an Adj-SID or LAN Adj-SID SID is read by its length, a three
octet label is masked to 20 bits and written in the rightmost bits (it used to read back 16
times larger), a Prefix Attribute Flags field longer than one octet is kept, and an SR
Capabilities SID/Label sub-TLV of the wrong size is refused.

**Recorded gaps:** the flags of the Adjacency SID, LAN Adjacency SID, Prefix SID and Prefix
Attribute Flags TLVs are named with the IS-IS layout whatever the Protocol-ID of the NLRI
(sections 2.2.1, 2.2.2, 2.3.1 and 2.3.2), because the attribute decoder cannot see the NLRI it
arrived with. An OSPF flag is therefore reported under an IS-IS name. Strict-xfail tests
demonstrate all four.

**Related Support RFCs** (via BGP-LS):
- **RFC 2328** - OSPF Version 2
- **RFC 4915** - Multi-Topology Routing in OSPF
- **RFC 5120** - M-ISIS: Multi Topology (MT) Routing in Intermediate System to Intermediate Systems (IS-IS)
- **RFC 5130** - A Policy Control Mechanism in IS-IS Using Administrative Tags
- **RFC 5305** - IS-IS Extensions for Traffic Engineering
- **RFC 5307** - IS-IS Extensions in Support of Generalized Multi-Protocol Label Switching (GMPLS), on the ledger for its Link Protection Type bits, which were read in the wrong order until 6.0.0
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

**Fixed in 6.0.0:** the O-flag of the SRv6 Capabilities TLV is read from its own bit and
reported as 0 or 1. It was read from a reserved bit, so a peer setting the O-flag was shown
without it.

**Implementation**: `src/exabgp/bgp/message/update/attribute/bgpls/link/srv6*.py` and related SRv6 modules

### RFC 9252 - BGP Overlay Services Based on Segment Routing over IPv6 (SRv6)
**Status**: Implemented, on the ledger

The SRv6 L3 and L2 Service TLVs of the BGP Prefix-SID attribute. Since 6.0.0 a malformed
Service TLV makes the route treat-as-withdraw, as section 7 asks; it used to discard the
attribute and keep the route with no Service SID. A repeated Service TLV is ignored after
the first, and a SID Structure whose value is not six octets is kept as an unknown
sub-sub-TLV rather than losing the whole attribute. Best path selection is not applicable:
ExaBGP hands every path to the API.

**Implementation**: `src/exabgp/bgp/message/update/attribute/sr/`

### RFC 9830 - Advertising Segment Routing Policies in BGP
**Status**: Implemented, on the ledger

The SR Policy SAFI (73) and its Tunnel Encapsulation attribute. Since 6.0.0 an SR Policy
route must carry the NO_ADVERTISE community or a Route Target in IPv4-address format, and a
Tunnel Encapsulation attribute (section 4.2.1). The configuration refuses one without them,
and `sr-policy` now takes `community [ ... ]` and `extended-community [ ... ]`, which it
used to ignore. A received update missing either is treat-as-withdraw, and this includes an
update from an external peer whose Tunnel Encapsulation the default
`tunnel-encapsulation auto` removed (RFC 9012 section 11): set `tunnel-encapsulation accept`
to receive SR Policy over eBGP. Either AFI accepts a 4, 16 or 32 octet next hop, and an
IPv4 next hop under AFI 2 is sent as four octets. The configuration also refuses a second
`preference`, `binding-sid`, `enlp`, `priority`, `policy-name` or `candidate-path-name`
(section 2.4), a `binding-sid mpls` label from 0 to 15 (section 2.4.2), and an
`endpoint-behavior` whose four lengths total more than 128 bits (section 2.4.4.2.4).

**Implementation**: `src/exabgp/bgp/message/update/nlri/sr_policy.py`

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

**Changed in 6.0.0:** `teardown` and `disable` send their Cease when Graceful Restart is
negotiated. The session used to be closed silently, so the peer kept our routes as stale.

`prefix-limit` counts address prefixes (section 4): with ADD-PATH, the paths of one prefix
count once until the last of them is withdrawn. The withdrawals of an UPDATE are counted
before its announcements, and with `flow-validation` a flow route counts once it becomes
feasible and stops counting when it no longer is.

**Implementation**: `src/exabgp/bgp/message/notification.py`

### RFC 6608 - Subcodes for BGP Finite State Machine Error
**Status**: Implemented, on the ledger

Specific error subcodes for BGP FSM errors.

**Changed in 6.0.0:** an OPEN received in Established is answered 5/3; it used to be dropped
without a word. The 5/1 and 5/2 sent in OpenSent and OpenConfirm carry the type of the
unexpected message in the Data field, where there used to be a sentence or nothing.

**Implementation**: `src/exabgp/bgp/message/notification.py`

### RFC 7606 - Revised Error Handling for BGP UPDATE Messages
**Status**: Implemented, on the ledger

Improved error handling using "treat-as-withdraw" approach instead of session reset.

This is the largest ledger in the tree, 52 binding requirements, and it is where most of
the 6.0.0 error handling work landed. A long list of malformed inputs which used to end the
session, costing the peer every route in every family, now withdraw the affected route
instead: a malformed community, a malformed BGP Prefix-SID, an MP_REACH with the wrong
attribute flags, a non-zero reserved octet in MP_REACH, a truncated tunnel encapsulation
TLV, a FlowSpec NLRI ExaBGP could not read back, two octets which crashed the MVPN decoder.
An empty FlowSpec NLRI used to decode to a filter with no component, which matches every
packet; it is treated as a withdrawal now.

Section 6 asks for an error log naming the NLRI and holding the UPDATE. An UPDATE with a
malformed attribute treated as withdraw, discarded or ignored, or whose routes are withdrawn
for a missing mandatory attribute or a rejected AS_PATH, is logged once, as an error
(`update.malformed`), with the reason, its NLRI and the message in hex. Some of these were
logged at debug level or not at all. See [Attribute Reference](Attribute-Reference#overview).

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
**Status**: Implemented, on the ledger

AIGP (Accumulated IGP) metric attribute for maintaining IGP metrics across AS boundaries.

**Changed in 6.0.0:** `aigp` in a neighbour's capability block is AIGP_SESSION, and when it
is not set the attribute is enabled on iBGP sessions and towards members of our
confederation, sent and accepted, and disabled on eBGP (section 3.3). It used to be sent on
iBGP but discarded on receipt, and `aigp false` did not stop it being sent. An AIGP received
on a disabled session is ignored and logged once. A malformed AIGP is discarded and the route
kept, an AIGP at its maximum value is treated as malformed (section 3.2), and the
configuration refuses `aigp 18446744073709551615`. TLVs other than the first AIGP TLV are
passed along.

**Implementation**: `src/exabgp/bgp/message/update/attribute/aigp.py`

### RFC 5082 - The Generalized TTL Security Mechanism (GTSM)
**Status**: Implemented, on the ledger

`incoming-ttl` is the lowest TTL accepted from the peer and `outgoing-ttl` the TTL sent
with. With `incoming-ttl` and no `outgoing-ttl` ExaBGP sends with 255, as section 3 asks;
when both are set `outgoing-ttl` wins, a divergence the ledger records. The inbound check is
installed on Linux and FreeBSD.

**Changed in 6.0.0:** the minimum is checked on each accepted connection once it is matched
to its neighbour, and never set on the listening socket, which every neighbour on one
address and port shares. The last neighbour configured used to decide for all of them, and a
connection reaching the global listener was not checked at all. On Linux the TTL of the
connection's SYN is read back from the kernel. FreeBSD keeps no SYN, so there the listening
socket carries the minimum when every neighbour which can connect to it asks for the same
one, and none, with the warning `listener.ttl.minimum.unset`, when they differ. See
[Security Hardening](Security-Hardening).

**Implementation**: `src/exabgp/reactor/network/tcp.py`, `src/exabgp/reactor/listener.py`

---

## Internet Drafts

### draft-ietf-idr-operational-message-00 - BGP OPERATIONAL Message
**Status**: Partially Implemented, on the ledger

Experimental operational messages for BGP state and statistics exchange.

Since 6.0.0 an OPERATIONAL message is sent only to a peer whose session negotiated the
capability (section 3.1); the API answers error for one which did not. The ledger entry has
no test yet.

**Implementation**: `src/exabgp/bgp/message/open/capability/operational.py`

### draft-walton-bgp-hostname-capability - BGP Hostname Capability
**Status**: Implemented

Allows BGP speakers to exchange hostname information (capability code 0x49).

**Implementation**: `src/exabgp/bgp/message/open/capability/hostname.py`

### draft-abraitis-bgp-version-capability-18 - BGP Software Version Capability
**Status**: Implemented, on the ledger

Allows BGP speakers to exchange software version information (capability code 0x4B). It is
off unless `software-version` is enabled on the neighbour.

**Changed in 6.0.0:** the capability is sent in the current format, the version string with
no length octet of its own, cut to 64 octets. Both formats are accepted, and an empty or
undecodable value is ignored where it used to refuse the session. The older format is
recognised by its length octet only when that octet is below 32, a control character, so a
version string whose first character happens to equal the length of the rest ("0" then 48
octets) is shown whole.

**Implementation**: `src/exabgp/bgp/message/open/capability/software.py`

The extended message draft was published as RFC 8654, listed under
[BGP Capabilities](#rfc-8654---extended-message-support-for-bgp).

### draft-mpmz-bess-mup-safi-05 - BGP Extensions for MUP
**Status**: Implemented, on the ledger

Mobile User Plane (MUP) SAFI support for 5G networks (SAFI 85).

**Changed in 6.0.0:** a Type 1 Session Transformed route is sent with its Source Address
Length octet, 0 when it has no source, as -05 encodes it; the -02 form without it is still
accepted, a deliberate leniency the ledger records. A TEID of 0 is malformed: the
configuration and the API refuse it, and a received route carrying one is withdrawn (Type 1)
or skipped (Type 2). Route types and architectures the draft does not define are ignored
rather than passed to the API, and a malformed MUP route is skipped, or withdrawn when its
key is intact, instead of resetting the session. The prefix of an ISD or a Type 1 Session
Transformed route must be of the family of the route and no longer than its address, 32 bits
for IPv4 and 128 for IPv6 (sections 3.1.1 and 3.1.3); the configuration refuses any other.

**Implementation**: `src/exabgp/protocol/family.py`

### draft-ietf-idr-linklocal-capability-06 - Link-Local Next Hop Capability for BGP
**Status**: Implemented since 6.0.0, on the ledger, with one gap

The Link-Local Next Hop capability (code 77) lets an IPv6 route carry a link-local next hop
on its own, 16 octets, where RFC 2545 wants a global one first. `link-local-nexthop enable;`
in the `capability` block advertises it. ExaBGP has no interface table, so a session is taken
to be one hop away unless `outgoing-ttl` is above one.

What the session can not carry is withheld rather than sent: a link-local next hop is refused
by the configuration and the API for a neighbour more than one hop away (section 4), and a
route with one is not sent, with a warning, when the peer did not advertise the capability
(section 2). An IPv4 route with a link-local next hop is sent as 32 octets, the unspecified
address then the link-local one, unless both this capability and the Extended Next Hop
Encoding were negotiated (section 5). Earlier 6.0.0 snapshots raised an error when such a
route was encoded, which reset the session again on every reconnection.

**Recorded gap:** section 6 has a malformed Next Hop field treated as withdraw. A 32 octet next
hop whose second address is not link-local is decoded as it is rather than found malformed.

See [Link-Local Next Hop](Neighbor-Configuration#link-local-next-hop-600).

**Implementation**: `src/exabgp/bgp/message/open/capability/linklocal.py`,
`src/exabgp/bgp/message/update/nlri/collection.py`

---

## Implementation Statistics

The counts below are of the RFCs listed on this page, which is a count of documents ExaBGP
has code for. It is not a compliance measure and never was. For a measure, read
[doc/RFC_COMPLIANCE.md](https://github.com/Exa-Networks/exabgp/blob/main/doc/RFC_COMPLIANCE.md),
which counts sentences and names the ones that fail.

- **Total RFCs with implementation**: 55+
- **Of those, with a checked requirement ledger**: 49, and five Internet Drafts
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

