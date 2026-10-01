# Anycast Management with ExaBGP

**Automated anycast network control for high availability and geographic distribution**

> 🌐 **ExaBGP enables application-driven anycast** - your services control their own routing

---

## Table of Contents

- [Overview](#overview)
- [How Anycast Works](#how-anycast-works)
- [Why ExaBGP for Anycast?](#why-exabgp-for-anycast)
- [Architecture Patterns](#architecture-patterns)
- [Service IP Management](#service-ip-management)
- [Health Check Integration](#health-check-integration)
- [Common Use Cases](#common-use-cases)
- [Implementation Guide](#implementation-guide)
- [Failover Scenarios](#failover-scenarios)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [Real-World Examples](#real-world-examples)

---

## Overview

**Anycast** is a network addressing method where the same IP address is announced from multiple locations. Traffic is automatically routed to the nearest/healthiest instance.

### The Anycast Concept

**Traditional Unicast:**
```
Client → Single Server IP (100.10.0.100)
         One location, single point of failure
```

**Anycast:**
```
Client → Same IP (100.10.0.100) announced from multiple locations
         ├─ Location A (if A is closest/healthy)
         ├─ Location B (if B is closest/healthy)
         └─ Location C (if C is closest/healthy)
```

**ExaBGP's Role:**
- Services announce their availability via BGP
- Health checks control announcements
- Automatic failover when services fail
- No manual intervention required

---

## How Anycast Works

### Basic Flow

**1. Service IPs Configured**
```bash
# On each server (loopback interface)
ip addr add 100.10.0.100/32 dev lo
```

**2. ExaBGP Announces Availability**
```python
# When service is healthy
announce route 100.10.0.100/32 next-hop self
```

**3. Network Routes Traffic**
```
Router receives announcements from multiple locations
→ BGP best path selection (closest/lowest metric wins)
→ Traffic routed to nearest healthy instance
```

**4. Automatic Failover**
```python
# When service fails health check
withdraw route 100.10.0.100/32
```

```
Network converges to remaining healthy instances
→ Traffic automatically rerouted
→ Users experience minimal disruption (BGP convergence ~5-15 seconds)
```

---

## Why ExaBGP for Anycast?

### Advantages

**vs. Hardware Load Balancers:**
- ✅ **No single point of failure**: Distributed across all nodes
- ✅ **Lower cost**: No expensive load balancer hardware
- ✅ **Geographic distribution**: Works across data centers/regions
- ✅ **Application-aware**: Services control their own routing

**vs. DNS-based Failover:**
- ✅ **Faster failover**: BGP convergence (~5-15 sec) vs. DNS TTL (minutes)
- ✅ **Automatic**: No DNS record updates required
- ✅ **Client-agnostic**: Works regardless of DNS caching
- ✅ **Connection-level**: Existing connections unaffected during failover

**vs. Static BGP Announcements:**
- ✅ **Health-aware**: Automatic withdrawal when service fails
- ✅ **Dynamic**: Announce/withdraw based on real-time service state
- ✅ **Flexible**: Custom health check logic
- ✅ **Application-driven**: Service determines when it's ready

---

## Architecture Patterns

### Pattern 1: Direct BGP Peering

**Simple deployment - each server peers directly with network:**

```
┌──────────────────┐         ┌──────────────────┐
│ Server 1         │         │ Server 2         │
│ ┌──────────────┐ │         │ ┌──────────────┐ │
│ │ Service      │ │         │ │ Service      │ │
│ │ 100.10.0.100 │ │         │ │ 100.10.0.100 │ │
│ └──────┬───────┘ │         │ └──────┬───────┘ │
│ ┌──────┴───────┐ │         │ ┌──────┴───────┐ │
│ │ ExaBGP       │◄┼─────────┼─┤ ExaBGP       │ │
│ └──────┬───────┘ │  iBGP   │ └──────┬───────┘ │
└────────┼─────────┘         └────────┼─────────┘
         │                            │
         └────────────┬───────────────┘
                      │
                      ▼
              ┌──────────────┐
              │ Edge Router  │
              └──────────────┘
                      │
                      ▼
                Client Traffic
```

**Characteristics:**
- Simple topology
- Each server announces its own service IP
- Edge router sees multiple paths, chooses best
- Good for small deployments (< 50 servers)

---

### Pattern 2: Route Server (Recommended)

**Scalable deployment with route reflectors:**

```
┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐
│Server 1 │  │Server 2 │  │Server 3 │  │Server N │
│ExaBGP   │  │ExaBGP   │  │ExaBGP   │  │ExaBGP   │
└────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘
     │            │            │            │
     └────────────┴────────────┴────────────┘
                  │ iBGP
                  ▼
          ┌──────────────┐
          │ Route Server │ (Route Reflector)
          │ (Redundant)  │
          └──────┬───────┘
                 │
     ┌───────────┼───────────┐
     │           │           │
     ▼           ▼           ▼
┌─────────┐ ┌─────────┐ ┌─────────┐
│ Edge    │ │ Edge    │ │ Edge    │
│ Router  │ │ Router  │ │ Router  │
└─────────┘ └─────────┘ └─────────┘
```

**Benefits:**
- Scales to thousands of servers
- Reduced BGP session count
- Centralized policy control
- Standard BGP best practice

---

### Pattern 3: Multi-Region Anycast

**Global anycast across multiple regions:**

```
Region A (US-East)          Region B (EU-West)
┌──────────────┐            ┌──────────────┐
│ Servers      │            │ Servers      │
│ ExaBGP       │            │ ExaBGP       │
│ 100.10.0.100 │            │ 100.10.0.100 │
└──────┬───────┘            └──────┬───────┘
       │                           │
       ▼                           ▼
┌──────────────┐            ┌──────────────┐
│ Route Server │            │ Route Server │
│ US-East      │            │ EU-West      │
└──────┬───────┘            └──────┬───────┘
       │                           │
       └──────────┬─────────────────┘
                  │
                  ▼
          ┌──────────────┐
          │ Global       │
          │ Backbone     │
          └──────────────┘

Clients routed to nearest region automatically
```

**Use cases:**
- CDN-style content delivery
- Global DNS anycast
- Latency-sensitive applications
- Geographic redundancy

---

## Service IP Management

### Loopback Configuration

**Configure service IPs on loopback interface (all servers):**

**Linux:**
```bash
# Add service IP to loopback
ip addr add 100.10.0.100/32 dev lo

# Make persistent (Ubuntu/Debian - /etc/network/interfaces)
auto lo:0
iface lo:0 inet static
    address 100.10.0.100
    netmask 255.255.255.255

# Or systemd-networkd (/etc/systemd/network/10-lo0.network)
[Match]
Name=lo

[Address]
Address=100.10.0.100/32
```

**FreeBSD:**
```bash
# /etc/rc.conf
ifconfig_lo0_alias0="inet 100.10.0.100 netmask 255.255.255.255"
```

---

### Multiple Service IPs

**Announce multiple service IPs per server:**

Each service gets its own `exabgp healthcheck` process, with its own check and its own address, so one failed service only withdraws its own IP:

```ini
process watch-web {
    run exabgp healthcheck --name web --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}

process watch-dns {
    run exabgp healthcheck --name dns --cmd "dig +time=1 +tries=1 @127.0.0.1 example.com" --ip 100.10.0.101/32 --withdraw-on-down;
    encoder text;
}

process watch-db {
    run exabgp healthcheck --name db --cmd /etc/exabgp/check-db.sh --ip 100.10.0.102/32 --withdraw-on-down;
    encoder text;
}
```

The database check is a script, `/etc/exabgp/check-db.sh`, because the configuration parser cannot read a quoted `--cmd` argument which contains a second pair of quotes:

```bash
#!/bin/sh
exec mysql -u check -e 'SELECT 1'
```

The three processes are then named together in the neighbour's `api { processes [ watch-web watch-dns watch-db ]; }` block. [Healthcheck](Healthcheck-Module) describes the checker and every option it accepts.

---

## Health Check Integration

### Basic TCP Health Check

**Simple TCP port check:**

The health checker shipped with ExaBGP runs a command every `--interval` seconds and counts an exit code of zero as a pass, so a TCP port check is a single command:

```ini
process healthcheck {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

With `--withdraw-on-down`, the route is withdrawn while the service fails. Without it, the checker keeps announcing the route with a worse MED (1000 instead of 100), which leaves the failed server as a last resort. [Healthcheck](Healthcheck-Module) describes both behaviours and every option.

---

### HTTP Health Check with Status Code

**Check HTTP endpoint:**

`curl -sf` exits with an error when the server answers with an HTTP error status, so the checker treats anything other than a successful answer as a failure:

```ini
process healthcheck {
    run exabgp healthcheck --cmd "curl -sf --max-time 2 http://127.0.0.1:80/health" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

---

### Advanced: Rise/Fall Counters

**Prevent flapping with dampening:**

The checker only changes the state of the service after `--rise` consecutive successes or `--fall` consecutive failures (3 of each by default), so a single failed check does not withdraw the route. This announces after 3 consecutive successes and withdraws after 2 consecutive failures:

```ini
process healthcheck {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down --rise 3 --fall 2;
    encoder text;
}
```

While a change of state is pending, the checker checks every `--fast-interval` seconds (1 by default), so the decision is reached quickly.

---

### Maintenance Mode

**Gracefully drain traffic for maintenance:**

`--disable FILE` makes the service disabled while the file exists, whatever the check says. With `--withdraw-on-down` the route is withdrawn while disabled; without it, the route is announced with MED 500, worse than a healthy server's 100.

```ini
process healthcheck {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down --disable /var/run/service-maintenance;
    encoder text;
}
```

**Enter maintenance:**
```bash
# Drain traffic from this server
touch /var/run/service-maintenance

# Perform maintenance
systemctl restart nginx

# Exit maintenance
rm /var/run/service-maintenance
```

---

## Common Use Cases

### 1. Anycast DNS

**Multiple DNS servers announce same IP:**

`dig` exits with an error when the local resolver does not answer, which makes it the check:

```ini
process watch-dns {
    run exabgp healthcheck --name dns --cmd "dig +time=1 +tries=1 @127.0.0.1 example.com" --ip 100.10.0.53/32 --withdraw-on-down;
    encoder text;
}
```

**Benefits:**
- Geographic distribution (low latency)
- Automatic failover (no DNS changes)
- DDoS resilience (distributed)
- Simple scaling (add more servers)

---

### 2. Anycast Web Services

**Load balancing across web servers:**

```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Web Server 1 │  │ Web Server 2 │  │ Web Server 3 │
│ NGINX        │  │ NGINX        │  │ NGINX        │
│ ExaBGP       │  │ ExaBGP       │  │ ExaBGP       │
│ 100.10.0.80  │  │ 100.10.0.80  │  │ 100.10.0.80  │
└──────────────┘  └──────────────┘  └──────────────┘
       │                 │                 │
       └─────────────────┴─────────────────┘
                         │
                         ▼
               Client traffic distributed
```

**Health check:**
```ini
process watch-web {
    run exabgp healthcheck --name web --cmd "curl -sf --max-time 2 http://127.0.0.1/health" --ip 100.10.0.80/32 --withdraw-on-down;
    encoder text;
}
```

---

### 3. Anycast Database Read Replicas

**Distribute read queries across replicas:**

The check can be any command which exits with zero when the replica is usable. Here `psql` returns a row only while the replication lag is below 10 seconds, and `grep -q` turns that into the exit code. The query has quotes of its own, so it goes in a script, `/etc/exabgp/check-replica.sh`, as the configuration parser cannot read a quoted `--cmd` argument which contains a second pair of quotes:

```bash
#!/bin/sh
psql -h 127.0.0.1 -U monitor -d postgres -tAc 'SELECT 1 WHERE COALESCE(EXTRACT(EPOCH FROM now() - pg_last_xact_replay_timestamp()), 0) < 10' | grep -q 1
```

```ini
process watch-replica {
    run exabgp healthcheck --name replica --interval 10 --cmd /etc/exabgp/check-replica.sh --ip 100.10.0.54/32 --withdraw-on-down;
    encoder text;
}
```

Only announce when replication lag is acceptable: a replica which falls behind withdraws its route, and announces it again once it has caught up for `--rise` checks in a row.

---

### 4. Anycast CDN Edge Nodes

**Content delivery network edge nodes:**

```
User Request → Anycast IP (100.10.0.80)
              → Routed to nearest healthy edge node
              → Content served from cache
              → If cache miss, origin fetch
```

**Features:**
- Geographic distribution
- Automatic failover
- Cache server health awareness
- Origin shield integration

---

## Implementation Guide

### Step 1: Plan Service IPs

**Decide on IP addressing:**

```
Service         IP              Port
─────────────────────────────────────
Web             100.10.0.80     80/443
DNS             100.10.0.53     53
Database (RO)   100.10.0.54     5432
API             100.10.0.44     443
```

---

### Step 2: Configure Loopback Interfaces

**On all servers:**

```bash
# Add service IP
ip addr add 100.10.0.80/32 dev lo

# Verify
ip addr show lo
```

---

### Step 3: Install ExaBGP

```bash
pip install exabgp
```

---

### Step 4: Configure ExaBGP

**Create config** (`/etc/exabgp/anycast.conf`):

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 unicast;
    }

    api {
        processes [ healthcheck ];
    }
}

process healthcheck {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.80/32 --withdraw-on-down;
    encoder text;
}
```

---

### Step 5: Check the Health Check

The process above runs the health checker shipped with ExaBGP, so there is no script to write. [Healthcheck](Healthcheck-Module) lists its options. The checker adds `100.10.0.80/32` to the loopback if it is missing, which needs root; `--no-ip-setup` turns this off when the address is configured by other means, as in Step 2.

**Test the check command by hand:**

```bash
nc -z 127.0.0.1 80; echo $?    # 0 means the checker counts a pass
```

When the decision needs more than the exit code of one command, [Writing API Programs](Writing-API-Programs) explains how to write your own program instead.

---

### Step 6: Start ExaBGP

```bash
# Foreground (testing)
exabgp /etc/exabgp/anycast.conf

# Background (production - systemd)
systemctl start exabgp
systemctl enable exabgp
```

---

### Step 7: Verify Announcements

**On router:**

```cisco
# Cisco
show ip bgp 100.10.0.80

# Juniper
show route 100.10.0.80
```

**Should see multiple paths (one per server)**

---

## Failover Scenarios

### Scenario 1: Service Failure

**Timeline:**

```
T+0s   : Service crashes on Server 1
T+0-5s : Health check detects failure
T+5s   : ExaBGP withdraws route
T+5-20s: BGP convergence
T+20s  : All traffic routed to Server 2
```

**User impact:** Active connections to Server 1 fail, new connections go to Server 2

---

### Scenario 2: Server Maintenance

**Graceful drain:**

```bash
# 1. Enter maintenance mode
touch /var/run/service-maintenance

# 2. ExaBGP withdraws route (existing connections continue)
# 3. Wait for connections to drain (check with: ss -tan | grep :80 | wc -l)
# 4. Perform maintenance
systemctl restart nginx

# 5. Exit maintenance
rm /var/run/service-maintenance

# 6. Service announces again, receives new traffic
```

---

### Scenario 3: Network Partition

**Split-brain scenario:**

```
Data Center A <--X--> Data Center B
(Servers 1-2)        (Servers 3-4)
```

**Result:**
- Clients in region A see Servers 1-2
- Clients in region B see Servers 3-4
- Each region has local service (good!)
- But services are partitioned (application-dependent)

**Mitigation:**
- Use external quorum/consensus service
- Monitor for partitions
- Alert operations team

---

## Best Practices

### 1. Use /32 Service IPs

**Always use /32 for service IPs:**

```bash
# ✅ Correct
ip addr add 100.10.0.80/32 dev lo

# ❌ Wrong
ip addr add 100.10.0.80/24 dev lo  # Too broad!
```

**Why:** Prevents unintended routing conflicts

---

### 2. Implement Rise/Fall Counters

**Prevent route flapping:**

```ini
run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.80/32 --rise 3 --fall 2;
```

---

### 3. Monitor BGP Session Health

**Ensure BGP sessions stay up:**

```python
import json
import subprocess

def check_bgp_session(peer='192.168.1.1'):
    """Check if the BGP session with the router is established (ExaBGP 6.0)"""
    result = subprocess.run(['exabgp', 'run', 'peer', 'list'], capture_output=True, text=True)
    if result.returncode != 0:
        return False  # ExaBGP is not running, or does not answer
    peers = json.loads(result.stdout)
    return any(p['peer-address'] == peer and p['state'] == 'ESTABLISHED' for p in peers)
```

`exabgp run peer list` asks the running ExaBGP for its neighbours and the state of each session. With ExaBGP 5.x, `exabgp cli show neighbor summary` gives the same information as text.

---

### 4. Log All Announcements

The health checker logs every state change to syslog, under the name given with `--name`. A program of your own should log each command together with ExaBGP's answer to it, using a `send()` function which writes the command and reads the answer, as in the template on [Reading the answers](Writing-API-Programs#reading-the-answers):

```python
import logging

logging.basicConfig(filename='/var/log/exabgp-anycast.log', level=logging.INFO)

def announce(ip):
    # send() writes the command, then reads ExaBGP's answer (done or error)
    if send(f"announce route {ip}/32 next-hop self"):
        logging.info(f"ANNOUNCE: {ip}")
    else:
        logging.error(f"ANNOUNCE refused: {ip}")
```

ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

---

### 5. Test Failover Regularly

**Schedule failover tests:**

```bash
# Simulate failure
systemctl stop nginx
# Wait for withdrawal
sleep 30
# Verify traffic rerouted
# Restart service
systemctl start nginx
```

---

## Troubleshooting

### Issue 1: Routes Not Announced

**Symptoms:** Service healthy but route not visible on router

**Check:**

```bash
# 1. Verify ExaBGP running
ps aux | grep exabgp

# 2. Check BGP session
exabgp run peer 192.168.1.1 show summary        # ExaBGP 6.0
exabgp cli show neighbor 192.168.1.1 summary    # ExaBGP 5.x

# 3. Verify the health checker is running
ps aux | grep 'exabgp healthcheck'

# 4. Run the health checker by hand, to see the commands it would send
exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.80/32 --no-ip-setup --rise 1 --interval 0
```

**Common causes:**
- ExaBGP not running
- BGP session down
- Health checker not started, or not root so it could not add the service IP to the loopback
- Service IP not on loopback

---

### Issue 2: Route Flapping

**Symptoms:** Route announced/withdrawn repeatedly

**Diagnosis:**

```bash
# Monitor route changes
watch -n 1 'show ip bgp 100.10.0.80 | grep paths'
```

**Solutions:**
- Implement rise/fall counters
- Increase health check interval
- Fix unstable service
- Adjust health check sensitivity

---

### Issue 3: Traffic Not Balanced

**Symptoms:** All traffic goes to one server despite multiple announcements

**Causes:**
- Routers see different AS paths (prefer shorter)
- Different MED values
- Different router IDs
- ECMP not enabled on routers

**Solutions:**

```python
# Ensure identical announcements from all servers
announce route 100.10.0.80/32 next-hop self

# Or use MED for preference
announce route 100.10.0.80/32 next-hop self med 100
```

**Enable ECMP on routers:**

```cisco
# Cisco
maximum-paths 4

# Juniper
set protocols bgp group anycast multipath
```

---

## Real-World Examples

### Example 1: DNS Anycast (NSONE)

**Architecture:**
- 30+ global DNS servers
- All announce same anycast IPs
- ExaBGP with health checks
- Sub-second failover

**Results:**
- 99.99% uptime
- Geographic load distribution
- DDoS resilience
- Simple management

---

### Example 2: Web Application (Shutterstock)

**Use case:** "Stop Buying Load Balancers"

**Architecture:**
- 100+ web servers in multiple DCs
- ExaBGP for anycast management
- Custom health checks (HTTP /health)
- ECMP across edge routers

**Benefits:**
- No hardware load balancers
- Automatic failover
- Cross-DC redundancy
- Cost savings

---

### Example 3: Database Read Replicas

**Architecture:**
- 10 PostgreSQL read replicas
- Anycast read-only IP
- Health check includes replication lag
- Automatic removal when lag > threshold

**Benefits:**
- Automatic read load distribution
- Lag-aware routing
- Simple client configuration (single IP)
- No application changes

---

## Next Steps

### Learn More

- **[Service High Availability](Service-High-Availability)** - Complete HA patterns
- **[Quick Start](Quick-Start)** - Basic setup tutorial
- **[API Overview](API-Overview)** - API architecture

### Configuration

- **[Configuration Syntax](Configuration-Syntax)** - Config reference
- **[First BGP Session](First-BGP-Session)** - BGP setup

### Operations

- **[Debugging](Debugging)** - Troubleshooting guide
- **[Monitoring](Monitoring)** - Monitoring setup

---

**Ready to deploy anycast?** See [Quick Start](Quick-Start) →

---

