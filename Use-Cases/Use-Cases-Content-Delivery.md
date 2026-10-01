# Content Delivery Networks (CDN)

ExaBGP enables intelligent traffic routing for Content Delivery Networks using anycast, geographic load balancing, and dynamic cache server advertisement.

## Table of Contents

- [Overview](#overview)
- [Architecture Patterns](#architecture-patterns)
- [Configuration Examples](#configuration-examples)
- [Health Checks](#health-checks)
- [Geographic Load Balancing](#geographic-load-balancing)
- [Cache Server Advertisement](#cache-server-advertisement)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

### CDN Challenges

Content Delivery Networks face several challenges:

- **Geographic distribution**: Serving content from locations close to users
- **Load balancing**: Distributing traffic across multiple cache servers
- **Failover**: Handling cache server failures gracefully
- **Capacity management**: Adding/removing servers based on demand
- **DDoS protection**: Mitigating attacks while maintaining service

### ExaBGP Role in CDN

ExaBGP enables dynamic CDN traffic management by:

1. **Anycast IP advertisement**: Multiple cache servers share the same IP address
2. **Health-based routing**: Automatically withdraw routes for failed servers
3. **Geographic steering**: Route users to nearest cache location
4. **Load-based balancing**: Adjust route advertisement based on server load
5. **DDoS mitigation**: Integrate with FlowSpec for attack filtering

**Important**: ExaBGP announces routes via BGP but does NOT manipulate the kernel routing table. Your API program must handle route installation if needed for local traffic.

## Architecture Patterns

### Pattern 1: Anycast CDN

Multiple cache servers advertise the same IP address from different locations:

```
[Cache NYC]    [Cache LON]    [Cache SFO]    [Cache TKY]
     |              |              |              |
  ExaBGP         ExaBGP         ExaBGP         ExaBGP
     |              |              |              |
     +---[BGP Network]---+--------+--------+-----+
                         |
                    [Internet]
                         |
                     [Users]
```

**Benefits:**
- Users automatically routed to nearest location
- Automatic failover if location goes down
- Simple DNS configuration (single IP address)

### Pattern 2: Geographic Steering

Use BGP communities to control which regions receive routes:

```
[US Caches] --community:100:1--> [US ISPs]
[EU Caches] --community:100:2--> [EU ISPs]
[APAC Caches] --community:100:3--> [APAC ISPs]
```

**Benefits:**
- Fine-grained geographic control
- Comply with data sovereignty requirements
- Optimize for regional peering

### Pattern 3: Multi-Tier CDN

Combine edge caches with origin servers:

```
[Edge Caches] --Anycast 1.2.3.4--> [Users]
       |
  [Origin Servers] --Anycast 10.0.0.1--> [Edge Caches]
```

**Benefits:**
- Two-tier architecture for scale
- Origin servers not directly exposed
- Edge cache misses served from origin

## Configuration Examples

### Basic Anycast CDN

**Configuration** (`/etc/exabgp/cdn-anycast.conf`):

```ini
process cache-monitor {
    run exabgp healthcheck --name cache --cmd "curl -sf --max-time 5 http://127.0.0.1/health" --ip 1.2.3.4/32 --next-hop 10.0.0.1 --interval 10 --rise 1 --fall 3 --withdraw-on-down;
    encoder text;
}

neighbor 192.0.2.1 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ cache-monitor ];
    }
}

neighbor 192.0.2.2 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ cache-monitor ];
    }
}
```

### Geographic Steering

**Configuration** (`/etc/exabgp/cdn-geo.conf`):

```ini
process geo-controller {
    run python3 /etc/exabgp/geo-steering.py;
    encoder json;
}

neighbor 192.0.2.1 {
    router-id 10.0.0.1;
    local-address 10.0.0.1;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ geo-controller ];
    }
}
```

## Health Checks

### HTTP Health Check for Cache Servers

The `cache-monitor` process above runs the health checker shipped with ExaBGP, so the cache server needs no program of its own. Every 10 seconds it fetches `http://127.0.0.1/health`; it announces `1.2.3.4/32` with next hop `10.0.0.1` after the first success, and withdraws it after 3 consecutive failures. [Healthcheck](Healthcheck-Module) describes every option.

### Load-Based Advertisement

Withdraw route when server is overloaded. The checker counts any command exiting with zero as a pass, so the load test can be a short Python script, `/etc/exabgp/load-ok.py`:

```python
#!/usr/bin/env python3
import sys

import psutil

ok = (
    psutil.cpu_percent(interval=1) < 80
    and psutil.virtual_memory().percent < 90
    and len(psutil.net_connections()) < 10000
)
sys.exit(0 if ok else 1)
```

The test lives in a file of its own because the configuration parser cannot read a `run` line whose quoted command contains a `;` or a second level of quotes.

```ini
process load-monitor {
    run exabgp healthcheck --name load --cmd /etc/exabgp/load-ok.py --ip 1.2.3.4/32 --next-hop 10.0.0.1 --interval 30 --rise 1 --fall 1 --withdraw-on-down;
    encoder text;
}
```

## Geographic Load Balancing

### Community-Based Geographic Steering

**API Program** (`/etc/exabgp/geo-steering.py`). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
import sys

ANYCAST_IP = "1.2.3.4/32"
NEXT_HOP = "10.0.0.1"

# Location detection (simplified)
import socket
hostname = socket.gethostname()

# Map locations to BGP communities
GEO_COMMUNITIES = {
    'us-east': '65000:1',
    'us-west': '65000:2',
    'eu-west': '65000:3',
    'eu-central': '65000:4',
    'apac': '65000:5'
}

# Detect location from hostname
location = None
for loc in GEO_COMMUNITIES:
    if loc in hostname:
        location = loc
        break

if location:
    community = GEO_COMMUNITIES[location]
    print(f"announce route {ANYCAST_IP} next-hop {NEXT_HOP} "
          f"community [{community}]", flush=True)
else:
    # Default: announce without community
    print(f"announce route {ANYCAST_IP} next-hop {NEXT_HOP}", flush=True)

# Keep running
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Multi-Region CDN

Announce different prefixes per region:

```python
#!/usr/bin/env python3
import sys
import json

# Regional anycast IPs
REGIONS = {
    'us': {
        'ip': '1.2.3.4/32',
        'next_hop': '10.1.0.1',
        'community': '65000:1'
    },
    'eu': {
        'ip': '1.2.3.5/32',
        'next_hop': '10.2.0.1',
        'community': '65000:2'
    },
    'apac': {
        'ip': '1.2.3.6/32',
        'next_hop': '10.3.0.1',
        'community': '65000:3'
    }
}

# Detect region (from config file, environment, etc.)
import os
region = os.environ.get('CDN_REGION', 'us')

if region in REGIONS:
    config = REGIONS[region]
    print(f"announce route {config['ip']} "
          f"next-hop {config['next_hop']} "
          f"community [{config['community']}]", flush=True)

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Cache Server Advertisement

### Dynamic Cache Pool Management

Add/remove cache servers from pool dynamically. The route is announced while at least one server of the pool answers its health URL, which the checker expresses as a chain of `curl` commands:

```ini
process pool-monitor {
    run exabgp healthcheck --name pool --cmd "curl -sf --max-time 2 http://10.0.1.1/health || curl -sf --max-time 2 http://10.0.1.2/health || curl -sf --max-time 2 http://10.0.1.3/health" --ip 1.2.3.4/32 --next-hop 10.0.0.1 --interval 15 --rise 1 --fall 1 --withdraw-on-down;
    encoder text;
}
```

When the decision needs more than the exit code of one command, such as a minimum number of healthy servers greater than one, [Writing API Programs](Writing-API-Programs) explains how to write your own program.

### Origin Shield Pattern

Protect origin servers with cache layer. This program reads ExaBGP's answer after each command, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
import sys
import time

# Edge cache announces customer-facing IP
EDGE_IP = "1.2.3.4/32"
EDGE_NEXT_HOP = "10.0.1.1"

# Origin announces private IP to edge caches only
ORIGIN_IP = "10.100.0.1/32"
ORIGIN_NEXT_HOP = "10.0.2.1"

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

def announce_edge():
    """Announce edge cache to internet"""
    send(f"announce route {EDGE_IP} next-hop {EDGE_NEXT_HOP}")

def announce_origin():
    """Announce origin to edge caches (with community)"""
    send(f"announce route {ORIGIN_IP} next-hop {ORIGIN_NEXT_HOP} "
         f"community [65000:100]")

# Determine server role
import os
role = os.environ.get('CDN_ROLE', 'edge')

if role == 'edge':
    announce_edge()
elif role == 'origin':
    announce_origin()

while True:
    time.sleep(60)
```

## Troubleshooting

### Issue: Asymmetric Routing

**Problem**: Return traffic not using optimal path

**Solution**:
```python
# Ensure consistent next-hop across all announcements
# Use loopback interface as next-hop

NEXT_HOP = "10.0.0.1"  # Loopback IP, always available

# Add to kernel routing table (outside ExaBGP)
# ip route add 1.2.3.4/32 dev lo
```

### Issue: Slow Failover

**Problem**: Traffic continues to failed cache server

**Debugging**:
```bash
# Check the routes ExaBGP sends to the neighbour
exabgp run rib show out 192.0.2.1          # ExaBGP 6.0
exabgp cli show adj-rib out 192.0.2.1      # ExaBGP 5.x

# Check route propagation
traceroute -n 1.2.3.4
```

**Solution**:
- Reduce health check interval
- Use BFD (Bidirectional Forwarding Detection) if supported
- Tune BGP timers on routers

### Issue: Geographic Steering Not Working

**Problem**: Users routed to wrong region

**Debugging**:
```bash
# Verify the routes are sent (check their communities on the router)
exabgp run rib show out 192.0.2.1          # ExaBGP 6.0
exabgp cli show adj-rib out 192.0.2.1      # ExaBGP 5.x

# Check router community configuration
# show ip bgp community 65000:1
```

**Solution**:
- Verify router accepts and honors communities
- Check community format (standard vs extended)
- Ensure no-export community if needed

## Production Deployment

### Monitoring

Monitor CDN health with Prometheus:

```python
#!/usr/bin/env python3
from prometheus_client import start_http_server, Gauge
import time
import requests

# Metrics
route_announced = Gauge('cdn_route_announced', 'Route announcement status')
cache_health = Gauge('cdn_cache_health', 'Cache server health')
cache_load = Gauge('cdn_cache_load', 'Cache server load')

start_http_server(9100)

while True:
    # Update metrics
    # ... health checks ...
    time.sleep(10)
```

### Logging

Log route changes for troubleshooting:

```python
import logging

logging.basicConfig(
    filename='/var/log/exabgp-cdn.log',
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)

def announce_route():
    logging.info(f"Announcing route {ANYCAST_IP}")
    # send() writes the command and reads ExaBGP's answer, see Reading the answers
    if not send(f"announce route {ANYCAST_IP} next-hop {NEXT_HOP}"):
        logging.error(f"ExaBGP refused to announce {ANYCAST_IP}")

def withdraw_route():
    logging.info(f"Withdrawing route {ANYCAST_IP}")
    if not send(f"withdraw route {ANYCAST_IP} next-hop {NEXT_HOP}"):
        logging.error(f"ExaBGP refused to withdraw {ANYCAST_IP}")
```

## See Also

### Related Use Cases
- [Anycast Management](Anycast-Management) - Anycast architecture patterns
- [Service High Availability](Service-High-Availability) - HA strategies
- [Load Balancing](Load-Balancing) - BGP-based load balancing
- [DDoS Mitigation](DDoS-Mitigation) - DDoS protection with FlowSpec

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### API
- [API Overview](API-Overview)
- [Writing API Programs](Writing-API-Programs)
- [Production Best Practices](Production-Best-Practices)

### Operations
- [Monitoring](Monitoring)
- [Debugging](Debugging)

---

