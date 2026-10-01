# Load Balancing with ExaBGP

**Dynamic BGP-based traffic distribution without hardware load balancers**

> ⚖️ **BGP-based traffic distribution** - automatic failover and equal-cost multi-path routing

> **⚠️ Important Limitation**: BGP provides equal distribution (ECMP) or primary/backup (MED). It does NOT provide weighted/proportional distribution. For weighted load balancing, use Layer 7 load balancers (HAProxy/NGINX).

---

## Table of Contents

- [Overview](#overview)
- [Load Balancing Strategies](#load-balancing-strategies)
- [Architecture Patterns](#architecture-patterns)
- [MED-Based Distribution](#med-based-distribution)
- [ECMP Load Balancing](#ecmp-load-balancing)
- [Proportional Load Distribution (NOT Possible with BGP Alone)](#proportional-load-distribution-not-possible-with-bgp-alone)
- [Multi-Tier Load Balancing](#multi-tier-load-balancing)
- [Health Check Integration](#health-check-integration)
- [Implementation Examples](#implementation-examples)
- [Best Practices](#best-practices)
- [Monitoring and Metrics](#monitoring-and-metrics)
- [Troubleshooting](#troubleshooting)

---

## Overview

**Load balancing with ExaBGP** eliminates the need for expensive hardware load balancers by using BGP to distribute traffic across backend servers.

### Traditional Load Balancing Problem

**Hardware load balancer approach:**
```
Internet → [Hardware LB] → Backend Servers
              (SPOF)
              (Expensive)
              (Vendor lock-in)
```

**Issues:**
- Single point of failure
- Expensive hardware ($10K-$100K+)
- Vendor lock-in
- Limited scalability
- Manual configuration

### ExaBGP Load Balancing Solution

**BGP-based approach:**
```
Internet → [Network (ECMP)] → Backend Servers
              (Distributed)       (ExaBGP announces routes)
              (No SPOF)           (Health-aware)
```

**Benefits:**
- No single point of failure
- Open source (zero licensing cost)
- Vendor-neutral
- Unlimited horizontal scaling
- Application-aware (real-time metrics)
- Dynamic (automatic failover)

---

## Load Balancing Strategies

### 1. Equal Distribution (ECMP)

**All servers announce same route with equal cost:**

```
Server 1 → announces 100.10.0.100/32 → receives 33% traffic
Server 2 → announces 100.10.0.100/32 → receives 33% traffic
Server 3 → announces 100.10.0.100/32 → receives 34% traffic
```

**Use case:** Identical servers with equal capacity

---

### 2. Primary/Backup with MED

> **⚠️ Important: MED does NOT provide proportional distribution**
>
> MED (Multi-Exit Discriminator) affects BGP route selection but does NOT distribute traffic proportionally:
> - Lower MED = preferred path
> - If one route has lower MED, it receives ALL traffic (not "more" traffic)
> - ECMP (equal distribution) only works when routes have equal cost AFTER considering MED
>
> **MED is for primary/backup, not weighted load balancing.**

**MED for primary/backup failover:**

```
Primary server    → MED 100 → receives ALL traffic (preferred)
Backup server     → MED 200 → receives NO traffic (unless primary fails)
```

**Use case:** Active/standby configuration with automatic failover

---

### 3. Active-Passive Failover (MED-based)

**One primary, one or more backups:**

```
Server 1: MED 100 → Active (receives all traffic)
Server 2: MED 200 → Standby (receives no traffic unless Server 1 fails)
Server 3: MED 300 → Standby (receives no traffic unless Server 1 & 2 fail)
```

**Use case:** Traditional active-passive HA with priority ordering

---

### 4. Multi-Service Distribution

**Different metrics per service IP:**

```
Server 1:
  - Service A (100.10.0.10) → MED 100 (primary)
  - Service B (100.10.0.20) → MED 150 (backup)

Server 2:
  - Service A (100.10.0.10) → MED 150 (backup)
  - Service B (100.10.0.20) → MED 100 (primary)
```

**Result:** Service A primarily on Server 1, Service B primarily on Server 2

**Use case:** Load distribution across multiple services

---

## Architecture Patterns

### Pattern 1: Direct ECMP

**Simple, flat architecture:**

```
┌────────────────────────────────────────────┐
│            Internet / Clients              │
└────────────────┬───────────────────────────┘
                 │
                 ▼
         ┌───────────────┐
         │ Edge Router   │ ← Receives routes from all servers
         │ (ECMP enabled)│
         └───────┬───────┘
                 │
     ┌───────────┼───────────┐
     ▼           ▼           ▼
┌─────────┐ ┌─────────┐ ┌─────────┐
│ Server 1│ │ Server 2│ │ Server 3│
│ ExaBGP  │ │ ExaBGP  │ │ ExaBGP  │
│ 100.10. │ │ 100.10. │ │ 100.10. │
│ 0.100   │ │ 0.100   │ │ 0.100   │
└─────────┘ └─────────┘ └─────────┘
```

**Characteristics:**
- Direct BGP peering to edge router
- ECMP distributes traffic equally
- Per-flow load balancing (same source → same server)
- Simple configuration

**Configuration:**

```ini
# Each server runs identical ExaBGP config
neighbor 192.168.1.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ load-balancer ];
    }
}

process load-balancer {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

---

### Pattern 2: Route Server (Scalable)

**For large deployments:**

```
                  Internet
                     │
                     ▼
             ┌───────────────┐
             │ Edge Routers  │
             │ (100s-1000s)  │
             └───────┬───────┘
                     │
                     ▼
             ┌───────────────┐
             │ Route         │ ← BIRD/FRRouting route reflectors
             │ Reflectors    │    Select best paths
             └───────┬───────┘
                     │
         ┌───────────┼───────────┐
         ▼           ▼           ▼
    ┌─────────┐ ┌─────────┐ ┌─────────┐
    │ Server 1│ │ Server 2│ │ Server 3│
    │ ExaBGP  │ │ ExaBGP  │ │ ExaBGP  │
    └─────────┘ └─────────┘ └─────────┘
```

**Benefits:**
- Scales to thousands of servers
- Centralized policy enforcement
- Reduced BGP session overhead
- Clean separation of concerns

---

### Pattern 3: Multi-Tier Load Balancing

**Four-tier architecture (Vincent Bernat pattern):**

```
Tier 0: DNS (Geographic distribution)
           │
           ▼
Tier 1: BGP + ExaBGP + ECMP (L3 distribution)
           │
           ▼
Tier 2: IPVS (L4 consistent hashing)
           │
           ▼
Tier 3: HAProxy (L7 application routing)
           │
           ▼
       Backend Servers
```

**Each tier serves different purpose:**

1. **Tier 0 (DNS)**: Geographic load balancing
2. **Tier 1 (ExaBGP + ECMP)**: Network-level distribution
3. **Tier 2 (IPVS)**: Consistent hashing L4 (minimizes connection disruption)
4. **Tier 3 (HAProxy)**: Application-level routing (host headers, paths, etc.)

**ExaBGP's role:** Announce load balancer IPs to enable ECMP distribution

---

## MED-Based Distribution

### What is MED?

**MED (Multi-Exit Discriminator)** is a BGP attribute that influences path selection.

- **Lower MED = Preferred path** (receives all the traffic)
- **Higher MED = Less preferred** (receives no traffic while a path with a lower MED exists)
- MED compared only among routes from same AS

### Basic MED Example

**Three servers with different capacities:**

The health checker shipped with ExaBGP announces its addresses with the MED given by `--up-metric` while the service is up, so each server only needs a different value:

```ini
# Set per server: high-end 50, mid-range 100, low-end 150
process med-announcer {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.100/32 --up-metric 100;
    encoder text;
}
```

[Healthcheck](Healthcheck-Module) describes the checker and the MED it uses in each state.

**Result:** High-end server (MED 50) receives all the traffic. The mid-range server (MED 100) takes over when it withdraws its route, and the low-end server (MED 150) when both have

---

### Dynamic MED Based on Load

**Adjust MED based on real-time CPU load:**

The checker uses a fixed MED for each state, so a MED computed from the load needs a program of your own. This one reads ExaBGP's answer after each command with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
"""
Dynamic load-based MED
Higher CPU usage → Higher MED → Less preferred
"""
import sys
import time
import psutil

SERVICE_IP = "100.10.0.100"
BASE_MED = 100

def send(command):
    """Write one command, then read lines until ExaBGP answers it"""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == 'done':
            return True
        if answer == 'error':
            return False

def calculate_med():
    """Calculate MED based on current system load"""
    # Get CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)

    # Get memory usage
    mem = psutil.virtual_memory()
    mem_percent = mem.percent

    # Get connection count
    connections = len(psutil.net_connections(kind='inet'))

    # Calculate load factor
    # CPU: 0-100% → 0-100 points
    # Memory: 0-100% → 0-50 points
    # Connections: 0-10000 → 0-50 points
    load_factor = int(
        cpu_percent +
        (mem_percent * 0.5) +
        (min(connections, 10000) / 10000 * 50)
    )

    # MED = BASE_MED + load_factor
    # Low load: MED ~100
    # High load: MED ~300
    med = BASE_MED + load_factor

    return med

time.sleep(2)
sys.stderr.write("[LOAD-BALANCER] Dynamic load balancer started\n")

while True:
    med = calculate_med()

    if send(f"announce route {SERVICE_IP}/32 next-hop self med {med}"):
        sys.stderr.write(f"[LOAD] Announced with MED={med}\n")
    else:
        sys.stderr.write(f"[LOAD] ExaBGP refused the announcement with MED={med}\n")

    # Update every 30 seconds
    time.sleep(30)
```

**How it works:**
```
Server 1: 30% CPU → MED 130 → Lowest metric → All the traffic ✓
Server 2: 60% CPU → MED 160 → Higher metric → No traffic
Server 3: 90% CPU → MED 190 → Highest metric → No traffic
```

**Result:** All the traffic goes to the least loaded server at its last announcement. That server then becomes the most loaded, so the traffic can swing as a whole from server to server

---

### Multi-Service Load Distribution

**Distribute different services across servers:**

The checker gives each address it announces the MED of the one before it plus `--increase`, and `--start-ip` chooses which address comes first, so each server lists the same addresses and only changes `--start-ip`:

```ini
# Server 1: Web primary (100), API backup (150), DB backup (200)
process services {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.10/32 --ip 100.10.0.20/32 --ip 100.10.0.30/32 --up-metric 100 --increase 50;
    encoder text;
}

# Server 2: API primary (100), DB backup (150), Web backup (200)
#   same line with --start-ip 1
# Server 3: DB primary (100), Web backup (150), API backup (200)
#   same line with --start-ip 2
```

**Result:** Even load distribution across servers

---

## ECMP Load Balancing

### What is ECMP?

**ECMP (Equal-Cost Multi-Path)** allows routers to distribute traffic across multiple equal-cost paths.

### How ECMP Works

**1. Multiple servers announce same route:**
```
Server 1 → announce 100.10.0.100/32
Server 2 → announce 100.10.0.100/32
Server 3 → announce 100.10.0.100/32
```

**2. Router sees 3 equal-cost paths:**
```
Router RIB:
100.10.0.100/32 via 192.168.1.10 (Server 1)
                via 192.168.1.11 (Server 2)
                via 192.168.1.12 (Server 3)
```

**3. Router distributes traffic:**
```
Flow hashing (src IP, dst IP, src port, dst port, protocol)
→ Hash determines which path
→ Same flow always goes to same server (connection persistence)
```

---

### Enable ECMP on Routers

**Cisco IOS-XR:**
```cisco
router bgp 65000
 address-family ipv4 unicast
  maximum-paths ibgp 8
  maximum-paths ebgp 8
 !
!
```

**Juniper Junos:**
```juniper
protocols {
    bgp {
        group servers {
            multipath;
        }
    }
}
```

**Arista EOS:**
```
router bgp 65000
   maximum-paths 8
```

---

### ECMP Load Balancing Script

**Simple health-check based announcement:**

All healthy servers announce the same route, using the health checker shipped with ExaBGP:

```ini
process ecmp {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

`--withdraw-on-down` withdraws the route while the service fails, so the router stops sending it traffic. [Healthcheck](Healthcheck-Module) lists every option.

---

## Proportional Load Distribution (NOT Possible with BGP Alone)

> **⚠️ Critical: BGP Cannot Do Weighted/Proportional Traffic Distribution**
>
> **Reality:**
> - BGP + ECMP provides **equal** distribution across announced routes (flow-based hashing)
> - There is NO way to make one server receive "twice as much traffic" as another via BGP
> - MED does NOT provide proportional distribution (it's for primary/backup selection)
>
> **For proportional/weighted load balancing, use:**
> - **Layer 7 Load Balancer** (HAProxy, NGINX) with weighted backends
> - **DNS-based** weighted round-robin (limited, client-side caching issues)
> - **Multi-tier architecture**: ExaBGP → L4 load balancers → Layer 7 weighted distribution

### Reality Check: Heterogeneous Server Pools

**Problem:**
```
Server 1: 64 GB RAM, 16 CPU cores (high-capacity)
Server 2: 32 GB RAM,  8 CPU cores (medium-capacity)
Server 3: 16 GB RAM,  4 CPU cores (low-capacity)
```

**What you CANNOT do:**
- Make Server 1 receive 4x traffic of Server 3 via BGP
- Proportionally distribute traffic based on capacity
- Adjust traffic percentage dynamically

**What you CAN do:**

**Option 1: ECMP with Load-Based Withdrawal**
Binary health check, withdraw when overloaded: each server announces the same route, ECMP distributes equally, and overloaded servers withdraw to prevent failure. The checker counts any command exiting with zero as a pass, so the check can be a short CPU test, `/etc/exabgp/cpu-ok.py`:

```python
#!/usr/bin/env python3
import sys

import psutil

# Low-capacity server: withdraw above 80% CPU
# High-capacity server: withdraw above 95% CPU
sys.exit(psutil.cpu_percent(interval=1) > 80)
```

The test is a script because the configuration parser cannot read a quoted `--cmd` argument which contains a second pair of quotes.

```ini
process overload {
    run exabgp healthcheck --cmd /etc/exabgp/cpu-ok.py --ip 100.10.0.100/32 --next-hop 192.0.2.1 --withdraw-on-down;
    encoder text;
}
```

**Result:** Equal distribution, but overloaded servers drop out

**Option 2: Multiple Service IPs**
```
Announce 3 different service IPs, assign to servers based on capacity:
- 100.10.0.10 → All 3 servers announce (ECMP: equal split)
- 100.10.0.11 → Only Server 1 announces (100% to Server 1)
- 100.10.0.12 → Only Server 1 announces (100% to Server 1)

Client-side uses all 3 IPs (e.g., DNS returns all 3)
Rough approximation: Server 1 gets ~66%, others ~33% combined
```

**Option 3: Multi-Tier with Layer 7**
```
ExaBGP (BGP layer)
    ↓ ECMP (equal distribution)
HAProxy/NGINX Tier (multiple instances)
    ↓ Weighted backends (2:1:1 ratio)
Backend Servers (heterogeneous capacity)
```

This is the **correct** architecture for proportional distribution.

---

## Multi-Tier Load Balancing

### Vincent Bernat's Four-Tier Architecture

**Production pattern for hyperscale deployments:**

```
┌──────────────────────────────────────┐
│ Tier 0: DNS (GeoDNS)                 │ ← Geographic distribution
│ Returns nearest datacenter IP        │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ Tier 1: BGP + ExaBGP + ECMP          │ ← Network-level distribution
│ Edge routers use ECMP                │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ Tier 2: IPVS (L4 LB)                 │ ← Consistent hashing
│ Maglev scheduling minimizes          │    (connection persistence)
│ connection disruption                │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│ Tier 3: HAProxy (L7 LB)              │ ← Application routing
│ Host headers, URL paths, SSL term    │
└──────────────┬───────────────────────┘
               │
               ▼
         Backend Servers
```

---

### ExaBGP Configuration for Multi-Tier

**Tier 1 Load Balancer Config:**

```ini
# /etc/exabgp/multi-tier-lb.conf
neighbor 192.168.1.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    api {
        processes [ tier1-announcer ];
    }
}

process tier1-announcer {
    run exabgp healthcheck --name tier1 --cmd /etc/exabgp/tier1-ready.sh --disable /etc/lb/disable --withdraw-on-down;
    encoder text;
}
```

The check is a script, `/etc/exabgp/tier1-ready.sh`, because the configuration parser cannot read a quoted `--cmd` argument which contains a second pair of quotes:

```bash
#!/bin/sh
test -f /etc/lb/v6-ready &&
ipvsadm -L -n | grep -q ActiveConn &&
echo 'show stat' | socat stdio /var/run/haproxy.sock | grep -q UP
```

**Health Check:**

The health checker shipped with ExaBGP does what a script would do here. Without `--ip` or `--label`, it announces every address configured on the loopback, except `127.0.0.0/8` and `::1`. The command checks that the service is marked ready, that IPVS has destinations and that HAProxy has backends up, and the routes are only announced while all three pass. While `/etc/lb/disable` exists the service is disabled, and with `--withdraw-on-down` its routes are withdrawn. [Healthcheck](Healthcheck-Module) describes every option.

**Maintenance workflow:**

```bash
# Enter maintenance mode (gradual traffic drain)
touch /etc/lb/disable
# Wait for connections to drain (~60 seconds)
sleep 60

# Perform maintenance
systemctl restart ipvsadm
systemctl restart haproxy

# Exit maintenance mode
rm /etc/lb/disable
```

---

## Health Check Integration

### Comprehensive Health Checks

**Check all dependencies before announcing:**

The health checker runs any command and only looks at its exit code, so a check of several dependencies is best written as a small script which exits with zero when everything passes, here `/etc/exabgp/check-all.py`, and given to the checker with `--cmd`:

```python
#!/usr/bin/env python3
"""
Comprehensive health checking for load balancing
Checks web server, database, cache, disk, memory
Exits with 0 when every check passes, used as: exabgp healthcheck --cmd
"""
import sys
import urllib.request
import psycopg2
import redis

def check_web_server():
    """Check web server responds"""
    try:
        response = urllib.request.urlopen('http://127.0.0.1/health', timeout=2)
        return response.getcode() == 200
    except:
        return False

def check_database():
    """Check database is accessible"""
    try:
        conn = psycopg2.connect(
            host='127.0.0.1',
            database='mydb',
            user='monitor',
            password='secret',
            connect_timeout=2
        )
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        result = cursor.fetchone()
        conn.close()
        return result[0] == 1
    except:
        return False

def check_redis():
    """Check Redis is accessible"""
    try:
        r = redis.Redis(host='127.0.0.1', port=6379, socket_timeout=2)
        return r.ping()
    except:
        return False

def check_system_resources():
    """Check disk and memory"""
    import shutil
    import psutil

    # Check disk space (at least 10% free)
    stat = shutil.disk_usage('/')
    free_percent = (stat.free / stat.total) * 100
    if free_percent < 10:
        return False

    # Check memory (at least 1 GB free)
    mem = psutil.virtual_memory()
    if mem.available < 1024 * 1024 * 1024:
        return False

    return True

def comprehensive_health_check():
    """Run all health checks"""
    checks = {
        'web': check_web_server(),
        'database': check_database(),
        'redis': check_redis(),
        'resources': check_system_resources(),
    }

    # Log individual check results
    for name, result in checks.items():
        status = "OK" if result else "FAIL"
        sys.stderr.write(f"[HEALTH] {name}: {status}\n")

    # All checks must pass
    return all(checks.values())

sys.exit(0 if comprehensive_health_check() else 1)
```

```ini
process lb-health {
    run exabgp healthcheck --cmd /etc/exabgp/check-all.py --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

---

## Implementation Examples

### Complete ECMP Setup

**Step 1: Configure loopback IP on all servers**

```bash
# Add service IP to loopback
ip addr add 100.10.0.100/32 dev lo
```

**Step 2: ExaBGP configuration**

```ini
# /etc/exabgp/lb.conf
neighbor 192.168.1.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ lb-health ];
    }
}

process lb-health {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down;
    encoder text;
}
```

**Step 3: Health check**

The process above runs the health checker shipped with ExaBGP, so there is no script to write. It announces `100.10.0.100/32` once the service has accepted connections three times in a row, and withdraws it once it has refused them three times in a row. [Healthcheck](Healthcheck-Module) lists its options.

**Step 4: Start ExaBGP**

```bash
exabgp /etc/exabgp/lb.conf
```

**Step 5: Enable ECMP on router**

```cisco
router bgp 65000
 maximum-paths 8
```

**Step 6: Verify**

```bash
# Check routes on router
show ip bgp 100.10.0.100

# Should see multiple paths
```

---

## Best Practices

### 1. Configure Service IPs on Loopback

**Always use loopback interface:**

```bash
# Correct
ip addr add 100.10.0.100/32 dev lo

# Wrong (don't use physical interface)
# ip addr add 100.10.0.100/24 dev eth0
```

**Why:** Loopback IPs don't fail when interface goes down

---

### 2. Enable ECMP on All Routers

```cisco
# Cisco
router bgp 65000
 maximum-paths ibgp 8
 maximum-paths ebgp 8

# Juniper
set protocols bgp group servers multipath

# Arista
router bgp 65000
   maximum-paths 8
```

---

### 3. Implement Health Check Dampening

**Prevent route flapping:**

The health checker counts consecutive results: `--rise` successes before announcing and `--fall` failures before withdrawing.

```ini
run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --withdraw-on-down --rise 3 --fall 2;
```

---

### 4. Monitor BGP Sessions

```python
import json
import subprocess

def check_bgp_session(peer='192.168.1.1'):
    """Verify BGP session is established (ExaBGP 6.0)"""
    result = subprocess.run(['exabgp', 'run', 'peer', 'list'], capture_output=True, text=True)
    if result.returncode != 0:
        return False  # ExaBGP is not running, or does not answer
    peers = json.loads(result.stdout)
    return any(p['peer-address'] == peer and p['state'] == 'ESTABLISHED' for p in peers)
```

`exabgp run peer list` asks the running ExaBGP for its neighbours and the state of each session. With ExaBGP 5.x, `exabgp cli show neighbor summary` gives the same information as text.

---

### 5. Log All Route Changes

```python
import logging

logging.basicConfig(
    filename='/var/log/exabgp-lb.log',
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)

def announce_route():
    # send() writes the command and reads ExaBGP's answer, see Writing API Programs
    if send(f"announce route {SERVICE_IP}/32 next-hop self"):
        logging.info(f"ANNOUNCE: {SERVICE_IP}")
    else:
        logging.error(f"ANNOUNCE refused: {SERVICE_IP}")
```

---

## Monitoring and Metrics

### Key Metrics

**1. Load Distribution:**
- Requests per server
- Bandwidth per server
- Connection count per server

**2. Health Checks:**
- Success rate
- Latency
- Consecutive failures

**3. BGP State:**
- Session status
- Routes announced
- Routes withdrawn

**4. System Metrics:**
- CPU usage
- Memory usage
- Network throughput

---

### Prometheus Integration

```python
#!/usr/bin/env python3
import time
from prometheus_client import start_http_server, Gauge, Counter

# check_health(), announce_route() and withdraw_route() are the program's own,
# as in the sections above

# Metrics
route_announced = Gauge('lb_route_announced', 'Route announcement status')
health_check_status = Gauge('lb_health_check_status', 'Health check result')
health_checks_total = Counter('lb_health_checks_total', 'Health checks', ['result'])
route_changes_total = Counter('lb_route_changes_total', 'Route changes', ['action'])

# Start metrics server
start_http_server(9100)

announced = False

while True:
    healthy = check_health()

    health_check_status.set(1 if healthy else 0)
    health_checks_total.labels(result='success' if healthy else 'failure').inc()

    if healthy and not announced:
        announce_route()
        route_announced.set(1)
        route_changes_total.labels(action='announce').inc()
        announced = True

    elif not healthy and announced:
        withdraw_route()
        route_announced.set(0)
        route_changes_total.labels(action='withdraw').inc()
        announced = False

    time.sleep(5)
```

---

## Troubleshooting

### Issue 1: Uneven Traffic Distribution

**Symptoms:** One server receives all traffic despite ECMP

**Check:**
```bash
# Verify ECMP enabled
show ip bgp 100.10.0.100
# Should show "multipath" or multiple paths

# Check routing table
show ip route 100.10.0.100
# Should show multiple next-hops
```

**Solutions:**
```cisco
# Enable ECMP
router bgp 65000
 maximum-paths 8

# Verify BGP best path selection
show ip bgp 100.10.0.100 bestpath
```

---

### Issue 2: Route Flapping

**Symptoms:** Routes repeatedly announced/withdrawn

**Diagnosis:**
```bash
# Monitor BGP updates
show ip bgp neighbors 192.168.1.10 | include Last
```

**Solutions:**
- Implement rise/fall thresholds
- Increase health check interval
- Add retry logic
- Fix unstable service

---

### Issue 3: Slow Failover

**Symptoms:** Traffic continues to failed server

**Check:**
```bash
# Check BGP timers
show ip bgp neighbors 192.168.1.10

# Check health check frequency (the health checker logs to syslog)
journalctl -f -t healthcheck
```

**Solutions:**
- Reduce health check interval (5s recommended)
- Tune BGP timers (keepalive 10s, hold 30s)
- Enable BFD for fast failure detection, with a BFD daemon on the server, as ExaBGP has no BFD of its own

---

## Next Steps

### Learn More

- **[Service High Availability](Service-High-Availability)** - Complete HA guide
- **[Anycast Management](Anycast-Management)** - Anycast patterns
- **[Traffic Engineering](Traffic-Engineering)** - Advanced traffic control

### Operations

- **[Monitoring](Monitoring)** - Monitoring setup
- **[Debugging](Debugging)** - Troubleshooting guide

### Configuration

- **[Configuration Syntax](Configuration-Syntax)** - Config reference
- **[API Overview](API-Overview)** - API patterns

---

**Ready to implement load balancing?** See [Quick Start](Quick-Start) →

---

