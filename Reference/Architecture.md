# ExaBGP Architecture

**Deep-dive into ExaBGP's internal architecture and design**

This document provides a comprehensive technical overview of how ExaBGP works internally, its design principles, component architecture, and code organization.

---

## Table of Contents

- [Overview](#overview)
- [Core Design Principles](#core-design-principles)
- [High-Level Architecture](#high-level-architecture)
- [Component Architecture](#component-architecture)
- [BGP Protocol Implementation](#bgp-protocol-implementation)
- [Process and API Architecture](#process-and-api-architecture)
- [Code Organization](#code-organization)
- [Extension Points](#extension-points)
- [Performance Considerations](#performance-considerations)
- [Version Differences](#version-differences)

---

## Overview

ExaBGP is a **pure BGP protocol implementation** designed for programmable network automation. Unlike traditional BGP implementations (BIRD, FRRouting, Cisco IOS), ExaBGP does NOT manipulate routing tables or forward packets.

### What ExaBGP IS
- ✅ Complete BGP-4 protocol implementation (RFC 4271)
- ✅ Support for 55+ BGP RFCs and extensions
- ✅ API for dynamic route control
- ✅ Multiprotocol BGP (IPv4, IPv6, VPN, FlowSpec, EVPN, BGP-LS)
- ✅ Language-agnostic external process integration

### What ExaBGP is NOT
- ❌ Does NOT select best paths (it keeps the routes it sends and receives, its Adj-RIBs, but has no Loc-RIB)
- ❌ Does NOT manipulate FIB (Forwarding Information Base)
- ❌ Does NOT forward packets
- ❌ Does NOT run IGP protocols (OSPF, IS-IS)
- ❌ Does NOT modify kernel routing tables

**Key Insight:** ExaBGP **speaks** the BGP protocol. External processes **decide** what to announce. The OS kernel or other software **performs** forwarding.

---

## Core Design Principles

### 1. Separation of Concerns

```
┌────────────────────────────────────────────────────┐
│  Business Logic (Health Checks, DDoS Detection)    │  ← Your Code
├────────────────────────────────────────────────────┤
│  BGP Protocol (Session Management, Messages)       │  ← ExaBGP
├────────────────────────────────────────────────────┤
│  Route Installation (ip route add, FRR, BIRD)      │  ← External Tools
├────────────────────────────────────────────────────┤
│  Packet Forwarding (Kernel, Hardware)              │  ← OS/Hardware
└────────────────────────────────────────────────────┘
```

**Rationale:**
- **Focus:** ExaBGP focuses on BGP protocol correctness
- **Flexibility:** Business logic in any language
- **Simplicity:** No complex routing policy language
- **Security:** Reduced attack surface (no kernel modifications)

---

### 2. API-First Architecture

Everything is controlled via **STDIN/STDOUT pipes** between ExaBGP and external processes.

**Command Flow:**
```
External Process → STDOUT → ExaBGP STDIN → BGP UPDATE → Neighbor Router
```

**Message Flow:**
```
Neighbor Router → BGP UPDATE → ExaBGP → Process STDIN → External Process
```

**Advantages:**
- Language-agnostic (Python, Shell, Go, Rust, etc.)
- Simple integration (just read/write text)
- No complex SDKs or libraries required
- Easy testing (pipe commands manually)

---

### 3. No RIB/FIB Manipulation

**Traditional BGP Implementation:**
```
BGP Peer → Receive Route → Update RIB → Select Best → Install in FIB → Forward Packets
```

**ExaBGP:**
```
BGP Peer → Receive Route → Send to External Process → [External Process Decides]
```

**Why?**
- **Flexibility:** External process can use any routing logic
- **Simplicity:** No complex route selection algorithm
- **Integration:** Easy to integrate with existing routing systems
- **Separation:** BGP protocol separate from routing policy

**Implication:** If you want routes installed in the kernel, **you** must write code to call `ip route add`.

**See also:** [RFC Support - No RIB/FIB Manipulation](RFC-Information)

---

## High-Level Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                      External Processes                          │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │ Health Check │  │ DDoS Detect  │  │ Custom Logic │            │
│  │   (Python)   │  │   (Shell)    │  │    (Go)      │            │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘            │
│         │ STDOUT          │ STDOUT          │ STDOUT             │
│         │ Commands        │ Commands        │ Commands           │
└─────────┼─────────────────┼─────────────────┼────────────────────┘
          ▼                 ▼                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                          ExaBGP Core                             │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                    Process Manager                         │  │
│  │  • Launch/monitor external processes                       │  │
│  │  • Manage STDIN/STDOUT pipes                               │  │
│  │  • Restart crashed processes                               │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌────────────────┐  ┌──────────────┐  ┌────────────────────┐    │
│  │     Parser     │  │   Encoder    │  │   Configuration    │    │
│  │  (Commands)    │  │ (JSON/Text)  │  │     Parser         │    │
│  └────────────────┘  └──────────────┘  └────────────────────┘    │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                  BGP Protocol Engine                       │  │
│  │                                                            │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │  │
│  │  │   Neighbor   │  │   Message    │  │   Capability     │  │  │
│  │  │  Management  │  │   Builder    │  │   Negotiation    │  │  │
│  │  └──────────────┘  └──────────────┘  └──────────────────┘  │  │
│  │                                                            │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │  │
│  │  │   FSM        │  │   Timer      │  │   Attribute      │  │  │
│  │  │ (RFC 4271)   │  │  Management  │  │   Handling       │  │  │
│  │  └──────────────┘  └──────────────┘  └──────────────────┘  │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────┬────────────────────────────────────────────────────┘
              │ TCP Port 179
              │ BGP Protocol
              ▼
┌──────────────────────────────────────────────────────────────────┐
│                      BGP Neighbor (Router)                       │
│         (Cisco, Juniper, Arista, FRRouting, BIRD, etc.)          │
└──────────────────────────────────────────────────────────────────┘
```

---

## Component Architecture

### Process Manager

**Purpose:** Manage external processes that control ExaBGP via API.

**Responsibilities:**
1. **Launch processes** - Fork configured processes at startup
2. **Monitor health** - Detect crashed processes
3. **Auto-restart** - Restart failed processes (configurable)
4. **Pipe management** - Establish STDIN/STDOUT pipes
5. **Clean shutdown** - Terminate processes on ExaBGP shutdown

**Configuration Example:**
```ini
process healthcheck {
    run python3 -m exabgp healthcheck --cmd "curl http://localhost";
    encoder text;
}

process ddos-detect {
    run /etc/exabgp/scripts/ddos-detect.py;
    encoder json;
}
```

**Process Lifecycle:**

```
ExaBGP Startup
    ↓
Read Configuration
    ↓
For Each Configured Process:
    ↓
    Fork Process → Create Pipes → Monitor
    ↓
Process Running ←──┐
    ↓              │
Process Crash?     │
    ↓ Yes          │
Auto-restart ──────┘
    ↓ No
Continue
```

**See also:** [Process Configuration](Process)

---

### Command Parser

**Purpose:** Parse commands from external processes and execute them.

**Input:** STDOUT from external processes
**Output:** Internal command queue

**Format:** text commands, one per line, whatever the encoder of the process

**Command Example:**
```python
announce route 10.0.0.0/24 next-hop 192.0.2.1 community [65001:100]
withdraw route 10.0.0.0/24
announce flow route { match { source 10.0.0.0/8; } then { discard; } }
shutdown
```

ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

**Parsing Flow:**

```
External Process STDOUT
    ↓
Read Line
    ↓
Parse Command
    ↓
Validate Syntax
    ↓
Queue for Execution
    ↓
Execute Command
    ↓
Send answer (done or error)
```

**See also:** [Text API Reference](Text-API-Reference), [JSON API Reference](JSON-API-Reference)

---

### Encoder

**Purpose:** Format received BGP messages for external processes.

**Input:** BGP messages from neighbors
**Output:** Formatted messages to process STDIN

**Text Format:**
```
neighbor 192.0.2.1 receive update start
neighbor 192.0.2.1 receive update announced 10.0.0.0/24 next-hop 192.0.2.1 origin igp as-path [ 65001 65002 ] community 65001:100
neighbor 192.0.2.1 receive update end
```

**JSON Format** (ExaBGP 6.0, one line, shown indented):
```json
{
  "exabgp": "6.0.0",
  "time": 1790846926.31,
  "host": "server",
  "pid": 3233650,
  "ppid": 3233648,
  "counter": 3,
  "type": "update",
  "neighbor": {
    "address": {"local": "192.0.2.2", "peer": "192.0.2.1"},
    "asn": {"local": 65000, "peer": 65001},
    "router-id": "192.0.2.2",
    "direction": "receive",
    "message": {
      "update": {
        "attribute": {
          "origin": "igp",
          "as-path": {"0": {"element": "as-sequence", "value": [65001, 65002]}},
          "community": [[65001, 100]]
        },
        "announce": {
          "ipv4 unicast": {
            "192.0.2.1": [{"nlri": "10.0.0.0/24"}]
          }
        }
      }
    },
    "negotiated": {
      "message_size": 65535, "hold_time": 180, "asn4": true, "multisession": false,
      "operational": false, "refresh": "absent", "families": ["ipv4 unicast"],
      "nexthop": [], "add_path": {"send": [], "receive": []}
    }
  }
}
```

**Message Types Encoded** (the JSON `type`):
- `update` - Route announcements/withdrawals
- `open` - BGP OPEN message
- `notification` - BGP NOTIFICATION (errors)
- `keepalive` - BGP KEEPALIVE
- `refresh` - Route refresh request
- `operational` - Operational messages
- `state` - Session state changes (`connected`, `up`, `down`)
- `negotiated` - What the OPEN messages negotiated
- `fsm` - Changes of the state machine
- `signal` - Signals ExaBGP received

**See also:** [API Overview](API-Overview)

---

### Configuration Parser

**Purpose:** Parse ExaBGP configuration file.

**Syntax:** hierarchical blocks with semicolon terminated directives (the INI style
`[exabgp.api]` syntax belongs to the environment file, not to the configuration file)

**Example:**
```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
        ipv4 flow;
    }

    static {
        route 10.0.0.0/24 next-hop 192.0.2.1;
    }

    api {
        processes [ healthcheck ];
    }
}

process healthcheck {
    run python3 -m exabgp healthcheck;
    encoder text;
}
```

**Parsing Features:**
- Template inheritance
- Syntax validation

**See also:** [Configuration Syntax](Configuration-Syntax)

---

## BGP Protocol Implementation

### BGP Finite State Machine (FSM)

**RFC 4271** - ExaBGP implements the complete BGP-4 FSM.

**States:**

```
┌──────┐
│ Idle │ ← Initial state, session not established
└───┬──┘
    │ Start event (configured neighbor)
    ▼
┌─────────┐
│ Connect │ ← Initiating TCP connection
└────┬────┘
     │ TCP connection established
     ▼
┌──────────┐
│OpenSent  │ ← OPEN message sent, waiting for peer OPEN
└────┬─────┘
     │ Received valid OPEN message
     ▼
┌─────────────┐
│OpenConfirm  │ ← OPEN confirmed, waiting for KEEPALIVE
└──────┬──────┘
       │ Received KEEPALIVE
       ▼
┌─────────────┐
│Established  │ ← Session established, exchanging routes
└─────────────┘
```

**State Transitions:**
- **Idle → Connect** - Configuration loaded
- **Connect → OpenSent** - TCP connection established
- **OpenSent → OpenConfirm** - Valid OPEN received
- **OpenConfirm → Established** - KEEPALIVE received
- **Established → Idle** - Error, NOTIFICATION, or manual shutdown

**See also:** [BGP State Machine](BGP-State-Machine)

---

### BGP Message Types

ExaBGP implements all BGP-4 message types:

#### 1. OPEN Message

**Purpose:** Session establishment and capability negotiation

**Fields:**
- Version (always 4)
- AS Number (16-bit or 32-bit)
- Hold Time
- BGP Identifier (Router ID)
- Optional Parameters (capabilities)

**Capabilities Negotiated:**
- Multiprotocol Extensions (IPv6, VPN, FlowSpec, etc.)
- 4-byte ASN Support
- ADD-PATH
- Graceful Restart
- Route Refresh
- Extended Message Support

**See also:** [Capabilities](Capabilities)

---

#### 2. UPDATE Message

**Purpose:** Route announcements and withdrawals

**Structure:**
```
┌────────────────────────────────────┐
│ Withdrawn Routes Length (2 bytes)  │
├────────────────────────────────────┤
│ Withdrawn Routes (variable)        │
├────────────────────────────────────┤
│ Path Attributes Length (2 bytes)   │
├────────────────────────────────────┤
│ Path Attributes (variable)         │
│  - ORIGIN                          │
│  - AS_PATH                         │
│  - NEXT_HOP                        │
│  - LOCAL_PREF                      │
│  - COMMUNITY                       │
│  - etc.                            │
├────────────────────────────────────┤
│ NLRI (Network Layer Reachability)  │
│  - Prefix length + IP prefix       │
└────────────────────────────────────┘
```

**Multiprotocol (MP-BGP):**
For non-IPv4 unicast, routes are carried in MP_REACH_NLRI and MP_UNREACH_NLRI attributes.

**See also:** [Attribute Reference](Attribute-Reference)

---

#### 3. NOTIFICATION Message

**Purpose:** Error reporting and session termination

**Error Codes:**
1. Message Header Error
2. OPEN Message Error
3. UPDATE Message Error
4. Hold Timer Expired
5. Finite State Machine Error
6. Cease

**Subcodes:** Specific error within each code

**See also:** [Debugging Guide](Debugging)

---

#### 4. KEEPALIVE Message

**Purpose:** Session maintenance

**Frequency:** Sent every (hold-time / 3) seconds, jittered by a random factor between 0.75 and 1 (RFC 4271 section 10)

**Format:** Empty message (header only)

---

#### 5. ROUTE-REFRESH Message

**Purpose:** Request re-advertisement of routes (RFC 2918)

**Use Case:** Policy changes without session reset

---

### Message Builder

**Purpose:** Construct BGP UPDATE messages from API commands.

**Flow:**
```
API Command
    ↓
Parse Attributes
    ↓
Validate Syntax
    ↓
Build BGP Attributes
    ↓
Construct UPDATE Message
    ↓
Send to Neighbor
```

**Attribute Encoding:**
- Type-Length-Value (TLV) format
- Flags: Optional/Well-Known, Transitive/Non-Transitive, Partial, Extended
- Correct byte ordering (network byte order)

**Address Family Support:**
- IPv4 Unicast (traditional NLRI)
- IPv6, VPN, FlowSpec, EVPN, BGP-LS (MP_REACH_NLRI)

**See also:** [Address Families](Address-Families-Overview)

---

### Neighbor Management

**Purpose:** Manage BGP sessions with configured neighbors.

**Per-Neighbor State:**
- TCP connection
- BGP FSM state
- Hold timer / Keepalive timer
- Capabilities negotiated
- Session statistics

**Capabilities Negotiation:**
```
Local Capabilities ∩ Peer Capabilities = Negotiated Capabilities
```

**Timer Management:**
- **Hold Timer:** Countdown from hold-time, reset on UPDATE/KEEPALIVE
- **Keepalive Timer:** Trigger KEEPALIVE every (hold-time / 3), jittered by a factor between 0.75 and 1, restarted by every KEEPALIVE or UPDATE sent (RFC 4271 8.2.2)

---

### Capability Negotiation

**Purpose:** Agree on optional BGP features during OPEN exchange.

**Common Capabilities:**
- **Multiprotocol Extensions (RFC 4760)** - AFI/SAFI support
- **4-byte ASN (RFC 4893)** - 32-bit AS numbers
- **ADD-PATH (RFC 7911)** - Multiple paths per prefix
- **Graceful Restart (RFC 4724)** - Forwarding preservation
- **Route Refresh (RFC 2918)** - Route re-advertisement
- **Extended Message (RFC 8654)** - Messages > 4096 bytes

**Negotiation Process:**
1. Local ExaBGP advertises capabilities in OPEN
2. Peer advertises capabilities in OPEN
3. Intersection of capabilities is used
4. Unsupported capabilities are ignored

**See also:** [Capabilities](Capabilities), [RFC Compliance](RFC-Information)

---

## Process and API Architecture

### API Communication Model

**Bi-directional pipes:**

```
┌────────────────┐
│ External       │
│ Process        │
│                │
│ stdin  stdout  │
└───▲────────┬───┘
    │        │
    │        │ Commands
    │        ▼
┌───┴────────▼───┐
│   ExaBGP       │
│                │
│  BGP Messages  │
└────────────────┘
```

**External Process Perspective:**
- **Read from STDIN** - Receive BGP messages from ExaBGP
- **Write to STDOUT** - Send commands to ExaBGP
- **Flush after write** - Critical for real-time communication

**ExaBGP Perspective:**
- **Read from Process STDOUT** - Receive commands
- **Write to Process STDIN** - Send BGP messages

---

### Command Acknowledgment (ACK)

ExaBGP answers each command a process writes with one line on the process's STDIN: `done` when it accepted the command, or `error` when it did not, and an `error` may be preceded by a line giving the reason: `error: <reason>` for an API 4 program, `{"error": "<reason>"}` for an API 6 one. `done` and `error` are plain text in 4.x, 5.x and 6.0, whatever the encoder. The process has to read them: in 5.x and 4.x ExaBGP blocks once the 64 KiB pipe is full and stops doing anything, BGP sessions included, and in 6.0 the unread answers accumulate in ExaBGP's memory without limit.

**Example Flow:**
```python
import sys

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

# Send command and read its answer
if not send("announce route 10.0.0.0/24 next-hop 192.0.2.1"):
    sys.exit(1)  # Command failed
```

ExaBGP 6.0 writes this command with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

**See also:** [Reading the answers](Writing-API-Programs#reading-the-answers), [API Overview - ACK Feature](API-Overview#command-acknowledgment-ack-feature)

---

### Event Loop Architecture

**ExaBGP uses a polling-based event loop (reactor pattern).** The diagram and details below
describe 5.x. In 6.0 the loop runs on Python's asyncio: each peer is an asyncio task, the
process pipes are watched by the asyncio event loop, and the main loop still checks its timers
on each iteration.

```
┌────────────────────────────────┐
│        Event Loop              │
│                                │
│  ┌──────────────────────────┐  │
│  │ Loop with Small Sleep    │  │
│  │  - Select() for I/O      │  │
│  │    • TCP sockets         │  │
│  │    • Process pipes       │  │
│  │  - Check Timers          │  │
│  │    • Hold timer          │  │
│  │    • Keepalive timer     │  │
│  └──────────────────────────┘  │
│                                │
│  Loop Iteration:               │
│    ├─ Select(timeout) for I/O  │
│    ├─ TCP Data? → Process BGP  │
│    ├─ Process Data? → Parse    │
│    ├─ Check Timers → Action    │
│    ├─ Sleep briefly            │
│    └─ Repeat                   │
└────────────────────────────────┘
```

**Implementation Details:**
- **I/O:** Uses `select()` for non-blocking socket/pipe I/O (5.x)
- **Timers:** Implemented as **loop-based polling** - not event-driven
  - Each iteration checks if timers have expired
  - Small sleep between iterations (reduces CPU usage)
  - Not using timer file descriptors (timerfd) or true event-driven timers
- **Single-threaded:** Simplicity, no locking required
- **Non-blocking I/O:** Efficient resource usage

**Why Polling for Timers?**
- Simplicity: No platform-specific timer APIs
- Portability: Works consistently across OS platforms
- Sufficient: BGP timers are typically seconds/minutes (not milliseconds)

---

## Code Organization

### Directory Structure

**Main codebase location:** `/src/exabgp/`

```
src/exabgp/
├── application/           # ExaBGP main application entry point
├── bgp/                   # BGP protocol implementation
│   ├── message/          # BGP message types (OPEN, UPDATE, etc.)
│   │   ├── open/         # OPEN message and capabilities
│   │   ├── update/       # UPDATE message and attributes
│   │   ├── notification.py # NOTIFICATION messages
│   │   └── refresh.py    # ROUTE-REFRESH
│   ├── neighbor/         # Neighbor settings
│   └── fsm.py            # Finite State Machine
├── configuration/         # Configuration parsing
│   ├── grammar/          # The configuration grammar (6.0)
│   ├── neighbor/         # Neighbor configuration
│   └── process/          # Process configuration
├── protocol/              # Protocol utilities
│   ├── ip/               # IP address handling
│   └── family.py         # AFI/SAFI definitions
├── reactor/               # Event loop (reactor pattern)
│   ├── loop.py           # Main event loop
│   ├── peer/             # BGP session with one peer
│   ├── api/              # API (process communication)
│   └── network/          # Network I/O
├── rib/                   # Adj-RIB-In/Out (limited use)
└── version.py             # Version information
```

**Key Modules:**

| Module | Purpose |
|--------|---------|
| `application/` | Main entry point, CLI |
| `bgp/message/` | BGP message encoding/decoding |
| `bgp/neighbor/` | Neighbor settings |
| `reactor/peer/` | BGP session with one peer |
| `configuration/` | Config file parsing |
| `reactor/` | Event loop and I/O |
| `protocol/` | Protocol utilities |

---

### Key Classes

#### Neighbor and Peer
**Files:** `src/exabgp/bgp/neighbor/neighbor.py`, `src/exabgp/reactor/peer/peer.py`

**Responsibilities:**
- `Neighbor` holds what the configuration says about one peer
- `Peer` manages the BGP session with that peer: the TCP connection, the FSM state, the
  negotiated capabilities and the timers

---

#### Message
**File:** `src/exabgp/bgp/message/`

**Hierarchy:**
```
Message (abstract)
├── Open
├── Update
├── Notification
├── KeepAlive
├── RouteRefresh
└── Operational
```

**Responsibilities:**
- Encode BGP messages to wire format
- Decode received BGP messages
- Validate message correctness

---

#### Attribute
**File:** `src/exabgp/bgp/message/update/attribute/`

**Supported Attributes:**
- ORIGIN, AS_PATH, NEXT_HOP
- LOCAL_PREF, MED
- COMMUNITY, EXTENDED_COMMUNITY, LARGE_COMMUNITY
- MP_REACH_NLRI, MP_UNREACH_NLRI
- ORIGINATOR_ID, CLUSTER_LIST
- And 20+ more

**See also:** [Attribute Reference](Attribute-Reference)

---

#### Reactor (Event Loop)
**File:** `src/exabgp/reactor/loop.py`

**Responsibilities:**
- Event-driven I/O multiplexing
- Process BGP messages from neighbors
- Process commands from external processes
- Manage timers
- Handle signals (reload, shutdown)

---

## Extension Points

ExaBGP is designed to be extended. Here are the main extension points:

### 1. Custom Address Families

**Add support for new AFI/SAFI combinations:**

1. Define AFI/SAFI in `src/exabgp/protocol/family.py`
2. Implement NLRI encoding/decoding
3. Add configuration parser support
4. Add API command support

**Example:** SRv6 Mobile User Plane (MUP) was added this way.

---

### 2. Custom Attributes

**Add support for new BGP attributes:**

1. Implement attribute class in `src/exabgp/bgp/message/update/attribute/`
2. Add encoding/decoding logic
3. Add to attribute registry
4. Update configuration parser

**See also:** [Generic Attribute Support](Attribute-Reference#generic-attribute-support)

---

### 3. Custom Process Encoders

**Create new API formats beyond text/json:**

1. Implement encoder in `src/exabgp/reactor/api/response/`
2. Register encoder in configuration
3. Handle message formatting

---

## Performance Considerations

### Single-Threaded Event Loop

**Design:** ExaBGP uses a single-threaded event loop (reactor pattern).

**Implications:**
- ✅ Simple, no locking required
- ✅ Predictable performance
- ❌ CPU-bound operations block event loop
- ❌ Limited to single CPU core

**Best Practice:** Keep external process logic fast. Use separate processes for CPU-intensive tasks.

---

### Memory Efficiency

**ExaBGP does NOT store full routing tables:**
- No Loc-RIB/FIB → Very low memory footprint
- Tracks: the routes it sends (Adj-RIB-Out), the routes it receives (Adj-RIB-In, which
  `adj-rib-in false` turns off), active sessions
- Typical memory: < 100 MB

**Contrast:** Traditional BGP implementations store millions of routes (GB of RAM).

---

### Scalability

**Neighbor scaling:**
- Tested with 100+ BGP neighbors
- Limited by event loop (single thread)

**Route scaling:**
- No limit on announced routes (external process decides)
- UPDATE message rate limited by neighbor capacity

**Process scaling:**
- Multiple external processes supported
- Each process runs independently

---

## Version Differences

### ExaBGP 3.x (Legacy)

**Characteristics:**
- Python 2 only
- Limited address family support
- Text API only
- No JSON encoder

**Status:** Deprecated, no longer maintained

---

### ExaBGP 4.x (Maintenance)

**Characteristics:**
- Python 3 support
- Full multiprotocol support (IPv6, VPN, FlowSpec, EVPN, BGP-LS)
- JSON API
- Wide adoption

**API:** Command acknowledgment (`done` or `error`), which only `exabgp.api.ack=false` turns off

**Configuration:** Environment variables + config file

**See also:** [Migration from 3.4 to 4.x](From-3.4-to-4.x)

---

### ExaBGP 5.x (Stable)

**New Features:**
- **ACK control commands** - `enable-ack`, `disable-ack` and `silence-ack` turn the `done`/`error` answers on and off at runtime
- Enhanced JSON API format
- Improved error messages
- SRv6, BGP-MUP support

**Breaking changes from 4.x:**
- Some configuration syntax updates
- Python 3.8+ required (Python 2 removed)

**See also:** [Migration from 4.2 to 5.0](From-4.x-to-5.x), [API Overview - ACK](API-Overview#command-acknowledgment-ack-feature)

---

### ExaBGP 6.0.0 (Development - main branch)

**New Features:**
- **asyncio Event Loop** - the reactor, asynchronous since the first version, now runs on Python's asyncio
- **Shell Completion** - Bash, Zsh, Fish support (`exabgp shell install`)
- **Enhanced CLI** - Tab completion, JSON pretty-printing, inline help
- **Health Monitoring API** - `session ping` and `daemon status` commands
- **Migration Tool** - `exabgp migrate` for config and API conversion
- **Type Annotations** - Full codebase type hints

**Breaking changes from 5.x:**
- Python 3.12+ required (3.7-3.11 dropped)
- BGP-LS JSON API field changes (ip→prefix, sr-adj→sr-adjs, etc.)
- The event loop runs on asyncio rather than ExaBGP's own select/poll loop (generators still work)

**See also:** [Migration from 5.x to 6.0.0](From-5.x-to-6.x)

---

## See Also

### Documentation
- [Configuration Syntax](Configuration-Syntax) - Config file format
- [API Overview](API-Overview) - API architecture
- [Text API Reference](Text-API-Reference) - Text API commands
- [JSON API Reference](JSON-API-Reference) - JSON API format

### Implementation Details
- [BGP State Machine](BGP-State-Machine) - FSM implementation
- [Attribute Reference](Attribute-Reference) - All BGP attributes
- [Command Reference](Command-Reference) - All commands

### Use Cases
- [DDoS Mitigation](DDoS-Mitigation) - FlowSpec architecture
- [Service High Availability](Service-High-Availability) - Health check integration
- [Anycast Management](Anycast-Management) - Anycast architecture

### Development
- [RFC Compliance](RFC-Information) - Implemented RFCs
- [Examples Index](Examples-Index) - Configuration examples

---

