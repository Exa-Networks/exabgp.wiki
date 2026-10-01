# API Overview

**Understanding ExaBGP's STDIN/STDOUT API**

---

## Table of Contents

- [What is the ExaBGP API?](#what-is-the-exabgp-api)
- [Why This API Design?](#why-this-api-design)
- [How It Works](#how-it-works)
- [Targeting Specific Neighbors](#targeting-specific-neighbors)
- [Text vs JSON Encoders](#text-vs-json-encoders)
- [API Versioning (6.0.0+)](#api-versioning-600)
- [API Architecture](#api-architecture)
- [Basic Examples](#basic-examples)
- [Process Lifecycle](#process-lifecycle)
- [Communication Flow](#communication-flow)
- [Command Acknowledgment (ACK Feature)](#command-acknowledgment-ack-feature)
- [Error Handling](#error-handling)
- [Best Practices](#best-practices)
- [Next Steps](#next-steps)

---

## What is the ExaBGP API?

The ExaBGP API is a **simple STDIN/STDOUT interface** that allows your programs to control BGP route announcements and receive BGP updates.

**Key characteristics:**
- **Language-agnostic**: Works with Python, Bash, Ruby, Go, Rust, Node.js, or any language
- **Simple**: No libraries needed - just read/write text or JSON
- **Bidirectional**: Your program sends commands, receives BGP messages
- **Process-based**: ExaBGP spawns your program as a subprocess

**Think of it as:**
```
Your Program ↔ STDIN/STDOUT ↔ ExaBGP ↔ BGP Protocol ↔ Router
```

---

## Why This API Design?

### Philosophy

> "The best API is no API"

ExaBGP uses **UNIX pipes** (STDIN/STDOUT) instead of complex libraries.

**Advantages:**
- ✅ **No dependencies**: Works with any language that can read/write streams
- ✅ **Simple**: `print()` to send commands, `readline()` to receive
- ✅ **Debugging-friendly**: Can test manually with echo/cat
- ✅ **Language-agnostic**: Not tied to Python or any specific ecosystem
- ✅ **Process isolation**: Your program crashes don't affect ExaBGP
- ✅ **Easy integration**: Wrap existing tools without modification

**Compared to alternatives:**
- **Library-based** (e.g., GoBGP's gRPC): Requires language-specific client
- **REST API**: Adds HTTP overhead, state management complexity
- **File-based**: Requires polling, slower updates

**STDIN/STDOUT is:**
- Fast (no network/HTTP overhead)
- Simple (just streams)
- Universal (every language supports it)

---

## How It Works

### Configuration

ExaBGP configuration defines which programs to run:

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    # API configuration
    api {
        processes [ my-program ];
    }
}

process my-program {
    run /etc/exabgp/api/my-program.py;
    encoder text;  # or 'json'
}
```

### Process Startup

When ExaBGP starts:

1. ExaBGP spawns `/etc/exabgp/api/my-program.py` as subprocess
2. ExaBGP connects to program's STDIN/STDOUT
3. Program can now:
   - **Write to STDOUT** → Commands to ExaBGP
   - **Read from STDIN** → BGP messages from ExaBGP

### Communication

```
┌─────────────────────┐
│  Your Program       │
│                     │
│  print("announce    │  STDOUT ──────┐
│    route ...")      │               │
│                     │               ▼
│  for line in stdin: │  STDIN  ◀──────┬─────────┐
│    process(line)    │                │ ExaBGP  │
└─────────────────────┘                │         │
                                       │ BGP     │
                                       │ Speaker │
                                       └────┬────┘
                                            │
                                            │ BGP Protocol
                                            ▼
                                       ┌─────────┐
                                       │ Router  │
                                       └─────────┘
```

---

## Targeting Specific Neighbors

When ExaBGP is configured with **multiple BGP neighbors**, you can use **neighbor selectors** to target specific peers with your API commands.

### Basic Syntax

```
neighbor <ip> [selector-options] <command>
```

**By default, commands apply to all configured neighbors.** Use the `neighbor` keyword to target specific peer(s) instead of broadcasting to all neighbors.

### Quick Examples

```python
# Target single neighbor
print("neighbor 127.0.0.1 announce route 10.0.0.0/24 next-hop self")

# Target all neighbors
print("neighbor * announce route 10.0.0.0/24 next-hop self")

# Target multiple neighbors
print("neighbor 10.0.0.1,10.0.0.2 announce route 10.0.0.0/24 next-hop self")

# Filter by peer ASN
print("neighbor 127.0.0.1 peer-as 65000 announce route 10.0.0.0/24 next-hop self")
```

### Available Selectors

You can use these selectors to differentiate between multiple peers:

- **`neighbor <ip>`** - Required: Target neighbor by IP address
- **`local-ip <ip>`** - Filter by local IP address (when multiple local IPs)
- **`local-as <asn>`** - Filter by local ASN (for multi-AS setups)
- **`peer-as <asn>`** - Filter by peer ASN
- **`router-id <id>`** - Filter by router ID
- **`family-allowed <families>`** - Filter by address family capabilities (e.g., `ipv4-unicast/ipv6-unicast` for multi-session, or `in-open` for single-session)

### Common Use Cases

**Multi-Provider Setup:**
```python
# Announce different routes to different providers
sys.stdout.write("neighbor 10.0.1.1 announce route 100.10.0.0/24 next-hop self as-path [65001 65001]\n")  # Provider A (de-preference)
sys.stdout.flush()

sys.stdout.write("neighbor 10.0.2.1 announce route 100.10.0.0/24 next-hop self\n")  # Provider B (preferred)
sys.stdout.flush()
```

**Geographic Load Balancing:**
```python
# US datacenter announces to US peers with high preference
sys.stdout.write("neighbor 192.168.1.1 announce route 100.10.0.100/32 next-hop self local-preference 200\n")
sys.stdout.flush()

# EU datacenter announces to EU peers with high preference
sys.stdout.write("neighbor 192.168.2.1 announce route 100.10.0.100/32 next-hop self local-preference 200\n")
sys.stdout.flush()
```

**ASN-Based Filtering:**
```python
# Only announce specific routes to peers in AS 65000
sys.stdout.write("neighbor * peer-as 65000 announce route 10.0.0.0/8 next-hop self\n")
sys.stdout.flush()
```

**Address Family Filtering:**
```python
# Send FlowSpec rules only to neighbors with FlowSpec capability
sys.stdout.write("neighbor * family-allowed ipv4-flowspec announce flow route { match { destination 10.0.0.0/8; } then { discard; } }\n")
sys.stdout.flush()

# Target multi-session neighbors with dual-stack capability
sys.stdout.write("neighbor * family-allowed ipv4-unicast/ipv6-unicast announce route 10.0.0.0/24 next-hop self\n")
sys.stdout.flush()
```

### Configuration Example

```ini
# Multiple neighbors sharing one API process
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ my-program ];
    }
}

neighbor 192.168.2.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65002;

    api {
        processes [ my-program ];
    }
}

process my-program {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

With this configuration, `my-program` can selectively announce routes to either neighbor using neighbor selectors.

### Important Notes

- 💡 **Default behavior**: Commands without `neighbor` selector apply to **all configured neighbors**
- 💡 **Selective targeting**: Use `neighbor` keyword to target specific peer(s) instead of all neighbors
- 💡 **Wildcard**: `neighbor *` explicitly targets all configured neighbors (same as default)
- 💡 **Multiple IPs**: Use comma-separated IPs (`neighbor 10.0.0.1,10.0.0.2`) to target multiple specific neighbors
- 💡 **AND Logic**: When combining selectors, all must match (e.g., `neighbor 127.0.0.1 peer-as 65000` requires both IP and ASN to match)
- 💡 **No Match = Silent**: If no neighbor matches your selectors, the command is silently ignored

**For detailed examples and more selector options**, see:
- [API Commands - Neighbor Selectors](API-Commands#neighbor-selectors-targeting-specific-peers)
- [Text API Reference - Neighbor Selectors](Text-API-Reference#neighbor-selectors)

---

## Text vs JSON Encoders

ExaBGP supports two encoding formats: **Text** and **JSON**.

> **⚠️ Important: Commands are ALWAYS text format**
>
> - **Commands you send to ExaBGP (STDOUT):** Always text format (`announce route ...`, `withdraw route ...`)
> - **Messages from ExaBGP (STDIN):** Can be text or JSON based on `encoder` setting
> - The `encoder` setting controls ONLY what format ExaBGP uses when sending messages to your program
> - **You CANNOT send JSON commands to ExaBGP** - all commands must be text

### Text Encoder

**Use case:** Sending commands + receiving simple text messages

**Configuration:**
```ini
process my-program {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

**Format:** Human-readable text commands (bidirectional)

**Example commands (your program → ExaBGP via STDOUT):**
```python
# Commands are ALWAYS text format, regardless of encoder setting
print("announce route 100.10.0.0/24 next-hop 192.0.2.1")
print("withdraw route 100.10.0.0/24")
print("announce flow route { match { destination 100.10.0.0/24; } then { discard; } }")
```

**Pros:**
- ✅ Human-readable (both directions)
- ✅ Easy to test manually
- ✅ Simple for both sending and receiving

**Cons:**
- ❌ Received messages harder to parse programmatically
- ❌ Limited structured data from ExaBGP

---

### JSON Encoder

**Use case:** Receiving BGP updates in structured format (routes, session state)

**Configuration:**
The top-level `process` block starts the helper and selects its encoder. The neighbor's `api` block attaches that helper and selects the events it receives.

```ini
process my-program {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ my-program ];
        neighbor-changes;  # Receive session state changes
        receive {
            parsed;  # Receive parsed BGP messages
            update;  # Receive route updates
        }
    }
}
```

**Format:** JSON lines (one JSON object per line)

**Example message:**
```json
{
  "exabgp": "4.2.25",
  "time": 1699564800.0,
  "type": "update",
  "neighbor": {
    "address": {
      "local": "192.168.1.2",
      "peer": "192.168.1.1"
    },
    "message": {
      "update": {
        "announce": {
          "ipv4 unicast": {
            "100.10.0.0/24": [
              {
                "next-hop": "192.168.1.2"
              }
            ]
          }
        }
      }
    }
  }
}
```

**Pros:**
- ✅ Structured data
- ✅ Easy to parse (every language has JSON support)
- ✅ Complete information

**Cons:**
- ❌ Verbose
- ❌ Harder to read manually

---

### Which Encoder Should You Use?

> **Remember:** The `encoder` setting ONLY affects messages FROM ExaBGP TO your program. Commands from your program to ExaBGP are always text.

**Use `encoder text` when:**
- Only sending commands (announce/withdraw)
- Want simple, human-readable messages from ExaBGP
- Testing manually
- Don't need structured parsing of received messages

**Use `encoder json` when:**
- Receiving BGP updates from router
- Need structured data parsing
- Building complex integrations
- Want easy programmatic parsing of ExaBGP messages

**Can use both (common pattern):**
```ini
# Process 1: Send commands (text)
process announce {
    run /etc/exabgp/api/announce.py;
    encoder text;
}

# Process 2: Receive updates (JSON)
process receive {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    api announce-api {
        processes [ announce ];
    }

    api receive-api {
        processes [ receive ];
        receive {
            parsed;
            update;
        }
    }
}
```

The separate named `api` blocks subscribe only the `receive` helper to incoming updates; the `announce` helper is attached without those subscriptions.

---

## API Versioning (6.0.0+)

ExaBGP 6.0.0 introduces **API versioning** with support for v4 (legacy) and v6 (default) API formats.

### API Versions

| Version | Description | Default In |
|---------|-------------|------------|
| **v6** | JSON-only, new command format | ExaBGP 6.0.0+ |
| **v4** | Legacy, supports text/JSON | ExaBGP 4.x, 5.x (compatible) |

### Checking/Setting API Version

Use the `api version` command to query or change the API version at runtime:

```python
# Query current API version
print("api version", flush=True)
# Response (JSON): {"api-version": 6, "description": "json-only"}

# Switch to v4 legacy mode
print("api version 4", flush=True)

# Switch back to v6 (json-only)
print("api version 6", flush=True)
```

### Command Format Differences

| Action | v4 Format | v6 Format |
|--------|-----------|-----------|
| Announce to all | `announce route ...` | `peer * announce route ...` |
| Announce to specific | `neighbor 1.2.3.4 announce ...` | `peer 1.2.3.4 announce route ...` |
| Withdraw | `withdraw route ...` | `peer * withdraw route ...` |
| Shutdown | `shutdown` | `daemon shutdown` |
| Enable ACK | `enable-ack` | `session ack enable` |
| Disable ACK | `disable-ack` | `session ack disable` |
| Show neighbors | `show neighbor` | `peer show` |
| Show RIB | `show adj-rib in` | `rib show in` |

### JSON Output Differences

Some JSON field names changed between v4/v5 and v6:

| v4/v5 Key | v6 Key | Context |
|-----------|--------|---------|
| `ip` | `prefix` | BGP-LS ip-reachability-tlv (now includes /length) |
| `sr-adj` | `sr-adjs` | BGP-LS adjacency SID (now array) |
| `remote-router-id` | `remote-router-ids` | BGP-LS (now array) |
| `sr_capability_flags` | `sr-capability-flags` | BGP-LS (hyphenated) |

### Backward Compatibility

- **Bridge mode** - Use `exabgp migrate api --exec` to run legacy scripts unchanged
- **Set v4 mode** - Use `api version 4` if your scripts depend on v4 JSON format

### Example: v6 Command Format

```python
#!/usr/bin/env python3
"""ExaBGP 6.0.0 v6 API format example"""
import sys

# v6 format: target comes first
sys.stdout.write("peer * announce route 10.0.0.0/24 next-hop self\n")
sys.stdout.flush()

# Target specific peer
sys.stdout.write("peer 192.168.1.1 announce route 10.0.1.0/24 next-hop self\n")
sys.stdout.flush()

# Withdraw from all peers
sys.stdout.write("peer * withdraw route 10.0.0.0/24\n")
sys.stdout.flush()
```

---

## API Architecture

### Components

```
┌──────────────────────────────────────────────────────┐
│                   Your Program(s)                    │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │  announce.py │  │  receive.py  │  │ health.py  │ │
│  │  (text)      │  │  (json)      │  │ (text)     │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬─────┘ │
│         │ STDOUT          │ STDIN           │ STDOUT│
└─────────┼─────────────────┼─────────────────┼───────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌──────────────────────────────────────────────────────┐
│                      ExaBGP                          │
│                                                      │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────┐ │
│  │  Process    │   │   BGP State  │   │  Route   │ │
│  │  Manager    │   │   Machine    │   │  Manager │ │
│  └─────────────┘   └──────────────┘   └──────────┘ │
└──────────────────────────┬───────────────────────────┘
                           │ BGP Protocol
                           ▼
                     ┌──────────┐
                     │  Router  │
                     └──────────┘
```

### Process Manager

- **Spawns** your programs as subprocesses
- **Monitors** process health (restarts if crashed)
- **Routes** commands from STDOUT to BGP engine
- **Sends** BGP messages to process STDIN

### Command Flow

```
1. Your program: print("announce route 100.10.0.0/24 next-hop self")
2. Process writes to STDOUT
3. ExaBGP reads from process STDOUT
4. ExaBGP parses command
5. ExaBGP generates BGP UPDATE message
6. ExaBGP sends UPDATE to router via TCP 179
7. Router installs route in RIB/FIB
```

### Update Flow

```
1. Router sends BGP UPDATE to ExaBGP
2. ExaBGP receives UPDATE
3. ExaBGP parses BGP message
4. ExaBGP converts to JSON (if encoder json)
5. ExaBGP writes JSON to process STDIN
6. Your program reads from STDIN
7. Your program processes the update
```

---

## Basic Examples

The programs below read ExaBGP's answer after each command they write, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

### Example 1: Simple Route Announcement (Python)

```python
#!/usr/bin/env python3
"""
announce.py - Announce static routes
"""
import sys
import time


def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + '\n')
    sys.stdout.flush()  # CRITICAL: Must flush!
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == 'done':
            return True
        if answer == 'error':
            return False


# Wait for ExaBGP to be ready
time.sleep(2)

# Announce routes
routes = [
    "100.10.0.0/24",
    "100.20.0.0/24",
]

for route in routes:
    if not send(f"announce route {route} next-hop self"):
        sys.stderr.write(f"ExaBGP refused {route}\n")

# Keep process alive
while True:
    time.sleep(60)
```

**Configuration:**
```ini
process announce {
    run /etc/exabgp/api/announce.py;
    encoder text;
}
```

---

### Example 2: Health Check

Announcing a route only while a service is healthy is what the health checker shipped with ExaBGP does, so no program needs to be written:

```ini
process healthcheck {
    run exabgp healthcheck --cmd "nc -z 100.10.0.100 80" --ip 100.10.0.100/32 --withdraw-on-down --no-ip-setup;
    encoder text;
}
```

The [Healthcheck](Healthcheck-Module) page describes every option of the checker, which here announces `100.10.0.100/32` once port 80 has answered three checks in a row and withdraws it after three failures.

---

### Example 3: Receive BGP Updates (Python)

```python
#!/usr/bin/env python3
"""
receive.py - Process incoming BGP updates
"""
import sys
import json

while True:
    line = sys.stdin.readline().strip()
    if not line:
        break

    try:
        msg = json.loads(line)

        # Route announcement
        if msg['type'] == 'update':
            if 'update' in msg['neighbor']['message']:
                update = msg['neighbor']['message']['update']

                # New routes announced
                if 'announce' in update:
                    if 'ipv4 unicast' in update['announce']:
                        routes = update['announce']['ipv4 unicast']
                        for prefix, attrs in routes.items():
                            nexthop = attrs[0]['next-hop']
                            print(f"[RECEIVED] {prefix} via {nexthop}", file=sys.stderr)

                # Routes withdrawn
                if 'withdraw' in update:
                    if 'ipv4 unicast' in update['withdraw']:
                        for prefix in update['withdraw']['ipv4 unicast'].keys():
                            print(f"[WITHDRAWN] {prefix}", file=sys.stderr)

        # Session state change
        elif msg['type'] == 'state':
            state = msg['neighbor']['state']
            print(f"[STATE] BGP session: {state}", file=sys.stderr)

    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
```

**Configuration:**
```ini
process receive {
    run /etc/exabgp/api/receive.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ receive ];
        neighbor-changes;
        receive {
            parsed;
            update;
        }
    }
}
```

---

### Example 4: Bash Script

```bash
#!/bin/bash
# announce.sh - Announce routes from bash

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

# Wait for ExaBGP
sleep 2

# Announce routes
send "announce route 100.10.0.0/24 next-hop self"
send "announce route 100.20.0.0/24 next-hop self"

# Keep running
while true; do
    sleep 60
done
```

---

### Example 5: Go Program

```go
package main

import (
    "bufio"
    "fmt"
    "os"
    "time"
)

var answers = bufio.NewScanner(os.Stdin)

// send writes one command, then reads lines until ExaBGP answers it.
func send(command string) bool {
    fmt.Println(command) // os.Stdout is not buffered
    for answers.Scan() {
        switch answers.Text() {
        case "done":
            return true
        case "error":
            return false
        }
    }
    os.Exit(0) // ExaBGP closed the pipe: it is stopping
    return false
}

func main() {
    // Wait for ExaBGP
    time.Sleep(2 * time.Second)

    // Announce routes
    routes := []string{
        "100.10.0.0/24",
        "100.20.0.0/24",
    }

    for _, route := range routes {
        if !send("announce route " + route + " next-hop self") {
            fmt.Fprintf(os.Stderr, "ExaBGP refused %s\n", route)
        }
    }

    // Keep alive
    for {
        time.Sleep(60 * time.Second)
    }
}
```

---

## Process Lifecycle

### 1. Startup

1. ExaBGP starts
2. Reads configuration file
3. Spawns process(es) defined in `process` blocks
4. Connects to process STDIN/STDOUT
5. Waits for BGP session to establish

**Your program should:**
- Sleep 2-5 seconds to wait for BGP session
- Send initial announcements
- Enter main loop

### 2. Running

**Your program:**
- Continuously runs (infinite loop or event-driven)
- Writes commands to STDOUT when needed
- Reads messages from STDIN if receiving updates
- Flushes STDOUT after each write

**ExaBGP:**
- Monitors process (checks if still running)
- Routes commands to BGP engine
- Sends BGP updates to process

### 3. Shutdown

**Graceful shutdown (SIGTERM):**
1. ExaBGP receives SIGTERM
2. ExaBGP sends SIGTERM to all processes
3. Processes should exit cleanly
4. ExaBGP closes BGP sessions (sends NOTIFICATION)
5. ExaBGP exits

**Process crash:**
1. Process exits/crashes
2. ExaBGP detects (broken pipe or process exit)
3. ExaBGP can restart process (if `respawn` enabled)

**Configuration for auto-restart:**
```ini
process my-program {
    run /etc/exabgp/api/my-program.py;
    encoder text;
}
```

ExaBGP automatically respawns crashed processes.

---

## Communication Flow

### Sending Commands (STDOUT → ExaBGP)

```python
# WRONG - Not flushed, nothing happens
print("announce route 100.10.0.0/24 next-hop self")

# CORRECT - Flushed, ExaBGP receives it
sys.stdout.write("announce route 100.10.0.0/24 next-hop self\n")
sys.stdout.flush()

# ALSO CORRECT - Print and flush
print("announce route 100.10.0.0/24 next-hop self")
sys.stdout.flush()

# ALSO CORRECT - Unbuffered mode
print("announce route 100.10.0.0/24 next-hop self", flush=True)
```

**Critical:** Always flush STDOUT, or use unbuffered mode:
```bash
python3 -u /etc/exabgp/api/announce.py
```

---

### Receiving Messages (STDIN ← ExaBGP)

```python
# Read lines forever
while True:
    line = sys.stdin.readline()
    if not line:
        break  # EOF
    process(line)
```

**Message types (JSON):**
- `type: "state"` - BGP session state changes
- `type: "update"` - Route announcements/withdrawals
- `type: "notification"` - BGP errors
- `type: "keepalive"` - Keepalive messages

---

## Command Acknowledgment (ACK Feature)

ExaBGP answers each command a program writes with one line on the program's standard input: `done` when it accepted the command, or `error` when it did not. An `error` may be preceded by a line starting with `error:` which gives the reason. The answers are plain text in 4.x, 5.x and 6.0, whatever the `encoder` of the process, so a program never receives them as JSON.

A program has to read these answers. In 5.x and 4.x, ExaBGP blocks once the 64 KiB pipe to the program is full, and stops doing anything else, its BGP sessions included, until the program reads. In 6.0 the unread answers accumulate in ExaBGP's memory without limit. Reading them also tells the program whether each command worked.

A program which has no use for the answers can turn them off by writing one of these commands:

| 6.0 | 5.x | Effect |
|-----|-----|--------|
| `session ack disable` | `disable-ack` | Answers this command with a last `done`, then sends no more answers |
| `session ack silence` | `silence-ack` | Sends no more answers, starting with this command, and errors are silenced too |
| `session ack enable` | `enable-ack` | Sends answers again, starting with `done` for this command |

Setting `exabgp.api.ack=false` turns the answers off for every program, and it is the only way to do so in 4.x. A shell `export` needs the underscore form, `export exabgp_api_ack=false`, while the dotted form only works as `env exabgp.api.ack=false exabgp ...`.

[Reading the answers](Writing-API-Programs#reading-the-answers) shows how a program reads them, with templates in Python, shell and Go.

---

## Error Handling

### Command Errors (When ACK is Disabled)

**ExaBGP logs errors but continues:**

```python
# Invalid command (when ACK is disabled)
print("announce route 100.10.0.0/24")  # Missing next-hop
```

**ExaBGP log:**
```
ERROR:    Could not parse command: announce route 100.10.0.0/24
```

**Your program won't know unless you monitor logs.**

---

### Command Errors (When ACK is Enabled - Default)

**ExaBGP sends error response:**

```python
# Invalid command (with ACK enabled - the default)
sys.stdout.write("announce route 100.10.0.0/24\n")  # Missing next-hop
sys.stdout.flush()

# Wait for response
ready, _, _ = select.select([sys.stdin], [], [], 5.0)
if ready:
    response = sys.stdin.readline().strip()
    if response == "error":
        sys.stderr.write("[ERROR] Command rejected by ExaBGP\n")
        # Check ExaBGP logs for details
```

**Your program knows immediately that the command failed.**

---

### Process Crashes

**If your program crashes:**
1. ExaBGP detects (broken pipe)
2. ExaBGP logs error
3. ExaBGP restarts process automatically

**Best practice:**
```python
try:
    main_loop()
except Exception as e:
    sys.stderr.write(f"[ERROR] {e}\n")
    sys.exit(1)
```

---

### BGP Session Failures

**If BGP session drops:**
- ExaBGP continues running
- Your process continues running
- Commands are queued until session re-establishes

**Receive updates about session state:**
```python
if msg['type'] == 'state':
    if msg['neighbor']['state'] == 'down':
        # Session dropped - stop announcing?
        pass
```

---

## Best Practices

### 1. Always Flush STDOUT

```python
sys.stdout.flush()  # After every write
```

Or use unbuffered mode:
```python
#!/usr/bin/env python3 -u
```

### 2. Wait for BGP Session

```python
time.sleep(2)  # Give ExaBGP time to establish session
```

### 3. Keep Process Alive

```python
while True:
    time.sleep(60)  # Don't exit immediately
```

### 4. Use Structured Logging

```python
import sys

def log(message):
    sys.stderr.write(f"[{time.time()}] {message}\n")

log("Service UP - announced route")
```

ExaBGP does not read a program's STDERR: it goes wherever ExaBGP's own standard error goes, the terminal or the service manager's journal.

### 5. Handle Errors Gracefully

```python
try:
    result = check_service()
except Exception as e:
    log(f"Health check error: {e}")
    # Assume down on error
    result = False
```

### 6. Use State Tracking

```python
announced = False

if should_announce and not announced:
    announce()
    announced = True
elif not should_announce and announced:
    withdraw()
    announced = False
```

Avoids redundant announcements.

### 7. Validate Commands

```python
def announce_route(prefix, nexthop="self"):
    if not is_valid_prefix(prefix):
        log(f"Invalid prefix: {prefix}")
        return
    sys.stdout.write(f"announce route {prefix} next-hop {nexthop}\n")
    sys.stdout.flush()
```

---

## Next Steps

### Detailed References

- **[Text API Reference](Text-API-Reference)** - All text commands
- **[JSON API Reference](JSON-API-Reference)** - JSON message format
- **[API Commands](API-Commands)** - Complete command reference
- **[Writing API Programs](Writing-API-Programs)** - Best practices guide
- **[Production Best Practices](Production-Best-Practices)** - Production deployment

### Examples

- **[Quick Start](Quick-Start)** - Basic examples
- **[High Availability](Service-High-Availability)** - Health check patterns
- **[DDoS Mitigation](DDoS-Mitigation)** - FlowSpec automation

### Configuration

- **[Configuration Syntax](Configuration-Syntax)** - Process configuration
- **[Environment Variables](Environment-Variables)** - API environment

---

**Ready to dive deeper?** Continue to [Text API Reference](Text-API-Reference) →

---

