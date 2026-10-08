# Configuration Directives Reference

**A-Z alphabetical reference for all ExaBGP configuration directives**

> 📚 **For complete configuration examples**, see [Configuration Syntax](Configuration-Syntax)
>
> 📋 **For every keyword the parser reads**, generated from the parser itself, see [Syntax Reference](Syntax-Reference)

---

## Table of Contents

- [Overview](#overview)
- [Global Settings](#global-settings-environment-variables)
- [Neighbor Directives](#neighbor-directives)
- [Family Directives](#family-directives)
- [API Directives](#api-directives)
- [Process Directives](#process-directives)
- [Capability Directives](#capability-directives)
- [Session Directives](#session-directives)
- [Static Route Directives](#static-route-directives)
- [Template Directives](#template-directives)
- [Alphabetical Index](#alphabetical-index)

---

## Overview

ExaBGP configuration uses **hierarchical INI-style syntax**.

**Basic structure:**

```ini
# Neighbor configuration
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ announce-routes ];
    }
}

# Process configuration
process announce-routes {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

---

## Global Settings (Environment Variables)

> **Note:** Global settings are not part of the configuration file. They are **environment variables**, which can also be written in an environment file given with `exabgp --env-file`. See [Environment Variables](Environment-Variables) for the complete reference.

**Common settings:**

```bash
# API settings
env exabgp.api.ack=true exabgp server config.conf
env exabgp.api.version=6 exabgp server config.conf

# Reactor settings
env exabgp.reactor.speed=1.0 exabgp server config.conf

# Logging
env exabgp.log.level=DEBUG exabgp server config.conf
```

**See also:**
- [Environment Variables](Environment-Variables) — complete reference
- [Writing API Programs - Reading the answers](Writing-API-Programs#reading-the-answers)

---

## Neighbor Directives

### neighbor

**Define BGP neighbor**

```ini
neighbor <peer-ip> {
    <directives>
}
```

**Example:**

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;
}
```

---

### router-id

**BGP router ID**

```ini
router-id <ip-address>;
```

**Required:** No when `local-address` is an IPv4 address, which is then used

**Example:**

```ini
router-id 192.168.1.2;
```

**Notes:**
- Must be unique per BGP speaker
- Typically set to loopback IP or local address
- Format: IPv4 address (even for IPv6-only sessions)

---

### local-address

**Source IP for BGP connection**

```ini
local-address <ip-address>;
```

**Required:** No: without it, or with `local-address auto;`, the address is found when connecting, and `router-id` has to be given. It is required with `listen`

**Example:**

```ini
local-address 192.168.1.2;
```

**Notes:**
- Must be configured on local interface
- Used as source IP for TCP connection
- Can be IPv4 or IPv6

---

### local-as

**Local AS number**

```ini
local-as <asn>;
```

**Required:** Yes

**Format:**
- 2-byte ASN: `1-65535`
- 4-byte ASN: `1-4294967295` or `X.Y` notation

**Examples:**

```ini
local-as 65001;           # 2-byte ASN
local-as 4200000001;      # 4-byte ASN (asplain notation)
```

---

### peer-as

**Peer AS number**

```ini
peer-as <asn>;
```

**Required:** Yes

**Examples:**

```ini
peer-as 65000;            # 2-byte ASN
peer-as 4200000000;       # 4-byte ASN
```

---

### description

**Neighbor description (comment)**

```ini
description "<text>";
```

**Example:**

```ini
description "Core router - Primary peer";
```

---

### hold-time

**BGP hold time (seconds)**

```ini
hold-time <seconds>;
```

**Default:** 180

**Range:** 3-65535 (0 = disable keepalives)

**Example:**

```ini
hold-time 90;
```

**Notes:**
- Hold time negotiated with peer (lower value wins)
- Keepalive interval = hold-time / 3, each interval multiplied by a random factor between 0.75 and 1 (RFC 4271 section 10)
- Sending an UPDATE restarts the keepalive interval, as sending a KEEPALIVE does (RFC 4271 section 8.2.2)

---

### md5-password

**TCP MD5 authentication**

```ini
md5-password "<password>";
```

**Example:**

```ini
md5-password "secretpassword123";
```

**Notes:**
- Must match peer configuration
- Use quotes if password contains spaces

---

### incoming-ttl

**TTL security (Generalized TTL Security Mechanism)**

```ini
incoming-ttl <hops>;
```

**Example:**

```ini
incoming-ttl 255;
```

**Notes:**
- Requires packets with minimum TTL (GTSM - RFC 5082)
- IPv4 uses `IP_MINTTL`, IPv6 uses `IPV6_MINHOPCOUNT`
- Protects against remote attacks on directly connected peers
- Can be combined with `outgoing-ttl`: the two settings are the two halves of GTSM and
  apply to opposite directions
- Where the platform has no `IP_MINTTL` (macOS), ExaBGP warns
  `ttl-security.inbound.unavailable` and brings the session up without the inbound check.
  Before 6.0.0 the IPv4 check was not installed on **any** platform and nothing was
  logged, so read your logs after upgrading
- Checked on each accepted connection against the neighbour it belongs to, so neighbours
  on one listener can use different values and the global listener is covered. On Linux the
  TTL of the SYN is checked too. On FreeBSD, which keeps no SYN, the shared listening socket
  carries the minimum when every neighbour on it asks for the same one; otherwise it carries
  none, with the warning `listener.ttl.minimum.unset`, and only the segments after the
  handshake are checked

---

### outgoing-ttl

**Set TTL on outgoing BGP packets (multihop)**

```ini
outgoing-ttl <hops>;
```

**Example:**

```ini
outgoing-ttl 5;
```

**Notes:**
- Required for eBGP peers not directly connected (multihop)
- Sets the IP TTL (IPv4) or hop limit (IPv6) on outgoing packets
- Can be combined with `incoming-ttl`
- Applies to sessions ExaBGP opens and to sessions the peer opens. Before 6.0.0 it was
  only applied to sessions ExaBGP opened
- With `incoming-ttl` set and no `outgoing-ttl`, ExaBGP sends with TTL 255, which is what
  RFC 5082 section 3 asks a GTSM speaker to do
- Replaces the deprecated `multihop` keyword from ExaBGP 4.x

---

### group-updates

**Group route updates in single BGP UPDATE**

```ini
group-updates <true|false>;
```

**Default:** true

**Example:**

```ini
group-updates true;
```

**Notes:**
- `true`: More efficient (fewer BGP UPDATEs)
- `false`: One route per UPDATE

---

### auto-flush

**Automatically flush pending updates**

```ini
auto-flush <true|false>;
```

**Default:** true

**Example:**

```ini
auto-flush true;
```

---

### role

**BGP role and route leak prevention (RFC 9234, 6.0.0+)**

```ini
role {
    local <provider|customer|peer|rs|rs-client>;
    strict <enable|disable>;    # default disable
    add-meta <enable|disable>;  # default enable
}
```

**Example:**

```ini
role {
    local provider;
}
```

**Notes:**
- `role` requires explicit `local-as` and `peer-as`; `auto` is refused
- `local` is mandatory inside the block
- Only-to-Customer marking is added to IPv4 and IPv6 unicast announcements toward a
  customer, peer or route-server client, and cannot be turned off
- `otc disable` inside `role`, and the per-route `otc none`, were removed in 6.0.0. A
  configuration using either is refused at load with a message naming RFC 9234 section 5.
  See [5.x to 6.0.0 Migration](From-5.x-to-6.x)

---

### confederation

**BGP confederation membership (RFC 5065, 6.0.0+)**

```ini
confederation {
    identifier <asn>;          # the AS Confederation Identifier (required)
    members [ <asn> ... ];     # the other Member-ASes
}
```

**Example:**

```ini
local-as 65001;
peer-as 65002;
confederation {
    identifier 65000;
    members [ 65002 65003 ];
}
```

**Notes:**
- `local-as` is our Member-AS Number; a peer whose `peer-as` is `local-as` or a member is
  inside the confederation
- the OPEN carries the identifier to a peer outside, and `local-as` to a peer inside
- confederation segments are removed from any AS_PATH sent to a peer outside
- `local-as` and `peer-as` must be explicit, `local-as` can not be the identifier, and the
  identifier can not be a member
- See [Confederations](Neighbor-Configuration#confederations-600)

---

### as-set

**Received AS_SET and AS_CONFED_SET (RFC 9774, 6.0.0+)**

```ini
as-set <withdraw|accept>;
```

**Default:** withdraw

A received route whose AS_PATH, or the AS4_PATH of a two octet peer, holds an AS_SET or an
AS_CONFED_SET is treated as withdrawn. `accept` passes it on as an announcement, as before
6.0.0.

---

## Family Directives

### family

**Enable address families**

```ini
family {
    <afi> <safi>;
    <afi> <safi>;
}
```

**Address families:**

| AFI | SAFI | Directive |
|-----|------|-----------|
| ipv4 | unicast | `ipv4 unicast;` |
| ipv4 | multicast | `ipv4 multicast;` |
| ipv4 | nlri-mpls | `ipv4 nlri-mpls;` |
| ipv4 | mpls-vpn | `ipv4 mpls-vpn;` |
| ipv4 | flow | `ipv4 flow;` |
| ipv4 | flow-vpn | `ipv4 flow-vpn;` |
| ipv6 | unicast | `ipv6 unicast;` |
| ipv6 | flow | `ipv6 flow;` |
| ipv6 | flow-vpn | `ipv6 flow-vpn;` |
| l2vpn | vpls | `l2vpn vpls;` |
| l2vpn | evpn | `l2vpn evpn;` |

**Example:**

```ini
neighbor 192.168.1.1 {
    family {
        ipv4 unicast;
        ipv6 unicast;
        ipv4 flow;
    }
}
```

**See also:**
- [Address Families Overview](Address-Families-Overview)

---

## API Directives

### api

**Enable API for dynamic route control**

```ini
api {
    processes [ <process-names> ];
}
```

**Example:**

```ini
neighbor 192.168.1.1 {
    api {
        processes [ announce-routes healthcheck ];
    }
}
```

**Notes:**
- Process names must match `process` blocks
- Multiple processes can be specified

**See also:**
- [API Overview](API-Overview)

---

## Process Directives

### process

**Define external process**

```ini
process <name> {
    run <command>;
    encoder <text|json>;
    respawn <true|false>;
    on-exit <withdraw|keep>;
}
```

**Required fields:**
- `run`: Command to execute

`encoder` defaults to `text` and `respawn` to `true`. Without `on-exit`, the routes of a
process using API 4 are kept when it exits, and those of any other process withdrawn.

**Example:**

```ini
process announce-routes {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

---

### run

**Command to execute for process**

```ini
run <command> [arguments];
```

**Example:**

```ini
run /usr/bin/python3 /etc/exabgp/api/healthcheck.py;
run /etc/exabgp/api/announce.sh;
```

**Notes:**
- Must be absolute path or in $PATH
- Arguments can be specified
- Process receives ExaBGP messages on STDIN

---

### encoder

**Output format for process**

```ini
encoder <text|json>;
```

**Values:**
- `text`: Human-readable text format
- `json`: JSON format

**Example:**

```ini
encoder json;
```

**See also:**
- [Text API Reference](Text-API-Reference)
- [JSON API Reference](JSON-API-Reference)

---

### respawn

**Start the process again if it exits**

```ini
respawn <true|false>;
```

**Default:** true

A process which exits more than five times in about a minute is not started again.

---

### on-exit

**What happens to the routes a process announced when it exits (6.0.0+)**

```ini
on-exit <withdraw|keep>;
```

**Default:** `keep` for a process using API 4, `withdraw` otherwise

With `withdraw`, the routes the process announced are withdrawn from every neighbor when it
exits, respawned or not, and a configured route it had replaced is announced again. `keep`
leaves them announced, as releases before 6.0.0 did. When `on-exit` is not set, a process
using API 4 (the commands of 4.x and 5.x) keeps its routes, and a process using API 6, or
one which never sent a command showing its version, has them withdrawn. The API version is
`exabgp.api.version` when set, otherwise detected from the first command of the process. An
explicit setting always wins. See [When a Process Exits](Process#when-a-process-exits-600).

---

## Capability Directives

### capability

**BGP capabilities configuration**

```ini
capability {
    <capability-name> <value>;
}
```

**Available capabilities:**

```ini
capability {
    asn4 enable;              # 4-byte ASN support
    route-refresh enable;     # Route refresh capability
    graceful-restart <time>;  # Graceful restart (seconds)
    add-path send;            # ADD-PATH send
    add-path receive;         # ADD-PATH receive
    multi-session enable;     # Multi-session support
}
```

**Example:**

```ini
neighbor 192.168.1.1 {
    capability {
        asn4 enable;
        route-refresh enable;
        graceful-restart 120;
    }
}
```

---

### asn4

**4-byte ASN capability**

```ini
asn4 <enable|disable>;
```

**Default:** enable (if peer supports)

**Example:**

```ini
capability {
    asn4 enable;
}
```

---

### route-refresh

**Route refresh capability**

```ini
route-refresh <enable|disable>;
```

**Default:** disable

**Example:**

```ini
capability {
    route-refresh enable;
}
```

---

### graceful-restart

**Graceful restart time**

```ini
graceful-restart <seconds>;
```

**Default:** disabled. `graceful-restart;` with no time uses the hold time.

**Example:**

```ini
capability {
    graceful-restart 180;
}
```

---

### add-path

**ADD-PATH capability**

```ini
add-path <send|receive|send/receive|disable>;
```

**Example:**

```ini
capability {
    add-path send/receive;
}
```

---

## Session Directives

### connect

**Remote TCP destination port**

```ini
connect <port>;
```

**Default:** 179 (standard BGP port).

Set this directly in the `neighbor` block. It selects the peer's TCP port, not a connection retry interval. Use `listen <port>;` for the local listening port; neither setting selects an outbound source port.

**Example:**

```ini
connect 1179;  # Connect to the peer on TCP port 1179
```

---

### passive

**Passive mode (don't initiate connection)**

```ini
passive <true|false>;
```

**Default:** false

**Example:**

```ini
passive true;  # Wait for peer to connect
```

---

### shutdown

**Start the session administratively disabled (6.0.0+)**

```ini
shutdown <true|false>;
```

**Default:** false

**Example:**

```ini
shutdown true;  # Stay down until "neighbor <ip> enable"
```

**Notes:**
- While disabled, ExaBGP does not connect and refuses the peer's connections with Cease /
  Connection Rejected (6, 5); the neighbour keeps its routes
- `neighbor <ip> enable` (v6 API: `peer <ip> enable`) brings it up; `neighbor <ip> disable
  [<text>]` takes it down again with Cease / Administrative Shutdown (6, 2)
- Lets an API process load its routes before the session exists
- A configuration reload only acts on `shutdown` when its value changed in the file, so it
  does not undo an API `disable` or `enable`
- See [Neighbor Configuration](Neighbor-Configuration#shutdown-600)

---

## Static Route Directives

### static

**Static route announcements**

```ini
neighbor 192.168.1.1 {
    static {
        route <prefix> {
            next-hop <ip>;
            <attributes>;
        }
    }
}
```

**Example:**

```ini
neighbor 192.168.1.1 {
    static {
        route 100.10.0.100/32 {
            next-hop self;
            community [ 65001:100 ];
            local-preference 200;
        }
    }
}
```

---

### route

**IPv4/IPv6 unicast route**

```ini
route <prefix> {
    next-hop <ip|self>;
    <attributes>;
}
```

**Attributes:**
- `next-hop`: Next-hop IP or `self`
- `community`: BGP communities
- `extended-community`: Extended communities
- `as-path`: AS path
- `local-preference`: Local preference
- `med`: MED (Multi-Exit Discriminator)
- `origin`: Origin (igp, egp, incomplete)

**Example:**

```ini
route 100.10.0.0/24 {
    next-hop self;
    community [ 65001:100 ];
    local-preference 150;
    med 50;
    origin igp;
}
```

---

### as-path

**AS_PATH of a route**

```ini
as-path <asn>;
as-path [ <asn> ... ] ( <asn> ... ) confed-sequence [ <asn> ... ] confed-set [ <asn> ... ];
as-path [ ];
```

| Written | Segment |
|---------|---------|
| `[ 65001 65002 ]` | AS_SEQUENCE |
| `( 65003 65004 )` | AS_SET |
| `confed-sequence [ 65010 ]` | AS_CONFED_SEQUENCE |
| `confed-set [ 65011 65012 ]` | AS_CONFED_SET |

**Examples:**

```ini
as-path 65001;
as-path [ 65001 65002 ] ( 65003 65004 );
as-path confed-sequence [ 65001 ] [ 65000 100 ];
as-path [ ];                                       # the empty AS_PATH
```

**Notes:**
- segments follow each other, in the order they are sent
- a segment closes with the bracket which opened it, holds at most 255 AS numbers, and can
  not be empty; `as-path [ ]` alone is the empty path
- confederation segments can not be written with `{ }`, as braces delimit sections in the
  configuration
- ExaBGP prints a path the same way, so a route it shows can be given back to it. Before
  6.0.0 it printed a sequence in `( )` and a set in `[ ]`, which swapped them when read back
- AS_SET and AS_CONFED_SET are deprecated by RFC 9774; ExaBGP sends them when written, and
  a peer implementing that RFC treats the route as withdrawn

---

### flow

**FlowSpec route**

```ini
flow {
    route {
        match {
            <conditions>;
        }
        then {
            <actions>;
        }
    }
}
```

**Example:**

```ini
neighbor 192.168.1.1 {
    family {
        ipv4 flow;
    }

    flow {
        route {
            match {
                destination 100.10.0.0/24;
                destination-port =80;
                protocol =tcp;
            }
            then {
                discard;
            }
        }
    }
}
```

**Notes:**
- `rd <rd>;` (flow-vpn), `path-information <id>;` and `next-hop <ip>;` go in the `route`
  block, next to `match` and `then`, not inside them
- `path-information` (6.0.0+) is the ADD-PATH path identifier, sent when ADD-PATH is
  negotiated for the flow family; see [ADD-PATH](ADD-PATH)

**See also:**
- [FlowSpec Overview](FlowSpec-Overview)
- [Match Conditions Reference](Match-Conditions)
- [Actions Reference](Actions-Reference)

---

### L3VPN routes

**L3VPN routes**

A `route` in `static` with a route distinguisher and a label is a VPN route (`ipv4 mpls-vpn`
or `ipv6 mpls-vpn`):

```ini
route <prefix> {
    next-hop <ip>;
    rd <rd>;
    label <label>;
    extended-community [ <communities> ];
}
```

**Example:**

```ini
route 10.0.0.0/24 {
    next-hop 192.168.1.2;
    rd 65001:100;
    label 16;
    extended-community [ target:65001:100 ];
}
```

`route-distinguisher` is accepted as another name for `rd`.

---

## Template Directives

### template

**Define reusable configuration template**

```ini
template {
    neighbor <name> {
        <directives>;
    }
}
```

**Example:**

```ini
template {
    neighbor standard-peer {
        router-id 192.168.1.2;
        local-as 65001;
        family {
            ipv4 unicast;
        }
    }
}

# Use template
neighbor 192.168.1.1 {
    inherit standard-peer;
    peer-as 65000;
    local-address 192.168.1.2;
}

neighbor 192.168.1.3 {
    inherit standard-peer;
    peer-as 65002;
    local-address 192.168.1.2;
}
```

---

### inherit

**Inherit from template**

```ini
inherit <template-name>;
```

**Example:**

```ini
neighbor 192.168.1.1 {
    inherit standard-peer;
    peer-as 65000;
}
```

---

## Alphabetical Index

| Directive | Section | Purpose |
|-----------|---------|---------|
| `add-path` | [Capability](#add-path) | ADD-PATH capability |
| `api` | [API](#api) | Enable API processes |
| `as-path` | [Static](#as-path) | AS_PATH of a route |
| `as-set` | [Neighbor](#as-set) | Received AS_SET handling (RFC 9774) |
| `asn4` | [Capability](#asn4) | 4-byte ASN capability |
| `auto-flush` | [Neighbor](#auto-flush) | Auto-flush updates |
| `capability` | [Capability](#capability-directives) | BGP capabilities |
| `confederation` | [Neighbor](#confederation) | BGP confederation (RFC 5065) |
| `connect` | [Session](#connect) | Remote TCP destination port |
| `description` | [Neighbor](#description) | Neighbor description |
| `encoder` | [Process](#encoder) | Process output format |
| `exabgp.*` | [Global](#global-settings-environment-variables) | Environment settings (API, daemon, log, TCP) |
| `family` | [Family](#family) | Address families |
| `flow` | [Static](#flow) | FlowSpec routes |
| `graceful-restart` | [Capability](#graceful-restart) | Graceful restart time |
| `group-updates` | [Neighbor](#group-updates) | Group route updates |
| `hold-time` | [Neighbor](#hold-time) | BGP hold time |
| `inherit` | [Template](#inherit) | Inherit template |
| `local-address` | [Neighbor](#local-address) | Source IP |
| `local-as` | [Neighbor](#local-as) | Local AS number |
| `md5-password` | [Neighbor](#md5-password) | TCP MD5 auth |
| `neighbor` | [Neighbor](#neighbor) | Define neighbor |
| `on-exit` | [Process](#on-exit) | Routes of a process which exits |
| `passive` | [Session](#passive) | Passive mode |
| `peer-as` | [Neighbor](#peer-as) | Peer AS number |
| `process` | [Process](#process) | Define process |
| `respawn` | [Process](#respawn) | Restart a process which exits |
| `role` | [Neighbor](#role) | RFC 9234 role and OTC marking |
| `route` | [Static](#route) | Static route |
| `route-refresh` | [Capability](#route-refresh) | Route refresh capability |
| `router-id` | [Neighbor](#router-id) | BGP router ID |
| `run` | [Process](#run) | Process command |
| `shutdown` | [Session](#shutdown) | Start the neighbour disabled |
| `static` | [Static](#static-route-directives) | Static routes |
| `template` | [Template](#template) | Define template |
| `incoming-ttl` | [Neighbor](#incoming-ttl) | TTL security (GTSM) |
| `outgoing-ttl` | [Neighbor](#outgoing-ttl) | Multihop TTL |
| `rd` | [Static](#l3vpn-routes) | Route distinguisher of an L3VPN route |
| `label` | [Static](#l3vpn-routes) | MPLS label of an L3VPN route |

---

## Common Configuration Patterns

### Basic BGP Peering

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }
}
```

---

### BGP with API

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ announce-routes ];
    }
}

process announce-routes {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

---

### FlowSpec Controller

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 flow;
    }

    api {
        processes [ flowspec-controller ];
    }
}

process flowspec-controller {
    run /etc/exabgp/api/flowspec.py;
    encoder text;
}
```

---

### Multiple Address Families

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
        l2vpn evpn;
    }

    api {
        processes [ controller ];
    }
}

process controller {
    run /etc/exabgp/api/controller.py;
    encoder json;
}
```

---

### Static Routes with Attributes

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    static {
        route 100.10.0.100/32 {
            next-hop self;
            community [ 65001:100 65001:200 ];
            local-preference 200;
            med 10;
        }

        route 100.10.0.0/24 {
            next-hop self;
            as-path [ 65001 65002 ];
            origin igp;
        }
    }
}
```

---

### Using Templates

```ini
template {
    neighbor internal-peer {
        router-id 192.168.1.2;
        local-as 65001;
        family {
            ipv4 unicast;
            ipv6 unicast;
        }
        capability {
            graceful-restart 120;
        }
    }
}

neighbor 192.168.1.1 {
    inherit internal-peer;
    peer-as 65001;
    local-address 192.168.1.2;
    description "Core-1";
}

neighbor 192.168.1.3 {
    inherit internal-peer;
    peer-as 65001;
    local-address 192.168.1.2;
    description "Core-2";
}
```

---

## Next Steps

### Learn More

- **[Configuration Syntax](Configuration-Syntax)** - Complete syntax guide
- **[First BGP Session](First-BGP-Session)** - Step-by-step setup
- **[API Overview](API-Overview)** - API architecture

### Address Families

- **[FlowSpec Overview](FlowSpec-Overview)** - FlowSpec configuration
- **[IPv4 Unicast](IPv4-Unicast)** - IPv4 unicast routes
- **[L3VPN](L3VPN-Overview)** - MPLS L3VPN

### Examples

- **[Quick Start](Quick-Start)** - First configuration
- **[Installation Guide](Installation-Guide)** - Install and configure

---

**Need help?** Join the [ExaBGP Slack](https://exabgp.slack.com/) or check [GitHub Discussions](https://github.com/Exa-Networks/exabgp/discussions) →

---

