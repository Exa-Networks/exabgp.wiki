# Configuration Directives Reference

**A-Z alphabetical reference for all ExaBGP configuration directives**

> 📚 **For complete configuration examples**, see [Configuration Syntax](Configuration-Syntax)

---

## Table of Contents

- [Overview](#overview)
- [Global Directives](#global-directives)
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
# Global settings
[exabgp.api]
ack = true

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

## Global Directives

### [exabgp.api]

**API configuration section**

```ini
[exabgp.api]
ack = true          # Enable command acknowledgment (4.x, 5.x, 6.x)
encoder = text      # Default encoder: text or json
```

**Values:**
- `ack`: `true` or `false` (default: `true`)
- `encoder`: `text` or `json`

**See also:**
- [API Overview - Command Acknowledgment](API-Overview#command-acknowledgment-ack-feature)

---

### [exabgp.reactor] (6.0.0+)

**Reactor configuration section (ExaBGP 6.0.0+ only)**

```ini
[exabgp.reactor]
speed = 1.0
```

**Values:**
- `speed`: Reactor loop time (default: `1.0`)
  - Only modify if you understand the code

**Note:** ExaBGP 6.0.0 uses the async/await reactor as the only mode. Generator-based callbacks still work inside the async system for backward compatibility.

**See also:**
- [Migration from 5.x to 6.x](From-5.x-to-6.x#async-reactor-now-default)

---

### [exabgp.daemon]

**Daemon mode configuration**

```ini
[exabgp.daemon]
daemonize = true    # Run as daemon
pid = /var/run/exabgp.pid
user = exabgp       # Drop privileges to this user
```

**Values:**
- `daemonize`: `true` or `false`
- `pid`: Path to PID file
- `user`: Username to drop privileges to

---

### [exabgp.log]

**Logging configuration**

```ini
[exabgp.log]
destination = syslog        # stdout, syslog, or file path
level = INFO                # DEBUG, INFO, WARNING, ERROR, CRITICAL
all = true                  # Log all messages
configuration = true        # Log configuration parsing
reactor = true              # Log event loop
processes = true            # Log process communication
network = true              # Log network events
packets = true              # Log BGP packets
message = true              # Log BGP messages
rib = true                  # Log RIB changes
timer = false               # Log timers
routes = false              # Log route changes
```

**Log levels:**
- `DEBUG`: Detailed debug information
- `INFO`: General information
- `WARNING`: Warning messages
- `ERROR`: Error messages
- `CRITICAL`: Critical errors

**Example:**

```ini
[exabgp.log]
destination = /var/log/exabgp.log
level = INFO
packets = true
message = true
```

---

### [exabgp.tcp]

**TCP connection settings**

```ini
[exabgp.tcp]
bind = ''           # Local IP to bind (empty = all)
port = 179          # BGP port
attempts = 0        # ⚠️ (internal/debug) Connection attempts (0=infinite). Not for production use.
```

⚠️ **Note**: The `attempts` option is an internal/debugging feature and is **not recommended for production use**. It controls the number of TCP connection attempts (0 = infinite retries). This replaced the deprecated `once` option from ExaBGP 4.x.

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

**Required:** Yes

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

**Required:** Yes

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
local-as 4200000001;      # 4-byte ASN
local-as 65001.1;         # 4-byte ASN (asdot notation)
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
- Keepalive interval = hold-time / 3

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
- Cannot be combined with `outgoing-ttl`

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
- Cannot be combined with `incoming-ttl`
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
| ipv4 | flowspec | `ipv4 flowspec;` |
| ipv6 | unicast | `ipv6 unicast;` |
| ipv6 | flowspec | `ipv6 flowspec;` |
| l2vpn | vpls | `l2vpn vpls;` |
| l2vpn | evpn | `l2vpn evpn;` |

**Example:**

```ini
neighbor 192.168.1.1 {
    family {
        ipv4 unicast;
        ipv6 unicast;
        ipv4 flowspec;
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
}
```

**Required fields:**
- `run`: Command to execute
- `encoder`: Output format (text or json)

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

**Default:** enable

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

**Default:** 120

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

**Connection retry time**

```ini
connect <seconds>;
```

**Default:** 5

**Example:**

```ini
connect 30;  # Retry every 30 seconds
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
        ipv4 flowspec;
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

**See also:**
- [FlowSpec Overview](FlowSpec-Overview)
- [Match Conditions Reference](Match-Conditions)
- [Actions Reference](Actions-Reference)

---

### vpnv4 / vpnv6

**L3VPN routes**

```ini
vpnv4 <prefix> {
    next-hop <ip>;
    route-distinguisher <rd>;
    label <label>;
    extended-community [ <communities> ];
}
```

**Example:**

```ini
vpnv4 10.0.0.0/24 {
    next-hop 192.168.1.2;
    route-distinguisher 65001:100;
    label 16;
    extended-community [ target:65001:100 ];
}
```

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
| `asn4` | [Capability](#asn4) | 4-byte ASN capability |
| `auto-flush` | [Neighbor](#auto-flush) | Auto-flush updates |
| `capability` | [Capability](#capability-directives) | BGP capabilities |
| `connect` | [Session](#connect) | Connection retry time |
| `description` | [Neighbor](#description) | Neighbor description |
| `encoder` | [Process](#encoder) | Process output format |
| `[exabgp.api]` | [Global](#exabgpapi) | API settings |
| `[exabgp.daemon]` | [Global](#exabgpdaemon) | Daemon settings |
| `[exabgp.log]` | [Global](#exabgplog) | Logging settings |
| `[exabgp.tcp]` | [Global](#exabgptcp) | TCP settings |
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
| `passive` | [Session](#passive) | Passive mode |
| `peer-as` | [Neighbor](#peer-as) | Peer AS number |
| `process` | [Process](#process) | Define process |
| `route` | [Static](#route) | Static route |
| `route-refresh` | [Capability](#route-refresh) | Route refresh capability |
| `router-id` | [Neighbor](#router-id) | BGP router ID |
| `run` | [Process](#run) | Process command |
| `static` | [Static](#static-route-directives) | Static routes |
| `template` | [Template](#template) | Define template |
| `incoming-ttl` | [Neighbor](#incoming-ttl) | TTL security (GTSM) |
| `outgoing-ttl` | [Neighbor](#outgoing-ttl) | Multihop TTL |
| `vpnv4` | [Static](#vpnv4--vpnv6) | L3VPN IPv4 route |
| `vpnv6` | [Static](#vpnv4--vpnv6) | L3VPN IPv6 route |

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
        ipv4 flowspec;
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
        ipv4 flowspec;
        ipv6 flowspec;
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
- **[IPv4 Unicast](Unicast)** - IPv4 unicast routes
- **[L3VPN](Overview)** - MPLS L3VPN

### Examples

- **[Quick Start](Quick-Start)** - First configuration
- **[Installation Guide](Installation-Guide)** - Install and configure

---

**Need help?** Join the [ExaBGP Slack](https://exabgp.slack.com/) or check [GitHub Discussions](https://github.com/Exa-Networks/exabgp/discussions) →

---

