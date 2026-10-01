# Data Center Interconnect (DCI)

ExaBGP takes part in Data Center Interconnect for multi-site deployments, disaster recovery, and workload mobility: it announces VPLS, L3VPN and anycast routes, and receives the EVPN routes of the VTEPs.

## Table of Contents

- [Overview](#overview)
- [DCI Architectures](#dci-architectures)
- [EVPN for DCI](#evpn-for-dci)
- [VPLS for DCI](#vpls-for-dci)
- [Configuration Examples](#configuration-examples)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

### DCI Requirements

Data Center Interconnect solutions need:

- **Layer 2 extension**: Stretch VLANs across sites for VM mobility
- **Layer 3 routing**: Efficient inter-site routing and traffic engineering
- **Multi-tenancy**: Isolated networks per customer/application
- **Disaster recovery**: Seamless failover between sites
- **Workload mobility**: Live migration of VMs/containers across sites
- **Geographic distribution**: Active-active or active-standby deployments

### DCI Technologies

ExaBGP supports multiple DCI approaches:

| Technology | Layer | Use Case | Complexity |
|------------|-------|----------|------------|
| EVPN | L2/L3 | Modern DCI, VXLAN-based (ExaBGP receives the routes, it cannot announce them) | Medium |
| VPLS | L2 | Legacy DCI, MPLS-based | Medium |
| L3VPN | L3 | IP-only DCI, no L2 extension | Low |
| Stretched Anycast | L3 | Service availability, no state | Low |

### ExaBGP Role

ExaBGP enables DCI by:

1. **Route exchange**: Advertise endpoints between data centers via BGP
2. **Topology discovery**: Collect site information via BGP-LS
3. **Traffic engineering**: Control inter-site traffic flow
4. **Automation**: Dynamic provisioning via API

**Important**: ExaBGP exchanges routes but does NOT create tunnels or manipulate forwarding tables. Your application must configure VXLAN/GRE tunnels and install routes.

## DCI Architectures

### Pattern 1: Active-Active DCI

Both data centers serve traffic simultaneously:

```
[DC1: VTEP 10.1.0.1]  <--EVPN-->  [DC2: VTEP 10.2.0.1]
        |                                  |
    [VMs: VNI 10000]                  [VMs: VNI 10000]
        |                                  |
    [IP: 192.168.1.0/24]              [IP: 192.168.1.0/24]
```

**Benefits:**
- Load distribution across sites
- No idle capacity
- Optimal resource utilization

**Challenges:**
- Requires stretched Layer 2
- Potential for MAC flapping
- Need for loop prevention

### Pattern 2: Active-Standby DCI

One site active, other standby for DR:

```
[DC1: Active]  <--EVPN-->  [DC2: Standby]
     |                           |
  [Services]              [Services (inactive)]
```

**Benefits:**
- Simple failover
- No split-brain issues
- Clear ownership

**Challenges:**
- Wasted standby capacity
- Slower failover than active-active

### Pattern 3: Multi-Site Fabric

Multiple data centers in full mesh:

```
    [DC1]
    /    \
[DC2]----[DC3]
    \    /
    [DC4]
```

**Benefits:**
- Geographic distribution
- Resilience to site failures
- Flexible workload placement

**Challenges:**
- Complex routing
- Higher WAN bandwidth needs
- Increased latency

## EVPN for DCI

### What ExaBGP can do with EVPN

ExaBGP decodes the EVPN routes it receives, when `l2vpn evpn` is in the neighbour's `family` block, and passes them to its API programs as JSON. It has no command and no configuration statement to announce an EVPN route, in 5.x or in 6.0, so the MAC/IP (type 2) and IP prefix (type 5) routes of an EVPN DCI come from the VTEPs themselves. An ExaBGP program can watch them, for example to report where each MAC address is learned. [Receiving messages from ExaBGP](Writing-API-Programs#receiving-messages-from-exabgp) shows how a program reads the routes it receives.

### L3VPN Prefix Advertisement

For Layer 3 DCI without L2 extension, ExaBGP can announce the prefixes of a site as L3VPN routes (`ipv4 mpls-vpn`). The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
import sys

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

DC_ID = 1
PE_IP = f"10.{DC_ID}.0.1"
LABEL = 10000

def announce_prefix(prefix):
    """Announce IP prefix to remote DC (L3VPN)"""
    rd = f"{PE_IP}:1"
    rt = "65000:10000"

    send(f"announce route {prefix} "
         f"next-hop {PE_IP} "
         f"rd {rd} "
         f"label {LABEL} "
         f"extended-community [target:{rt}]")

# Announce DC1 prefixes to DC2
announce_prefix("192.168.1.0/24")
announce_prefix("192.168.2.0/24")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

The neighbours receiving these routes need `ipv4 mpls-vpn` in their `family` block.

### Gateway Redundancy

As ExaBGP cannot announce EVPN MAC/IP routes, gateway failover based on them has to come from the VTEPs. ExaBGP can instead announce the gateway's address as an IPv4 route while a health check of the gateway passes, and withdraw it when the check fails, as in [Stretched Anycast](#stretched-anycast) below.

## VPLS for DCI

### VPLS Overview

VPLS (Virtual Private LAN Service) provides Layer 2 VPN using MPLS:

```python
#!/usr/bin/env python3
import sys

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

# VPLS configuration
VE_ID = 1               # this site's VPLS edge identifier
LABEL_BASE = 10000      # first label of the block this site offers
RD = "10.1.0.1:100"
RT = "65000:100"
PE_ADDRESS = "10.1.0.1"

def announce_vpls():
    """Announce VPLS endpoint"""
    # VPLS via BGP (RFC 4761)
    send(f"announce vpls rd {RD} "
         f"endpoint {VE_ID} "
         f"base {LABEL_BASE} offset 1 size 8 "
         f"next-hop {PE_ADDRESS} "
         f"extended-community [target:{RT}]")

announce_vpls()

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Multi-Site VPLS

Connect multiple data centers via VPLS:

```python
#!/usr/bin/env python3
import sys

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

# Multi-site VPLS
SITES = {
    'dc1': {'pe': '10.1.0.1', 'vpls_id': 100, 've_id': 1},
    'dc2': {'pe': '10.2.0.1', 'vpls_id': 100, 've_id': 2},
    'dc3': {'pe': '10.3.0.1', 'vpls_id': 100, 've_id': 3}
}

SITE_NAME = 'dc1'  # Current site
RD_BASE = SITES[SITE_NAME]['pe']
VPLS_ID = SITES[SITE_NAME]['vpls_id']
RT = f"65000:{VPLS_ID}"

def announce_vpls_endpoint():
    """Announce VPLS endpoint for this site"""
    rd = f"{RD_BASE}:{VPLS_ID}"
    pe = SITES[SITE_NAME]['pe']

    send(f"announce vpls rd {rd} "
         f"endpoint {SITES[SITE_NAME]['ve_id']} "
         f"base 10000 offset 1 size 8 "
         f"next-hop {pe} "
         f"extended-community [target:{RT}]")

announce_vpls_endpoint()

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Configuration Examples

### EVPN DCI Configuration

**Configuration** (`/etc/exabgp/dci-evpn.conf`):

```ini
process dci-controller {
    run python3 /etc/exabgp/dci-evpn.py;
    encoder json;
}

# Connection to local spine switches
neighbor 10.1.0.254 {
    router-id 10.1.0.1;
    local-address 10.1.0.1;
    local-as 65001;
    peer-as 65001;

    family {
        l2vpn evpn;
        ipv4 unicast;
    }

    api {
        processes [ dci-controller ];
    }
}

# Connection to remote DC (via DCI circuit)
neighbor 10.2.0.1 {
    router-id 10.1.0.1;
    local-address 10.1.0.1;
    local-as 65001;
    peer-as 65002;

    family {
        l2vpn evpn;
    }

    api {
        processes [ dci-controller ];
    }
}
```

### VPLS DCI Configuration

**Configuration** (`/etc/exabgp/dci-vpls.conf`):

```ini
process vpls-controller {
    run python3 /etc/exabgp/vpls-announce.py;
    encoder text;
}

neighbor 10.1.0.254 {
    router-id 10.1.0.1;
    local-address 10.1.0.1;
    local-as 65001;
    peer-as 65001;

    family {
        l2vpn vpls;
    }

    api {
        processes [ vpls-controller ];
    }
}

neighbor 10.2.0.1 {
    router-id 10.1.0.1;
    local-address 10.1.0.1;
    local-as 65001;
    peer-as 65002;

    family {
        l2vpn vpls;
    }

    api {
        processes [ vpls-controller ];
    }
}
```

### Stretched Anycast

Simple anycast without L2 extension, using the health checker shipped with ExaBGP:

```ini
process anycast {
    run exabgp healthcheck --cmd "curl -sf --max-time 2 http://127.0.0.1:8080/health" --ip 1.2.3.4/32 --next-hop 10.1.0.1 --interval 10 --rise 1 --fall 1 --withdraw-on-down;
    encoder text;
}
```

The route is announced after the first successful check and withdrawn after the first failed one. [Healthcheck](Healthcheck-Module) describes every option.

## Troubleshooting

### Issue: MAC Flapping

**Problem**: Same MAC appears in multiple locations

**Debugging**:
```bash
# Check for duplicate MAC
show bgp l2vpn evpn route-type 2 | grep "00:11:22:33:44:55"

# Verify Route Distinguishers are unique (on the router)
show bgp l2vpn evpn
```

**Solution**:
- Ensure unique RD per VTEP
- Check for VM migration loops
- Verify no duplicate MAC addresses assigned

### Issue: High Latency Between Sites

**Problem**: Slow inter-site communication

**Debugging**:
```bash
# Check underlay latency
ping 10.2.0.1

# Verify tunnel MTU
ip link show vxlan10

# Check for packet fragmentation
tcpdump -i eth0 -vv udp port 4789
```

**Solution**:
- Optimize underlay routing
- Adjust MTU for VXLAN overhead (typically -50 bytes)
- Use jumbo frames if supported

### Issue: Split-Brain

**Problem**: Both sites think they're primary

**Debugging**:
```bash
# Check gateway announcements from both sites
show bgp l2vpn evpn | grep "192.168.1.1"
```

**Solution**:
- Implement proper health checking
- Use consensus mechanism (e.g., Raft, etcd)
- Add manual override capability

## Production Best Practices

### Monitoring

Monitor DCI health:

```python
#!/usr/bin/env python3
from prometheus_client import start_http_server, Gauge
import sys
import json

# Metrics
dci_link_status = Gauge('dci_link_status', 'DCI link status', ['site'])
dci_endpoints = Gauge('dci_endpoints_total', 'Total endpoints', ['site'])
dci_latency = Gauge('dci_latency_ms', 'Inter-site latency', ['site'])

start_http_server(9100)

# Update metrics
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break

    try:
        data = json.loads(line)
        # Parse BGP updates and update metrics
    except:
        pass
```

### Capacity Planning

Consider DCI bandwidth requirements:

- **Control plane**: BGP updates (typically < 1 Mbps)
- **Data plane**: Actual workload traffic (depends on applications)
- **Overhead**: VXLAN/GRE adds ~50 bytes per packet
- **Burst handling**: Account for VM migration traffic

### Security

Secure DCI links:

1. **Encryption**: Use IPsec or MACsec for DCI links
2. **Authentication**: Use BGP MD5 or TCP-AO
3. **Route filtering**: Accept only expected routes
4. **Rate limiting**: Protect against BGP route storms

## See Also

### Address Families
- [EVPN Overview](EVPN-Overview)
- [VPLS Overview](VPLS-Overview)
- [L3VPN Overview](L3VPN-Overview)

### Related Use Cases
- [Data Center Fabrics](Use-Cases-Data-Center-Fabrics)
- [Service High Availability](Service-High-Availability)
- [Multi-Tenant](Use-Cases-Multi-Tenant)

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### API
- [API Overview](API-Overview)
- [Writing API Programs](Writing-API-Programs)

---

