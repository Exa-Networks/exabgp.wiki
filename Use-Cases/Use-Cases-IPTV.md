# IPTV and Multicast Distribution

ExaBGP enables efficient IPTV and video distribution using multicast BGP, Multicast VPN, and optimized content delivery.

## Table of Contents

- [Overview](#overview)
- [Multicast BGP](#multicast-bgp)
- [Multicast VPN for IPTV](#multicast-vpn-for-iptv)
- [QoS Considerations](#qos-considerations)
- [Configuration Examples](#configuration-examples)
- [See Also](#see-also)

## Overview

### IPTV Requirements

IPTV and video distribution systems need:

- **Efficient multicast**: One stream to many receivers
- **Quality of Service**: Prioritize video traffic
- **Channel management**: Dynamic channel lineup changes
- **Multi-tenancy**: Separate content per customer/subscriber
- **Source redundancy**: Failover between video sources
- **Geographic distribution**: Regional content delivery

### ExaBGP Role

ExaBGP enables IPTV distribution by:

1. **Multicast source advertisement**: Announce video sources via multicast BGP
2. **Multicast VPN**: Isolate IPTV traffic per customer/tenant
3. **Source failover**: Automatically switch between video sources
4. **Channel control**: Dynamically add/remove channels

**Important**: ExaBGP announces multicast routes but does NOT handle IGMP/PIM or actual multicast forwarding. Your router or multicast daemon handles packet replication.

## Multicast BGP

### Basic Multicast Announcement

Multicast BGP (the `ipv4 multicast` family) does not carry multicast groups or (S,G) state. It carries the unicast prefixes of the sources, which routers use for the reverse path forwarding (RPF) check of PIM, so that the multicast tree towards a source can follow other paths than unicast traffic. The groups, and which receivers join them, remain the business of IGMP and PIM. The neighbours need `ipv4 multicast` in their `family` block, as in the [IPTV Headend](#iptv-headend) configuration.

Advertise multicast source. The programs on this page read ExaBGP's answer (`done` or `error`) after each command they write, with the `send()` function from [Reading the answers](Writing-API-Programs#reading-the-answers), or skip the answers in the loop which reads their input. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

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

# Video source configuration
VIDEO_SOURCES = {
    'hd-sports': {
        'group': '239.1.1.10',
        'source': '10.1.1.100',
        'rate': '8000'  # kbps
    },
    'hd-news': {
        'group': '239.1.1.11',
        'source': '10.1.1.101',
        'rate': '8000'
    },
    'sd-general': {
        'group': '239.1.1.20',
        'source': '10.1.1.102',
        'rate': '3000'
    }
}

NEXT_HOP = "10.1.1.1"

# Announce multicast sources
for channel, config in VIDEO_SOURCES.items():
    # Announce the source's address in the IPv4 multicast family (SAFI 2)
    send(f"announce ipv4 multicast {config['source']}/32 "
         f"next-hop {NEXT_HOP} "
         f"origin igp")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Source Redundancy

Failover between primary and backup video sources. Both encoders send the channel from the same address, `10.1.1.200`, and each also has an address of its own on which it can be checked. The program announces `10.1.1.200/32` in the `ipv4 multicast` family with the next hop of the encoder in service, so that the routers' RPF check, and the multicast tree, lead to it:

```python
#!/usr/bin/env python3
import sys
import time
import socket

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

# Channel configuration
CHANNEL = {
    'group': '239.1.1.10',
    'source': '10.1.1.200',          # address both encoders send from
    'primary_encoder': '10.1.1.100',  # address of each encoder, to check it
    'backup_encoder': '10.1.1.101'
}

NEXT_HOP_PRIMARY = "10.1.1.1"
NEXT_HOP_BACKUP = "10.1.1.2"

def check_video_source(encoder_ip, port=8080):
    """Check if the encoder answers on its management port"""
    try:
        with socket.create_connection((encoder_ip, port), timeout=2):
            return True
    except OSError:
        return False

# Monitor sources and switch
current_source = None
SOURCE = f"{CHANNEL['source']}/32"

while True:
    primary_ok = check_video_source(CHANNEL['primary_encoder'])
    backup_ok = check_video_source(CHANNEL['backup_encoder'])

    if primary_ok and current_source != 'primary':
        # Switch to primary
        if current_source:
            send(f"withdraw ipv4 multicast {SOURCE} next-hop {NEXT_HOP_BACKUP}")
        send(f"announce ipv4 multicast {SOURCE} next-hop {NEXT_HOP_PRIMARY}")
        current_source = 'primary'

    elif not primary_ok and backup_ok and current_source != 'backup':
        # Switch to backup
        if current_source:
            send(f"withdraw ipv4 multicast {SOURCE} next-hop {NEXT_HOP_PRIMARY}")
        send(f"announce ipv4 multicast {SOURCE} next-hop {NEXT_HOP_BACKUP}")
        current_source = 'backup'

    time.sleep(5)
```

## Multicast VPN for IPTV

### Per-Customer IPTV

Isolate IPTV streams per customer using Multicast VPN. The program announces a Source Active A-D route (RFC 6514) for each channel in the customer's VPN, in the `ipv4 mcast-vpn` family:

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

# Customer IPTV configurations
CUSTOMERS = {
    'customer-a': {
        'vrf': 'CUST-A-IPTV',
        'rd': '10.1.1.1:100',
        'rt': '65000:100',
        'channels': {
            'sports': '239.100.1.1',
            'news': '239.100.1.2',
            'movies': '239.100.1.3'
        }
    },
    'customer-b': {
        'vrf': 'CUST-B-IPTV',
        'rd': '10.1.1.1:200',
        'rt': '65000:200',
        'channels': {
            'sports': '239.200.1.1',
            'news': '239.200.1.2',
            'entertainment': '239.200.1.4'
        }
    }
}

NEXT_HOP = "10.1.1.1"
SOURCE = "10.1.1.100"  # the headend sending the channels

# Announce per-customer channels
for customer, config in CUSTOMERS.items():
    rd = config['rd']
    rt = config['rt']

    for channel_name, group in config['channels'].items():
        # Announce the (source, group) of the channel in the customer VPN
        send(f"announce ipv4 mcast-vpn source-ad "
             f"source {SOURCE} group {group} "
             f"rd {rd} "
             f"next-hop {NEXT_HOP} "
             f"extended-community [target:{rt}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Regional Content Delivery

Deliver different content per region, with the same Source Active A-D routes:

```python
#!/usr/bin/env python3
import sys

# Regional channel lineup
SOURCE = "10.1.1.100"  # the headend sending the channels

REGIONS = {
    'us-east': {
        'rd': '10.1.0.1:1',
        'rt': '65000:1',
        'channels': ['239.1.1.1', '239.1.1.2', '239.1.1.3']
    },
    'us-west': {
        'rd': '10.2.0.1:1',
        'rt': '65000:2',
        'channels': ['239.2.1.1', '239.2.1.2', '239.2.1.3']
    },
    'eu': {
        'rd': '10.3.0.1:1',
        'rt': '65000:3',
        'channels': ['239.3.1.1', '239.3.1.2', '239.3.1.3']
    }
}

# Determine region
import socket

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
hostname = socket.gethostname()
region = None
for r in REGIONS:
    if r in hostname:
        region = r
        break

if region:
    config = REGIONS[region]
    for group in config['channels']:
        send(f"announce ipv4 mcast-vpn source-ad "
             f"source {SOURCE} group {group} "
             f"rd {config['rd']} "
             f"next-hop self "
             f"extended-community [target:{config['rt']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## QoS Considerations

### Mark IPTV Traffic

Use communities on the announcements of the sources, so that the routers can apply a QoS policy to the traffic of each source:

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

# QoS classes
QOS_CLASSES = {
    '4K-premium': {
        'community': '65000:10',  # Highest priority
        'dscp': 46  # EF
    },
    'HD': {
        'community': '65000:20',
        'dscp': 34  # AF41
    },
    'SD': {
        'community': '65000:30',
        'dscp': 26  # AF31
    }
}

# Channels with QoS
CHANNELS = {
    '4k-sports': {
        'group': '239.1.1.1',
        'source': '10.1.1.100',
        'qos': '4K-premium'
    },
    'hd-news': {
        'group': '239.1.1.2',
        'source': '10.1.1.101',
        'qos': 'HD'
    },
    'sd-general': {
        'group': '239.1.1.3',
        'source': '10.1.1.102',
        'qos': 'SD'
    }
}

NEXT_HOP = "10.1.1.1"

# Announce with QoS communities
for channel, config in CHANNELS.items():
    qos_class = QOS_CLASSES.get(config['qos'])
    if qos_class:
        send(f"announce ipv4 multicast {config['source']}/32 "
             f"next-hop {NEXT_HOP} "
             f"community [{qos_class['community']}]")

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

### Bandwidth Management

Announce available bandwidth for admission control:

```python
#!/usr/bin/env python3
import sys
import psutil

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

# Video source capacity
MAX_BANDWIDTH_MBPS = 1000
CHANNEL_BANDWIDTH_MBPS = 8  # HD channel

def get_available_bandwidth():
    """Calculate available IPTV bandwidth"""
    net_io = psutil.net_io_counters()
    # Simplified: check interface utilization
    # In production, query actual multicast stream count
    return MAX_BANDWIDTH_MBPS

def announce_capacity():
    """Announce available capacity to admission control"""
    available = get_available_bandwidth()
    max_channels = int(available / CHANNEL_BANDWIDTH_MBPS)

    # Use extended community for capacity
    # This is a simplified example
    send(f"announce route 10.1.1.1/32 "
         f"next-hop self "
         f"community [65000:100]")

announce_capacity()

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break
```

## Configuration Examples

### IPTV Headend

**Configuration** (`/etc/exabgp/iptv-headend.conf`):

```ini
process iptv-channels {
    run python3 /etc/exabgp/iptv-announce.py;
    encoder json;
}

neighbor 10.0.0.1 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 multicast;
    }

    api {
        processes [ iptv-channels ];
    }
}

neighbor 10.0.0.2 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 multicast;
    }

    api {
        processes [ iptv-channels ];
    }
}
```

### Multicast VPN Provider Edge

**Configuration** (`/etc/exabgp/mvpn-pe.conf`):

```ini
process mvpn-controller {
    run python3 /etc/exabgp/mvpn-announce.py;
    encoder text;
}

neighbor 10.0.0.1 {
    router-id 10.1.1.1;
    local-address 10.1.1.1;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 mpls-vpn;
        ipv4 mcast-vpn;
    }

    api {
        processes [ mvpn-controller ];
    }
}
```

### Dynamic Channel Provisioning

**API Program** (`/etc/exabgp/iptv-announce.py`):

ExaBGP's standard input only carries ExaBGP's own messages and answers, so the channel lineup reaches the program another way. Here the EPG system writes it to a file, `/etc/exabgp/channels.json`, which the program reads every minute, announcing the source of each new channel in the `ipv4 multicast` family and withdrawing a source no channel uses any more:

```python
#!/usr/bin/env python3
import sys
import json
import time

LINEUP = '/etc/exabgp/channels.json'  # written by the EPG system
NEXT_HOP = '10.1.1.1'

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

def load_channel_lineup():
    """{"hd-1": {"group": "239.1.1.1", "source": "10.1.1.100"}, ...}, or None"""
    try:
        with open(LINEUP) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None  # keep the current lineup until the file can be read

# Sources currently announced
announced = set()

while True:
    channels = load_channel_lineup()
    if channels is not None:
        sources = {config['source'] for config in channels.values()}
        for source in sorted(sources - announced):
            if send(f"announce ipv4 multicast {source}/32 next-hop {NEXT_HOP}"):
                announced.add(source)
            else:
                sys.stderr.write(f"ExaBGP refused to announce {source}\n")
        for source in sorted(announced - sources):
            if send(f"withdraw ipv4 multicast {source}/32 next-hop {NEXT_HOP}"):
                announced.discard(source)

    # Periodic refresh
    time.sleep(60)
```

## See Also

### Address Families
- [IPv4 Multicast](IPv4-Multicast)
- [IPv6 Multicast](IPv6-Multicast)
- [L3VPN Overview](L3VPN-Overview)

### Related Use Cases
- [Content Delivery](Use-Cases-Content-Delivery)
- [Service Provider VPN](Use-Cases-Service-Provider-VPN)
- [Multi-Tenant](Use-Cases-Multi-Tenant)

### Configuration
- [Configuration Syntax](Configuration-Syntax)
- [Neighbor Configuration](Neighbor-Configuration)

### Features
- [Communities](Communities)

---

