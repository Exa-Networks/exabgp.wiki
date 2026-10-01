# Process Configuration

The `process` directive in ExaBGP configures external programs that communicate with ExaBGP via its API. Processes are used for dynamic route control, health checking, monitoring, and integration with external systems.

## Table of Contents

- [Overview](#overview)
- [Basic Process Configuration](#basic-process-configuration)
- [Process Directives](#process-directives)
- [Environment Variables](#environment-variables)
- [API Communication](#api-communication)
- [Multiple Processes](#multiple-processes)
- [Process Types](#process-types)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

**Important**: ExaBGP does NOT manipulate the routing table (RIB/FIB). External processes use the ExaBGP API to dynamically announce and withdraw routes based on application logic (health checks, monitoring, traffic engineering, etc.).

### Process Architecture

```
┌─────────────────────┐
│  ExaBGP Main        │
│  Process            │
└──────┬──────────────┘
       │ stdin/stdout
       │ pipe communication
       ▼
┌─────────────────────┐
│  API Process        │
│  (Python/Bash/Go)   │
└──────┬──────────────┘
       │
       │ checks service/logic
       ▼
┌─────────────────────┐
│  External System    │
│  (Service/Monitor)  │
└─────────────────────┘
```

### Key Concepts

- **Process** - External program that communicates with ExaBGP via API
- **API** - Text or JSON-based protocol for sending commands to ExaBGP
- **Encoder** - Format for API messages (text or JSON)
- **Run** - Command to execute the process
- **Environment Variables** - Configuration passed to the process

## Basic Process Configuration

### Minimal Process Configuration

```ini
# /etc/exabgp/exabgp.conf

process announce-routes {
    run /etc/exabgp/announce.py;
    encoder text;
}

neighbor 192.0.2.1 {
    router-id 192.0.2.10;
    local-address 192.0.2.10;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 unicast;
    }

    api {
        processes [ announce-routes ];
    }
}
```

### Simple Announcement Script

```python
#!/usr/bin/env python3
# /etc/exabgp/announce.py

import sys
import time


def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + '\n')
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


# Announce a route
send("announce route 198.51.100.0/24 next-hop 192.0.2.10")

# Keep process running
while True:
    time.sleep(60)
```

ExaBGP answers every command with `done` or `error`, and a program has to read these answers, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. The examples on this page use this `send()` function for that. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

## Process Directives

### Complete Process Syntax

```ini
process process-name {
    # Command to execute (required)
    run /path/to/program [arguments];

    # API message format: text or json (default: text)
    encoder text;

    # Start the program again if it exits (default: true)
    respawn true;

    # What happens to the routes it announced when it exits (6.0.0+, default: withdraw)
    on-exit withdraw;
}
```

What a process receives from a peer (state changes, updates, packets) is not set here: it
is chosen per neighbor, in the neighbor's `api` block. See
[Process with Neighbor Updates](#process-with-neighbor-updates).

### Directive Reference

| Directive | Description | Values | Default |
|-----------|-------------|--------|---------|
| `run` | Command to execute | Path + arguments | Required |
| `encoder` | API message format | `text`, `json` | `text` |
| `respawn` | Start the program again if it exits | `true`, `false` | `true` |
| `on-exit` | What happens to the routes it announced when it exits (6.0.0+) | `withdraw`, `keep` | `withdraw` |

### Process with Arguments

```ini
process healthcheck {
    run /usr/bin/python3 /etc/exabgp/healthcheck.py --interval 10 --route 198.51.100.0/24;
    encoder text;
}
```

### Process with Neighbor Updates

The process is declared once, and each neighbor says what it sends it:

```ini
process monitor {
    run /etc/exabgp/monitor.py;
    encoder json;
}

neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ monitor ];
        neighbor-changes;
        receive {
            parsed;
            update;
        }
    }
}
```

### When a Process Exits (6.0.0+)

When a process exits, the routes it announced are withdrawn from every neighbor. A process
which dies should not leave its routes behind: a crashed DDoS detector would otherwise keep
its blackholes up with nothing left to withdraw them (issue #304).

- If the process replaced a route from the configuration with one for the same prefix,
  the configured route is announced again rather than the prefix going away.
- The same happens when the process is respawned: the new process starts with nothing
  announced, and announces its routes again.
- The last process to announce a prefix owns it. A withdraw from anywhere, or the
  configuration announcing the prefix again, takes it away from the process.
- Routes sent from the CLI are never withdrawn this way.

To keep the routes announced, as releases before 6.0.0 did:

```ini
process announcer {
    run /etc/exabgp/announce.py;
    encoder text;
    on-exit keep;
}
```

A process which announces its routes and then exits on purpose needs `on-exit keep`, or it
should stay running (see [Keep Processes Running](#4-keep-processes-running)).

To stop ExaBGP altogether when a process dies, set the environment variable
`exabgp.api.terminate=true`. Every session is closed, so the peers drop every route, and
ExaBGP exits with 1. A process is then not respawned, whatever `respawn` says. Before
6.0.0 this setting had no effect on a process which simply exited.

## Environment Variables

ExaBGP passes configuration information to processes via environment variables prefixed with `exabgp.`.

### Available Environment Variables

```bash
# Process Information
exabgp.version              # ExaBGP version (e.g., "5.0.0")
exabgp.api.encoder          # Encoder type (text or json)

# Neighbor Information (per neighbor)
exabgp.neighbor.address     # Neighbor IP address
exabgp.neighbor.as          # Neighbor AS number
exabgp.neighbor.local_address  # Local IP address
exabgp.neighbor.local_as    # Local AS number
exabgp.neighbor.peer_as     # Peer AS number

# File Locations
exabgp.etc                  # ExaBGP configuration directory
exabgp.log                  # Log file location
```

### Using Environment Variables in Python

```python
#!/usr/bin/env python3
# /etc/exabgp/announce-with-env.py

import os
import sys

# Read ExaBGP environment variables
version = os.environ.get('exabgp.version', 'unknown')
encoder = os.environ.get('exabgp.api.encoder', 'text')
neighbor = os.environ.get('exabgp.neighbor.address', 'unknown')

sys.stderr.write(f"ExaBGP version: {version}\n")
sys.stderr.write(f"API encoder: {encoder}\n")
sys.stderr.write(f"Neighbor: {neighbor}\n")

# Use local address for next-hop
local_address = os.environ.get('exabgp.neighbor.local_address', 'self')

send(f"announce route 198.51.100.0/24 next-hop {local_address}")  # send() as defined above

while True:
    import time
    time.sleep(60)
```

### Using Environment Variables in Bash

```bash
#!/bin/bash
# /etc/exabgp/announce-with-env.sh

# Read ExaBGP environment variables
NEIGHBOR="${exabgp.neighbor.address}"
LOCAL_AS="${exabgp.neighbor.local_as}"
PEER_AS="${exabgp.neighbor.peer_as}"

echo "Connected to neighbor: $NEIGHBOR (AS $PEER_AS)" >&2
echo "Our AS: $LOCAL_AS" >&2

send() {
    echo "$1"
    while read -r answer; do
        case "$answer" in
            done) return 0 ;;
            error) return 1 ;;
        esac
    done
    exit 0   # ExaBGP closed the pipe: it is stopping
}

# Announce route
send "announce route 198.51.100.0/24 next-hop self"

# Keep running
while true; do
    sleep 60
done
```

## API Communication

### Text API Format

Text API uses simple command syntax:

```python
#!/usr/bin/env python3
# /etc/exabgp/text-api.py

import sys

# send() as defined in the Simple Announcement Script above

# Announce route
send("announce route 198.51.100.0/24 next-hop 192.0.2.10")

# Announce with attributes
send("announce route 203.0.113.0/24 next-hop 192.0.2.10 as-path [ 65001 65002 ] community [ 65001:100 ]")

# Withdraw route
send("withdraw route 198.51.100.0/24 next-hop 192.0.2.10")

# FlowSpec rule
send("announce flow route { match { source 192.0.2.0/24; destination-port =80; } then { rate-limit 9600; } }")

while True:
    import time
    time.sleep(60)
```

### JSON API Format

JSON API uses structured JSON messages:

```python
#!/usr/bin/env python3
# /etc/exabgp/json-api.py

import sys
import json

# Announce route (JSON format)
route = {
    "exabgp": "5.0.0",
    "type": "update",
    "neighbor": {
        "address": {"local": "192.0.2.10", "peer": "192.0.2.1"},
        "asn": {"local": 65001, "peer": 65001}
    },
    "announce": {
        "ipv4 unicast": {
            "192.0.2.10": {
                "198.51.100.0/24": {
                    "next-hop": "192.0.2.10",
                    "as-path": [65001],
                    "community": [[65001, 100]]
                }
            }
        }
    }
}

print(json.dumps(route), flush=True)

while True:
    import time
    time.sleep(60)
```

### Configuration for JSON Encoder

```ini
process json-api {
    run /etc/exabgp/json-api.py;
    encoder json;  # Use JSON format
}
```

## Multiple Processes

You can configure multiple processes for different purposes.

### Multiple Process Configuration

```ini
# /etc/exabgp/exabgp.conf

# Health check process
process healthcheck {
    run /etc/exabgp/healthcheck.py;
    encoder text;
}

# Monitoring process
process monitor {
    run /etc/exabgp/monitor.py;
    encoder json;
}

# Metrics exporter
process metrics {
    run /usr/bin/python3 -m exabgp.application.metrics;
    encoder json;
}

neighbor 192.0.2.1 {
    router-id 192.0.2.10;
    local-address 192.0.2.10;
    local-as 65001;
    peer-as 65001;

    family {
        ipv4 unicast;
        ipv4 flow;
    }

    api {
        # All processes can send commands
        processes [ healthcheck, monitor, metrics ];
    }
}
```

What the monitoring process receives is chosen in the neighbor's `api` block, as shown in [Process with Neighbor Updates](#process-with-neighbor-updates). Every process named in that block receives those messages, so a process which only reads its answers, such as the health check, is better attached through an `api` block of its own.

### Process Coordination

Multiple processes can coordinate by reading shared state:

```python
#!/usr/bin/env python3
# /etc/exabgp/coordinated-announce.py

import sys
import time
import json
import os

STATE_FILE = "/var/run/exabgp/state.json"

def read_state():
    """Read shared state file"""
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def should_announce():
    """Check if we should announce based on shared state"""
    state = read_state()
    return state.get('all_healthy', False)

route_announced = False

while True:
    # send() as defined in the Simple Announcement Script above
    if should_announce() and not route_announced:
        if send("announce route 198.51.100.0/24 next-hop self"):
            route_announced = True
        sys.stderr.write("Route announced based on shared state\n")
    elif not should_announce() and route_announced:
        if send("withdraw route 198.51.100.0/24 next-hop self"):
            route_announced = False
        sys.stderr.write("Route withdrawn based on shared state\n")

    time.sleep(10)
```

## Process Types

### Health Check Process

```ini
process healthcheck {
    run exabgp healthcheck --cmd "curl -sf --max-time 5 http://127.0.0.1/health" --ip 198.51.100.0/24 --no-ip-setup --interval 10 --withdraw-on-down;
    encoder text;
}
```

The health checker shipped with ExaBGP announces the route while the check passes and withdraws it when it fails, see [Healthcheck](Healthcheck-Module) for its options. When the decision needs more logic than one command can give, [Writing API Programs](Writing-API-Programs) explains how to write your own program.

### Monitoring Process

```ini
process monitor {
    run /etc/exabgp/monitor.py;
    encoder json;
}

neighbor 192.0.2.1 {
    # ...
    api {
        processes [ monitor ];
        neighbor-changes;
        receive {
            parsed;
            update;
        }
    }
}
```

```python
#!/usr/bin/env python3
import sys
import json

# Read updates from ExaBGP
while True:
    line = sys.stdin.readline().strip()
    if not line:
        break

    try:
        data = json.loads(line)

        # Log neighbor state changes
        if data.get('type') == 'state':
            neighbor = data['neighbor']['address']['peer']
            state = data['neighbor']['state']
            sys.stderr.write(f"Neighbor {neighbor} is {state}\n")

        # Log received routes
        elif data.get('type') == 'update':
            sys.stderr.write(f"Received update: {json.dumps(data)}\n")

    except Exception as e:
        sys.stderr.write(f"Error processing message: {e}\n")
```

### Traffic Engineering Process

```ini
process traffic-engineering {
    run /etc/exabgp/traffic-engineering.py;
    encoder text;
}
```

```python
#!/usr/bin/env python3
import sys
import time
import random

ROUTES = ["198.51.100.0/24", "203.0.113.0/24"]
AS_PATHS = [
    "[65001 65002]",
    "[65001 65003 65003]",  # Longer path
]

while True:
    # Randomly adjust AS path to influence routing
    for route in ROUTES:
        as_path = random.choice(AS_PATHS)
        send(f"announce route {route} next-hop self as-path {as_path}")  # send() as defined above
        sys.stderr.write(f"Updated {route} with AS path {as_path}\n")

    time.sleep(300)  # Adjust every 5 minutes
```

### FlowSpec DDoS Mitigation Process

```ini
process ddos-mitigation {
    run /etc/exabgp/ddos-mitigation.py;
    encoder text;
}
```

```python
#!/usr/bin/env python3
import sys
import time

def block_attack(source_ip, dport):
    """Send FlowSpec rule to block attack"""
    rule = f"announce flow route {{ match {{ source {source_ip}/32; destination-port ={dport}; }} then {{ discard; }} }}"
    if send(rule):  # send() as defined above
        sys.stderr.write(f"Blocked {source_ip} attacking port {dport}\n")
    else:
        sys.stderr.write(f"ExaBGP refused: {rule}\n")

# Example: Block detected attacks
while True:
    # In real implementation, read from IDS/monitoring system
    # For demo, just block example attack
    block_attack("192.0.2.100", 80)

    time.sleep(3600)  # Check every hour
```

## Best Practices

### 1. Always Flush stdout

ExaBGP reads from the process's stdout. Always flush after printing:

```python
print("announce route 198.51.100.0/24 next-hop self", flush=True)
```

Or set unbuffered output:

```python
#!/usr/bin/env python3 -u
# -u flag makes Python unbuffered
```

### 2. Handle Signals Gracefully

Withdraw routes before exiting:

```python
import signal
import sys

def signal_handler(signum, frame):
    print("withdraw route 198.51.100.0/24 next-hop self", flush=True)
    sys.stderr.write("Graceful shutdown - routes withdrawn\n")
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)
```

### 3. Use stderr for Logging

stdout is for API commands only. Use stderr for logging:

```python
sys.stderr.write("Health check passed\n")  # Logging
print("announce route 198.51.100.0/24 next-hop self", flush=True)  # API command
```

### 4. Keep Processes Running

Since 6.0.0 the routes a process announced are withdrawn when it exits, unless the process
is configured with `on-exit keep` (see [When a Process Exits](#when-a-process-exits-600)).
Before 6.0.0 they stayed announced, with nothing left to withdraw them.

```python
# GOOD: Process keeps running
while True:
    check_and_announce()
    time.sleep(10)

# BAD: Process exits after announcing
print("announce route 198.51.100.0/24 next-hop self", flush=True)
# Process exits here - since 6.0.0 its routes are withdrawn
```

### 5. Make Scripts Executable

```bash
chmod +x /etc/exabgp/announce.py
```

### 6. Use Absolute Paths

```ini
# GOOD
run /usr/bin/python3 /etc/exabgp/announce.py;

# BAD (may not work)
run python3 announce.py;
```

### 7. Test Scripts Independently

Test your script before using it with ExaBGP:

```bash
# Test script runs and outputs correctly
/etc/exabgp/announce.py

# Should output:
# announce route 198.51.100.0/24 next-hop self
```

### 8. Monitor Process Health

Use systemd or supervisor to restart failed processes:

```ini
# /etc/systemd/system/exabgp.service
[Service]
Restart=always
RestartSec=10
```

## Troubleshooting

### Problem: Process Not Starting

**Symptoms**: ExaBGP logs show process start failures.

**Solutions**:

1. Check script is executable:
```bash
chmod +x /etc/exabgp/announce.py
```

2. Check shebang line:
```python
#!/usr/bin/env python3  # Correct
#!/usr/bin/python3      # Also correct
```

3. Test script manually:
```bash
/etc/exabgp/announce.py
# Should run without errors
```

4. Check ExaBGP logs:
```bash
tail -f /var/log/exabgp/exabgp.log
```

### Problem: Routes Not Being Announced

**Symptoms**: Process runs but routes don't appear.

**Solutions**:

1. Ensure stdout is flushed:
```python
print("announce route ...", flush=True)
```

2. Check API is enabled for the process:
```ini
api {
    processes [ announce-routes ];  # Process must be listed
}
```

3. Verify BGP session is established:
```bash
grep "Peer.*up" /var/log/exabgp/exabgp.log
```

4. Check address family is configured:
```ini
family {
    ipv4 unicast;  # Must match route type
}
```

### Problem: Process Crashes

**Symptoms**: Process exits unexpectedly.

**Solutions**:

1. Add exception handling:
```python
try:
    while True:
        check_and_announce()
        time.sleep(10)
except Exception as e:
    sys.stderr.write(f"Fatal error: {e}\n")
    sys.exit(1)
```

2. Check for syntax errors:
```bash
python3 -m py_compile /etc/exabgp/announce.py
```

3. Review stderr output:
```bash
# ExaBGP logs process stderr
tail -f /var/log/exabgp/exabgp.log | grep -i error
```

### Problem: Process Receives No Updates

**Symptoms**: Monitoring process doesn't receive neighbor/route updates.

**Solutions**:

1. Enable update reception in the neighbor's `api` block:
```ini
api {
    processes [ monitor ];
    neighbor-changes;   # For neighbor state updates
    receive {
        parsed;
        update;         # For route updates
    }
}
```

2. Use correct encoder:
```ini
process monitor {
    encoder json;  # Updates are in JSON format
}
```

3. Read from stdin properly:
```python
while True:
    line = sys.stdin.readline()
    if not line:
        break
    # Process update
```

### Problem: Multiple Processes Conflict

**Symptoms**: Processes announce conflicting routes.

**Solutions**:

1. Use different routes per process:
```python
# Process 1: Announces 198.51.100.0/24
# Process 2: Announces 203.0.113.0/24
```

2. Coordinate via shared state:
```python
# Use lock file or shared state file
```

3. Use single master process:
```python
# One process coordinates and announces all routes
```

## See Also

- [API Overview](../API/API-Overview) - ExaBGP API architecture
- [Text API Reference](../API/Text-API-Reference) - Text API command syntax
- [JSON API Reference](../API/JSON-API-Reference) - JSON API format
- [Configuration Syntax](Configuration-Syntax) - Overall configuration reference
- [Health Checks](../Operations/Health-Checks) - Health checking patterns
- [Writing API Programs](../API/Writing-API-Programs) - API program development guide

---

