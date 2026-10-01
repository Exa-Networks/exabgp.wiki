# Service Provider Layer 2 VPN Services

ExaBGP enables service provider L2VPN services using VPLS for enterprise customers, E-LINE/E-LAN services, and circuit provisioning.

## Table of Contents

- [Overview](#overview)
- [VPLS for Enterprise Services](#vpls-for-enterprise-services)
- [E-LINE and E-LAN Services](#e-line-and-e-lan-services)
- [Circuit Provisioning](#circuit-provisioning)
- [Configuration Examples](#configuration-examples)
- [See Also](#see-also)

## Overview

### L2VPN Service Types

Service providers offer various L2VPN services:

- **VPLS**: Virtual Private LAN Service (multipoint-to-multipoint)
- **E-LINE**: Point-to-point Ethernet service
- **E-LAN**: Multipoint Ethernet LAN service
- **E-TREE**: Rooted multipoint service

### ExaBGP Role

ExaBGP enables L2VPN service provisioning by:

1. **VPLS endpoint advertisement**: Announce PE router participation in VPLS
2. **Circuit provisioning**: Dynamic circuit setup via API
3. **Multi-customer support**: Isolate services using Route Targets
4. **Service automation**: Integrate with OSS/BSS systems

**Important**: ExaBGP announces VPLS routes but does NOT create pseudowires or MPLS tunnels. Your network OS must configure the data plane.

## VPLS for Enterprise Services

### Basic VPLS Service

Provide multipoint L2 connectivity for enterprise customer. A VPLS route (RFC 4761) carries the VE ID of the PE inside the VPLS (`endpoint`), the block of labels it offers to the other PEs (`base`, `offset`, `size`), its address as `next-hop`, and the Route Target of the VPLS. The neighbours need `l2vpn vpls` in their `family` block. The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers), or skip the answers in the loop which reads their input. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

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

# Enterprise customer VPLS
CUSTOMER_VPLS = {
    'customer-id': 'ACME-Corp',
    'vpls-id': 1000,
    'rd': '10.1.1.1:1000',
    'rt_export': '65000:1000',
    'rt_import': '65000:1000',
    'pe-endpoints': [
        {'pe': '10.1.1.1', 'site': 'New York HQ'},
        {'pe': '10.2.2.2', 'site': 'London Office'},
        {'pe': '10.3.3.3', 'site': 'Tokyo Office'}
    ]
}

# Announce VPLS endpoint
PE_ADDRESS = "10.1.1.1"  # This PE
VE_ID = 1  # This PE's VE ID: its place in pe-endpoints, from 1

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

send("announce " + vpls_route(CUSTOMER_VPLS['rd'], CUSTOMER_VPLS['rt_export'],
                              CUSTOMER_VPLS['vpls-id'], VE_ID))

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Multi-Site VPLS

Connect multiple customer sites via VPLS:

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

# Multi-site customer VPLS
CUSTOMERS = {
    'enterprise-a': {
        'vpls-id': 1001,
        'rd': '10.1.1.1:1001',
        'rt': '65000:1001',
        'sites': ['site-1', 'site-2', 'site-3', 'site-4']
    },
    'enterprise-b': {
        'vpls-id': 1002,
        'rd': '10.1.1.1:1002',
        'rt': '65000:1002',
        'sites': ['site-a', 'site-b']
    }
}

PE_ADDRESS = "10.1.1.1"
VE_ID = 1  # This PE's VE ID in each VPLS

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

# Announce VPLS for all customers at this PE
for customer, config in CUSTOMERS.items():
    send("announce " + vpls_route(config['rd'], config['rt'], config['vpls-id'], VE_ID))

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Hierarchical VPLS

Hub-and-spoke VPLS topology:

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

# Hierarchical VPLS (hub-and-spoke)
HVPLS = {
    'core': {
        'vpls-id': 2000,
        'rd': '10.1.1.1:2000',
        'rt': '65000:2000',
        'role': 'hub'
    },
    'edge-sites': [
        {
            'vpls-id': 2001,
            'rd': '10.1.1.1:2001',
            'rt': '65000:2001',
            'role': 'spoke',
            'parent-vpls': 2000
        },
        {
            'vpls-id': 2002,
            'rd': '10.1.1.1:2002',
            'rt': '65000:2002',
            'role': 'spoke',
            'parent-vpls': 2000
        }
    ]
}

PE_ADDRESS = "10.1.1.1"
ROLE = 'hub'  # or 'spoke'
VE_ID = 1  # This PE's VE ID in each VPLS

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

if ROLE == 'hub':
    # Announce core VPLS
    config = HVPLS['core']
    send("announce " + vpls_route(config['rd'], config['rt'], config['vpls-id'], VE_ID))
else:
    # Announce spoke VPLS
    for spoke in HVPLS['edge-sites']:
        send("announce " + vpls_route(spoke['rd'], spoke['rt'], spoke['vpls-id'], VE_ID))

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## E-LINE and E-LAN Services

### E-LINE Service

Point-to-point Ethernet private line:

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

# E-LINE service (point-to-point)
ELINE_SERVICES = {
    'eline-001': {
        'customer': 'ACME-Corp',
        'circuit-id': 'NYC-LON-001',
        'vpls-id': 3001,
        'rd': '10.1.1.1:3001',
        'rt': '65000:3001',
        'endpoints': ['10.1.1.1', '10.2.2.2'],  # NYC, London PEs
        'bandwidth': '1G'
    },
    'eline-002': {
        'customer': 'TechCo',
        'circuit-id': 'LAX-SFO-002',
        'vpls-id': 3002,
        'rd': '10.1.1.1:3002',
        'rt': '65000:3002',
        'endpoints': ['10.3.3.3', '10.4.4.4'],
        'bandwidth': '10G'
    }
}

PE_ADDRESS = "10.1.1.1"

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

# Announce E-LINE services at this PE
for service_id, config in ELINE_SERVICES.items():
    if PE_ADDRESS in config['endpoints']:
        # VE ID: this PE's place in the endpoints, from 1
        ve_id = config['endpoints'].index(PE_ADDRESS) + 1
        send("announce " + vpls_route(config['rd'], config['rt'], config['vpls-id'], ve_id))

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### E-LAN Service

Multipoint Ethernet LAN service:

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

# E-LAN service (multipoint)
ELAN_SERVICES = {
    'elan-retail-001': {
        'customer': 'RetailChain',
        'vpls-id': 4001,
        'rd': '10.1.1.1:4001',
        'rt': '65000:4001',
        'sites': [
            {'pe': '10.1.1.1', 'location': 'Store-1'},
            {'pe': '10.2.2.2', 'location': 'Store-2'},
            {'pe': '10.3.3.3', 'location': 'Store-3'},
            {'pe': '10.4.4.4', 'location': 'DC-Primary'}
        ]
    }
}

PE_ADDRESS = "10.1.1.1"

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

# Announce E-LAN services
for service_id, config in ELAN_SERVICES.items():
    # Check if this PE participates, VE ID: its place in the sites, from 1
    pes = [site['pe'] for site in config['sites']]

    if PE_ADDRESS in pes:
        ve_id = pes.index(PE_ADDRESS) + 1
        send("announce " + vpls_route(config['rd'], config['rt'], config['vpls-id'], ve_id))

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Circuit Provisioning

### Dynamic Service Provisioning

Provision services on demand. ExaBGP's standard input only carries ExaBGP's own messages and answers, so the requests reach the program another way: here the provisioning system writes the services which should exist to a file, `/etc/exabgp/vpls-services.json`, and the program reads it every ten seconds, announcing the VPLS route of a new service in which this PE takes part and withdrawing the route of a service which disappeared:

```python
#!/usr/bin/env python3
import sys
import json
import time

SERVICE_FILE = '/etc/exabgp/vpls-services.json'  # written by the provisioning system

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

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

def load_services():
    """{"5000": {"customer": "ACME-Corp", "endpoints": ["10.1.1.1", ...]}, ...}, or None"""
    try:
        with open(SERVICE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None  # keep the current services until the file can be read

# Routes currently announced
announced = set()

while True:
    services = load_services()
    if services is not None:
        wanted = set()
        for vpls_id, service in services.items():
            endpoints = service.get('endpoints', [])
            if PE_ADDRESS in endpoints:
                vpls_id = int(vpls_id)
                wanted.add(vpls_route(f"{RD_BASE}:{vpls_id}", f"{RT_BASE}:{vpls_id}",
                                      vpls_id, endpoints.index(PE_ADDRESS) + 1))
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

### Integration with OSS/BSS

Integrate with service provider OSS/BSS systems:

```python
#!/usr/bin/env python3
import sys
import json
import time
import requests

# OSS/BSS API configuration
OSS_API_URL = "https://oss.example.com/api/v1"
API_KEY = "secret-key"

PE_ADDRESS = "10.1.1.1"
VE_ID = 1  # This PE's VE ID in each VPLS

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

def vpls_route(rd, rt, vpls_id, ve_id):
    """A VPLS route (RFC 4761): this PE's VE ID and a block of 8 labels"""
    return (f"vpls rd {rd} endpoint {ve_id} "
            f"base {vpls_id * 8} offset 1 size 8 "
            f"next-hop {PE_ADDRESS} "
            f"extended-community [target:{rt}]")

def fetch_service_orders():
    """Fetch pending service orders from OSS"""
    try:
        response = requests.get(
            f"{OSS_API_URL}/service-orders",
            headers={'Authorization': f"Bearer {API_KEY}"},
            params={'pe': PE_ADDRESS, 'status': 'pending'}
        )
        return response.json().get('orders', [])
    except:
        return []

def update_service_status(order_id, status):
    """Update service status in OSS"""
    try:
        requests.put(
            f"{OSS_API_URL}/service-orders/{order_id}",
            headers={'Authorization': f"Bearer {API_KEY}"},
            json={'status': status}
        )
    except:
        pass

def provision_from_oss():
    """Provision services from OSS orders"""
    orders = fetch_service_orders()

    for order in orders:
        try:
            # Provision service
            rd = f"{PE_ADDRESS}:{order['vpls_id']}"
            rt = f"65000:{order['vpls_id']}"

            accepted = send("announce " + vpls_route(rd, rt, order['vpls_id'], VE_ID))

            # Update OSS
            update_service_status(order['id'], 'active' if accepted else 'failed')

        except Exception as e:
            update_service_status(order['id'], 'failed')

# Initial provisioning
provision_from_oss()

# Periodic sync
while True:
    time.sleep(300)  # Check every 5 minutes
    provision_from_oss()
```

## Configuration Examples

### VPLS PE Router

**Configuration** (`/etc/exabgp/vpls-pe.conf`):

```ini
process vpls-controller {
    run python3 /etc/exabgp/vpls-announce.py;
    encoder json;
}

# Connection to route reflector
neighbor 10.0.0.1 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        l2vpn vpls;
    }

    api {
        processes [ vpls-controller ];
    }
}
```

### E-LINE Service Configuration

**Configuration** (`/etc/exabgp/eline-service.conf`):

```ini
process eline-provisioning {
    run python3 /etc/exabgp/eline-provision.py;
    encoder json;
}

neighbor 10.0.0.1 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        l2vpn vpls;
    }

    api {
        processes [ eline-provisioning ];
        receive {
            parsed;
        }
    }
}
```

## See Also

### Address Families
- [VPLS Overview](VPLS-Overview)
- [EVPN Overview](EVPN-Overview)
- [L3VPN Overview](L3VPN-Overview)

### Related Use Cases
- [Service Provider VPN](Use-Cases-Service-Provider-VPN)
- [Data Center Interconnect](Use-Cases-Data-Center-Interconnect)
- [Multi-Tenant](Use-Cases-Multi-Tenant)

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### Features
- [Communities](Communities)

---

