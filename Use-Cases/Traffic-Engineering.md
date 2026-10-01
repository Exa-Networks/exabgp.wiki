# Traffic Engineering with ExaBGP

**Programmatic BGP traffic control for network optimization**

> 🛣️ **Application-driven traffic engineering** - control routing paths dynamically with BGP

---

## Table of Contents

- [Overview](#overview)
- [Traffic Engineering Concepts](#traffic-engineering-concepts)
- [BGP Attributes for Traffic Control](#bgp-attributes-for-traffic-control)
- [AS-PATH Prepending](#as-path-prepending)
- [MED Manipulation](#med-manipulation)
- [Communities for Policy](#communities-for-policy)
- [Local Preference](#local-preference)
- [Inbound Traffic Engineering](#inbound-traffic-engineering)
- [Outbound Traffic Engineering](#outbound-traffic-engineering)
- [Multi-Homing Scenarios](#multi-homing-scenarios)
- [Implementation Examples](#implementation-examples)
- [Best Practices](#best-practices)
- [Monitoring and Validation](#monitoring-and-validation)
- [Troubleshooting](#troubleshooting)

---

## Overview

**Traffic Engineering (TE)** with ExaBGP enables programmatic control of routing paths using BGP attributes.

### What is Traffic Engineering?

**Traffic Engineering** is the process of controlling how traffic flows through a network to:
- Optimize link utilization
- Avoid congestion
- Reduce latency
- Lower costs (prefer cheaper transit)
- Implement policy routing
- Enable graceful maintenance

### Traditional TE vs. ExaBGP TE

**Traditional approach:**
```
Manual router configuration
→ SSH to routers
→ Configure static routes, route-maps, policies
→ Error-prone, slow, not dynamic
```

**ExaBGP approach:**
```
Application-driven automation
→ ExaBGP API announces routes with specific attributes
→ Dynamic, automated, application-aware
→ Can react to network conditions in real-time
```

---

## Traffic Engineering Concepts

### BGP Decision Process

**BGP selects best path using this order:**

1. **Highest Local Preference** (outbound TE)
2. **Shortest AS-PATH** (inbound TE via prepending)
3. **Lowest Origin Type** (IGP < EGP < Incomplete)
4. **Lowest MED** (inbound TE)
5. **Prefer eBGP over iBGP**
6. **Lowest IGP metric to next-hop**
7. **Lowest router ID**

**ExaBGP controls:** Local-pref, AS-PATH, MED, Communities

---

### Traffic Flow Direction

**Inbound Traffic:** Traffic entering your network
- Controlled by attributes visible to upstream/peers
- Use: AS-PATH prepending, MED, communities

**Outbound Traffic:** Traffic leaving your network
- Controlled by attributes within your network
- Use: Local-preference, communities (internal)

---

## BGP Attributes for Traffic Control

### Attribute Summary

| Attribute | Scope | Direction | Use Case |
|-----------|-------|-----------|----------|
| **Local-Pref** | iBGP | Outbound | Prefer specific exit point |
| **AS-PATH** | eBGP | Inbound | Make path less attractive |
| **MED** | eBGP | Inbound | Suggest preferred entry point |
| **Communities** | Both | Both | Policy tagging and signaling |

---

## AS-PATH Prepending

### What is AS-PATH Prepending?

**AS-PATH prepending** adds extra AS numbers to make a path artificially longer, making it less preferred.

**Example:**
```
Normal announcement: AS-PATH = 65001
Prepended 2x:        AS-PATH = 65001 65001 65001
Prepended 5x:        AS-PATH = 65001 65001 65001 65001 65001 65001
```

**Result:** Upstream routers prefer shorter AS-PATH (normal announcement)

---

### Use Cases

**1. Traffic Balancing Between Multiple Upstreams**

```
Your network (AS 65001) has two transit providers:
- ISP A (fast, expensive)
- ISP B (slower, cheaper)

Goal: Send most traffic via ISP A, only overflow to ISP B
```

**Solution:** Prepend AS-PATH on announcements to ISP B

---

**2. Maintenance Draining**

```
Need to perform maintenance on link to ISP A
→ Prepend AS-PATH heavily on ISP A announcements
→ Traffic shifts to ISP B
→ Perform maintenance on ISP A with minimal traffic
→ Remove prepending when maintenance complete
```

---

**3. Geographic Traffic Steering**

```
Datacenter A (US East): Announce normally
Datacenter B (US West): Prepend 3x for European peers

Result: European traffic prefers Datacenter A (shorter AS-PATH)
```

---

### Implementation

**Basic AS-PATH prepending:**

The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers), or skip the answers in the loop which reads their input. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
"""
AS-PATH prepending for traffic engineering
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"
LOCAL_AS = 65001

# Prepend configuration
# 0 = no prepending (normal announcement)
# 1 = prepend once (AS-PATH = 65001 65001)
# 3 = prepend 3 times (AS-PATH = 65001 65001 65001 65001)
PREPEND_COUNT = 0  # Set per peer/prefix

def build_as_path(prepend_count):
    """Build AS-PATH with prepending"""
    if prepend_count == 0:
        return str(LOCAL_AS)
    else:
        # Prepend LOCAL_AS multiple times
        as_path = ' '.join([str(LOCAL_AS)] * (prepend_count + 1))
        return as_path

time.sleep(2)

while True:
    as_path = build_as_path(PREPEND_COUNT)

    send(
        f"announce route {PREFIX} "
        f"next-hop self "
        f"as-path [ {as_path} ]"
    )

    time.sleep(30)
```

---

### Dynamic Prepending Based on Link Utilization

**Automatically prepend when link is congested:**

```python
#!/usr/bin/env python3
"""
Dynamic AS-PATH prepending based on link utilization
Prepend more when link is congested
"""
import sys
import time
import subprocess
import re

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

PREFIX = "203.0.113.0/24"
LOCAL_AS = 65001
INTERFACE = "eth0"  # Interface to monitor

def get_interface_utilization(interface):
    """
    Get interface utilization percentage
    Returns: 0-100 (percentage of capacity)
    """
    try:
        # Read interface stats
        with open(f'/sys/class/net/{interface}/statistics/tx_bytes', 'r') as f:
            tx_bytes_1 = int(f.read())

        time.sleep(1)

        with open(f'/sys/class/net/{interface}/statistics/tx_bytes', 'r') as f:
            tx_bytes_2 = int(f.read())

        # Calculate bytes per second
        bps = (tx_bytes_2 - tx_bytes_1) * 8

        # Assume 10 Gbps interface
        capacity_bps = 10 * 1000 * 1000 * 1000
        utilization = (bps / capacity_bps) * 100

        return utilization

    except:
        return 0

def calculate_prepend_count(utilization):
    """
    Calculate prepend count based on utilization
    0-40%:   No prepending (normal traffic)
    40-60%:  Prepend 1x (reduce incoming traffic slightly)
    60-80%:  Prepend 3x (reduce incoming traffic moderately)
    80-100%: Prepend 5x (reduce incoming traffic heavily)
    """
    if utilization < 40:
        return 0
    elif utilization < 60:
        return 1
    elif utilization < 80:
        return 3
    else:
        return 5

time.sleep(2)
sys.stderr.write("[TE] AS-PATH prepending based on link utilization\n")

while True:
    utilization = get_interface_utilization(INTERFACE)
    prepend_count = calculate_prepend_count(utilization)

    # Build AS-PATH
    if prepend_count == 0:
        as_path = str(LOCAL_AS)
    else:
        as_path = ' '.join([str(LOCAL_AS)] * (prepend_count + 1))

    send(
        f"announce route {PREFIX} "
        f"next-hop self "
        f"as-path [ {as_path} ]"
    )

    sys.stderr.write(
        f"[TE] Utilization: {utilization:.1f}%, "
        f"Prepend: {prepend_count}x, "
        f"AS-PATH: {as_path}\n"
    )

    time.sleep(30)
```

---

## MED Manipulation

### What is MED?

**MED (Multi-Exit Discriminator)** suggests to neighbors which entry point to use.

- **Lower MED = Preferred entry point**
- **Higher MED = Less preferred**
- MED only compared among routes from same neighbor AS

---

### Use Cases

**1. Multi-Homed with Same Provider**

```
Your network connected to ISP in two locations:
- Connection A (New York)
- Connection B (San Francisco)

For prefix 203.0.113.0/24:
- Announce MED 100 via Connection A (preferred)
- Announce MED 200 via Connection B (backup)

Result: ISP sends traffic via Connection A
```

---

**2. Load Distribution**

```
Multiple links to same ISP:
- Link 1: MED 100 (10 Gbps)
- Link 2: MED 100 (10 Gbps) ← Equal cost, traffic split
- Link 3: MED 150 (1 Gbps backup)
```

---

### Implementation

**Static MED announcement:**

```python
#!/usr/bin/env python3
"""
MED-based traffic engineering
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"
MED = 100  # Lower = preferred

time.sleep(2)

while True:
    send(
        f"announce route {PREFIX} "
        f"next-hop self "
        f"med {MED}"
    )

    time.sleep(30)
```

---

**Dynamic MED based on link cost:**

```python
#!/usr/bin/env python3
"""
Dynamic MED based on link cost/utilization
Announce lower MED on cheaper/less utilized links
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"

# Link configuration
LINK_COST = 100  # Cost per Mbps (e.g., expensive=200, cheap=50)

def get_link_utilization():
    """Get current link utilization (0-100%)"""
    # TODO: Implement actual monitoring
    return 50

def calculate_med():
    """Calculate MED based on link cost and utilization"""
    utilization = get_link_utilization()

    # MED = base_cost + utilization_penalty
    # Higher utilization → higher MED → less preferred
    base_med = LINK_COST
    utilization_penalty = int(utilization)

    med = base_med + utilization_penalty

    return med

time.sleep(2)

while True:
    med = calculate_med()

    send(
        f"announce route {PREFIX} "
        f"next-hop self "
        f"med {med}"
    )

    sys.stderr.write(f"[TE] Announced with MED={med}\n")

    time.sleep(30)
```

---

## Communities for Policy

### What are BGP Communities?

**Communities** are tags attached to routes for policy enforcement.

**Format:** `AS:VALUE` (e.g., `65000:100`)

**Common uses:**
- Signal routing preferences to providers
- Tag routes for filtering
- Implement complex policies

---

### Provider Community Examples

**Major ISPs publish community-based policies:**

**Hurricane Electric (AS 6939):**
```
6939:100  = Set local-pref 100 (default)
6939:150  = Set local-pref 150 (prefer this route)
6939:50   = Set local-pref 50 (depref this route)
6939:666  = Blackhole this prefix
```

**Cogent (AS 174):**
```
174:10    = Prepend 1x to all peers
174:20    = Prepend 2x to all peers
174:30    = Prepend 3x to all peers
174:70    = Do not announce to peers
```

---

### Implementation

**Announce with communities for traffic control:**

```python
#!/usr/bin/env python3
"""
BGP communities for traffic engineering
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"

# Communities configuration
# Example: Hurricane Electric communities
COMMUNITIES = [
    "6939:150",  # Prefer this route (higher local-pref at HE)
]

time.sleep(2)

while True:
    # Build community string
    community_str = ' '.join(COMMUNITIES)

    send(
        f"announce route {PREFIX} "
        f"next-hop self "
        f"community [{community_str}]"
    )

    time.sleep(30)
```

---

**Dynamic communities based on traffic patterns:**

```python
#!/usr/bin/env python3
"""
Dynamic community tagging based on DDoS detection
Automatically signal blackhole community when under attack
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"
BLACKHOLE_COMMUNITY = "6939:666"  # HE blackhole community

def is_under_ddos_attack():
    """
    Check if prefix is under DDoS attack
    TODO: Integrate with DDoS detection system
    """
    # Placeholder - check traffic rate, packet patterns, etc.
    return False

time.sleep(2)
sys.stderr.write("[TE] DDoS-aware community announcements\n")

while True:
    if is_under_ddos_attack():
        # Under attack - signal blackhole
        send(
            f"announce route {PREFIX} "
            f"next-hop self "
            f"community [{BLACKHOLE_COMMUNITY}]"
        )
        sys.stderr.write(f"[TE] Under attack, blackholing {PREFIX}\n")
    else:
        # Normal operation - announce without blackhole
        send(
            f"announce route {PREFIX} "
            f"next-hop self"
        )

    time.sleep(30)
```

---

## Local Preference

### What is Local-Pref?

**Local Preference** controls outbound traffic (exit point selection).

- **Higher local-pref = Preferred exit**
- **Default = 100**
- iBGP only (not sent to eBGP peers)

---

### Use Case: Prefer Specific ISP

```
Your network (AS 65001) has two ISPs:
- ISP A (AS 1000) - expensive, low latency
- ISP B (AS 2000) - cheap, higher latency

Goal: Prefer ISP A for all traffic
```

**Configuration:**

This program reacts to the routes its neighbours send, which ExaBGP only passes to it when the neighbour's `api` block asks for them with `receive { parsed; update; }`, and with `encoder json` in the process block. The answers to its own commands arrive on the same input as the messages, so its main loop skips them rather than waiting for each one. A command without a selector goes to every neighbour the process is attached to, the ISPs included, so its commands name the route reflector with the `neighbor` selector (`peer 10.0.0.100 announce ...` in ExaBGP 6.0).

```python
#!/usr/bin/env python3
"""
Local-pref for outbound traffic engineering
Announce routes learned from ISP A with higher local-pref
"""
import sys
import time
import json

ROUTE_REFLECTOR = '10.0.0.100'  # the iBGP neighbour which receives the routes

def handle_bgp_message(message):
    """Process BGP messages from ExaBGP"""
    try:
        msg = json.loads(message)

        if 'neighbor' in msg and 'update' in msg['neighbor'].get('message', {}):
            neighbor_ip = msg['neighbor']['address']['peer']
            update = msg['neighbor']['message']['update']

            # Check if this is a route from ISP A
            if neighbor_ip == '192.168.1.1':  # ISP A
                # Announce to route reflector with higher local-pref
                if 'announce' in update and 'ipv4 unicast' in update['announce']:
                    for prefix_data in update['announce']['ipv4 unicast'].values():
                        for route in prefix_data:
                            prefix = route['nlri']
                            # Re-announce with local-pref 150
                            sys.stdout.write(
                                f"neighbor {ROUTE_REFLECTOR} announce route {prefix} "
                                f"next-hop 192.168.1.1 "
                                f"local-preference 150\n"
                            )

            elif neighbor_ip == '192.168.2.1':  # ISP B
                # Announce with default local-pref 100
                if 'announce' in update and 'ipv4 unicast' in update['announce']:
                    for prefix_data in update['announce']['ipv4 unicast'].values():
                        for route in prefix_data:
                            prefix = route['nlri']
                            sys.stdout.write(
                                f"neighbor {ROUTE_REFLECTOR} announce route {prefix} "
                                f"next-hop 192.168.2.1 "
                                f"local-preference 100\n"
                            )

            sys.stdout.flush()

    except Exception as e:
        sys.stderr.write(f"[ERROR] {e}\n")

time.sleep(2)

# Process messages from ExaBGP
while True:
    line = sys.stdin.readline()
    if not line:  # ExaBGP closed the pipe: it is stopping
        break
    answer = line.strip()
    # The answers to this program's commands arrive on the same input
    if answer == 'error':
        sys.stderr.write("[ERROR] ExaBGP refused a command\n")
    if answer in ('done', 'error') or answer.startswith('error:'):
        continue
    handle_bgp_message(line)
```

---

## Inbound Traffic Engineering

### Controlling Traffic Coming Into Your Network

**Tools:**
1. AS-PATH prepending (make path less attractive)
2. MED (suggest entry point)
3. Communities (provider-specific policies)

---

### Example: Balance Traffic Between Two Links

**Scenario:**
```
Your AS 65001 connected to ISP (AS 1000) via:
- Link A (10 Gbps in New York)
- Link B (10 Gbps in Los Angeles)

Goal: Balance traffic 50/50
```

**Solution:** Announce same prefixes with equal MED

```python
#!/usr/bin/env python3
"""
Inbound traffic balancing between two links
"""
import sys
import time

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

# Prefix to announce
PREFIXES = [
    "203.0.113.0/24",
    "203.0.113.128/25",
]

# Same MED on both links for equal distribution
MED = 100

time.sleep(2)

while True:
    for prefix in PREFIXES:
        send(
            f"announce route {prefix} "
            f"next-hop self "
            f"med {MED}"
        )

    time.sleep(30)
```

---

### Example: Primary/Backup Links

**Scenario:**
```
Link A = Primary (prefer this)
Link B = Backup (only use if A fails)
```

**Solution:** Different MED values

```python
# Link A configuration
MED = 50  # Lower = preferred

# Link B configuration
MED = 150  # Higher = backup
```

---

## Outbound Traffic Engineering

### Controlling Traffic Leaving Your Network

**Tools:**
1. Local-preference (within your AS)
2. Static routes with higher preference
3. Communities (for policy enforcement)

---

### Example: Prefer Cheaper ISP

**Scenario:**
```
ISP A (AS 1000): Expensive but fast
ISP B (AS 2000): Cheap but slower

Goal: Use ISP B for most traffic, ISP A only for important services
```

**Implementation:**

```python
#!/usr/bin/env python3
"""
Outbound traffic engineering with local-preference
Prefer cheap ISP by default, expensive ISP for critical traffic
"""
import sys
import time
import json

ROUTE_REFLECTOR = '10.0.0.100'  # the iBGP neighbour which receives the routes

CRITICAL_PREFIXES = [
    "8.8.8.0/24",      # Google DNS
    "1.1.1.0/24",      # Cloudflare DNS
    # Add critical destinations
]

def is_critical_prefix(prefix):
    """Check if prefix is critical"""
    return prefix in CRITICAL_PREFIXES

def handle_bgp_update(message):
    """Process BGP updates and set local-pref"""
    try:
        msg = json.loads(message)

        if 'neighbor' in msg and 'update' in msg['neighbor'].get('message', {}):
            neighbor_ip = msg['neighbor']['address']['peer']
            update = msg['neighbor']['message']['update']

            if 'announce' in update and 'ipv4 unicast' in update['announce']:
                for prefix_data in update['announce']['ipv4 unicast'].values():
                    for route in prefix_data:
                        prefix = route['nlri']
                        if neighbor_ip == '192.168.1.1':  # ISP A (expensive)
                            if is_critical_prefix(prefix):
                                # Critical traffic via expensive ISP
                                local_pref = 200
                            else:
                                # Non-critical via expensive ISP (backup)
                                local_pref = 50
                        else:  # ISP B (cheap)
                            # Most traffic via cheap ISP
                            local_pref = 100

                        # only to the route reflector, never back to the ISPs
                        sys.stdout.write(
                            f"neighbor {ROUTE_REFLECTOR} announce route {prefix} "
                            f"next-hop {neighbor_ip} "
                            f"local-preference {local_pref}\n"
                        )

            sys.stdout.flush()

    except Exception as e:
        sys.stderr.write(f"[ERROR] {e}\n")

time.sleep(2)

while True:
    line = sys.stdin.readline()
    if not line:  # ExaBGP closed the pipe: it is stopping
        break
    answer = line.strip()
    # The answers to this program's commands arrive on the same input
    if answer == 'error':
        sys.stderr.write("[ERROR] ExaBGP refused a command\n")
    if answer in ('done', 'error') or answer.startswith('error:'):
        continue
    handle_bgp_update(line)
```

---

## Multi-Homing Scenarios

### Scenario 1: Dual-Homed to Single ISP

**Setup:**
```
Your AS 65001 → Two connections to ISP (AS 1000)
- Link A (primary)
- Link B (backup)
```

**Traffic Engineering:**

**Inbound (from ISP):**
```python
# Link A (primary)
announce with MED 50

# Link B (backup)
announce with MED 150
```

**Outbound (to ISP):**
```python
# Prefer Link A
Set local-pref 150 for routes from Link A
Set local-pref 100 for routes from Link B
```

---

### Scenario 2: Multi-Homed to Multiple ISPs

**Setup:**
```
Your AS 65001 → Connections to:
- ISP A (AS 1000) - Tier 1, expensive
- ISP B (AS 2000) - Regional, cheap
```

**Traffic Engineering:**

**Inbound:**
```python
# Announce to ISP A with normal AS-PATH
as_path = [65001]

# Announce to ISP B with prepending (make less attractive globally)
as_path = [65001, 65001, 65001]
```

**Outbound:**
```python
# Default: Prefer cheaper ISP B (local-pref 150)
# Fallback: ISP A (local-pref 100)
```

---

### Scenario 3: Geographic Traffic Engineering

**Setup:**
```
Datacenter A (US East) - AS 65001
Datacenter B (US West) - AS 65002

Goal: US traffic to nearest DC, EU traffic to US East
```

**Implementation:**

```python
#!/usr/bin/env python3
"""
Geographic traffic engineering
Different AS-PATH prepending based on peer location
"""
import sys
import time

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

PREFIX = "203.0.113.0/24"
LOCAL_AS = 65001
DATACENTER = 'US-EAST'  # Set per datacenter

# Peer configuration
PEERS = {
    '192.168.1.1': {  # US peer
        'location': 'US',
        'prepend': 0,  # No prepending for US peers
    },
    '192.168.2.1': {  # EU peer
        'location': 'EU',
        'prepend': 0 if DATACENTER == 'US-EAST' else 3,  # Prefer US-EAST for EU
    },
}

time.sleep(2)

# Each announcement names its neighbour with the `neighbor` selector
# (`peer 192.168.1.1 announce ...` in ExaBGP 6.0), so each peer gets its own AS-PATH
while True:
    for peer_ip, config in PEERS.items():
        prepend_count = config['prepend']

        if prepend_count == 0:
            as_path = str(LOCAL_AS)
        else:
            as_path = ' '.join([str(LOCAL_AS)] * (prepend_count + 1))

        send(
            f"neighbor {peer_ip} announce route {PREFIX} "
            f"next-hop self "
            f"as-path [ {as_path} ]"
        )

    time.sleep(30)
```

---

## Implementation Examples

### Complete Traffic Engineering Setup

**ExaBGP Configuration:**

```ini
# /etc/exabgp/traffic-engineering.conf
neighbor 192.168.1.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 1000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ te-controller ];
    }
}

neighbor 192.168.2.1 {
    router-id 192.168.1.10;
    local-address 192.168.1.10;
    local-as 65001;
    peer-as 2000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ te-controller ];
    }
}

process te-controller {
    run /etc/exabgp/te-controller.py;
    encoder text;
}
```

**Traffic Engineering Controller:**

```python
#!/usr/bin/env python3
"""
Comprehensive traffic engineering controller
Handles AS-PATH prepending, MED, communities based on policy
"""
import sys
import time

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

# Prefix announcements
PREFIXES = {
    "203.0.113.0/24": {
        # ISP A (AS 1000) - Primary
        "192.168.1.1": {
            "med": 50,
            "prepend": 0,
            "communities": ["65001:100"],
        },
        # ISP B (AS 2000) - Backup
        "192.168.2.1": {
            "med": 150,
            "prepend": 2,
            "communities": ["65001:200"],
        },
    },
}

LOCAL_AS = 65001

def announce_prefix(prefix, neighbor_ip, config):
    """Announce prefix with traffic engineering attributes"""
    med = config.get('med', 100)
    prepend = config.get('prepend', 0)
    communities = config.get('communities', [])

    # Build AS-PATH
    if prepend == 0:
        as_path = str(LOCAL_AS)
    else:
        as_path = ' '.join([str(LOCAL_AS)] * (prepend + 1))

    # Build community string
    community_str = ' '.join(communities) if communities else ''

    # Build announcement, for this neighbour only
    # (`peer 192.168.1.1 announce ...` in ExaBGP 6.0)
    announcement = f"neighbor {neighbor_ip} announce route {prefix} next-hop self"
    announcement += f" med {med}"
    announcement += f" as-path [ {as_path} ]"
    if community_str:
        announcement += f" community [{community_str}]"

    send(announcement)

time.sleep(2)
sys.stderr.write("[TE] Traffic engineering controller started\n")

while True:
    for prefix, neighbors in PREFIXES.items():
        for neighbor_ip, config in neighbors.items():
            announce_prefix(prefix, neighbor_ip, config)


    time.sleep(30)
```

---

## Best Practices

### 1. Conservative Prepending

**Don't over-prepend:**
```
Good: Prepend 1-3 times
Bad:  Prepend 10+ times (unnecessary, can cause issues)
```

---

### 2. Document Your Policies

```python
# Bad - no documentation
MED = 50

# Good - clear documentation
MED = 50  # Primary link via NYC POP, prefer this entry point
```

---

### 3. Test Before Production

```bash
# Announce test prefix first
TEST_PREFIX = "203.0.113.254/32"

# Verify at upstream
# show ip bgp 203.0.113.254
# Check AS-PATH, MED, communities

# Then deploy to production prefixes
```

---

### 4. Monitor Traffic Shifts

```python
import subprocess

def check_traffic_flow():
    """Monitor which link is receiving traffic"""
    # Check interface statistics
    result = subprocess.run(
        ['ifstat', '-i', 'eth0,eth1', '1', '1'],
        capture_output=True
    )
    # Log and alert on unexpected shifts
```

---

### 5. Gradual Changes

```python
# Don't immediately shift all traffic
# Gradually change MED/prepending

# Step 1: Small change
MED = 120  # Was 100

# Wait and observe
time.sleep(300)

# Step 2: Larger change
MED = 150

# Continue gradually
```

---

## Monitoring and Validation

### Verify BGP Attributes

**Check announcements received by upstream:**

```bash
# Request looking glass from ISP
# Or use public route servers

telnet route-server.example.com
> show ip bgp 203.0.113.0
```

**Expected output:**
```
Network          Next Hop            Metric LocPrf Weight Path
*> 203.0.113.0/24 192.168.1.10        50             0 65001 i
*  203.0.113.0/24 192.168.2.10        150            0 65001 65001 65001 i
                                                          ^^^^^^^^^^^^^^^
                                                          Prepended AS-PATH
```

---

### Monitor Traffic Flow

```python
#!/usr/bin/env python3
"""
Monitor traffic flow distribution across links
"""
import time
import subprocess

INTERFACES = ['eth0', 'eth1']  # Links to ISPs

def get_interface_traffic(interface):
    """Get traffic in Mbps"""
    with open(f'/sys/class/net/{interface}/statistics/tx_bytes', 'r') as f:
        bytes_1 = int(f.read())

    time.sleep(1)

    with open(f'/sys/class/net/{interface}/statistics/tx_bytes', 'r') as f:
        bytes_2 = int(f.read())

    mbps = ((bytes_2 - bytes_1) * 8) / (1000 * 1000)
    return mbps

while True:
    print(f"\nTraffic Distribution:")
    for interface in INTERFACES:
        mbps = get_interface_traffic(interface)
        print(f"  {interface}: {mbps:.2f} Mbps")

    time.sleep(10)
```

---

## Troubleshooting

### Issue 1: AS-PATH Prepending Not Working

**Symptoms:** Traffic still coming via prepended path

**Diagnosis:**

```bash
# Check if upstream sees prepending
telnet route-server.isp.net
> show ip bgp 203.0.113.0
```

**Possible causes:**
1. Upstream ignores AS-PATH length (uses other attributes)
2. No alternative path available
3. Local-pref or MED overrides AS-PATH

**Solutions:**
- Verify upstream BGP policy
- Use MED in addition to prepending
- Request ISP's policy documentation

---

### Issue 2: MED Not Honored

**Symptoms:** Traffic not following MED preference

**Diagnosis:**

```bash
# Check if upstream receives MED
show ip bgp neighbors 192.168.1.10 advertised-routes
```

**Possible causes:**
1. ISP doesn't honor MED (policy decision)
2. MED only compared within same AS (multiple ISPs)
3. Always-compare-med not configured

**Solutions:**
- Use AS-PATH prepending instead
- Use provider communities
- Engage ISP support

---

### Issue 3: Unexpected Traffic Flow

**Symptoms:** Traffic flowing via wrong link

**Check:**

```bash
# Verify announcements
exabgp run rib show out          # ExaBGP 6.0
exabgp cli show adj-rib out      # ExaBGP 5.x

# Check BGP decision process on upstream
show ip bgp 203.0.113.0 bestpath
```

**Common causes:**
- Local-pref overriding your attributes
- Routing policy filters
- BGP decision order

---

## Next Steps

### Learn More

- **[Load Balancing](Load-Balancing)** - Load distribution patterns
- **[Service High Availability](Service-High-Availability)** - HA architectures
- **[SDN Integration](SDN-Integration)** - SDN controller integration

### Operations

- **[Monitoring](Monitoring)** - Monitoring setup
- **[Debugging](Debugging)** - Troubleshooting guide

### Configuration

- **[Configuration Syntax](Configuration-Syntax)** - Config reference
- **[API Overview](API-Overview)** - API patterns

---

**Ready to implement traffic engineering?** See [Quick Start](Quick-Start) →

---

