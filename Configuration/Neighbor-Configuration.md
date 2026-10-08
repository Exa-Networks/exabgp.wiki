# Neighbor Configuration

**Complete reference for configuring BGP neighbors in ExaBGP**

---

## Table of Contents

- [Overview](#overview)
- [Basic Neighbor Configuration](#basic-neighbor-configuration)
- [Required Parameters](#required-parameters)
- [Optional Parameters](#optional-parameters)
- [iBGP vs eBGP Configuration](#ibgp-vs-ebgp-configuration)
- [Confederations](#confederations-600)
- [Family Declarations](#family-declarations)
- [TCP Settings](#tcp-settings)
- [Timers and Keepalives](#timers-and-keepalives)
- [Capabilities Negotiation](#capabilities-negotiation)
- [Multiple Neighbors](#multiple-neighbors)
- [Common Neighbor Patterns](#common-neighbor-patterns)
- [Common Mistakes](#common-mistakes)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

---

## Overview

A **neighbor** is a BGP peer that ExaBGP establishes a session with. Each neighbor configuration defines:

- **Session parameters**: Router ID, AS numbers, addresses
- **Transport settings**: TCP MD5, TTL, ports
- **Protocol features**: Address families, capabilities
- **API integration**: Which processes to attach
- **Static routes**: Optionally announce static routes

**Basic neighbor structure:**

```ini
neighbor <peer-ip> {
    # Session parameters
    router-id <id>;
    local-address <ip>;
    local-as <asn>;
    peer-as <asn>;

    # Optional configuration
    family { ... }
    capability { ... }
    api { ... }
    static { ... }
}
```

---

## Basic Neighbor Configuration

### Minimal Configuration

A simple neighbor configuration gives 4 parameters:

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}
```

This creates:
- An eBGP session (different AS numbers)
- Every address family ExaBGP knows (no `family` block)
- Standard timers (hold-time: 180s)
- No API integration
- No static routes

---

### Production Configuration

A more realistic production configuration:

```ini
neighbor 192.168.1.1 {
    # Identity
    description "Core Router - Primary";
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    # Timers
    hold-time 180;

    # Security
    md5-password "SecurePassword123";
    incoming-ttl 255;

    # Address families
    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    # Capabilities
    capability {
        route-refresh;
        graceful-restart;
    }

    # API integration
    api {
        processes [ announce-routes ];
    }
}
```

---

## Required Parameters

`local-as` and `peer-as` are **mandatory** for every neighbor. `router-id` defaults to the
`local-address` when that is an IPv4 address, so it has to be given for an IPv6 session or
when `local-address` is left out:

### router-id

**Your BGP router identifier** - must be unique across your network.

```ini
router-id 192.168.1.2;
```

**Requirements:**
- Must be in IPv4 address format (even for IPv6-only sessions)
- Must be unique for this BGP speaker
- Typically set to:
  - Loopback interface IP
  - Primary local address
  - Any unique IPv4 address

**Example:**
```ini
# Using loopback IP as router-id
neighbor 192.168.1.1 {
    router-id 10.0.0.1;  # Loopback address
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}
```

**Common mistake:**
```ini
# WRONG: Different router-id per neighbor (unless you really need this)
neighbor 192.168.1.1 {
    router-id 192.168.1.2;  # ID changes per neighbor
    # ...
}

neighbor 192.168.2.1 {
    router-id 192.168.2.2;  # Different ID
    # ...
}

# CORRECT: Same router-id across all neighbors
neighbor 192.168.1.1 {
    router-id 10.0.0.1;  # Same ID
    # ...
}

neighbor 192.168.2.1 {
    router-id 10.0.0.1;  # Same ID
    # ...
}
```

---

### local-address

**IP address to bind to** - must be reachable by the peer.

```ini
local-address 192.168.1.2;
```

**Requirements:**
- Must exist on a local interface
- Must be routable by the peer
- Can be different from router-id

**IPv6 example:**
```ini
neighbor 2001:db8::1 {
    router-id 10.0.0.1;           # Still IPv4 format
    local-address 2001:db8::2;    # IPv6 local address
    local-as 65001;
    peer-as 65000;
}
```

**Loopback addresses:**
```ini
# iBGP sessions often use loopback addresses
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;  # Loopback
    local-as 65001;
    peer-as 65001;           # iBGP
    outgoing-ttl 5;              # TTL of the packets sent (the kernel default applies without it)
}
```

---

### local-as

**Your AS number** (Autonomous System Number).

```ini
local-as 65001;
```

**Requirements:**
- Range: 1 to 4294967295
- Private AS: 64512-65534 (16-bit) or 4200000000-4294967294 (32-bit)
- Public AS: Assigned by RIR (ARIN, RIPE, APNIC, etc.)

**AS number types:**

```ini
# 16-bit AS (legacy)
local-as 65001;

# 32-bit AS (4-byte ASN, RFC 6793)
local-as 4200000000;

# Public AS example
local-as 13335;  # Cloudflare AS
```

**Private AS ranges:**
- **16-bit private**: 64512 - 65534
- **32-bit private**: 4200000000 - 4294967294
- **Reserved**: 0, 23456, 65535

---

### peer-as

**Peer's AS number**.

```ini
peer-as 65000;
```

**Determines session type:**
- `peer-as` ≠ `local-as` → **eBGP** (external BGP)
- `peer-as` = `local-as` → **iBGP** (internal BGP)

**Examples:**

```ini
# eBGP session
neighbor 192.168.1.1 {
    local-as 65001;
    peer-as 65000;    # Different AS = eBGP
    # ...
}

# iBGP session
neighbor 10.0.0.2 {
    local-as 65001;
    peer-as 65001;    # Same AS = iBGP
    # ...
}
```

---

## Optional Parameters

### description

Human-readable description of the neighbor.

```ini
description "Core Router - Primary Link";
```

**Example:**
```ini
neighbor 192.168.1.1 {
    description "ISP Transit - Provider A - 10Gbps";
    # ...
}
```

**Best practices:**
- Include router hostname
- Note link type/capacity
- Include contact info if external peer

---

### peer-address

Explicit peer IP address (normally inferred from `neighbor` line).

```ini
peer-address 192.168.1.1;
```

**Usually not needed** - use only for advanced scenarios like:
- Passive BGP sessions
- NAT traversal
- Testing

**Example (rare usage):**
```ini
neighbor 0.0.0.0 {
    peer-address 192.168.1.1;  # Actual peer IP
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}
```

---

### hold-time

BGP hold timer in seconds. Session drops if no keepalive/update received for this duration.

```ini
hold-time 180;
```

**Default:** 180 seconds

**Valid range:** 0 (disabled, not recommended) or 3-65535

**Keepalive interval:** Automatically set to `hold-time / 3`, then jittered: each interval
is multiplied by a random factor between 0.75 and 1, as RFC 4271 section 10 suggests, and
never falls below one second. The delay before retrying a connection is jittered the same
way. Sending an UPDATE restarts the interval as a KEEPALIVE does (RFC 4271 8.2.2), so a
KEEPALIVE only goes out after an interval in which nothing else was sent. Before 6.0.0 one
was sent every interval, however many UPDATEs had been sent.

**Examples:**

```ini
# Standard hold-time (default)
hold-time 180;  # Keepalive every 60 seconds

# Shorter hold-time for faster failure detection
hold-time 90;   # Keepalive every 30 seconds

# Longer hold-time for unstable links
hold-time 240;  # Keepalive every 80 seconds
```

**Important:**
- Both peers negotiate the **minimum** hold-time
- Setting too low can cause flapping on unstable links
- Setting too high delays failure detection

---

### group-updates

Group multiple route updates into single UPDATE message.

```ini
group-updates true;   # Enable (default)
group-updates false;  # Disable
```

**Default:** `true`

**When to disable:**
- Testing individual route announcements
- Debugging route updates
- Working with peers that have issues with grouped updates

---

### shutdown (6.0.0+)

Start the neighbour administratively disabled (issue #1013).

```ini
shutdown true;    # Start disabled
shutdown false;   # Start normally (default)
```

**Default:** `false`

While the neighbour is disabled:
- ExaBGP does not open a connection to the peer
- A connection from the peer is refused with Cease / Connection Rejected (6, 5)
- The neighbour keeps its routes; what the API announces to it meanwhile is sent once it is enabled
- `show neighbor` reports its state as disabled

**Enable and disable at runtime:**

```bash
neighbor 192.168.1.1 enable                     # connect again, straight away
neighbor 192.168.1.1 disable "maintenance, 2h"  # Cease / Administrative Shutdown (6, 2)
peer 192.168.1.1 enable                         # v6 API
peer 192.168.1.1 disable                        # v6 API
```

The optional text given to `disable` is sent as the RFC 9003 Shutdown Communication.

**Typical use:** let an API process load all its routes before the session exists, then enable the neighbour so the peer receives the full table from the start.

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
    shutdown true;    # wait for "neighbor 192.168.1.1 enable" from the API

    api {
        processes [ route-loader ];
    }
}
```

**Configuration reload:** a reload only acts on `shutdown` when its value changed in the file. Changing it to `true` disables the neighbour, changing it to `false` enables it. A reload which leaves the value as it was does not undo an `enable` or `disable` sent through the API.

---

### as-set (6.0.0+)

What happens to a received route whose AS_PATH holds an AS_SET or an AS_CONFED_SET.

```ini
as-set withdraw;   # Treat the route as withdrawn (default)
as-set accept;     # Pass it on to the API as an announcement
```

**Default:** `withdraw`

RFC 9774 deprecates both segment types, and a route received with either, in its AS_PATH or
in the AS4_PATH of a peer without four octet AS support, is treated as withdrawn, as RFC 7606
describes. The API sees a withdrawal for it. Before 6.0.0 these routes were passed on as
announcements; `as-set accept` keeps that, which a route collector will want.

Routes ExaBGP sends are not checked: a set only reaches the wire when a route was written
with one, and the RFC leaves that to the operator.

---

## iBGP vs eBGP Configuration

ExaBGP compares `local-as` and `peer-as`: equal is iBGP, different is eBGP. It sends the
attributes each route was configured with, and fills in only what a route leaves out:

| Missing from the route | eBGP | iBGP |
|------------------------|------|------|
| ORIGIN | `igp` | `igp` |
| AS_PATH | `[ local-as ]` | empty |
| LOCAL_PREF | not sent | `100` |

A configured `as-path` is sent exactly as written, on eBGP too: ExaBGP does not prepend
`local-as` to it, so the route to an eBGP peer should start with your own AS. A configured
`local-preference` is not sent to an eBGP peer. The next hop is the one the route was
configured with, `next-hop self` when you want the local address. The TTL is the kernel's
default unless `outgoing-ttl` or `incoming-ttl` is set.

### eBGP Configuration

External BGP - between different autonomous systems.

```ini
neighbor 203.0.113.1 {
    description "ISP Transit Provider";
    router-id 192.0.2.1;
    local-address 192.0.2.1;
    local-as 65001;
    peer-as 65000;        # Different AS = eBGP

    # eBGP settings
    hold-time 90;
    md5-password "secret123";

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    # a route with no as-path is sent with [ 65001 ]
    # LOCAL_PREF is not sent
}
```

---

### iBGP Configuration

Internal BGP - within the same autonomous system.

```ini
neighbor 10.0.0.2 {
    description "iBGP Route Reflector Client";
    router-id 10.0.0.1;
    local-address 10.0.0.1;  # Loopback
    local-as 65001;
    peer-as 65001;            # Same AS = iBGP

    # iBGP settings
    outgoing-ttl 5;               # TTL of the packets sent (the kernel default applies without it)

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    capability {
        route-refresh;
    }

    # a route with no as-path is sent with an empty one
    # LOCAL_PREF is sent, 100 unless configured
}
```

iBGP between routers needs a full mesh or route reflectors.

**iBGP full mesh example:**
```ini
# Router 1 configuration
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65001;
    outgoing-ttl 5;
}

neighbor 10.0.0.3 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65001;
    outgoing-ttl 5;
}

# Need N*(N-1)/2 sessions for N routers
# 3 routers = 3 sessions, 2 per router
```

---

## Confederations (6.0.0+)

A `confederation` block makes the neighbor a member of an RFC 5065 confederation (issue #96).
`local-as` is then our Member-AS Number, and `identifier` is the AS the world outside sees.

```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;               # our Member-AS
    peer-as 65002;                # the peer's AS, inside or outside

    confederation {
        identifier 65000;         # the AS Confederation Identifier
        members [ 65002 65003 ];  # the other Member-ASes
    }
}
```

A peer whose `peer-as` is our own `local-as` or one of the `members` is inside the
confederation. Any other peer is outside it.

| | Same Member-AS | Another member | Outside |
|--|----------------|----------------|---------|
| AS in the OPEN | `local-as` | `local-as` | `identifier` |
| AS_PATH of a route without one | empty | `confed-sequence [ local-as ]` | `[ identifier ]` |
| LOCAL_PREF | sent | sent | not sent |
| Confederation segments of a configured as-path | kept | kept | removed |
| An OTC attribute naming a Member-AS | kept | kept | sent with the `identifier` (RFC 9234 5) |
| AIGP, when `aigp` is left unset | sent and accepted | sent and accepted | neither (RFC 7311 3.3) |

As outside a confederation, a configured `as-path` is sent as written and nothing is
prepended to it. A route for another member should start with our Member-AS:

```ini
route 10.0.0.0/24 next-hop 192.0.2.2 as-path confed-sequence [ 65001 ] [ 65000 100 ];
```

Received routes are checked once a confederation is configured, and treated as withdrawn
when:
- a peer outside the confederation sends confederation segments
- another member sends a path which does not start with a `confed-sequence`

Without a `confederation` block, an external (EBGP) neighbour which sends confederation
segments has its routes treated as withdrawn too (RFC 5065 5), where earlier 6.0.0 snapshots
accepted them. Paths from an internal neighbour are accepted as they always were.

`local-as` and `peer-as` must be explicit, not `auto`, `local-as` can not be the identifier,
and the identifier can not be one of the members.

ExaBGP originates routes: it does not propagate what it learns or select paths, so the
RFC 5065 rules for those do not apply to it.

---

## Family Declarations

Configure which address families (AFI/SAFI) are enabled for the session.

### IPv4/IPv6 Unicast

```ini
family {
    ipv4 unicast;
    ipv6 unicast;
}
```

**Default:** If `family` block is omitted, every address family ExaBGP knows is enabled (6.0 leaves out `ipv4 rtc`, which has to be listed).

---

### FlowSpec

DDoS mitigation and traffic filtering.

```ini
family {
    ipv4 flow;
    ipv6 flow;
}
```

**See also:** [FlowSpec Overview](FlowSpec-Overview)

---

### L3VPN (MPLS VPN)

```ini
family {
    ipv4 mpls-vpn;
    ipv6 mpls-vpn;
}
```

RFC 4364 - BGP/MPLS IP VPNs

**See also:** [L3VPN Overview](L3VPN-Overview)

---

### EVPN

```ini
family {
    l2vpn evpn;
}
```

RFC 7432 - Ethernet VPN for data center fabrics

**See also:** [EVPN Overview](EVPN-Overview)

---

### BGP-LS

```ini
family {
    bgp-ls bgp-ls;
}
```

RFC 7752 - Link-State info for SDN controllers

**See also:** [BGP-LS Overview](BGP-LS-Overview)

---

### VPLS

```ini
family {
    l2vpn vpls;
}
```

Virtual Private LAN Service

---

### Multiple Families

You can enable multiple address families simultaneously:

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
        ipv6 unicast;
        ipv4 flow;
        ipv6 flow;
        ipv4 mpls-vpn;
        l2vpn evpn;
    }
}
```

**Important:**
- A process only receives the routes when the neighbor's `api` block has `receive { parsed; update; }`
- Peer must support the same families
- Negotiated during BGP OPEN

---

## TCP Settings

### MD5 Authentication

TCP MD5 signature (RFC 2385) for session security.

```ini
md5-password "SecurePassword123";
```

**Requirements:**
- Must be configured identically on both peers
- Password is case-sensitive
- At most 80 bytes (the kernel's limit for a TCP MD5 key)

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    md5-password "mY$3cR3tP@ssw0rd!";
}
```

**Security note:**
- Password stored in plaintext in config file
- Protect config file permissions: `chmod 600 /etc/exabgp/exabgp.conf`
- Consider using configuration management tools for secret distribution

---

### TCP-AO Authentication (6.0.0+)

TCP Authentication Option (RFC 5925) - the modern replacement for TCP MD5.

**ExaBGP 6.0.0+** adds TCP-AO support with the `tcp-ao` configuration block:

```ini
tcp-ao {
    keyid <0-255>;
    algorithm hmac-sha-1-96|aes-128-cmac-96|hmac-sha-256;
    password "<string>";
    base64 true|false;  # Optional, default: false
}
```

**Parameters:**

| Parameter | Required | Description |
|-----------|----------|-------------|
| `keyid` | Yes | Key ID (0-255), used for both send and receive |
| `algorithm` | Yes | Cryptographic algorithm (see below) |
| `password` | Yes | Authentication key (max 80 bytes) |
| `base64` | No | If true, password is base64 encoded (default: false) |

**Supported algorithms:**
- `hmac-sha-1-96` - HMAC-SHA1 truncated to 96 bits
- `aes-128-cmac-96` - AES-128-CMAC truncated to 96 bits
- `hmac-sha-256` - HMAC-SHA256 (most secure, recommended)

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    tcp-ao {
        keyid 1;
        algorithm hmac-sha-256;
        password "MySecretKey123!";
    }
}
```

**Example with base64 password:**
```ini
neighbor 192.168.1.1 {
    # ...
    tcp-ao {
        keyid 42;
        algorithm aes-128-cmac-96;
        password "TXlTZWNyZXRLZXkxMjMh";
        base64 true;
    }
}
```

**Requirements:**
- **Linux kernel 6.7+** with TCP-AO support compiled in (TCP-AO is only supported on Linux)
- Both peers must have matching keyid, algorithm, and password
- Cannot be used together with MD5 authentication

**TCP-AO vs MD5:**
| Feature | MD5 (RFC 2385) | TCP-AO (RFC 5925) |
|---------|----------------|-------------------|
| Key rollover | No | Yes (multiple keys) |
| Algorithms | MD5 only | SHA-1, AES-CMAC, SHA-256 |
| Replay protection | Limited | Yes |
| Security | Deprecated | Recommended |

**Troubleshooting:**
- Check kernel support: the kernel must be 6.7 or later (`uname -r`) and built with `CONFIG_TCP_AO`
- Verify matching configuration on both peers
- Session stuck in "Active" usually means authentication mismatch

---

### Incoming TTL (GTSM)

Generalized TTL Security Mechanism (GTSM, RFC 5082).

```ini
incoming-ttl 255;
```

**How it works:**
- Peer sends packets with TTL = 255
- The kernel drops anything arriving with a TTL below the configured value, so a packet
  which crossed a router cannot reach the session
- ExaBGP sends with TTL 255 as well, which RFC 5082 section 3 asks of a GTSM speaker

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    incoming-ttl 255;  # Expect TTL >= 255 (directly connected)
}
```

> ⚠️ **If you configured `incoming-ttl` on 5.x or earlier, the IPv4 inbound check was not
> there.** ExaBGP looked the `IP_MINTTL` socket option up by name in Python's `socket`
> module, which exports it on no platform, and swallowed the miss. On every operating
> system, Linux included, the session came up, nothing was logged, and arriving packets
> were never checked against the minimum. IPv6 (`IPV6_MINHOPCOUNT`) was not affected, so
> the same configuration was protected for IPv6 and not for IPv4. 6.0.0 takes the option
> number from the kernel headers and installs the check on Linux and FreeBSD. On macOS the
> option does not exist at all, so ExaBGP warns `ttl-security.inbound.unavailable` and
> brings the session up without the inbound half. If you rely on GTSM for IPv4, read your
> logs after upgrading and treat macOS as unprotected.

**incoming-ttl vs outgoing-ttl:**
- `incoming-ttl` sets the minimum TTL accepted from the peer (GTSM)
- `outgoing-ttl` sets the TTL ExaBGP sends with (multihop)
- They are the two halves of GTSM and can be used together. With `incoming-ttl` alone,
  ExaBGP sends with 255
- Both apply whichever side opened the session. Before 6.0.0 a session ExaBGP opened never
  installed `incoming-ttl`, and a session the peer opened never applied `outgoing-ttl`

**Where the check is made:** the minimum is applied to each accepted connection once it is
matched to its neighbour. Neighbours behind the same listener can therefore have different
`incoming-ttl` values, and connections reaching the global listener are checked too. On
Linux the TTL of the connection's SYN is read back from the kernel, a connection below the
minimum is closed and logged as `connection.ttl.dropped`, and the listening socket, which
every neighbour on one address shares, carries no minimum. FreeBSD does not keep the SYN, so
there the listening socket carries the minimum when every neighbour which can connect to it
asks for the same `incoming-ttl`, and the handshake is checked; when they differ, or one asks
for none, it carries none, ExaBGP warns `listener.ttl.minimum.unset`, and only the segments
after the handshake are checked. Until 6.0.0 the minimum was set on the listening socket, so
the last neighbour configured decided for all of them, and a session reaching the global
listener was not checked at all.

---

### Outgoing TTL (Multihop)

Allow eBGP sessions to non-directly connected peers.

```ini
outgoing-ttl 5;
```

**Default:** not set: the operating system's default TTL is used (64 on Linux), or 255 when `incoming-ttl` is set (6.0)

**Valid range:** 0-255, or `disable`

**When to use:**
- Loopback-to-loopback eBGP sessions
- Peering across intermediate routers
- iBGP sessions (typically use higher values)

**Example - eBGP multihop (outgoing-ttl):**
```ini
neighbor 203.0.113.50 {
    description "ISP Router Loopback";
    router-id 192.0.2.1;
    local-address 192.0.2.1;   # Local loopback
    local-as 65001;
    peer-as 65000;

    outgoing-ttl 2;  # Allow 1 hop between us
}
```

**Example - iBGP:**
```ini
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;  # Loopback
    local-as 65001;
    peer-as 65001;           # iBGP

    outgoing-ttl 5;              # Allow up to 5 hops
}
```

---

### Listening and Remote Ports

Use `listen` for the local TCP listening port and `connect` for the remote TCP destination port. These settings belong directly in the `neighbor` block.

```ini
listen 1790;
connect 179;
```

`listen` accepts incoming connections; it does not set the source port of outgoing connections. `connect 179;` uses the standard BGP destination port. `local-port` and `peer-port` are not valid configuration keywords in ExaBGP 5.0 or main.

**Rarely needed** - use only for:
- Testing multiple sessions on same IP
- Non-standard deployments
- Port forwarding scenarios

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    listen 1790;  # Accept incoming connections on local port 1790
    connect 179;  # Connect to the peer's standard BGP port
}
```

---


## Timers and Keepalives

### Hold Timer

See [hold-time](#hold-time) in Optional Parameters section.

**Summary:**
```ini
hold-time 180;  # Default: 180 seconds
```

- Determines when session is considered dead
- Keepalive interval = hold-time / 3, jittered down by up to a quarter (RFC 4271 10), and
  restarted by every UPDATE sent (RFC 4271 8.2.2)
- Negotiated to minimum of both peers

---

### Manual Keepalive Control

**ExaBGP automatically manages keepalives** based on hold-time.

You cannot manually configure keepalive interval: it is always `hold-time / 3`, multiplied
for each keepalive by a random factor between 0.75 and 1 (RFC 4271 section 10), and never
under one second. The table gives the base interval:

**Examples:**

| hold-time | keepalive interval |
|-----------|-------------------|
| 90        | 30 seconds        |
| 180       | 60 seconds        |
| 240       | 80 seconds        |

---

## Capabilities Negotiation

BGP capabilities are negotiated during OPEN message exchange.

### Route Refresh

Allow peer to request route table refresh.

```ini
capability {
    route-refresh;
}
```

**RFC 2918** - Route Refresh Capability

**Benefits:**
- Peer can request full route table without session reset
- Useful for policy changes

ExaBGP only sends a ROUTE-REFRESH to a peer which advertised the capability, and only for
the families negotiated with it; a refresh asked from the API for a family no selected peer
can take is answered `error`. A ROUTE-REFRESH, BoRR or EoRR received for a family we did not
negotiate is ignored. See [Route Refresh](Route-Refresh).

---

### Graceful Restart

Allow routes to persist during session restart.

```ini
capability {
    graceful-restart;
}
```

**RFC 4724** - Graceful Restart Mechanism

**With custom restart time:**
```ini
capability {
    graceful-restart 120;  # 120 seconds restart time
}
```

**Benefits:**
- Reduces routing churn during planned maintenance
- Preserves forwarding during control plane restart

When a peer which advertised Graceful Restart connects again while its session is still
established, the new connection replaces the session once it has sent an OPEN the session
would accept: the old session is closed without a NOTIFICATION and the peer's routes are
kept as stale (RFC 4724 4.2). ExaBGP sends its own OPEN first on that connection. A
connection which sends no valid OPEN changes nothing. `teardown` and `disable` send their
Cease even when Graceful Restart is negotiated. See [Graceful Restart](Graceful-Restart).

---

### ADD-PATH

Advertise/receive multiple paths to same destination.

```ini
capability {
    add-path send/receive;
}
```

**RFC 7911** - Advertisement of Multiple Paths

**Options:**
- `send` - Send multiple paths
- `receive` - Receive multiple paths
- `send/receive` - Both directions

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    capability {
        add-path receive;  # Receive multiple paths from peer
    }
}
```

---

### Four-Byte ASN

Enable 32-bit AS numbers.

```ini
capability {
    asn4;
}
```

**RFC 6793** - Four-Octet AS Number Space

**Enabled by default**, and needed when `local-as` or `peer-as` > 65535.

---

### Extended Message

Support messages larger than 4096 bytes.

```ini
capability {
    extended-message;
}
```

**RFC 8654** - Extended Message Support

**Use cases:**
- Large BGP UPDATE messages
- Many routes in single update
- Large communities

---

### Multi-Session

Allow multiple BGP sessions to same peer (experimental).

```ini
capability {
    multi-session;
}
```

**Experimental feature** - use with caution.

---

### Link-Local Next Hop (6.0.0+)

**ExaBGP 6.0.0** adds Link-Local Next Hop Capability (LLNH, code 77) for IPv6 peering.

RFC 2545 requires a global next-hop in `MP_REACH_NLRI` and allows a link-local
address to be carried after it as a second 16 bytes. LLNH lifts that requirement,
so a session can announce a link-local address on its own. This is useful on
point-to-point links and in data centre fabrics where the interfaces carry no
global address.

A link-local next-hop only means something to a peer on the same link, so ExaBGP
never sends one over a multihop session (`outgoing-ttl` above 1). A route with a
link-local next-hop for such a neighbour is refused by the configuration and by the API
(draft-ietf-idr-linklocal-capability section 4):

```
route 2001:db8:100::/48: next-hop fe80::1 is link-local and can not reach the multihop peer 2001:db8::1
```

When the peer did not advertise the capability, an IPv6 route whose next-hop is link-local
is not sent, and a warning names it. Earlier 6.0.0 snapshots raised an error in both cases when the route was
encoded, which reset the session again on every reconnection, and `configuration validate`
ended with a traceback.

```ini
capability {
    link-local-nexthop enable;
}
```

**Configuration options:**

| Option | Description |
|--------|-------------|
| `link-local-nexthop enable` | Advertise LLNH capability |
| `link-local-nexthop disable` | Disable LLNH capability |
| `link-local-prefer true` | Accepted and stored, but nothing reads it yet (see Limitations) |

**Announcing a global and a link-local next-hop together:**

```ini
neighbor 2001:db8::1 {
    router-id 192.168.1.2;
    local-address 2001:db8::2;
    local-link-local fe80::2;  # your link-local address
    local-as 65001;
    peer-as 65000;

    capability {
        link-local-nexthop enable;
    }
}
```

The TCP session runs over the global addresses. `local-link-local` plays no part
in establishing it and is used only when building the next-hop.

**What ends up in `MP_REACH_NLRI`:**

| Situation | Next-hop sent |
|-----------|---------------|
| LLNH not negotiated | the global next-hop as configured, 16 bytes |
| Multihop session (`outgoing-ttl` above 1) | the global next-hop as configured, no link-local appended |
| Next-hop is link-local | that address alone, 16 bytes |
| Next-hop is the session's `local-address` (`next-hop self`, or written out) and `local-link-local` is set | global then link-local, 32 bytes |
| Next-hop is any other global address, or `local-link-local` is unset | the global address alone, 16 bytes |

RFC 2545 section 3 adds the link-local address only when the speaker shares a link with
both the peer and the global next-hop, and ExaBGP only knows that of its own address. Earlier 6.0.0 snapshots appended
`local-link-local` to every global next-hop, a third party's included.

An IPv4 route can also carry a link-local next-hop once the Extended Next Hop Encoding is
negotiated for its family (`nexthop` in the `capability` block, RFC 8950). It is sent as 16
octets when the Link-Local Next Hop capability was negotiated too, and otherwise as 32 octets,
the unspecified address `::` then the link-local one (draft-ietf-idr-linklocal-capability
section 5). Earlier 6.0.0 snapshots sent 16 octets in every case.

**Requirements:**

- IPv6 enabled on the interface
- `local-link-local` must be an IPv6 link-local address (fe80::/10)
- The peer must be directly connected
- Both peers must support the LLNH capability
- `source-interface` on Linux when the host has more than one IPv6 interface

**Using a link-local address for the session itself:**

A link-local `local-address` becomes the next-hop of every IPv6 route announced
with `next-hop self`, so ExaBGP refuses the configuration unless such a next-hop
can be sent. Both of these are rejected at load time:

```
a link-local local-address requires capability link-local-nexthop enable
a link-local local-address can not be used on a multihop session
```

The same refusal applies to routes injected through the API, which never pass
through configuration validation.

On a host with more than one IPv6 interface the kernel also needs to be told
which link the address belongs to, which `source-interface` does:

```ini
neighbor fe80::1 {
    router-id 192.168.1.2;
    local-address fe80::2;
    source-interface eth0;
    local-as 65001;
    peer-as 65000;

    capability {
        link-local-nexthop enable;
    }
}
```

`source-interface` sets `SO_BINDTODEVICE` on the socket before it is bound and
connected, which is what a link-local `bind()` and `connect()` require. Without
it both fail with `EINVAL` unless the host has a single interface. This is a
Linux facility; on BSD and macOS the option does not exist and the connection
fails with `Could not bind to device`.

**Limitations:**

There is no syntax for an interface scope. `neighbor fe80::1%eth0` and
`local-address fe80::2%eth0` are **not** supported: glibc rejects the `%eth0`
part outright, so on Linux the configuration fails to load, while BSD and macOS
accept the string and throw the scope away. ExaBGP passes a scope identifier of
zero to `bind()` and `connect()` in every case. A session sourced from, or
peering with, a link-local address therefore only works on a host with a single
IPv6 interface, or one named by `source-interface`. Anywhere else, run the
session over global addresses and use `local-link-local` for the next-hop.

`link-local-prefer` is parsed and stored, and no code reads it. The order of a
32 byte next-hop is fixed by RFC 2545 with the global address first, and which
of the two to use is a decision for the receiving router.

**RFC Reference:** draft-ietf-idr-linklocal-capability, RFC 2545

---

### Multiple Capabilities

Combine capabilities:

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    capability {
        route-refresh;
        graceful-restart 120;
        add-path send/receive;
        extended-message;
    }
}
```

---

## Multiple Neighbors

### Basic Multiple Neighbors

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}

neighbor 192.168.2.1 {
    router-id 192.168.1.2;    # Same router-id
    local-address 192.168.2.2; # Different local address
    local-as 65001;
    peer-as 65002;
}

neighbor 192.168.3.1 {
    router-id 192.168.1.2;    # Same router-id
    local-address 192.168.3.2;
    local-as 65001;
    peer-as 65003;
}
```

**Important:**
- `router-id` should be **same** across all neighbors (it identifies YOUR router)
- `local-address` must be appropriate for each link
- `peer-as` determines session type

---

### Using Templates

Reduce duplication with templates:

```ini
# Define template
template {
    neighbor common-settings {
        router-id 192.168.1.2;
        local-as 65001;

        family {
            ipv4 unicast;
        }

        capability {
            route-refresh;
            graceful-restart;
        }
    }
}

# Use template
neighbor 192.168.1.1 {
    inherit common-settings;
    local-address 192.168.1.2;
    peer-as 65000;
    description "Core Router 1";
}

neighbor 192.168.2.1 {
    inherit common-settings;
    local-address 192.168.2.2;
    peer-as 65000;
    description "Core Router 2";
}
```

**See also:** [Templates and Inheritance](Templates-and-Inheritance)

---

## Common Neighbor Patterns

### Pattern 1: Basic eBGP for Anycast

```ini
process healthcheck {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --withdraw-on-down;
    encoder text;
}

neighbor 192.168.1.1 {
    description "Anycast Upstream Router";
    router-id 10.0.0.1;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    capability {
        route-refresh;
    }

    api {
        processes [ healthcheck ];
    }
}
```

**Use case:** Anycast IP announcement based on health checks

The health checker shipped with ExaBGP announces the address while the check passes and withdraws it when it fails, see [Healthcheck](Healthcheck-Module) for its options.

---

### Pattern 2: iBGP Route Reflector Client

```ini
neighbor 10.0.0.2 {
    description "Route Reflector Server";
    router-id 10.0.0.1;
    local-address 10.0.0.1;  # Loopback
    local-as 65001;
    peer-as 65001;           # iBGP

    outgoing-ttl 5;

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    capability {
        route-refresh;
        graceful-restart 120;
    }
}
```

**Use case:** iBGP client to route reflector (eliminates full mesh)

---

### Pattern 3: FlowSpec DDoS Mitigation

```ini
process ddos-blocker {
    run /etc/exabgp/api/ddos_blocker.py;
    encoder text;
}

neighbor 192.168.1.1 {
    description "FlowSpec Peer - Core Router";
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 flow;
    }

    api {
        processes [ ddos-blocker ];
    }
}
```

**Use case:** Dynamic DDoS mitigation with FlowSpec

---

### Pattern 4: Multi-Protocol Session

```ini
process announce-all {
    run /etc/exabgp/api/announce.py;
    encoder text;
}

process receive-all {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    description "Multi-Protocol Peer";
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
        ipv6 unicast;
        ipv4 flow;
        ipv4 mpls-vpn;
        l2vpn evpn;
    }

    capability {
        route-refresh;
        graceful-restart;
        extended-message;
    }

    api announce {
        processes [ announce-all ];
    }
    api receive {
        processes [ receive-all ];
        receive {
            parsed;
            update;
        }
    }
}
```

**Use case:** Advanced multi-service BGP peer

---

### Pattern 5: Secure Internet Transit

```ini
neighbor 203.0.113.1 {
    description "ISP Transit - Primary (10Gbps)";
    router-id 192.0.2.1;
    local-address 192.0.2.1;
    local-as 65001;
    peer-as 174;  # Cogent AS example

    # Security
    md5-password "SuperSecretPassword123!";
    incoming-ttl 255;

    # Fast failure detection
    hold-time 90;

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    capability {
        route-refresh;
        graceful-restart;
    }
}
```

**Use case:** Production internet transit with security

---

## Common Mistakes

### Mistake 1: Forgetting Required Parameters

**Wrong:**
```ini
neighbor 192.168.1.1 {
    local-as 65001;
    peer-as 65000;
}
```

**Error (6.0):**
```
/etc/exabgp/exabgp.conf:1:1: incomplete neighbor, missing router-id
```

**Correct:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}
```

---

### Mistake 2: Different router-id Per Neighbor

**Wrong (usually):**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;  # Changes per neighbor
    # ...
}

neighbor 192.168.2.1 {
    router-id 192.168.2.2;  # Different ID
    # ...
}
```

**Correct:**
```ini
neighbor 192.168.1.1 {
    router-id 10.0.0.1;  # Same ID for all neighbors
    local-address 192.168.1.2;
    # ...
}

neighbor 192.168.2.1 {
    router-id 10.0.0.1;  # Same ID
    local-address 192.168.2.2;
    # ...
}
```

**Explanation:** `router-id` identifies **your** BGP speaker, not the peer. It should be consistent across all neighbor configurations.

---

### Mistake 3: Multihop Without Proper Routing

**Wrong:**
```ini
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;  # Loopback
    local-as 65001;
    peer-as 65001;

    outgoing-ttl 5;
    # Missing: static routes or IGP to reach 10.0.0.2
}
```

**Problem:** Session won't establish because 10.0.0.2 is not routable.

**Correct:**
```bash
# Ensure routing to peer loopback
ip route add 10.0.0.2/32 via 192.168.1.1
```

Then configure:
```ini
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65001;
    outgoing-ttl 5;
}
```

---

### Mistake 4: Asking for a minimum TTL the peer cannot reach

Combining `incoming-ttl` and `outgoing-ttl` is not an error, and earlier versions of this
page said it was. They are the two halves of GTSM and apply to opposite directions. What
does break a session is a minimum higher than what survives the path.

**Wrong:**
```ini
neighbor 203.0.113.50 {
    router-id 192.0.2.1;
    local-address 192.0.2.1;
    local-as 65001;
    peer-as 65000;

    outgoing-ttl 5;
    incoming-ttl 255;  # the peer is 4 hops away, nothing arrives with 255
}
```

The kernel drops every packet from that peer and the session never establishes. There is
no log line from ExaBGP, because the packets never reach it.

**Right:**
```ini
# Directly connected, GTSM both ways
incoming-ttl 255;

# Two hops away, GTSM still usable: 255 sent, at least 253 expected back
outgoing-ttl 255;
incoming-ttl 253;
```

---

### Mistake 5: Missing Family Declaration

**Wrong (for receiving routes):**
```ini
process receive-routes {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;  # Only IPv4 unicast is negotiated
    }

    api {
        processes [ receive-routes ];
        receive {
            parsed;
            update;
        }
    }
}
```

**Problem:** If peer sends IPv6 routes, you won't receive them.

**Correct:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
        ipv6 unicast;  # Now you'll receive IPv6 routes
    }

    api {
        processes [ receive-routes ];
        receive {
            parsed;
            update;
        }
    }
}
```

---

### Mistake 6: MD5 Password Mismatch

**Router A:**
```ini
neighbor 192.168.1.2 {
    md5-password "Secret123";
    # ...
}
```

**Router B (ExaBGP):**
```ini
neighbor 192.168.1.1 {
    md5-password "secret123";  # Case mismatch!
    # ...
}
```

**Result:** Session stuck in "Active" or "Connect" state - TCP connection fails silently.

**Fix:** Passwords must match **exactly** (case-sensitive).

---

### Mistake 7: Wrong AS Numbers for iBGP

**Wrong:**
```ini
# Trying to do iBGP but using different AS numbers
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65002;  # Different AS = eBGP, not iBGP!

    outgoing-ttl 5;
}
```

**Correct iBGP:**
```ini
neighbor 10.0.0.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65001;  # Same AS = iBGP

    outgoing-ttl 5;
}
```

---

## Troubleshooting

### Session Won't Establish

**Symptom:** Session stuck in "Active" or "Connect" state.

**Checks:**

1. **Network connectivity:**
```bash
ping <peer-ip>
```

2. **TCP port 179 reachable:**
```bash
telnet <peer-ip> 179
nc -zv <peer-ip> 179
```

3. **MD5 password match:**
- Verify passwords are identical (case-sensitive)
- Check both peer configs

4. **Firewall rules:**
```bash
# Allow BGP traffic
iptables -A INPUT -p tcp --dport 179 -j ACCEPT
iptables -A OUTPUT -p tcp --sport 179 -j ACCEPT
```

5. **Check ExaBGP logs:**
```bash
exabgp_log_level=DEBUG exabgp /etc/exabgp/exabgp.conf
```

---

### Session Flapping

**Symptom:** Session repeatedly goes up and down.

**Causes:**

1. **Hold-time too short for unstable link:**
```ini
# Increase hold-time
hold-time 240;  # From default 180
```

2. **Network path MTU issues:**
```bash
# Test MTU
ping -M do -s 1472 <peer-ip>
```

3. **Keepalive packets being dropped:**
```bash
# Check packet loss
ping -c 100 <peer-ip>
```

---

### Routes Not Received

**Symptom:** Session up, but no routes received.

**Checks:**

1. **Family configuration:**
```ini
# Ensure family is configured
family {
    ipv4 unicast;  # Must match what peer sends
}
```

2. **API receive configuration:**

Define the helper at the top level, then subscribe it to received UPDATE messages inside the neighbor's `api` block. The keyword is `update`, not `updates`.

```ini
process receive {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ receive ];
        neighbor-changes;  # Optional session state notifications
        receive {
            parsed;  # Forward decoded BGP messages to the helper
            update;  # Subscribe to UPDATE messages
        }
    }
}
```

3. **Peer is sending routes:**
- Check peer BGP table
- Verify peer export policy allows routes to you

---

### Routes Not Announced

**Symptom:** API sends routes, but peer doesn't receive them.

**Checks:**

1. **Process configured in neighbor:**
```ini
neighbor 192.168.1.1 {
    # ...
    api {
        processes [ announce-routes ];  # Must list process
    }
}
```

2. **API command format:**

Commands are text, one per line, whatever the encoder. Send one by hand to the running
ExaBGP with the CLI, and read its answer:
```bash
exabgp run "peer * announce route 10.0.0.0/24 next-hop self"
```
See [ExaBGP CLI](ExaBGP-CLI) for the CLI, and
[How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp) for the
commands a program writes.

3. **Session family supports route type:**
```ini
family {
    ipv4 unicast;  # Required for IPv4 unicast routes
}
```

---

### Performance Issues

**Symptom:** ExaBGP using high CPU or memory.

**Optimizations:**

1. **Enable group-updates:**
```ini
group-updates true;  # Group multiple routes per UPDATE
```

2. **Reduce logging:**
```bash
export exabgp_log_level=WARNING
export exabgp_log_routes=false
export exabgp_log_packets=false
```

3. **Use text encoder (faster than JSON):**
```ini
process my-process {
    encoder text;  # Faster than json
}
```

---

## See Also

- **[Configuration Syntax](Configuration-Syntax)** - Complete configuration reference
- **[Templates and Inheritance](Templates-and-Inheritance)** - Reduce configuration duplication
- **[Directives Reference](Directives-Reference)** - A-Z directive listing
- **[First BGP Session](First-BGP-Session)** - Step-by-step setup guide
- **[API Overview](API-Overview)** - Process and API configuration
- **[Debugging](Debugging)** - Troubleshooting guide

---

**Ready to configure?** Start with [Quick Start Guide](Quick-Start) →

---

