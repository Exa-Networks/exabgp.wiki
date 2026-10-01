# Data Center Fabrics with EVPN

ExaBGP takes part in EVPN-based data center fabrics, with their VXLAN control plane, multi-tenancy, and leaf-spine architectures, by receiving the EVPN routes of the fabric and by announcing host routes from the compute hosts.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Configuration Examples](#configuration-examples)
- [Multi-Tenancy](#multi-tenancy)
- [Integration Patterns](#integration-patterns)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

### Data Center Fabric Challenges

Modern data centers require:

- **Scalability**: Support thousands of VMs/containers
- **Multi-tenancy**: Isolated networks for different customers/applications
- **Mobility**: VM/container migration across hosts
- **Layer 2 extension**: Stretch VLANs across the fabric
- **Layer 3 routing**: Efficient inter-subnet routing
- **Automation**: Dynamic network provisioning

### EVPN Solution

EVPN (Ethernet VPN, RFC 7432) provides:

- **MAC/IP advertisement**: Distribute endpoint information via BGP
- **Multi-tenancy**: VNI (VXLAN Network Identifier) isolation
- **ARP suppression**: Reduce broadcast traffic
- **Integrated routing and bridging (IRB)**: L2/L3 integration
- **Multi-homing**: Active-active host connectivity

### ExaBGP Role

ExaBGP decodes the EVPN routes it receives, and passes them to its API programs as JSON. It has no command and no configuration statement to announce an EVPN route, in 5.x or in 6.0, so the MAC/IP, Inclusive Multicast and IP Prefix routes of the fabric come from the leaf switches. Within the fabric ExaBGP is used for:

1. **Route learning**: Receive EVPN routes from fabric switches
2. **Integration**: Feed SDN controllers, orchestrators, or monitoring systems with them
3. **Host routes**: Announce container/VM addresses from the compute hosts as IPv4 or IPv6 unicast routes

**Important**: ExaBGP does NOT manipulate forwarding tables. It exchanges routes via BGP. Your application must program VXLAN tunnels and forwarding rules (e.g., via Linux kernel, OVS, hardware ASICs).

## Architecture

### Leaf-Spine Topology

Standard data center fabric architecture:

```
    [Spine 1]  [Spine 2]
        |   \/   |
        |   /\   |
    [Leaf 1]  [Leaf 2]  [Leaf 3]
        |        |        |
     [VMs]    [VMs]    [VMs]
```

**BGP Configuration:**
- Leaf-Spine: eBGP (different AS per leaf) or iBGP (same AS)
- EVPN address family: l2vpn evpn
- Underlay: IPv4/IPv6 unicast for VTEP reachability
- Overlay: EVPN for MAC/IP distribution

### ExaBGP Integration

ExaBGP can integrate in multiple ways:

#### Pattern 1: ExaBGP on Compute Hosts

```
[Leaf Switch] <--IPv4/IPv6 unicast--> [Compute Host with ExaBGP]
                                            |
                                     [Containers/VMs]
```

**Use case**: Advertise container/VM addresses directly from hosts, as host routes the leaf carries into the fabric

#### Pattern 2: ExaBGP for Monitoring

```
[Monitor with ExaBGP] <--EVPN--> [Fabric]
        |
    [Analytics]
```

**Use case**: Collect EVPN routes for visibility and analytics

## Configuration Examples

### Basic EVPN Neighbor

**Configuration** (`/etc/exabgp/evpn-monitor.conf`), which passes the EVPN routes ExaBGP receives to a program:

```ini
process evpn-monitor {
    run python3 /etc/exabgp/evpn-monitor.py;
    encoder json;
}

neighbor 10.0.0.1 {
    router-id 10.0.1.1;
    local-address 10.0.1.1;
    local-as 65001;
    peer-as 65000;

    family {
        l2vpn evpn;
    }

    api {
        processes [ evpn-monitor ];
        receive {
            parsed;
            update;
        }
    }
}

neighbor 10.0.0.2 {
    router-id 10.0.1.1;
    local-address 10.0.1.1;
    local-as 65001;
    peer-as 65000;

    family {
        l2vpn evpn;
    }

    api {
        processes [ evpn-monitor ];
        receive {
            parsed;
            update;
        }
    }
}
```

### iBGP Route Reflector Setup

For larger fabrics, use route reflectors:

```ini
neighbor 10.0.0.100 {
    router-id 10.0.1.1;
    local-address 10.0.1.1;
    local-as 65000;
    peer-as 65000;

    family {
        l2vpn evpn;
    }

    api {
        processes [ evpn-monitor ];
        receive {
            parsed;
            update;
        }
    }
}
```

## Multi-Tenancy

### Reading EVPN Routes per Tenant

Tenants are separated by their VNI, carried in the routes as the Ethernet Tag, and by their Route Targets. This program, `/etc/exabgp/evpn-monitor.py`, keeps the MAC/IP advertisements (type 2) it receives, per Ethernet Tag, with the VTEP which announced each one, which is the next hop of the route. A MAC address announced by two VTEPs at once is reported, as it is a sign of a duplicate address or of a VM moving back and forth. The program only reads, so it has no answers to wait for: anything which is not JSON is skipped.

```python
#!/usr/bin/env python3
import sys
import json

# (ethernet tag, mac) -> {vtep: ip}
MACS = {}


def on_update(update):
    # announce: family -> next hop (the VTEP) -> list of routes
    for vtep, routes in update.get('announce', {}).get('l2vpn evpn', {}).items():
        for route in routes:
            if route.get('code') != 2:  # MAC/IP advertisement
                continue
            key = (route.get('ethernet-tag'), route['mac'])
            MACS.setdefault(key, {})[vtep] = route.get('ip')
            if len(MACS[key]) > 1:
                sys.stderr.write(f"MAC {route['mac']} tag {key[0]} at {sorted(MACS[key])}\n")
    # withdraw: family -> list of routes, without next hop
    for route in update.get('withdraw', {}).get('l2vpn evpn', []):
        if route.get('code') == 2:
            MACS.pop((route.get('ethernet-tag'), route['mac']), None)


for line in sys.stdin:
    try:
        data = json.loads(line)
    except ValueError:
        continue  # not JSON: the answer to a command
    if data.get('type') != 'update':
        continue
    update = data['neighbor']['message'].get('update')
    if update:
        on_update(update)
```

A withdrawal does not say which VTEP withdrew the route, so this program forgets the MAC address for every VTEP; a program which needs more precision can key its table by route distinguisher as well, which each VTEP sets to its own.

## Integration Patterns

### Container Network Integration

Integrate with Docker networking: each compute host announces the addresses of its own containers as /32 routes, with its own address as next hop, and withdraws them when the containers go away. The program reads the local container list every ten seconds, so a container moved to another host is withdrawn by the old host and announced by the new one. The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

```python
#!/usr/bin/env python3
import sys
import json
import time
import subprocess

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

HOST_IP = "10.0.1.1"  # this compute host, the next hop of its containers


def get_container_addresses():
    """IPv4 addresses of the containers on the Docker bridge, or None"""
    try:
        result = subprocess.run(
            ['docker', 'network', 'inspect', 'bridge'],
            capture_output=True, text=True
        )
        network_info = json.loads(result.stdout)
    except (OSError, ValueError):
        return None  # keep the current routes until Docker answers

    containers = network_info[0].get('Containers', {})
    return {
        info['IPv4Address'].split('/')[0]
        for info in containers.values()
        if info.get('IPv4Address')
    }


announced = set()

while True:
    addresses = get_container_addresses()
    if addresses is not None:
        for ip in sorted(addresses - announced):
            if send(f"announce route {ip}/32 next-hop {HOST_IP}"):
                announced.add(ip)
        for ip in sorted(announced - addresses):
            if send(f"withdraw route {ip}/32 next-hop {HOST_IP}"):
                announced.discard(ip)
    time.sleep(10)
```

The neighbour, the leaf switch, needs `ipv4 unicast` in its `family` block for these routes.

## Troubleshooting

### Issue: EVPN Routes Not Received

**Problem**: ExaBGP's program receives no EVPN routes from the leaf switches

**Debugging**:
```bash
# Check the BGP session, and that l2vpn evpn was negotiated
exabgp run peer 10.0.0.1 show extensive          # ExaBGP 6.0
exabgp cli show neighbor 10.0.0.1 extensive      # ExaBGP 5.x
```

**Solution**:
- Ensure `family { l2vpn evpn; }` configured
- Verify peer supports EVPN and sends its EVPN routes to ExaBGP
- Check the `api` block names the program and has `receive { parsed; update; }`

### Issue: MAC Learning Problems

**Problem**: Duplicate MAC addresses or missing entries

**Debugging**:
```bash
# Check EVPN Type 2 routes
show bgp l2vpn evpn route-type 2

# Verify MAC/IP bindings
bridge fdb show
```

**Solution**:
- Ensure unique Route Distinguishers per VTEP
- Verify MAC addresses are correct
- Check for MAC flapping (VM migration loops)

### Issue: VXLAN Tunnel Not Established

**Problem**: No connectivity between endpoints

**Debugging**:
```bash
# Check VXLAN interfaces
ip -d link show type vxlan

# Verify VTEP reachability
ping 10.0.1.1

# Check VXLAN forwarding
bridge fdb show dev vxlan10
```

**Solution**:
- Verify underlay routing (IP reachability between VTEPs)
- Ensure VXLAN interface created with correct VNI
- Check firewall rules (UDP 4789 for VXLAN)

## Production Best Practices

### Monitoring

Monitor EVPN fabric health:

```python
#!/usr/bin/env python3
from prometheus_client import start_http_server, Gauge
import json
import sys

# Metrics
evpn_routes = Gauge('evpn_routes_total', 'Total EVPN routes')
evpn_macs = Gauge('evpn_mac_addresses', 'Total MAC addresses')
evpn_vteps = Gauge('evpn_vteps_total', 'Total VTEPs')

start_http_server(9100)

# Parse ExaBGP updates, until ExaBGP closes the pipe
for line in sys.stdin:
    try:
        data = json.loads(line)
    except ValueError:
        continue  # not JSON: the answer to a command
    # Update metrics based on BGP updates (data['neighbor']['message']['update'],
    # read as in the evpn-monitor.py program above)
    # ... parsing logic ...
```

### Scaling Considerations

For large deployments:

1. **Route Reflectors**: Use RR to reduce iBGP mesh
2. **Route Target Filtering**: Use RT-Constrain to reduce routes
3. **Batching**: Batch route announcements to reduce BGP churn
4. **Caching**: Cache EVPN state locally to avoid re-computation

## See Also

### Address Families
- [EVPN Overview](EVPN-Overview) - Detailed EVPN documentation
- [Address Families Overview](Address-Families-Overview)

### Related Use Cases
- [Data Center Interconnect](Use-Cases-Data-Center-Interconnect) - DCI with EVPN
- [Multi-Tenant](Use-Cases-Multi-Tenant) - Multi-tenancy patterns
- [SDN Integration](SDN-Integration) - SDN controller integration

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### API
- [API Overview](API-Overview)
- [JSON API Reference](JSON-API-Reference)
- [Writing API Programs](Writing-API-Programs)

---

