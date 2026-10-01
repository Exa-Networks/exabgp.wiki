# FastNetMon Integration

FastNetMon is a high-performance DDoS detection system that can integrate with ExaBGP to automatically deploy FlowSpec rules for attack mitigation. This guide covers how to set up and use FastNetMon with ExaBGP.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Installation](#installation)
- [FastNetMon Configuration](#fastnetmon-configuration)
- [ExaBGP Configuration](#exabgp-configuration)
- [Attack Detection and Mitigation](#attack-detection-and-mitigation)
- [FlowSpec Rule Generation](#flowspec-rule-generation)
- [Custom Integration Scripts](#custom-integration-scripts)
- [Monitoring and Logging](#monitoring-and-logging)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

**Important**: ExaBGP does NOT manipulate the routing table (RIB/FIB). When integrated with FastNetMon, ExaBGP announces FlowSpec rules to BGP routers, which then filter traffic according to the rules. The actual traffic filtering happens at the routers, not on the ExaBGP host.

### Why FastNetMon + ExaBGP?

**FastNetMon** provides:
- Real-time traffic analysis (using netflow, sflow, or packet capture)
- DDoS attack detection
- Attack pattern recognition
- Traffic statistics

**ExaBGP** provides:
- FlowSpec rule announcement via BGP
- Dynamic route control
- Integration with existing BGP infrastructure

**Together**: Automatic DDoS mitigation by detecting attacks (FastNetMon) and deploying FlowSpec blocking rules (ExaBGP).

## Architecture

### Integration Flow

```
┌─────────────────────┐
│  Network Traffic    │
│  (Netflow/sFlow)    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│    FastNetMon       │  1. Detects attack
│  (Attack Detection) │  2. Triggers script
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Integration Script │  3. Generates FlowSpec rule
│  (Python/Bash)      │  4. Sends to ExaBGP API
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│      ExaBGP         │  5. Announces FlowSpec via BGP
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   BGP Routers       │  6. Apply traffic filtering
│  (Cisco/Juniper)    │
└─────────────────────┘
```

### Deployment Topology

```
                    ┌──────────────┐
                    │  FastNetMon  │
                    │  + ExaBGP    │
                    └──────┬───────┘
                           │ BGP FlowSpec
                           │
           ┌───────────────┼───────────────┐
           │               │               │
    ┌──────▼────┐   ┌──────▼────┐   ┌──────▼────┐
    │  Router 1 │   │  Router 2 │   │  Router 3 │
    │  (Edge)   │   │  (Edge)   │   │  (Edge)   │
    └───────────┘   └───────────┘   └───────────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
                    ┌──────▼───────┐
                    │   Internet   │
                    └──────────────┘
```

## Installation

### Install FastNetMon

```bash
# Ubuntu/Debian
curl https://install.fastnetmon.com/installer -o fastnetmon_installer
sudo bash fastnetmon_installer

# CentOS/RHEL
curl https://install.fastnetmon.com/installer -o fastnetmon_installer
sudo bash fastnetmon_installer
```

### Install ExaBGP

```bash
# Via pip
pip install exabgp

# Or from source
git clone https://github.com/Exa-Networks/exabgp.git
cd exabgp
pip install .
```

### Verify Installations

```bash
# Check FastNetMon
fastnetmon --version

# Check ExaBGP
exabgp version
```

## FastNetMon Configuration

### Basic FastNetMon Configuration

```bash
# /etc/fastnetmon.conf

# Network to monitor (your IP ranges)
networks_list_path = /etc/networks_list

# Enable BGP integration
enable_ban_for_tcp_syn_flood = on
enable_ban_for_udp_flood = on
enable_ban_for_icmp_flood = on

# BGP FlowSpec integration
exabgp = on
exabgp_command_pipe = /var/run/exabgp.cmd
exabgp_community = 65001:666

# Attack thresholds
ban_for_pps = off
ban_for_bandwidth = on
threshold_mbps = 1000

# Attack detection
threshold_pps = 20000
threshold_flows = 3500

# Notification script
notify_script_path = /etc/fastnetmon/scripts/notify.sh
```

### Networks List

```bash
# /etc/networks_list
# Networks to monitor

198.51.100.0/24
203.0.113.0/24
```

### FastNetMon BGP Integration

```bash
# /etc/fastnetmon.conf

# Enable ExaBGP integration
exabgp = on

# ExaBGP command pipe
exabgp_command_pipe = /var/run/exabgp.cmd

# FlowSpec community tag
exabgp_community = 65001:666

# FlowSpec next-hop
exabgp_next_hop = 192.0.2.1

# FlowSpec announce host
exabgp_flow_spec_announces = on
```

## ExaBGP Configuration

### ExaBGP Configuration for FastNetMon

```ini
# /etc/exabgp/exabgp.conf

# Process to receive commands from FastNetMon
process fastnetmon {
    run /etc/exabgp/fifo-relay.sh;
    encoder text;
}

# BGP neighbor (your edge router)
neighbor 192.0.2.1 {
    router-id 192.0.2.10;
    local-address 192.0.2.10;
    local-as 65001;
    peer-as 65001;

    # FlowSpec capability
    family {
        ipv4 flow;
        ipv6 flow;
    }

    # API for FastNetMon
    api {
        processes [ fastnetmon ];
    }
}
```

### Pipe Relay

The `fastnetmon` process copies each line written to the named pipe to ExaBGP, and reads ExaBGP's answer to each one. A plain `cat` of the pipe would never read the answers, which would fill the pipe from ExaBGP. The relay reads the named pipe on file descriptor 3 and the answers on its standard input, and logs refused commands to its standard error:

```sh
#!/bin/sh
# /etc/exabgp/fifo-relay.sh
send() {
    echo "$1"
    while read -r answer; do
        case "$answer" in
            done) return 0 ;;
            error) echo "refused: $1" >&2; return 1 ;;
        esac
    done
    exit 0   # ExaBGP closed the pipe: it is stopping
}

while true; do
    while read -r command <&3; do
        send "$command"
    done 3< /var/run/exabgp.cmd
done
```

See [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

### Named Pipe Setup

```bash
# Create named pipe for FastNetMon -> ExaBGP communication
sudo mkfifo /var/run/exabgp.cmd
sudo chown exabgp:exabgp /var/run/exabgp.cmd
sudo chmod 660 /var/run/exabgp.cmd
```

### Systemd Service for Named Pipe

```bash
# /etc/systemd/system/exabgp-pipe.service

[Unit]
Description=ExaBGP Named Pipe
Before=exabgp.service

[Service]
Type=oneshot
ExecStart=/usr/bin/mkfifo -m 660 /var/run/exabgp.cmd
ExecStart=/bin/chown exabgp:exabgp /var/run/exabgp.cmd
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

## Attack Detection and Mitigation

### Attack Detection

FastNetMon continuously analyzes traffic and detects attacks based on:

- **PPS (Packets Per Second)** thresholds
- **Bandwidth** thresholds
- **Flow count** thresholds
- **Protocol-specific** patterns (SYN flood, UDP flood, etc.)

### Automatic Mitigation Flow

```
1. FastNetMon detects attack
   ↓
2. FastNetMon generates FlowSpec rule
   ↓
3. FastNetMon writes rule to /var/run/exabgp.cmd
   ↓
4. ExaBGP reads rule from named pipe
   ↓
5. ExaBGP announces FlowSpec rule via BGP
   ↓
6. Edge routers receive FlowSpec rule
   ↓
7. Edge routers filter attack traffic
```

### Example: UDP Flood Attack

```
Attack detected:
- Target: 198.51.100.50
- Protocol: UDP
- Rate: 15 Gbps
- PPS: 2.5M packets/sec

FastNetMon generates FlowSpec rule:
- Match: destination=198.51.100.50/32, protocol=UDP
- Action: rate-limit 12500000 (12.5 MB/s = ~100 Mbps)

ExaBGP announces rule to edge routers

Edge routers rate-limit UDP traffic to 198.51.100.50
```

## FlowSpec Rule Generation

### FastNetMon FlowSpec Output

When FastNetMon detects an attack, it writes FlowSpec rules to the ExaBGP pipe:

```bash
# Example FlowSpec rule sent by FastNetMon
announce flow route {
    match {
        destination 198.51.100.50/32;
        protocol udp;
    }
    then {
        discard;
    }
}
```

### FlowSpec Actions

FastNetMon can generate various FlowSpec actions:

```bash
# Discard (drop all matching traffic)
then { discard; }

# Rate-limit (limit to specific bandwidth)
then { rate-limit 9600; }  # 9600 bytes/sec

# Redirect to scrubbing center
then { redirect 65001:100; }

# Mark traffic
then { mark 100; }
```

### Custom FlowSpec Templates

You can customize FlowSpec rules in FastNetMon:

```bash
# /etc/fastnetmon/flowspec_templates.conf

# UDP flood template
udp_flood:
  match:
    - destination: $TARGET_IP/32
    - protocol: udp
  then:
    - rate-limit: 100000

# SYN flood template
syn_flood:
  match:
    - destination: $TARGET_IP/32
    - protocol: tcp
    - tcp-flags: syn
  then:
    - discard

# ICMP flood template
icmp_flood:
  match:
    - destination: $TARGET_IP/32
    - protocol: icmp
  then:
    - rate-limit: 10000
```

## Custom Integration Scripts

### Python Integration Script

```python
#!/usr/bin/env python3
# /etc/fastnetmon/scripts/exabgp-integration.py

import sys
import os
import json

# Configuration
EXABGP_PIPE = "/var/run/exabgp.cmd"
COMMUNITY = "65001:666"

def send_flowspec_rule(target_ip, protocol, action):
    """Send FlowSpec rule to ExaBGP"""

    # Build FlowSpec rule
    if protocol == "udp":
        rule = f"""announce flow route {{
    match {{
        destination {target_ip}/32;
        protocol udp;
    }}
    then {{
        {action};
    }}
}}"""
    elif protocol == "tcp_syn":
        rule = f"""announce flow route {{
    match {{
        destination {target_ip}/32;
        protocol tcp;
        tcp-flags syn;
    }}
    then {{
        {action};
    }}
}}"""
    elif protocol == "icmp":
        rule = f"""announce flow route {{
    match {{
        destination {target_ip}/32;
        protocol icmp;
    }}
    then {{
        {action};
    }}
}}"""
    else:
        rule = f"""announce flow route {{
    match {{
        destination {target_ip}/32;
    }}
    then {{
        {action};
    }}
}}"""

    # Write to ExaBGP pipe
    try:
        with open(EXABGP_PIPE, 'w') as pipe:
            pipe.write(rule + "\n")
            pipe.flush()

        sys.stderr.write(f"FlowSpec rule sent for {target_ip} ({protocol})\n")
        return True
    except Exception as e:
        sys.stderr.write(f"Error sending FlowSpec rule: {e}\n")
        return False

def main():
    # FastNetMon passes attack data as arguments or environment variables
    target_ip = os.environ.get('ATTACK_TARGET_IP', sys.argv[1] if len(sys.argv) > 1 else None)
    attack_type = os.environ.get('ATTACK_TYPE', sys.argv[2] if len(sys.argv) > 2 else 'unknown')
    attack_power = os.environ.get('ATTACK_POWER', sys.argv[3] if len(sys.argv) > 3 else '0')

    if not target_ip:
        sys.stderr.write("Error: No target IP specified\n")
        sys.exit(1)

    # Determine action based on attack power
    attack_mbps = int(attack_power) if attack_power.isdigit() else 0

    if attack_mbps > 10000:
        action = "discard"  # Drop all traffic for massive attacks
    elif attack_mbps > 1000:
        action = "rate-limit 100000"  # Rate limit to 100 KB/s (~800 Kbps)
    else:
        action = "rate-limit 10000"  # Rate limit to 10 KB/s (~80 Kbps)

    # Send FlowSpec rule
    protocol_map = {
        'udp_flood': 'udp',
        'syn_flood': 'tcp_syn',
        'icmp_flood': 'icmp',
    }
    protocol = protocol_map.get(attack_type, 'unknown')

    send_flowspec_rule(target_ip, protocol, action)

    # Log attack
    sys.stderr.write(f"Attack detected: {target_ip} - {attack_type} - {attack_mbps} Mbps\n")

if __name__ == "__main__":
    main()
```

### Bash Integration Script

```bash
#!/bin/bash
# /etc/fastnetmon/scripts/exabgp-integration.sh

EXABGP_PIPE="/var/run/exabgp.cmd"
TARGET_IP="$1"
ATTACK_TYPE="$2"
ATTACK_POWER="$3"

# Validate input
if [ -z "$TARGET_IP" ]; then
    echo "Error: No target IP specified" >&2
    exit 1
fi

# Generate FlowSpec rule based on attack type
case "$ATTACK_TYPE" in
    udp_flood)
        RULE="announce flow route { match { destination ${TARGET_IP}/32; protocol udp; } then { discard; } }"
        ;;
    syn_flood)
        RULE="announce flow route { match { destination ${TARGET_IP}/32; protocol tcp; tcp-flags syn; } then { discard; } }"
        ;;
    icmp_flood)
        RULE="announce flow route { match { destination ${TARGET_IP}/32; protocol icmp; } then { rate-limit 9600; } }"
        ;;
    *)
        RULE="announce flow route { match { destination ${TARGET_IP}/32; } then { discard; } }"
        ;;
esac

# Send to ExaBGP
echo "$RULE" > "$EXABGP_PIPE"

# Log
echo "$(date): FlowSpec rule sent for $TARGET_IP ($ATTACK_TYPE, $ATTACK_POWER Mbps)" >&2
```

### Unban Script

```python
#!/usr/bin/env python3
# /etc/fastnetmon/scripts/exabgp-unban.py

import sys
import os

EXABGP_PIPE = "/var/run/exabgp.cmd"

def withdraw_flowspec_rule(target_ip, protocol):
    """Withdraw FlowSpec rule from ExaBGP"""

    if protocol == "udp":
        rule = f"""withdraw flow route {{
    match {{
        destination {target_ip}/32;
        protocol udp;
    }}
}}"""
    elif protocol == "tcp_syn":
        rule = f"""withdraw flow route {{
    match {{
        destination {target_ip}/32;
        protocol tcp;
        tcp-flags syn;
    }}
}}"""
    else:
        rule = f"""withdraw flow route {{
    match {{
        destination {target_ip}/32;
    }}
}}"""

    try:
        with open(EXABGP_PIPE, 'w') as pipe:
            pipe.write(rule + "\n")
            pipe.flush()

        sys.stderr.write(f"FlowSpec rule withdrawn for {target_ip}\n")
        return True
    except Exception as e:
        sys.stderr.write(f"Error withdrawing FlowSpec rule: {e}\n")
        return False

if __name__ == "__main__":
    target_ip = sys.argv[1] if len(sys.argv) > 1 else None
    protocol = sys.argv[2] if len(sys.argv) > 2 else "all"

    if target_ip:
        withdraw_flowspec_rule(target_ip, protocol)
```

## Monitoring and Logging

### FastNetMon Logs

```bash
# View FastNetMon logs
sudo tail -f /var/log/fastnetmon.log

# Filter for attack detections
sudo tail -f /var/log/fastnetmon.log | grep -i attack

# Filter for BGP/FlowSpec announcements
sudo tail -f /var/log/fastnetmon.log | grep -i "exabgp\|flowspec"
```

### ExaBGP Logs

```bash
# View ExaBGP logs
sudo tail -f /var/log/exabgp/exabgp.log

# Filter for FlowSpec announcements
sudo tail -f /var/log/exabgp/exabgp.log | grep -i "flow\|announce"
```

### Combined Monitoring Script

```bash
#!/bin/bash
# /usr/local/bin/monitor-ddos-mitigation.sh

echo "=== DDoS Mitigation Monitor ==="
echo ""

# FastNetMon status
echo "FastNetMon Status:"
systemctl status fastnetmon --no-pager | grep "Active:"
echo ""

# ExaBGP status
echo "ExaBGP Status:"
systemctl status exabgp --no-pager | grep "Active:"
echo ""

# Recent attacks
echo "Recent Attacks (last 10):"
tail -20 /var/log/fastnetmon.log | grep "Attack" | tail -10
echo ""

# Active FlowSpec rules
echo "Active FlowSpec Rules:"
grep "announce flow" /var/log/exabgp/exabgp.log | tail -10
echo ""
```

## Best Practices

### 1. Test FlowSpec Support

Verify your routers support FlowSpec:

```bash
# Cisco IOS XR
show bgp flow ipv4 unicast summary

# Juniper Junos
show route table inetflow.0
```

### 2. Use Rate-Limiting Before Discarding

```bash
# Prefer rate-limiting for small attacks
then { rate-limit 100000; }

# Use discard only for massive attacks
then { discard; }
```

### 3. Set Appropriate Thresholds

```bash
# /etc/fastnetmon.conf

# Avoid false positives
threshold_mbps = 1000  # 1 Gbps
threshold_pps = 20000  # 20K PPS

# Adjust based on your network baseline
```

### 4. Implement Auto-Unban

```bash
# /etc/fastnetmon.conf

# Automatically unban after timeout
ban_time = 1900  # 1900 seconds (31 minutes)

# Unban script
unban_script_path = /etc/fastnetmon/scripts/exabgp-unban.py
```

### 5. Monitor False Positives

```bash
# Review blocked traffic regularly
# Whitelist legitimate high-volume sources
```

### 6. Use Communities for Traffic Steering

```bash
# Tag FlowSpec rules with communities
exabgp_community = 65001:666

# Routers can match on community for special handling
```

## Troubleshooting

### Problem: FlowSpec Rules Not Being Announced

**Symptoms**: FastNetMon detects attacks but ExaBGP doesn't announce FlowSpec rules.

**Solutions**:

1. Check named pipe exists:
```bash
ls -la /var/run/exabgp.cmd
```

2. Verify ExaBGP is reading from pipe:
```bash
tail -f /var/log/exabgp/exabgp.log | grep pipe
```

3. Test writing to pipe manually:
```bash
echo "announce flow route { match { destination 198.51.100.50/32; } then { discard; } }" > /var/run/exabgp.cmd
```

### Problem: Routers Not Applying FlowSpec Rules

**Symptoms**: FlowSpec rules announced but traffic not filtered.

**Solutions**:

1. Verify FlowSpec capability in BGP session:
```bash
# Check ExaBGP logs
grep "flow" /var/log/exabgp/exabgp.log
```

2. Check router FlowSpec configuration:
```cisco
# Cisco: Enable FlowSpec
router bgp 65001
 address-family ipv4 flow
  neighbor 192.0.2.10 activate
```

3. Verify FlowSpec rules on router:
```cisco
show bgp ipv4 flow
```

### Problem: False Positives

**Symptoms**: Legitimate traffic being blocked.

**Solutions**:

1. Increase thresholds:
```bash
# /etc/fastnetmon.conf
threshold_mbps = 5000
threshold_pps = 50000
```

2. Whitelist IP ranges:
```bash
# /etc/fastnetmon_whitelist.conf
198.51.100.0/24
203.0.113.0/24
```

3. Use more specific FlowSpec rules:
```bash
# Instead of blocking all traffic, rate-limit specific ports
match { destination 198.51.100.50/32; destination-port =80; }
```

## See Also

- [FlowSpec Overview](../Address-Families/FlowSpec/FlowSpec-Overview) - FlowSpec documentation
- [DDoS Mitigation](../Use-Cases/DDoS-Mitigation) - DDoS mitigation patterns
- [API Overview](../API/API-Overview) - ExaBGP API documentation
- [Match Conditions](../Address-Families/FlowSpec/Match-Conditions) - FlowSpec match conditions
- [Actions Reference](../Address-Families/FlowSpec/Actions-Reference) - FlowSpec actions

---

