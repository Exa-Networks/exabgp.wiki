# FlowSpec Match Conditions Reference

**Complete reference for all FlowSpec match conditions**

> RFC 8955 (IPv4, obsoletes RFC 5575) / RFC 8956 (IPv6)

---

## Table of Contents

- [Overview](#overview)
- [Match Operators](#match-operators)
- [Destination Prefix](#destination-prefix)
- [Source Prefix](#source-prefix)
- [IP Protocol](#ip-protocol)
- [Destination Port](#destination-port)
- [Source Port](#source-port)
- [TCP Flags](#tcp-flags)
- [Packet Length](#packet-length)
- [ICMP Type](#icmp-type)
- [ICMP Code](#icmp-code)
- [DSCP](#dscp)
- [Fragment](#fragment)
- [Other Conditions](#other-conditions)
- [Combining Conditions](#combining-conditions)
- [Best Practices](#best-practices)
- [Common Patterns](#common-patterns)

---

## Overview

FlowSpec match conditions define **which traffic** to filter.

**Basic structure:**

```python
announce flow route { match { <condition1>; <condition2>; <condition3>; } then { <action>; } }
```

A program writes the whole command on one line, since ExaBGP reads one command per line. In the configuration file the same `match` and `then` blocks go in a `flow { route <name> { ... } }` section.

**Logic:** All conditions must match (AND logic).

**Example:**

```python
match {
    source 10.0.0.0/8;           # AND
    destination-port =80;         # AND
    protocol =tcp;                # AND
}
```

This matches: TCP packets from 10.0.0.0/8 **AND** to port 80 **AND** protocol TCP.

---

## Match Operators

FlowSpec supports numeric comparison operators:

| Operator | Meaning | Example |
|----------|---------|---------|
| `=N` (or `N`) | Equals N | `destination-port =80` |
| `>N` | Greater than N | `packet-length >1500` |
| `<N` | Less than N | `packet-length <64` |
| `>=N` | Greater or equal | `source-port >=1024` |
| `<=N` | Less or equal | `source-port <=65535` |
| `!=N` | Not equal (6.0) | `destination-port !=22` |
| `>=N&<=M` | Range (AND) | `destination-port >=80&<=443` |
| `[ =N =M ]` | Equals N OR M | `destination-port [ =80 =443 ]` |
| `>N&<M` | Greater N AND less M | `packet-length >64&<1500` |

**Important:**
- Use `&` inside one value for AND
- Use a bracketed list `[ ... ]` for OR: each value in the list is an alternative
- There is no `|` operator: `destination-port =80|=443` is refused
- Can combine multiple operators

---

## Destination Prefix

**Match packets destined for specific IP prefix**

**Syntax:**

```python
destination <prefix>
```

**Examples:**

```python
# IPv4 single host
match {
    destination 100.10.0.100/32;
}

# IPv4 network
match {
    destination 100.10.0.0/24;
}

# IPv6 single host
match {
    destination 2001:db8::1/128;
}

# IPv6 network
match {
    destination 2001:db8::/32;
}
```

**Use cases:**
- Protect specific server IPs
- Protect entire subnets
- Protect anycast IPs

A rule holds one destination prefix: RFC 8955 section 4.2 allows each component type once. A second `destination` is refused, in the configuration and on the API (the 5.0 commands included), with a message naming both prefixes, where 5.x sent the component twice. A received flow route repeating a component is treated as withdrawn. To cover two prefixes, announce two rules.

**Example - Protect web server:**

```python
# Web server IP
# HTTP/HTTPS
# 100 MB/s (~800 Mbps)
announce flow route { match { destination 100.10.0.100/32; destination-port [ =80 =443 ]; } then { rate-limit 100000000; } }
```

---

## Source Prefix

**Match packets from specific IP prefix**

**Syntax:**

```python
source <prefix>
```

**Examples:**

```python
# Block single attacker
match {
    source 203.0.113.50/32;
}

# Block entire network
match {
    source 203.0.113.0/24;
}

# Block RFC 1918 private addresses (shouldn't be on internet)
match {
    source 10.0.0.0/8;
}
```

A rule holds one source prefix, for the same reason as the destination: a second `source` is refused, and two networks need two rules.

**Use cases:**
- Block known attackers
- Block spoofed sources
- Block geographic regions (via prefix lists)
- Block unwanted sources

**Example - Block botnet C2:**

```python
# Known C2 network
announce flow route { match { source 198.51.100.0/24; } then { discard; } }
```

---

## IP Protocol

**Match specific IP protocol number**

**Syntax:**

```python
protocol =<number>
protocol =<name>
```

**Common protocols:**

| Protocol | Number | Name |
|----------|--------|------|
| ICMP | 1 | `icmp` |
| IGMP | 2 | `igmp` |
| TCP | 6 | `tcp` |
| UDP | 17 | `udp` |
| GRE | 47 | `gre` |
| ESP | 50 | `esp` |
| AH | 51 | `ah` |
| ICMPv6 | 58 | no name, write `=58` (with `next-header` in an IPv6 rule) |

**Examples:**

```python
# Match TCP (numeric)
match {
    protocol =6;
}

# Match TCP (name)
match {
    protocol =tcp;
}

# Match UDP
match {
    protocol =udp;
}

# Match ICMP
match {
    protocol =icmp;
}

# Match GRE
match {
    protocol =gre;
}
```

**Use cases:**
- Block all ICMP during ICMP flood
- Rate-limit UDP (amplification attacks)
- Filter specific protocols

**Example - Block all ICMP:**

```python
announce flow route { match { protocol =icmp; } then { discard; } }
```

---

## Destination Port

**Match destination port (TCP/UDP)**

**Syntax:**

```python
destination-port <operator><value>
```

**Examples:**

```python
# Exact port
destination-port =80

# Port 80 OR 443
destination-port [ =80 =443 ]

# Ports above 1023 (ephemeral)
destination-port >1023

# Port range (80-443)
destination-port >=80&<=443

# Multiple specific ports
destination-port [ =80 =443 =8080 =8443 ]

# Everything except 22 (6.0)
destination-port [ <22 >22 ]
destination-port !=22
```

**Common ports:**

| Port | Service |
|------|---------|
| 20, 21 | FTP |
| 22 | SSH |
| 23 | Telnet |
| 25 | SMTP |
| 53 | DNS |
| 80 | HTTP |
| 110 | POP3 |
| 143 | IMAP |
| 443 | HTTPS |
| 3306 | MySQL |
| 3389 | RDP |
| 5432 | PostgreSQL |

**Use cases:**
- Protect web servers (80, 443)
- Block attack on specific service
- Rate-limit DNS queries

**Example - Protect web services:**

```python
# HTTP + HTTPS
# 100 MB/s (~800 Mbps)
announce flow route { match { destination 100.10.0.100/32; destination-port [ =80 =443 ]; protocol =tcp; } then { rate-limit 100000000; } }
```

**Example - Block DNS amplification:**

```python
# Large DNS responses, which come from port 53
announce flow route { match { source-port =53; protocol =udp; packet-length >512; } then { discard; } }
```

---

## Source Port

**Match source port (TCP/UDP)**

**Syntax:**

```python
source-port <operator><value>
```

**Examples:**

```python
# Block DNS responses (source port 53)
source-port =53

# Block responses from common amplification vectors
source-port [ =53 =123 =1900 ]  # DNS, NTP, SSDP

# Ephemeral ports (client connections)
source-port >=1024&<=65535

# Privileged ports
source-port <1024
```

**Use cases:**
- Block amplification responses
- Identify server vs. client traffic
- Block specific service responses

**Example - Block NTP amplification:**

```python
# NTP server response
# Large NTP response (amplification)
announce flow route { match { source-port =123; protocol =udp; packet-length >100; } then { discard; } }
```

**Example - Block SSDP amplification:**

```python
# SSDP
announce flow route { match { source-port =1900; protocol =udp; } then { discard; } }
```

---

## TCP Flags

**Match specific TCP flags**

**Syntax:**

```python
tcp-flags [ <flags> ]
```

**Available flags:**

| Flag | Meaning |
|------|---------|
| `fin` | FIN - Connection termination |
| `syn` | SYN - Connection establishment |
| `rst` | RST - Connection reset |
| `push` | PSH - Push data immediately |
| `ack` | ACK - Acknowledgment |
| `urg` | URG - Urgent data |
| `ece` | ECE - ECN echo |
| `cwr` | CWR - Congestion window reduced |

A flag written alone matches a packet which has it set, whatever the other flags. `!flag` matches a packet which does not have it. `&` joins conditions which must all hold, and the values of a bracketed list are alternatives (OR). `+` joins flags into one value, `syn+ack` being the bitmask with both bits; a flag named twice is that flag once, where 5.x added the bits and sent `syn+syn` as `rst`.

**Examples:**

```python
# SYN set (also matches SYN+ACK)
tcp-flags [ syn ]

# SYN set and ACK not set (SYN flood)
tcp-flags [ syn&!ack ]

# SYN and ACK both set (handshake answer)
tcp-flags [ syn&ack ]

# SYN set OR ACK set
tcp-flags [ syn ack ]

# FIN flag
tcp-flags [ fin ]

# RST flag (connection reset)
tcp-flags [ rst ]

# All six flags set (invalid, likely attack)
tcp-flags [ fin&syn&rst&push&ack&urg ]
```

**Use cases:**
- SYN flood detection
- Invalid flag combinations
- Connection abuse

**Example - Block SYN flood:**

```python
# SYN without ACK
# 10 MB/s (~80 Mbps)
announce flow route { match { destination-port =80; protocol =tcp; tcp-flags [ syn&!ack ]; } then { rate-limit 10000000; } }
```

**Example - Block XMAS scan (all flags):**

```python
# All six flags set
announce flow route { match { protocol =tcp; tcp-flags [ fin&syn&rst&push&ack&urg ]; } then { discard; } }
```

**Example - Block NULL scan (no flags):**

```python
# None of the six flags set (a rule without tcp-flags matches every flag combination)
announce flow route { match { protocol =tcp; tcp-flags [ !fin&!syn&!rst&!push&!ack&!urg ]; } then { discard; } }
```

---

## Packet Length

**Match packet size in bytes**

**Syntax:**

```python
packet-length <operator><value>
```

**Examples:**

```python
# Exact size
packet-length =1500

# Larger than a 1500 byte MTU (jumbo)
packet-length >1500

# Tiny packets (runt)
packet-length <64

# Normal range
packet-length >=64&<=1500

# Large packets only
packet-length >=1400
```

**Use cases:**
- Block oversized packets
- Block tiny packets (runt frames)
- Detect amplification (large responses)
- Filter specific packet sizes

**Example - Block oversized packets:**

```python
# Larger than standard MTU (fragments are matched with "fragment", see below)
announce flow route { match { packet-length >1500; } then { discard; } }
```

**Example - Block DNS amplification (large responses):**

```python
# DNS responses shouldn't be this large
announce flow route { match { source-port =53; protocol =udp; packet-length >512; } then { discard; } }
```

**Example - Block runt packets:**

```python
# Below minimum Ethernet frame size
announce flow route { match { packet-length <64; } then { discard; } }
```

---

## ICMP Type

**Match ICMP message type**

**Syntax:**

```python
icmp-type =<number>
```

**Common ICMP types:**

| Type | Name | Description |
|------|------|-------------|
| 0 | Echo Reply | Ping response |
| 3 | Destination Unreachable | Cannot reach destination |
| 5 | Redirect | Route change |
| 8 | Echo Request | Ping |
| 11 | Time Exceeded | TTL expired |
| 13 | Timestamp | Timestamp request |
| 14 | Timestamp Reply | Timestamp response |

**Examples:**

```python
# Block ping requests
icmp-type =8

# Block ping responses
icmp-type =0

# Block destination unreachable
icmp-type =3

# Block time exceeded
icmp-type =11
```

**Use cases:**
- Block ICMP floods
- Block reconnaissance (ping sweeps)
- Block specific ICMP types

**Example - Block ping:**

```python
# Echo request
announce flow route { match { protocol =icmp; icmp-type =8; } then { discard; } }
```

**Example - Block ICMP flood (all types):**

```python
# No icmp-type = match all types
# 1 MB/s (~8 Mbps)
announce flow route { match { protocol =icmp; } then { rate-limit 1000000; } }
```

---

## ICMP Code

**Match ICMP message code (sub-type)**

**Syntax:**

```python
icmp-code =<number>
```

**Common codes (for type 3 - Destination Unreachable):**

| Code | Meaning |
|------|---------|
| 0 | Network unreachable |
| 1 | Host unreachable |
| 2 | Protocol unreachable |
| 3 | Port unreachable |
| 4 | Fragmentation needed |
| 9 | Network administratively prohibited |
| 10 | Host administratively prohibited |
| 13 | Communication administratively prohibited |

**Examples:**

```python
# Port unreachable
match {
    protocol =icmp;
    icmp-type =3;
    icmp-code =3;
}

# Network unreachable
match {
    protocol =icmp;
    icmp-type =3;
    icmp-code =0;
}
```

**Use cases:**
- Filter specific ICMP error messages
- Block reconnaissance responses

**Example - Block port unreachable:**

```python
# Destination unreachable
# Port unreachable
announce flow route { match { protocol =icmp; icmp-type =3; icmp-code =3; } then { discard; } }
```

---

## DSCP

**Match Differentiated Services Code Point (QoS marking)**

**Syntax:**

```python
dscp =<value>
```

**Common DSCP values:**

| DSCP | Name | Use |
|------|------|-----|
| 0 | BE (Best Effort) | Default |
| 46 | EF (Expedited Forwarding) | Voice |
| 34 | AF41 | Video |
| 26 | AF31 | Signaling |
| 10 | AF11 | Bulk data |

**Examples:**

```python
# Match best effort (default)
dscp =0

# Match expedited forwarding (voice)
dscp =46

# Match video
dscp =34
```

**Use cases:**
- Filter by QoS class
- Rate-limit specific traffic classes
- Block marked attack traffic

**Example - Rate-limit best effort during attack:**

```python
# Best effort
# 10 MB/s (~80 Mbps)
announce flow route { match { dscp =0; } then { rate-limit 10000000; } }
```

---

## Fragment

**Match packet fragmentation state**

**Syntax:**

```python
fragment [ <flags> ]
```

**Available flags:**

| Flag | Meaning | Version |
|------|---------|---------|
| `dont-fragment` | Don't Fragment bit set (DF) | IPv4 only |
| `is-fragment` | Any fragment | All versions |
| `first-fragment` | First fragment only | All versions |
| `last-fragment` | Last fragment only | All versions |
| `not-a-fragment` | ~~Not fragmented~~ | ⚠️ **4.x only** (removed in 5.0.0) |

> ⚠️ **Breaking Change in 5.0.0**: The `not-a-fragment` syntax was removed. Use `!is-fragment` instead, which matches a packet that is not a fragment (`dont-fragment` is a different test: it matches the DF bit in the IP header).

**IPv6 has no Don't Fragment bit.** RFC 8956 figure 1 reserves the position RFC 8955 gives to
DF, so `dont-fragment` is meaningless on an `ipv6 flow` rule. Up to 6.0.0 one bitmask served
both families, so a reserved bit arriving on an IPv6 flow was reported back as
`dont-fragment` and the string ExaBGP printed for it was malformed
(`fragment 0Ddont-fragment+first-fragment`). The masks are split per family now, and the IPv6
path cannot report a bit IPv6 does not have.

A fragment value can also be written as a number, read as the bitmask, and since 6.0.0 one
which sets a bit the family does not define is refused (RFC 8955 4.2.2.12, RFC 8956 3.6): 1,
2, 4 and 8 are the IPv4 bits, and the same without 1 (`dont-fragment`) for IPv6. `fragment 255`
used to be sent with the reserved bits set, and `fragment 256` as two octets where the bitmask
is one:

```
fragment 255 sets a reserved bit, the fragment bits are 0x0f (dont-fragment is-fragment first-fragment last-fragment)
```

Flags joined with `+` make one bitmask, and a flag named twice is that flag once. 5.x added
the values, so `is-fragment+is-fragment` was sent as `first-fragment`. The same
applies to `tcp-flags`.

**Examples:**

```python
# Any fragment
fragment [ is-fragment ]

# First fragment
fragment [ first-fragment ]

# Last fragment
fragment [ last-fragment ]

# Don't Fragment bit set
fragment [ dont-fragment ]

# Not fragmented (ExaBGP 4.x syntax - removed in 5.0.0)
# fragment [ not-a-fragment ]  # Use !is-fragment instead

# Not a fragment
fragment [ !is-fragment ]
```

**Use cases:**
- Block all fragments (avoid fragmentation attacks)
- Allow only non-fragmented packets
- Filter specific fragment types

**Example - Block all fragments:**

```python
announce flow route { match { fragment [ is-fragment ]; } then { discard; } }
```

**Example - Match packets with DF bit set:**

```python
announce flow route { match { fragment [ dont-fragment ]; } then { accept; } }
```

**Example - Block all fragments:**

```python
# Match fragments
# Drop them
announce flow route { match { fragment [ is-fragment ]; } then { discard; } }
# Non-fragmented packets pass through
```

**Note:** Fragment filtering can break legitimate traffic using large MTUs or IPv6 (which relies on fragmentation).

---

## Other Conditions

| Condition | Matches | Family |
|-----------|---------|--------|
| `port <operator><value>` | Source OR destination port (RFC 8955 type 4) | IPv4 and IPv6 |
| `next-header <operator><value>` | IPv6 next header, in place of `protocol` (RFC 8956 type 3) | IPv6 only |
| `traffic-class <operator><value>` | The DSCP of an IPv6 packet, 0 to 63, in place of `dscp` (RFC 8956 type 11, read as six bits on receipt as RFC 8955 defines it) | IPv6 only |
| `flow-label <operator><value>` | IPv6 flow label (RFC 8956 type 13) | IPv6 only |
| `source-ipv4`, `destination-ipv4`, `source-ipv6`, `destination-ipv6` | Other spellings of `source` and `destination` | |

A rule matches one address family, set by its `source` or `destination` prefix. `protocol` and `next-header` are the same type 3, so either is accepted in a rule with an IPv6 prefix, and `next-header` is the IPv6 name for it.

```python
# IPv6: TCP to 2001:db8::/32
announce flow route { match { destination 2001:db8::/32; next-header =tcp; } then { discard; } }
```

---

## Combining Conditions

**All conditions in a match block use AND logic.**

### Example 1: Specific Attack

```python
# From 10.0.0.0/8 AND
# To 100.10.0.100 AND
# Port 80 AND
# TCP AND
# SYN flag set
announce flow route { match { source 10.0.0.0/8; destination 100.10.0.100/32; destination-port =80; protocol =tcp; tcp-flags [ syn ]; } then { discard; } }
```

**Matches:** TCP SYN packets from 10.0.0.0/8 to 100.10.0.100:80.

---

### Example 2: Multiple Ports (OR Logic)

```python
# Port 80 OR 443 OR 8080
announce flow route { match { destination 100.10.0.100/32; destination-port [ =80 =443 =8080 ]; protocol =tcp; } then { rate-limit 100000000; } }
```

**Matches:** TCP to 100.10.0.100 on ports 80, 443, or 8080.

---

### Example 3: Complex Attack Pattern

```python
# Target network AND
# UDP AND
# From DNS servers AND
# Large packets (amplification)
announce flow route { match { destination 100.10.0.0/24; protocol =udp; source-port =53; packet-length >512; } then { discard; } }
```

**Matches:** DNS amplification attack (UDP from port 53 with large packets).

---

## Best Practices

### 1. Be Specific

**Bad (too broad):**

```python
match {
    protocol =tcp;
}
then {
    discard;
}
```

Blocks **all TCP traffic** (including SSH, database connections, etc.).

**Good (specific):**

```python
match {
    source 10.0.0.0/8;
    destination-port =80;
    protocol =tcp;
    tcp-flags [ syn ];
}
then {
    discard;
}
```

Blocks only TCP SYN packets from 10.0.0.0/8 to port 80.

---

### 2. Test Before Deploying

**Always test FlowSpec rules in lab environment first:**

```python
# Test: rate-limit instead of discard
match {
    destination 100.10.0.100/32;
    destination-port =80;
}
then {
    rate-limit 100000;  # Low limit to test
}
```

After confirming it works, increase rate or change to discard.

---

### 3. Use Specific Prefixes

**Bad (too broad):**

```python
source 0.0.0.0/0;  # Entire internet
```

**Good (specific):**

```python
source 203.0.113.0/24;  # Specific attack source
```

---

### 4. Monitor Rule Effectiveness

**Log when rules are announced:**

```python
import logging

logging.info(f"Blocking SYN flood from {attacker_ip}")
# send() writes the command and reads ExaBGP's answer, see Writing-API-Programs
send(f"announce flow route {{ match {{ source {attacker_ip}/32; tcp-flags [ syn&!ack ]; }} then {{ discard; }} }}")
```

**Track metrics:**
- Bandwidth before/after rule
- Number of packets blocked
- Attack duration

---

### 5. Auto-Expire Rules

```python
import time

expiry = {}  # rule -> time at which it is withdrawn

def announce_for(rule, timeout=300):
    """Announce a rule (the text after "announce ") and withdraw it after timeout seconds"""
    if send(f"announce {rule}"):  # send() as in Writing-API-Programs
        expiry[rule] = time.time() + timeout

def withdraw_expired():
    """Call this regularly from the program's main loop"""
    now = time.time()
    for rule, when in list(expiry.items()):
        if when <= now and send(f"withdraw {rule}"):
            del expiry[rule]

# Announce with 5-minute timeout
announce_for("flow route { match { source 203.0.113.0/24; } then { discard; } }", 300)
```

Every command goes through the same `send()`, from the main loop: a second thread writing commands and reading answers at the same time would take answers meant for the other.

---

## Common Patterns

### SYN Flood Protection

```python
match {
    destination 100.10.0.100/32;
    destination-port [ =80 =443 ];
    protocol =tcp;
    tcp-flags [ syn ];
}
then {
    rate-limit 10000000;  # 10 MB/s (~80 Mbps)
}
```

---

### DNS Amplification

```python
match {
    source-port =53;
    protocol =udp;
    packet-length >512;
}
then {
    discard;
}
```

---

### NTP Amplification

```python
match {
    source-port =123;
    protocol =udp;
    packet-length >100;
}
then {
    discard;
}
```

---

### ICMP Flood

```python
match {
    protocol =icmp;
    icmp-type =8;  # Echo request
}
then {
    rate-limit 1000000;  # 1 MB/s (~8 Mbps)
}
```

---

### Block Fragmented Packets

```python
match {
    fragment [ is-fragment ];
}
then {
    discard;
}
```

---

### UDP Flood to Service

```python
match {
    destination 100.10.0.100/32;
    destination-port =80;
    protocol =udp;
}
then {
    discard;
}
```

---

### Port Scan Detection

```python
match {
    destination 100.10.0.0/24;
    tcp-flags [ syn ];
    destination-port >=1&<=1024;  # Scan privileged ports
}
then {
    rate-limit 1000000;
}
```

---

## Next Steps

### Learn More

- **[FlowSpec Overview](FlowSpec-Overview)** - Introduction to FlowSpec
- **[Actions Reference](Actions-Reference)** - What to do with matched traffic
- **[DDoS Mitigation Guide](DDoS-Mitigation)** - Complete mitigation workflow

### API Reference

- **[Text API Reference](Text-API-Reference)** - FlowSpec API commands
- **[API Commands](API-Commands)** - Command reference

### Examples

- **[Quick Start](Quick-Start)** - First FlowSpec rule
- **[Production Best Practices](Production-Best-Practices)** - Production deployment

---

**Ready to define actions?** See [Actions Reference](Actions-Reference) →

---

