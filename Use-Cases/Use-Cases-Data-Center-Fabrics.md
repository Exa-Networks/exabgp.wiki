# Data Center Fabrics with EVPN

ExaBGP enables EVPN-based data center fabrics for VXLAN control plane, multi-tenancy, and leaf-spine architectures.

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

ExaBGP acts as an EVPN control plane:

1. **Route advertisement**: Advertise MAC/IP bindings via BGP EVPN
2. **Route learning**: Receive EVPN routes from fabric switches
3. **Integration**: Connect SDN controllers, orchestrators, or monitoring systems
4. **Automation**: Dynamic endpoint provisioning via API

**Important**: ExaBGP does NOT manipulate forwarding tables. It exchanges EVPN routes via BGP. Your application must program VXLAN tunnels and forwarding rules (e.g., via Linux kernel, OVS, hardware ASICs).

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
[Leaf Switch] <--EVPN--> [Compute Host with ExaBGP]
                              |
                         [Containers/VMs]
```

**Use case**: Advertise container/VM endpoints directly from hosts

#### Pattern 2: ExaBGP as Controller

```
[Controller with ExaBGP] <--EVPN--> [Leaf Switches]
        |
    [Orchestrator]
```

**Use case**: Centralized EVPN route injection for automation

#### Pattern 3: ExaBGP for Monitoring

```
[Monitor with ExaBGP] <--EVPN--> [Fabric]
        |
    [Analytics]
```

**Use case**: Collect EVPN routes for visibility and analytics

## Configuration Examples

### Basic EVPN Neighbor

**Configuration** (`/etc/exabgp/evpn-leaf.conf`):

```ini
process evpn-controller {
    run python3 /etc/exabgp/evpn-announce.py;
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
        processes [ evpn-controller ];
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
        processes [ evpn-controller ];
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

    # Enable route reflection
    capability {
        route-refresh;
    }

    api {
        processes [ evpn-controller ];
    }
}
```

## Multi-Tenancy

### EVPN Type 2: MAC/IP Advertisement

Advertise endpoint with VNI for tenant isolation:

The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

**API Program** (`/etc/exabgp/evpn-announce.py`):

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

def announce_mac_ip(mac, ip, vni, rd, rt):
    """
    Announce EVPN Type 2 route (MAC/IP Advertisement)

    mac: MAC address (e.g., "00:11:22:33:44:55")
    ip: IP address (e.g., "192.168.1.10")
    vni: VXLAN Network Identifier (e.g., 10000)
    rd: Route Distinguisher (e.g., "10.0.1.1:1")
    rt: Route Target (e.g., "65000:10000")
    """
    send(f"announce route-distinguisher {rd} "
         f"mac {mac} ip {ip} "
         f"label {vni} "
         f"route-target {rt}")

# Example: Announce VM endpoint
announce_mac_ip(
    mac="00:11:22:33:44:55",
    ip="192.168.1.10",
    vni=10000,
    rd="10.0.1.1:1",
    rt="65000:10000"
)

# Keep running
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### EVPN Type 3: Inclusive Multicast Route

Advertise VTEP for BUM (Broadcast, Unknown Unicast, Multicast) traffic:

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

def announce_imet(vtep_ip, vni, rd, rt):
    """
    Announce EVPN Type 3 route (Inclusive Multicast Ethernet Tag)

    vtep_ip: VTEP IP address (e.g., "10.0.1.1")
    vni: VXLAN Network Identifier
    rd: Route Distinguisher
    rt: Route Target
    """
    # EVPN Type 3 via text API
    send(f"announce route-distinguisher {rd} "
         f"multicast {vtep_ip} "
         f"label {vni} "
         f"route-target {rt}")

# Example: Announce VTEP for VNI 10000
announce_imet(
    vtep_ip="10.0.1.1",
    vni=10000,
    rd="10.0.1.1:1",
    rt="65000:10000"
)

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Multiple Tenants

Isolate tenants using different VNIs and Route Targets:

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

# Tenant configuration
TENANTS = {
    'tenant-a': {
        'vni': 10000,
        'rt': '65000:10000',
        'subnets': ['192.168.10.0/24']
    },
    'tenant-b': {
        'vni': 20000,
        'rt': '65000:20000',
        'subnets': ['192.168.20.0/24']
    },
    'tenant-c': {
        'vni': 30000,
        'rt': '65000:30000',
        'subnets': ['192.168.30.0/24']
    }
}

VTEP_IP = "10.0.1.1"
RD_BASE = "10.0.1.1"

def announce_tenant_vtep(tenant_id):
    """Announce VTEP for tenant's VNI"""
    config = TENANTS.get(tenant_id)
    if not config:
        return

    vni = config['vni']
    rt = config['rt']
    rd = f"{RD_BASE}:{vni}"

    send(f"announce route-distinguisher {rd} "
         f"multicast {VTEP_IP} "
         f"label {vni} "
         f"route-target {rt}")

# Announce all tenants
for tenant_id in TENANTS:
    announce_tenant_vtep(tenant_id)

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Integration Patterns

### Container Network Integration

Integrate with Docker/Kubernetes networking:

```python
#!/usr/bin/env python3
import sys
import json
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

VTEP_IP = "10.0.1.1"
VNI = 10000
RD = "10.0.1.1:1"
RT = "65000:10000"

def get_container_endpoints():
    """Get container network endpoints from Docker"""
    try:
        result = subprocess.run(
            ['docker', 'network', 'inspect', 'bridge'],
            capture_output=True, text=True
        )
        network_info = json.loads(result.stdout)

        containers = network_info[0].get('Containers', {})
        endpoints = []

        for container_id, info in containers.items():
            endpoints.append({
                'mac': info.get('MacAddress'),
                'ip': info.get('IPv4Address', '').split('/')[0]
            })

        return endpoints
    except:
        return []

def announce_endpoint(mac, ip):
    """Announce container endpoint via EVPN"""
    send(f"announce route-distinguisher {RD} "
         f"mac {mac} ip {ip} "
         f"label {VNI} "
         f"route-target {RT}")

# Announce all container endpoints
endpoints = get_container_endpoints()
for ep in endpoints:
    if ep['mac'] and ep['ip']:
        announce_endpoint(ep['mac'], ep['ip'])

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### OpenStack Integration

Integrate with OpenStack Neutron:

```python
#!/usr/bin/env python3
import sys
import time
from neutronclient.v2_0 import client as neutron_client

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

# OpenStack credentials
OS_AUTH_URL = "http://controller:5000/v3"
OS_USERNAME = "admin"
OS_PASSWORD = "secret"
OS_PROJECT_NAME = "admin"

VTEP_IP = "10.0.1.1"

def get_neutron_client():
    """Create Neutron client"""
    return neutron_client.Client(
        username=OS_USERNAME,
        password=OS_PASSWORD,
        project_name=OS_PROJECT_NAME,
        auth_url=OS_AUTH_URL
    )

def announce_neutron_ports():
    """Announce all Neutron ports via EVPN"""
    neutron = get_neutron_client()
    ports = neutron.list_ports()['ports']

    for port in ports:
        mac = port['mac_address']
        fixed_ips = port.get('fixed_ips', [])

        for ip_info in fixed_ips:
            ip = ip_info.get('ip_address')
            network_id = port['network_id']

            # Derive VNI from network ID (simplified)
            vni = int(network_id[:8], 16) % 16777215
            rd = f"{VTEP_IP}:{vni}"
            rt = f"65000:{vni}"

            send(f"announce route-distinguisher {rd} "
                 f"mac {mac} ip {ip} "
                 f"label {vni} "
                 f"route-target {rt}")

# Initial announcement
announce_neutron_ports()

# Periodic refresh
while True:
    time.sleep(300)  # Re-announce every 5 minutes
    announce_neutron_ports()
```

### VM Migration Handling

Handle VM migration by updating EVPN routes:

```python
#!/usr/bin/env python3
import sys
import json

def handle_vm_migration(mac, old_ip, new_ip, vni):
    """Handle VM migration between hosts"""
    rd = f"10.0.1.1:{vni}"
    rt = f"65000:{vni}"

    # Withdraw old endpoint
    if old_ip:
        print(f"withdraw route-distinguisher {rd} "
              f"mac {mac} ip {old_ip}", flush=True)

    # Announce new endpoint
    print(f"announce route-distinguisher {rd} "
          f"mac {mac} ip {new_ip} "
          f"label {vni} "
          f"route-target {rt}", flush=True)

# Listen for migration events (from orchestrator, message queue, etc.)
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break

    # ExaBGP's answers to the commands above arrive on the same input
    if line in ('done', 'error') or line.startswith('error:'):
        if line == 'error':
            sys.stderr.write("ExaBGP refused a command\n")
        continue

    try:
        event = json.loads(line)
        if event.get('type') == 'vm-migrate':
            handle_vm_migration(
                mac=event['mac'],
                old_ip=event.get('old_ip'),
                new_ip=event['new_ip'],
                vni=event['vni']
            )
    except:
        pass
```

## Troubleshooting

### Issue: EVPN Routes Not Received

**Problem**: Leaf switches don't receive EVPN routes from ExaBGP

**Debugging**:
```bash
# Check BGP session
exabgpcli show neighbor summary

# Check EVPN capability negotiation
exabgpcli show neighbor 10.0.0.1 capabilities

# Verify routes announced
exabgpcli show neighbor 10.0.0.1 advertised-routes
```

**Solution**:
- Ensure `family { l2vpn evpn; }` configured
- Verify peer supports EVPN
- Check route-target configuration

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

# Parse ExaBGP updates
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break

    try:
        data = json.loads(line)
        # Update metrics based on BGP updates
        # ... parsing logic ...
    except:
        pass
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
- [Address Families Overview](../Address-Families/Address-Families-Overview)

### Related Use Cases
- [Data Center Interconnect](Use-Cases-Data-Center-Interconnect) - DCI with EVPN
- [Multi-Tenant](Use-Cases-Multi-Tenant) - Multi-tenancy patterns
- [SDN Integration](SDN-Integration) - SDN controller integration

### Configuration
- [Configuration Syntax](../Configuration/Configuration-Syntax)
- [Neighbor Configuration](../Configuration/Neighbor-Configuration)

### API
- [API Overview](../API/API-Overview)
- [JSON API Reference](../API/JSON-API-Reference)
- [Writing API Programs](../API/Writing-API-Programs)

---

