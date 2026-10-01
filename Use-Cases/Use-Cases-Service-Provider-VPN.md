# Service Provider Layer 3 VPN Services

ExaBGP enables service provider L3VPN services using MPLS L3VPN for enterprise customers, Internet and VPN separation, and BGP/MPLS VPN architecture.

## Table of Contents

- [Overview](#overview)
- [MPLS L3VPN Architecture](#mpls-l3vpn-architecture)
- [Internet and VPN Separation](#internet-and-vpn-separation)
- [Multi-VRF Customer Services](#multi-vrf-customer-services)
- [Configuration Examples](#configuration-examples)
- [See Also](#see-also)

## Overview

### L3VPN Service Model

Service providers offer L3VPN services for:

- **Enterprise connectivity**: Connect branch offices, headquarters, data centers
- **Internet access**: Separate internet and VPN traffic
- **Managed services**: Hosting, cloud connectivity, managed WAN
- **Multi-tenancy**: Isolate customer networks
- **Any-to-any connectivity**: Full mesh within VPN
- **Hub-and-spoke**: Centralized internet/DC access

### ExaBGP Role

ExaBGP enables L3VPN services by:

1. **VPN route advertisement**: Advertise customer prefixes with RD/RT
2. **Route target control**: Import/export routes per customer
3. **Service provisioning**: Dynamic VPN setup via API
4. **Internet gateway**: Provide internet access per VPN

**Important**: ExaBGP exchanges VPN routes but does NOT create VRFs or program MPLS labels in any data plane: each route carries the label the program writes in it. Your PE router must configure the MPLS data plane and VRF forwarding.

## MPLS L3VPN Architecture

### Basic L3VPN Service

Provide L3VPN for enterprise customer. An `ipv4 mpls-vpn` route needs a route distinguisher and a label, and carries its Route Targets as extended communities. The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers), or skip the answers in the loop which reads their input. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Enterprise L3VPN configuration
CUSTOMER_VPN = {
    'customer': 'Enterprise-A',
    'vrf': 'CUSTOMER-A',
    'rd': '10.1.1.1:100',
    'rt_export': '65000:100',
    'rt_import': '65000:100',
    'sites': {
        'hq': '192.168.1.0/24',
        'branch-1': '192.168.2.0/24',
        'branch-2': '192.168.3.0/24',
        'datacenter': '192.168.100.0/24'
    }
}

PE_ADDRESS = "10.1.1.1"
SITE = 'hq'  # This PE serves HQ site

# Announce site prefix
if SITE in CUSTOMER_VPN['sites']:
    prefix = CUSTOMER_VPN['sites'][SITE]

    send(f"announce route {prefix} "
         f"next-hop {PE_ADDRESS} "
         f"route-distinguisher {CUSTOMER_VPN['rd']} "
         f"label {label_of(CUSTOMER_VPN['rd'])} "
         f"extended-community [target:{CUSTOMER_VPN['rt_export']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Multi-Site L3VPN

Connect multiple customer sites via L3VPN:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Multi-site enterprise VPN
ENTERPRISE_VPN = {
    'customer-id': 'ACME-Corp',
    'rd': '10.1.1.1:200',
    'rt': '65000:200',
    'sites': [
        {'pe': '10.1.1.1', 'location': 'New York HQ', 'prefix': '10.100.1.0/24'},
        {'pe': '10.2.2.2', 'location': 'London', 'prefix': '10.100.2.0/24'},
        {'pe': '10.3.3.3', 'location': 'Singapore', 'prefix': '10.100.3.0/24'},
        {'pe': '10.4.4.4', 'location': 'Data Center', 'prefix': '10.100.100.0/24'}
    ]
}

PE_ADDRESS = "10.1.1.1"

# Find sites at this PE
local_sites = [s for s in ENTERPRISE_VPN['sites'] if s['pe'] == PE_ADDRESS]

# Announce local site prefixes
for site in local_sites:
    send(f"announce route {site['prefix']} "
         f"next-hop {PE_ADDRESS} "
         f"route-distinguisher {ENTERPRISE_VPN['rd']} "
         f"label {label_of(ENTERPRISE_VPN['rd'])} "
         f"extended-community [target:{ENTERPRISE_VPN['rt']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Hub-and-Spoke VPN

Central hub site with spoke branches:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Hub-and-spoke VPN
HUB_SPOKE_VPN = {
    'hub': {
        'rd': '10.1.1.1:300',
        'rt_export': '65000:300',
        'rt_import': '65000:301',  # Import from spokes
        'prefix': '10.200.0.0/16'  # Hub prefix
    },
    'spokes': {
        'rd': '10.1.1.1:301',
        'rt_export': '65000:301',  # Export to hub
        'rt_import': '65000:300',  # Import from hub only
        'prefixes': [
            '10.201.1.0/24',  # Branch 1
            '10.201.2.0/24',  # Branch 2
            '10.201.3.0/24'   # Branch 3
        ]
    }
}

PE_ADDRESS = "10.1.1.1"
ROLE = 'hub'  # or 'spoke'

if ROLE == 'hub':
    # Announce hub prefix
    send(f"announce route {HUB_SPOKE_VPN['hub']['prefix']} "
         f"next-hop {PE_ADDRESS} "
         f"route-distinguisher {HUB_SPOKE_VPN['hub']['rd']} "
         f"label {label_of(HUB_SPOKE_VPN['hub']['rd'])} "
         f"extended-community [target:{HUB_SPOKE_VPN['hub']['rt_export']}]")
else:
    # Announce spoke prefixes
    for prefix in HUB_SPOKE_VPN['spokes']['prefixes']:
        send(f"announce route {prefix} "
             f"next-hop {PE_ADDRESS} "
             f"route-distinguisher {HUB_SPOKE_VPN['spokes']['rd']} "
             f"label {label_of(HUB_SPOKE_VPN['spokes']['rd'])} "
             f"extended-community [target:{HUB_SPOKE_VPN['spokes']['rt_export']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Internet and VPN Separation

### Separate Internet and VPN Routes

Provide both internet and VPN access per customer:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Customer with both VPN and internet
CUSTOMER = {
    'vpn': {
        'rd': '10.1.1.1:100',
        'rt_export': '65000:100',
        'rt_import': '65000:100',
        'prefixes': ['192.168.1.0/24', '192.168.2.0/24']
    },
    'internet': {
        'rd': '10.1.1.1:999',
        'rt_export': '65000:999',  # Internet VRF
        'rt_import': '65000:999',
        'default_route': '0.0.0.0/0',
        'gateway': '10.1.1.254'
    }
}

PE_ADDRESS = "10.1.1.1"

# Announce VPN routes
for prefix in CUSTOMER['vpn']['prefixes']:
    send(f"announce route {prefix} "
         f"next-hop {PE_ADDRESS} "
         f"route-distinguisher {CUSTOMER['vpn']['rd']} "
         f"label {label_of(CUSTOMER['vpn']['rd'])} "
         f"extended-community [target:{CUSTOMER['vpn']['rt_export']}]")

# Announce default route for internet VRF
send(f"announce route {CUSTOMER['internet']['default_route']} "
     f"next-hop {CUSTOMER['internet']['gateway']} "
     f"route-distinguisher {CUSTOMER['internet']['rd']} "
     f"label {label_of(CUSTOMER['internet']['rd'])} "
     f"extended-community [target:{CUSTOMER['internet']['rt_export']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Per-Customer Internet Gateways

Different internet breakout per customer:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Multiple customers with dedicated internet gateways
CUSTOMERS = {
    'customer-a': {
        'vpn-rd': '10.1.1.1:100',
        'vpn-rt': '65000:100',
        'internet-gateway': '10.1.10.1',
        'internet-rd': '10.1.1.1:1000',
        'internet-rt': '65000:1000'
    },
    'customer-b': {
        'vpn-rd': '10.1.1.1:200',
        'vpn-rt': '65000:200',
        'internet-gateway': '10.1.20.1',
        'internet-rd': '10.1.1.1:2000',
        'internet-rt': '65000:2000'
    }
}

# Announce default routes with customer-specific gateways
for customer_id, config in CUSTOMERS.items():
    send(f"announce route 0.0.0.0/0 "
         f"next-hop {config['internet-gateway']} "
         f"route-distinguisher {config['internet-rd']} "
         f"label {label_of(config['internet-rd'])} "
         f"extended-community [target:{config['internet-rt']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Multi-VRF Customer Services

### Multiple VRFs per Customer

Provide network segmentation within customer network:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# Customer with multiple VRFs
CUSTOMER_VRFS = {
    'ACME-Corp': {
        'corporate': {
            'rd': '10.1.1.1:100',
            'rt': '65000:100',
            'prefixes': ['10.100.0.0/16']
        },
        'guest': {
            'rd': '10.1.1.1:101',
            'rt': '65000:101',
            'prefixes': ['10.200.0.0/16']
        },
        'iot': {
            'rd': '10.1.1.1:102',
            'rt': '65000:102',
            'prefixes': ['198.51.100.0/24']
        },
        'dmz': {
            'rd': '10.1.1.1:103',
            'rt': '65000:103',
            'prefixes': ['203.0.113.0/24']
        }
    }
}

PE_ADDRESS = "10.1.1.1"

# Announce all VRFs
for customer, vrfs in CUSTOMER_VRFS.items():
    for vrf_name, config in vrfs.items():
        for prefix in config['prefixes']:
            send(f"announce route {prefix} "
                 f"next-hop {PE_ADDRESS} "
                 f"route-distinguisher {config['rd']} "
                 f"label {label_of(config['rd'])} "
                 f"extended-community [target:{config['rt']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Cross-VRF Route Leaking

Allow controlled communication between VRFs:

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

def label_of(rd):
    """The MPLS label of a VRF: here, the number of its route distinguisher"""
    return int(rd.split(':')[1])

# VRFs with selective route import/export
VRFS_WITH_LEAKING = {
    'corporate': {
        'rd': '10.1.1.1:100',
        'rt_export': ['65000:100'],
        'rt_import': ['65000:100', '65000:999'],  # Import shared services
        'prefixes': ['10.100.0.0/16']
    },
    'guest': {
        'rd': '10.1.1.1:101',
        'rt_export': ['65000:101'],
        'rt_import': ['65000:101', '65000:999'],  # Import shared services
        'prefixes': ['10.200.0.0/16']
    },
    'shared-services': {
        'rd': '10.1.1.1:999',
        'rt_export': ['65000:999'],  # All VRFs import this
        'rt_import': ['65000:100', '65000:101'],  # Can reach all VRFs
        'prefixes': ['10.255.0.0/16']  # DNS, NTP, etc.
    }
}

PE_ADDRESS = "10.1.1.1"

# Announce routes with appropriate RTs
for vrf_name, config in VRFS_WITH_LEAKING.items():
    for prefix in config['prefixes']:
        # Export with all configured RTs
        rt_list = ' '.join(f"target:{rt}" for rt in config['rt_export'])
        send(f"announce route {prefix} "
             f"next-hop {PE_ADDRESS} "
             f"route-distinguisher {config['rd']} "
             f"label {label_of(config['rd'])} "
             f"extended-community [{rt_list}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Configuration Examples

### Provider Edge (PE) Router

**Configuration** (`/etc/exabgp/l3vpn-pe.conf`):

```ini
process vpn-controller {
    run python3 /etc/exabgp/l3vpn-announce.py;
    encoder json;
}

# Connection to route reflector
neighbor 10.0.0.1 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 mpls-vpn;
        ipv6 mpls-vpn;
    }

    api {
        processes [ vpn-controller ];
    }
}
```

### Dynamic VPN Provisioning

**API Program** (`/etc/exabgp/l3vpn-announce.py`):

ExaBGP's standard input only carries ExaBGP's own messages and answers, so the provisioning requests reach the program another way: here the provisioning system writes the VPNs which should exist to a file, `/etc/exabgp/vpns.json`, and the program reads it every ten seconds, announcing the routes of a new VPN or prefix and withdrawing those which disappeared:

```python
#!/usr/bin/env python3
import sys
import json
import time

VPN_FILE = '/etc/exabgp/vpns.json'  # written by the provisioning system

PE_ADDRESS = "10.1.1.1"
RD_BASE = "10.1.1.1"
RT_BASE = 65000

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

def load_vpns():
    """{"customer-a": {"vpn_id": 1000, "prefixes": ["192.168.10.0/24"]}, ...}, or None"""
    try:
        with open(VPN_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None  # keep the current VPNs until the file can be read

def vpn_route(vpn_id, prefix):
    """The VPN route of one prefix, without announce or withdraw"""
    return (f"route {prefix} "
            f"next-hop {PE_ADDRESS} "
            f"route-distinguisher {RD_BASE}:{vpn_id} "
            f"label {vpn_id} "
            f"extended-community [target:{RT_BASE}:{vpn_id}]")

# Routes currently announced
announced = set()

while True:
    vpns = load_vpns()
    if vpns is not None:
        wanted = {
            vpn_route(config['vpn_id'], prefix)
            for config in vpns.values()
            for prefix in config.get('prefixes', [])
        }
        for route in sorted(wanted - announced):
            if send(f"announce {route}"):
                announced.add(route)
            else:
                sys.stderr.write(f"ExaBGP refused: announce {route}\n")
        for route in sorted(announced - wanted):
            if send(f"withdraw {route}"):
                announced.discard(route)
    time.sleep(10)
```

## See Also

### Address Families
- [L3VPN Overview](L3VPN-Overview)
- [IPv4 Unicast](IPv4-Unicast)
- [IPv6 Unicast](IPv6-Unicast)

### Related Use Cases
- [Enterprise WAN](Use-Cases-Enterprise-WAN)
- [Multi-Tenant](Use-Cases-Multi-Tenant)
- [Service Provider L2VPN](Use-Cases-Service-Provider-L2VPN)

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### Features
- [Communities](Communities)
- [Route Refresh](Route-Refresh)

---

