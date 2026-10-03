# Process Configuration

The `process` directive in ExaBGP configures external programs that communicate with ExaBGP via its API. Processes are used for dynamic route control, health checking, monitoring, and integration with external systems.

## Table of Contents

- [Overview](#overview)
- [Basic Process Configuration](#basic-process-configuration)
- [Process Directives](#process-directives)
- [Environment and Arguments](#environment-and-arguments)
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
- **API** - Text commands the process writes to ExaBGP, and the messages ExaBGP writes back to it
- **Encoder** - Format of the messages ExaBGP writes to the process (text or JSON)
- **Run** - Command to execute the process, with its arguments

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

    # API message format: text or json (default in 6.0: text, required in 5.x)
    encoder text;

    # Start the program again if it exits (default: true)
    respawn true;

    # What happens to the routes it announced when it exits (6.0.0+)
    # unset: kept for a process using API 4, withdrawn otherwise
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
| `encoder` | API message format | `text`, `json` | `text` (6.0), required in 5.x |
| `respawn` | Start the program again if it exits | `true`, `false` | `true` |
| `on-exit` | What happens to the routes it announced when it exits (6.0.0+) | `withdraw`, `keep` | API 4: `keep`, otherwise `withdraw` |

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

`on-exit` decides what happens to the routes a process announced when it exits. With
`withdraw`, they are withdrawn from every neighbor. A process which dies should not leave
its routes behind: a crashed DDoS detector would otherwise keep its blackholes up with
nothing left to withdraw them (issue #304). With `keep`, they stay announced.

When `on-exit` is not set, the API the process speaks decides:

- A process using API 4, the commands of 4.x and 5.x (`announce route ...`,
  `neighbor <ip> announce ...`), keeps its routes, as 4.x and 5.x did. An old helper which
  announces its routes and exits works unchanged.
- A process using API 6, or one which never sent a command showing its version, has its
  routes withdrawn.

The API version is `exabgp.api.version` when it is set to `4` or `6`, otherwise it is
detected from the first command of each process (see
[api.version](Environment-Variables#apiversion)). An explicit `on-exit keep;` or
`on-exit withdraw;` always wins, whatever the API.

When the routes are withdrawn:

- If the process replaced a route from the configuration with one for the same prefix,
  the configured route is announced again rather than the prefix going away.
- The same happens when the process is respawned: the new process starts with nothing
  announced, and announces its routes again.
- The last process to announce a prefix owns it. A withdraw from anywhere, or the
  configuration announcing the prefix again, takes it away from the process.

Routes sent from the CLI are never withdrawn this way.

When a process exits, ExaBGP logs whether its routes were kept or withdrawn, and why: the
`on-exit` setting, API 4, API 6, or an API it could not decide.

To keep the routes announced whatever the API:

```ini
process announcer {
    run /etc/exabgp/announce.py;
    encoder text;
    on-exit keep;
}
```

A process using API 6 which announces its routes and then exits on purpose needs
`on-exit keep`, or it should stay running (see [Keep Processes Running](#4-keep-processes-running)).
`exabgp migrate conf` to 6.0 writes `on-exit keep;` in every process block which does not set
`on-exit`, as `--wrap-api` moves the helper to API 6 through the `exabgp migrate api` bridge.

To stop ExaBGP altogether when a process dies, set the environment variable
`exabgp.api.terminate=true`. Every session is closed, so the peers drop every route, and
ExaBGP exits with 1. A process is then not respawned, whatever `respawn` says. Before
6.0.0 this setting had no effect on a process which simply exited.

## Environment and Arguments

ExaBGP passes no per-neighbor information to a process through its environment. The process
inherits the environment ExaBGP was started with, so any `exabgp.*` or `exabgp_*` variable set
when starting ExaBGP is visible to it as well, but nothing describes the neighbors.

Information a program needs about its neighbor, such as the address to use as next hop, is
given to it as arguments on the `run` line:

```ini
process announce-routes {
    run /etc/exabgp/announce-with-args.py 192.0.2.10;
    encoder text;
}
```

### Using Arguments in Python

```python
#!/usr/bin/env python3
# /etc/exabgp/announce-with-args.py

import sys
import time

# The next hop is the first argument on the run line
next_hop = sys.argv[1] if len(sys.argv) > 1 else 'self'

send(f"announce route 198.51.100.0/24 next-hop {next_hop}")  # send() as defined above

while True:
    time.sleep(60)
```

### Using Arguments in Bash

```bash
#!/bin/bash
# /etc/exabgp/announce-with-args.sh

# The next hop is the first argument on the run line
NEXT_HOP="${1:-self}"

echo "Announcing with next hop $NEXT_HOP" >&2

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
send "announce route 198.51.100.0/24 next-hop $NEXT_HOP"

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

The encoder only sets the format of the messages ExaBGP writes to the process. The commands a
process writes are text in both cases, and with `encoder json` ExaBGP writes the messages it
sends the process as one JSON object per line. A route received from a neighbor looks like
this (one line, shortened):

```json
{ "exabgp": "6.0.0", "time": 1790845866.49, "host": "server", "pid": 3065105, "ppid": 3065102, "counter": 1, "type": "update", "neighbor": { "address": { "local": "192.0.2.10", "peer": "192.0.2.1" }, "asn": { "local": 65001, "peer": 65001 }, "router-id": "192.0.2.10", "direction": "in", "message": { "update": { "attribute": { "origin": "igp", "local-preference": 100, "community": [ [ 65001, 100 ] ] }, "announce": { "ipv4 unicast": { "192.0.2.10": [ { "nlri": "198.51.100.0/24" } ] } } } } } }
```

A program which reads these messages is shown in [Monitoring Process](#monitoring-process).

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
        processes [ healthcheck, monitor ];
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
#!/usr/bin/env -S python3 -u
# -u flag makes Python unbuffered (env needs -S to pass python3 an option)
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
uses API 4 or is configured with `on-exit keep` (see [When a Process Exits](#when-a-process-exits-600)).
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
# announce route 198.51.100.0/24 next-hop 192.0.2.10
# then wait for the answer: type done
```

### 8. Monitor Process Health

ExaBGP restarts a process which exits (see `respawn`). Use systemd or supervisor to restart ExaBGP itself if it stops:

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
# "state": "up" for each neighbor with a session; the log line is peer.connected
exabgp run peer show summary
grep peer.connected /var/log/exabgp/exabgp.log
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
# A process inherits ExaBGP's stderr: what it writes there appears wherever
# ExaBGP's own stderr goes (the terminal, or the journal under systemd)
journalctl -u exabgp | grep -i error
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

- [API Overview](API-Overview) - ExaBGP API architecture
- [Text API Reference](Text-API-Reference) - Text API command syntax
- [JSON API Reference](JSON-API-Reference) - JSON API format
- [Configuration Syntax](Configuration-Syntax) - Overall configuration reference
- [Health Checks](Health-Checks) - Health checking patterns
- [Writing API Programs](Writing-API-Programs) - API program development guide

---

