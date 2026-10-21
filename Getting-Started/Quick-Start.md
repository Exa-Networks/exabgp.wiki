# Quick Start Guide

**Get ExaBGP running in 5 minutes**

> **ℹ️ Version Notice**
>
> This guide covers **ExaBGP 6.0.0** (main branch). Python 3.12+ required.
>
> Upgrading from an older version? See [Migration Guides](Migration-Guide).

---

## Table of Contents

- [What is ExaBGP?](#what-is-exabgp)
- [Important: What ExaBGP Does NOT Do](#important-what-exabgp-does-not-do)
- [Installation](#installation)
- [Your First BGP Session](#your-first-bgp-session)
- [Your First API Program](#your-first-api-program)
- [Next Steps](#next-steps)

---

## What is ExaBGP?

ExaBGP is a **pure BGP protocol implementation** that allows you to control BGP route announcements programmatically. It's the BGP swiss army knife of networking.

**🔥 Most Popular Use Case: Health-Check Based Routing**

ExaBGP's killer feature is **automatic route control based on service health**:
- Your application monitors its own health
- When healthy → announce route via BGP → receive traffic
- When failing → withdraw route via BGP → stop receiving traffic
- **No external monitoring needed** - the application controls its own routing
- **Automatic failover** - routers redirect traffic to healthy instances (5-15 seconds)

**Other common use cases:**
- **DDoS Mitigation** via FlowSpec (pioneered open-source FlowSpec)
- **Anycast Management** with automatic site failover
- **Load Balancing** using BGP ECMP across healthy instances
- **Traffic Engineering** and SDN integration
- **Network Automation** with application-driven routing

---

## Important: What ExaBGP Does NOT Do

> ⚠️ **Critical Concept**: ExaBGP does NOT manipulate the kernel routing table (RIB/FIB).

**ExaBGP is a pure BGP protocol implementation.** It speaks BGP to routers, but:
- ❌ Does NOT install routes in the kernel
- ❌ Does NOT forward packets
- ❌ Is NOT a router

**What it DOES:**
- ✅ Announces routes to BGP peers (routers install them)
- ✅ Receives routes from BGP peers (your program processes them)
- ✅ Provides a simple API (STDIN/STDOUT) for your programs to control BGP

**Think of it as:** Your application tells ExaBGP "announce this route" → ExaBGP tells the router → Router installs it and forwards traffic.

---

## Installation

### Option 1: pipx (Recommended)

```bash
pipx install exabgp
```

### Option 2: uv (fast, modern)

```bash
uv tool install exabgp
```

### Option 3: From Source (latest development)

```bash
git clone https://github.com/Exa-Networks/exabgp.git
cd exabgp
pip install -e .
```

### Verify Installation

```bash
exabgp version
```

---

## Your First BGP Session

Let's create a simple configuration that announces a route to a BGP peer.

### Step 1: Create Configuration File

Create `/etc/exabgp/exabgp.conf`:

```ini
# Minimal BGP configuration
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    # Announce a static route
    static {
        route 100.10.0.0/24 next-hop 192.168.1.2;
    }
}
```

**What this does:**
- Peers with router `192.168.1.1` (AS 65000)
- Our router-id is `192.168.1.2` (AS 65001)
- Announces `100.10.0.0/24` to the peer
- The peer (router) will install this route and forward traffic to us

### Step 2: Run ExaBGP

```bash
exabgp /etc/exabgp/exabgp.conf
```

ExaBGP logs the loading of its configuration, then the connection to the neighbor; the router shows the session as established and the route as received.

**That's it!** Your first BGP session is established and the route is announced.

---

## Your First API Program

The real power of ExaBGP is the **API** - your programs control route announcements dynamically.

### Use Case: High Availability with Health Checks

Announce a service IP only when the service is healthy. If the service fails, withdraw the route automatically.

ExaBGP ships with a health checker, `exabgp healthcheck`, which does exactly this without any code of your own. ExaBGP starts it as a process, it runs a check command at a regular interval, and it announces or withdraws the service address according to the result.

### Step 1: Update Configuration

Update `/etc/exabgp/exabgp.conf`:

```ini
process watch-service {
    run exabgp healthcheck --cmd "nc -z 100.10.0.100 80" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    # API process - the health checker controls announcements
    api {
        processes [ watch-service ];
    }
}
```

The checker adds `100.10.0.100/32` to the loopback interface when it starts, which needs root. When ExaBGP does not run as root, add the address yourself and give the checker `--no-ip-setup`. When `exabgp` is not on ExaBGP's `PATH`, `run /usr/bin/python3 -m exabgp healthcheck ...` starts the same checker.

### Step 2: Run ExaBGP

```bash
exabgp /etc/exabgp/exabgp.conf
```

**What happens:**
1. ExaBGP starts and launches the health checker
2. The checker runs `nc -z 100.10.0.100 80` every 5 seconds, and every second while the state of the service is changing
3. After 3 successful checks in a row, it announces `100.10.0.100/32` to the router, with the local address of the session as next hop
4. After 3 failed checks in a row, it withdraws `100.10.0.100/32`
5. Router automatically redirects traffic based on route presence

**Result:** Automatic high availability! If the service fails, the route is withdrawn and traffic goes elsewhere.

Without `--withdraw-on-down`, the checker keeps the route announced while the service is down, with a worse MED (1000 instead of 100), so that the routers prefer a healthy server but keep this one as a last resort. The [Healthcheck](Healthcheck-Module) page describes every option: the timers, draining a server with `--disable`, communities, and commands run on each state change.

When the decision needs more than the exit code of one command, you can write your own program. [Writing API Programs](Writing-API-Programs#templates) has templates in Python, shell and Go which do the same job and read ExaBGP's answer to each command correctly.

---

## How the API Works

ExaBGP uses a simple **STDIN/STDOUT** API:

```
┌──────────────┐                 ┌──────────┐
│ Your Program │ STDOUT ────────→│ ExaBGP   │
│              │                 │          │
│ Python/Bash/ │ STDIN  ←────────│ BGP      │
│ Any Language │                 │ Speaker  │
└──────────────┘                 └──────────┘
                                       │
                                       │ BGP Protocol
                                       ↓
                                 ┌──────────┐
                                 │ Router   │
                                 └──────────┘
```

**To announce a route:**
```python
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.1", flush=True)
```

**To withdraw a route:**
```python
print("peer * withdraw route 100.10.0.0/24", flush=True)
```

ExaBGP answers each command with one line on the program's STDIN, `done` or `error`, and the program must read it: unread answers make ExaBGP 5.x block once the pipe is full, and make the memory of ExaBGP 6.0 grow. See [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

**To receive updates from router:**
```python
for line in sys.stdin:
    # Process BGP updates from router
    message = json.loads(line)
```

That's it. No complex libraries. Any language that can read/write STDIN/STDOUT can control BGP.

---

## Common Use Cases

### 1. DDoS Mitigation (FlowSpec)

Automatically block attack traffic by announcing FlowSpec rules:

```python
# Block SYN flood from 10.0.0.0/8 to port 80
print("peer * announce flow route { "
      "match { source 10.0.0.0/8; destination-port =80; tcp-flags [ syn ]; } "
      "then { discard; } "
      "}")
```

The router immediately drops matching packets. **ExaBGP pioneered open-source FlowSpec** (now also in GoBGP, FRRouting, BIRD).

### 2. Anycast Service Announcement

Multiple servers announce the same IP. Router uses ECMP to distribute load:

```python
# Each server announces the same service IP
print("peer * announce route 100.10.0.100/32 next-hop 192.0.2.1")
```

If one server fails (route withdrawn), traffic automatically goes to healthy servers.

### 3. Traffic Engineering

Control traffic paths with BGP communities and metrics:

```python
# Prefer this path (lower MED)
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.1 med 100")

# Backup path (higher MED), announced by the backup server
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.2 med 200")
```

---

## Next Steps

### 📚 Learn More

- **[Installation Guide](Installation-Guide)** - Detailed installation for all platforms
- **[First BGP Session](First-BGP-Session)** - Step-by-step BGP fundamentals
- **[API Overview](API-Overview)** - Complete API documentation
- **[Configuration Syntax](Configuration-Syntax)** - Full configuration reference

### 🎯 Explore Use Cases

- **[DDoS Mitigation](DDoS-Mitigation)** - FlowSpec for automated DDoS response
- **[High Availability](Service-High-Availability)** - Health checks and anycast
- **[Load Balancing](Anycast-Management)** - BGP-based load distribution

### 🔧 Dive Deeper

- **[FlowSpec Overview](FlowSpec-Overview)** - Traffic filtering with BGP
- **[Text API Reference](Text-API-Reference)** - All API commands
- **[98 Configuration Examples](Examples-Index)** - Real-world configs

### 🌐 Community

- **GitHub**: https://github.com/Exa-Networks/exabgp
- **Slack**: https://exabgp.slack.com
- **Mailing List**: exabgp-users@googlegroups.com

---

## Production Deployments

Organisations that have described their use of ExaBGP in public include:

- **Facebook/Meta**: announcing the VIPs of the Katran L4 load balancer (2018), and the anycast IP of its DHCP servers (2016)
- **Dailymotion**: a fully routed on-premises Kubernetes network (2019)
- **Oracle Dyn**: anycast routes, and FlowSpec rules for DDoS response (2017)

See [Production Users](Production-Users) for every entry, its source, and what the source says.

---

## Quick Reference Card

### Basic Commands

```bash
# Install
pipx install exabgp

# Run with config
exabgp /etc/exabgp/exabgp.conf

# Run with debug
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf

# Reload configuration (send SIGUSR1)
kill -USR1 $(pidof exabgp)

# Graceful shutdown (send SIGTERM)
kill -TERM $(pidof exabgp)
```

### API Commands (print to STDOUT)

```python
# IPv4 Unicast
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.1")
print("peer * withdraw route 100.10.0.0/24")

# IPv6 Unicast
print("peer * announce route 2001:db8::/32 next-hop 2001:db8::1")

# FlowSpec
print("peer * announce flow route { match { destination 100.10.0.0/24; } then { discard; } }")

# With attributes
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.1 med 100 local-preference 200")
print("peer * announce route 100.10.0.0/24 next-hop 192.0.2.1 community [65000:100]")

# Flush output (critical!)
sys.stdout.flush()
```

---

## Troubleshooting

### BGP Session Not Establishing

**Check:**
1. Router can reach `local-address`
2. `router-id` is set and unique
3. Firewall allows TCP port 179
4. AS numbers match router config

**Debug:**
```bash
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf
```

### Routes Not Announced

**Check:**
1. Your program prints to STDOUT
2. You call `sys.stdout.flush()` after each print
3. ExaBGP log shows "announced route"
4. Router's BGP table shows the route

**Verify on router:**
```bash
# Cisco
show ip bgp neighbor 192.168.1.2 received-routes

# Juniper
show route receive-protocol bgp 192.168.1.2

# FRRouting
show ip bgp neighbor 192.168.1.2 received-routes
```

### API Program Not Starting

**Check:**
1. Script is executable (`chmod +x`)
2. Correct shebang (`#!/usr/bin/env python3`)
3. ExaBGP log shows "process started"

**Debug:**
```bash
# Run the health checker by hand: it prints the commands it would send
exabgp healthcheck --cmd "nc -z 100.10.0.100 80" --ip 100.10.0.100/32 --no-ip-setup --rise 1 --interval 0

# Run your own script manually
/etc/exabgp/my-program.py

# Check ExaBGP log
tail -f /var/log/exabgp.log
```

---

## Key Concepts Recap

✅ **ExaBGP is a BGP protocol speaker, NOT a router**
✅ **It does NOT install routes in the kernel**
✅ **Your program controls BGP via simple STDIN/STDOUT API**
✅ **Routers receive BGP updates and install routes**
✅ **Traffic flows based on router's routing decisions**

---

**Need help?** Check the [FAQ](FAQ) or ask on [Slack](https://exabgp.slack.com).

**Ready to learn more?** Continue to [Installation Guide](Installation-Guide) →

---

