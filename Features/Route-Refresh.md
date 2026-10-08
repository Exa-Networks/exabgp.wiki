# Route Refresh

**BGP Route Refresh** allows BGP speakers to request re-advertisement of routes from a peer without tearing down the BGP session. ExaBGP provides full RFC 2918 and RFC 7313 support, enabling soft reconfiguration and enhanced route refresh for dynamic policy changes and operational flexibility.

## Table of Contents

- [What is Route Refresh?](#what-is-route-refresh)
- [How Route Refresh Works](#how-route-refresh-works)
- [ExaBGP Route Refresh Capabilities](#exabgp-route-refresh-capabilities)
- [Route Refresh vs Soft Reconfiguration](#route-refresh-vs-soft-reconfiguration)
- [Configuration](#configuration)
- [API Usage](#api-usage)
- [Enhanced Route Refresh (RFC 7313)](#enhanced-route-refresh-rfc-7313)
- [Use Cases](#use-cases)
- [Monitoring and Verification](#monitoring-and-verification)
- [Common Errors and Solutions](#common-errors-and-solutions)
- [See Also](#see-also)
- [References](#references)

---

## What is Route Refresh?

**Route Refresh** is a BGP capability defined in **RFC 2918** that enables a BGP speaker to request a peer to resend all routes for a specific address family without closing and re-establishing the BGP session.

### The Problem Without Route Refresh

Before Route Refresh, applying new routing policies required:

1. **Soft reconfiguration inbound**: Store duplicate copy of all received routes (memory intensive)
2. **Hard reset**: Tear down BGP session and re-establish (service disruption)

**Result**: Either high memory usage or service interruption for policy changes.

### The Solution With Route Refresh

With Route Refresh capability:

1. Change routing policy (import filters, route-maps, etc.)
2. Send Route Refresh request to peer
3. Peer re-sends all routes for requested address family
4. Apply new policy to refreshed routes
5. **No session disruption, no duplicate storage**

**Result**: Dynamic policy changes without downtime or memory overhead.

---

## How Route Refresh Works

### Route Refresh Message Flow

```
[Policy Change with Route Refresh]

ExaBGP                                  BGP Peer
   │                                        │
   │  BGP session established               │
   │  Route Refresh capability negotiated   │
   │                                        │
   │  Operator changes import policy        │
   │  (e.g., filter routes from AS 64512)  │
   │                                        │
   │──── Route Refresh Request ────────────▶│
   │     AFI: IPv4 (1)                      │
   │     SAFI: Unicast (1)                  │
   │                                        │
   │                                  Peer re-sends
   │                                  all IPv4 routes
   │                                        │
   │◀──── UPDATE (route 1) ─────────────────│
   │◀──── UPDATE (route 2) ─────────────────│
   │◀──── UPDATE (route 3) ─────────────────│
   │◀──── ... ───────────────────────────────│
   │◀──── END-OF-RIB ────────────────────────│
   │                                        │
   │  Apply new policy to all routes        │
   │  Filtered routes not installed         │
   │                                        │
   │  Policy change complete - NO SESSION   │
   │  DISRUPTION!                           │
```

**Key Points:**
- Request specifies AFI/SAFI (address family)
- Peer re-advertises ALL routes for that family
- Session remains established
- Minimal disruption (just route processing)

---

## ExaBGP Route Refresh Capabilities

ExaBGP provides **full Route Refresh implementation**:

✅ **Route Refresh Capability (RFC 2918)**:
- Request route refresh for any address family
- Support as both sender and receiver
- Per-AFI/SAFI refresh requests

✅ **Enhanced Route Refresh (RFC 7313)**:
- BoRR (Beginning-of-Route-Refresh) marker
- EoRR (End-of-Route-Refresh) marker
- Demarcate refresh operation boundaries

✅ **Any Configured Address Family**:
- Route refresh is not tied to a list of families: it works for any family the neighbour has
  in its `family` block
- `announce route-refresh <afi> <safi>` takes any AFI name ExaBGP knows (`ipv4`, `ipv6`,
  `l2vpn`, `bgp-ls`) followed by any SAFI name (`unicast`, `multicast`, `nlri-mpls`,
  `labeled-unicast`, `mpls-vpn`, `mcast-vpn`, `flow`, `flow-vpn`, `mup`, `sr-policy`, `rtc`,
  `vpls`, `evpn`, `bgp-ls`, `bgp-ls-vpn`)
- The request is only queued when that family is configured on the neighbour; otherwise
  ExaBGP logs `the route family (<afi>, <safi>) is not configured on neighbor <neighbor>`
- A request received from a peer is answered from ExaBGP's adj-rib-out for that family

✅ **API Integration**:
- Trigger route refresh with the text command `announce route-refresh <afi> <safi>`
- API processes can be told about ROUTE-REFRESH messages received from peers
- Received messages are reported in JSON or text, following the process `encoder`

**Implementation**: `src/exabgp/bgp/message/refresh.py`

**RFC Compliance**:
- RFC 2918: Route Refresh Capability for BGP-4
- RFC 7313: Enhanced Route Refresh Capability for BGP-4

---

## Route Refresh vs Soft Reconfiguration

### Comparison

| Feature | Route Refresh | Soft Reconfiguration Inbound |
|---------|---------------|------------------------------|
| **Memory Usage** | Normal (single RIB) | High (duplicate routes stored) |
| **Session Impact** | None | None |
| **RFC** | RFC 2918 | Pre-RFC mechanism |
| **Peer Support Required** | Yes (capability) | No |
| **Performance** | Re-transmission overhead | Instant (stored routes) |
| **Recommended** | ✅ Yes (modern) | ❌ No (legacy) |

### When to Use Route Refresh

**✅ Use Route Refresh when:**
- Peer supports Route Refresh capability (most modern BGP implementations)
- Memory is constrained
- Moderate route refresh frequency
- Standard deployment

**❌ Avoid Route Refresh when:**
- Extremely frequent policy changes (multiple times per minute)
- Peer does not support Route Refresh capability
- Memory is abundant and instant policy application required

**Recommendation**: Always prefer Route Refresh over soft reconfiguration inbound. It's the modern, standard approach.

---

## Configuration

### Enable Route Refresh Capability

**Basic configuration:**

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    capability {
        route-refresh;  # Enable route refresh capability
    }

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    api {
        processes [ policy-manager ];
    }
}

process policy-manager {
    run python3 /etc/exabgp/api/refresh.py;
    encoder text;
}
```

**Notes:**
- `route-refresh` is disabled by default, in 5.x and 6.0: the capability is only advertised when it is configured
- Capability must be negotiated during session establishment

### Disable Route Refresh

**Disable Route Refresh (rare):**

```ini
neighbor 192.168.1.1 {
    # ... neighbor config ...

    capability {
        route-refresh disable;  # Explicitly disable
    }
}
```

**When to disable:**
- Testing legacy BGP behavior
- Peer incompatibility (very rare)
- Debugging route refresh issues

---

## API Usage

### Request Route Refresh (Text Format)

**Trigger route refresh via API:**

```python
#!/usr/bin/env python3
import sys

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

def request_refresh():
    """Request IPv4 unicast route refresh"""
    send("announce route-refresh ipv4 unicast")

def request_ipv6_refresh():
    """Request IPv6 unicast route refresh"""
    send("announce route-refresh ipv6 unicast")

def request_flowspec_refresh():
    """Request IPv4 FlowSpec route refresh"""
    send("announce route-refresh ipv4 flow")

# Trigger refresh after policy change
request_refresh()
```

The programs on this page read ExaBGP's answer after each command with this `send()` function, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains.

ExaBGP sends a ROUTE-REFRESH only to a peer which advertised the capability, and only for a
family negotiated with that peer (RFC 2918 section 4). When no selected peer can take the
request, the command is answered `error`. The same applies to OPERATIONAL messages and to
an End-of-RIB sent by hand: each goes only to the peers which negotiated it, for their
negotiated families.

**Syntax**:
```
announce route-refresh <afi> <safi>
```

**Examples**:
```bash
announce route-refresh ipv4 unicast
announce route-refresh ipv6 unicast
announce route-refresh ipv4 multicast
announce route-refresh ipv4 mpls-vpn
announce route-refresh ipv4 flow
announce route-refresh l2vpn evpn
announce route-refresh bgp-ls bgp-ls
```

The command takes exactly two words after `route-refresh`, an AFI and a SAFI, so
`announce route-refresh evpn` or `announce route-refresh ipv4 vpn` are rejected.

**v6 API syntax** (target first):
```bash
peer * announce route-refresh ipv4 unicast
peer 192.168.1.1 announce route-refresh ipv6 unicast
```

There is no JSON form of this command: API processes send commands as text, whatever their
`encoder`. The encoder only chooses how ExaBGP writes messages to the process.

### Receive Route Refresh Requests

When a peer sends a ROUTE-REFRESH request, **ExaBGP answers it itself**: it re-sends the
routes of that family from its own adj-rib-out (bracketed by BoRR and EoRR when Enhanced
Route Refresh was negotiated). The API process does not need to re-announce anything.
Enabling `route-refresh` turns `adj-rib-out` on for the neighbour, since the replay needs it.

An API process can still be told that the request happened, if it asks for refresh messages:

```ini
neighbor 192.168.1.1 {
    # ... neighbor config ...
    api {
        processes [ refresh-monitor ];
        receive {
            refresh;
        }
    }
}

process refresh-monitor {
    run python3 /etc/exabgp/api/refresh-monitor.py;
    encoder json;
}
```

**Log incoming refresh requests (no action needed):**

```python
#!/usr/bin/env python3
import sys
import json

while True:
    line = sys.stdin.readline()
    if not line:
        break

    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        continue

    if msg.get('type') != 'refresh':
        continue

    refresh = msg['neighbor']['route-refresh']
    if refresh['subtype'] == 'query':
        peer = msg['neighbor']['address']['peer']
        print(f"{peer} requested refresh: {refresh['afi']}/{refresh['safi']}", file=sys.stderr)
        # ExaBGP is already re-sending its routes, nothing to do here
```

---

## Enhanced Route Refresh (RFC 7313)

**RFC 7313** defines Enhanced Route Refresh with **BoRR** (Beginning-of-Route-Refresh) and **EoRR** (End-of-Route-Refresh) markers to clearly demarcate refresh operations.

### Benefits of Enhanced Route Refresh

1. **Clear Boundaries**: Know when refresh starts and ends
2. **Concurrent Refresh**: Support multiple simultaneous refresh operations
3. **Debugging**: Easier troubleshooting of refresh operations
4. **Stale Route Detection**: Identify routes not refreshed

### How Enhanced Route Refresh Works

```
ExaBGP                                  BGP Peer
   │                                        │
   │──── Route Refresh Request ────────────▶│
   │     AFI: IPv4, SAFI: Unicast           │
   │     Subtype: Request (0)               │
   │                                        │
   │◀──── BoRR Marker ──────────────────────│
   │     (Beginning-of-Route-Refresh)       │
   │     Subtype: BoRR (1)                  │
   │                                        │
   │◀──── UPDATE (route 1) ─────────────────│
   │◀──── UPDATE (route 2) ─────────────────│
   │◀──── UPDATE (route 3) ─────────────────│
   │◀──── ... ───────────────────────────────│
   │                                        │
   │◀──── EoRR Marker ──────────────────────│
   │     (End-of-Route-Refresh)             │
   │     Subtype: EoRR (2)                  │
   │                                        │
   │  Routes not re-sent between BoRR and   │
   │  EoRR are removed as stale             │
```

**BoRR/EoRR Subtypes:**
- **0**: Normal Route Refresh (RFC 2918)
- **1**: BoRR (Beginning-of-Route-Refresh)
- **2**: EoRR (End-of-Route-Refresh)

A request is always subtype 0. BoRR and EoRR are sent by the speaker which re-advertises
its routes, around them; they are not requests.

The subtypes only have this meaning when Enhanced Route Refresh was negotiated, that is when
both OPENs carried it. ExaBGP advertises Enhanced Route Refresh whenever `route-refresh` is
enabled. Without it, the octet is the RFC 2918 Reserved field and every ROUTE-REFRESH
received is taken as a request.

**ExaBGP Support**: message in `src/exabgp/bgp/message/refresh.py`, handling in
`src/exabgp/reactor/peer/handlers/route_refresh.py`

### How ExaBGP Handles BoRR and EoRR (6.0.0+)

ExaBGP 6.0.0 follows RFC 7313 section 4. Before 6.0.0, a BoRR or EoRR received from a peer
was taken as a refresh request, and ExaBGP answered it by re-sending all its routes.

**Receiving, from a peer refreshing its routes:**
- A **BoRR** marks the peer's routes of that family stale in the adj-rib-in
- The **EoRR** removes the routes still stale, those the peer did not send again, logs
  how many were removed, and reports each one to the API processes as a withdrawal
- Routes marked by a BoRR and routes kept stale for a Graceful Restart are tracked apart, so
  an EoRR does not remove routes waiting for an End-of-RIB, and an End-of-RIB does not
  remove routes waiting for an EoRR
- An **EoRR with no BoRR** before it is ignored and logged
- If the peer advertised **Graceful Restart**, a BoRR received before its End-of-RIB for that
  family is ignored and logged
- The prefix limit count is released for the removed routes, with `adj-rib-in` off too

**Sending, when ExaBGP re-advertises its routes:**
- A request from the peer is answered with the routes bracketed by BoRR and EoRR when
  Enhanced Route Refresh was negotiated, and without the markers otherwise
- `rib flush out` (v4 API: `flush adj-rib out`) only brackets the refresh with BoRR and EoRR
  when the peer advertised Enhanced Route Refresh. Before 6.0.0 it went by ExaBGP's own
  configuration
- When ExaBGP advertised Graceful Restart, it does not send a BoRR for a family before its
  own End-of-RIB for that family; that refresh goes out without the markers
- Without an adj-rib-out there is nothing to replay, so no BoRR or EoRR is sent and a
  `rib.resend.skipped` warning is logged: a BoRR followed at once by an EoRR would have the
  peer purge every route it holds from us

**Malformed or unknown messages:**
- A ROUTE-REFRESH, BoRR or EoRR received for a family we did not negotiate with that peer
  is ignored
- A ROUTE-REFRESH with a subtype other than 0, 1 or 2 is ignored and logged (RFC 7313
  section 5). Before 6.0.0 it was answered with NOTIFICATION code 7 subcode 2, which closed
  the session
- A ROUTE-REFRESH of the wrong length is answered with NOTIFICATION code 7 subcode 1
  (Invalid Message Length), with the whole message in the Data field

---

## Use Cases

### 1. Dynamic Policy Changes

**Scenario**: Change BGP import policy without session disruption.

**Example:**

```python
#!/usr/bin/env python3
"""Dynamic BGP policy manager with route refresh"""
import sys
import time

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

def apply_new_policy():
    """Apply new import policy and refresh routes"""

    # Step 1: Update policy (e.g., filter specific AS)
    print("Applying new import policy: block AS 64512", file=sys.stderr)

    # Step 2: Request route refresh to apply new policy
    send("announce route-refresh ipv4 unicast")

    print("Route refresh requested - policy will apply to refreshed routes", file=sys.stderr)

# Trigger policy change
apply_new_policy()
```

**Benefits**:
- No BGP session reset
- No traffic disruption
- Immediate policy enforcement

### 2. Re-learning the Peer's Routes After a Restart

**Scenario**: A program which keeps the routes it receives loses them when it restarts. It asks the peer to send them again.

A ROUTE-REFRESH asks the peer to send its own routes again. It does not re-evaluate or resend the routes ExaBGP announces, which the program controls with `announce` and `withdraw`.

**Example:**

```python
#!/usr/bin/env python3
"""Ask for the peer's routes again when the session comes up"""
import json
import sys

routes = {}  # prefix -> next hop, rebuilt from what the peer sends

def handle(message):
    """Keep the received routes; request a refresh when the session is up"""
    neighbor = message.get('neighbor', {})
    if message.get('type') == 'state' and neighbor.get('state') == 'up':
        # the session is established: ask for every IPv4 unicast route again
        sys.stdout.write(f"peer {neighbor['address']['peer']} announce route-refresh ipv4 unicast\n")
        sys.stdout.flush()
    elif message.get('type') == 'update':
        update = neighbor['message']['update']
        for family, next_hops in update.get('announce', {}).items():
            for next_hop, announced in next_hops.items():
                for route in announced:
                    routes[route['nlri']] = next_hop
        for family, withdrawn in update.get('withdraw', {}).items():
            for route in withdrawn:
                routes.pop(route['nlri'], None)

for line in sys.stdin:
    line = line.strip()
    if line in ('done', 'error') or line.startswith('error:'):
        if line != 'done':
            sys.stderr.write(f"ExaBGP: {line}\n")
        continue  # the answer to the refresh request
    try:
        handle(json.loads(line))
    except ValueError:
        continue
```

The process needs `neighbor-changes;` and `receive { parsed; update; }` in the neighbour's `api` block, and the command is the 6.0 form. ExaBGP answers `error` when no session is established, which is why the program waits for the session to come up.

### 3. FlowSpec Rule Refresh

**Scenario**: Update FlowSpec filtering rules dynamically.

**Example:**

```python
#!/usr/bin/env python3
"""FlowSpec DDoS mitigation with route refresh"""
import sys

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

def update_ddos_filters():
    """Update FlowSpec filters and refresh"""

    # Announce new FlowSpec rule
    flowspec = (
        "announce flow route "
        "{ match { source 1.2.3.4/32; destination-port =80; protocol tcp; } "
        "then { rate-limit 0; } }"
    )

    send(flowspec)

    print("FlowSpec filter announced", file=sys.stderr)

update_ddos_filters()
```

Announcing the rule is enough for the peer to receive it. `announce route-refresh ipv4 flow` would ask the peer to send its own flow routes again; it does not resend the rules ExaBGP announces.

### 4. Route Reflector Operations

**Scenario**: Route Reflector client requests refresh after policy change.

**Configuration:**

```ini
neighbor 192.168.1.254 {  # Route Reflector
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65001;  # iBGP

    capability {
        route-refresh;
    }

    family {
        ipv4 unicast;
        ipv6 unicast;
        ipv4 mpls-vpn;
    }

    api {
        processes [ rr-client ];
    }
}
```

**API usage:**

```python
#!/usr/bin/env python3
"""Route Reflector client route refresh"""
import sys

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

def refresh_from_rr():
    """Request full route refresh from Route Reflector"""
    families = [
        "ipv4 unicast",
        "ipv6 unicast",
        "ipv4 mpls-vpn",
    ]

    for family in families:
        send(f"announce route-refresh {family}")

    print("Requested route refresh from RR for all families", file=sys.stderr)

refresh_from_rr()
```

---

## Monitoring and Verification

### Via API (JSON Format)

With `receive { refresh; }` in the neighbour's `api` block and `encoder json`, each
ROUTE-REFRESH received is written to the process as one line. This is what ExaBGP 6.0.0
emits for a BoRR, produced by calling the JSON encoder's `refresh()` writer
(`src/exabgp/reactor/api/response/json.py`); the `time`, `host`, `pid`, `ppid` and
`counter` values change on every run, and the host name is shortened here:

```json
{ "exabgp": "6.0.0", "time": 1790532816.722024, "host" : "myhost", "pid" : 34780, "ppid" : 34774, "counter": 2, "type": "refresh", "neighbor": { "address": { "local": "192.168.1.2", "peer": "192.168.1.1" }, "asn": { "local": 65001, "peer": 65000 }, "router-id": "192.168.1.2" , "direction": "receive", "route-refresh": { "afi": "ipv4", "safi": "unicast", "subtype": "begin" } } }
```

The fields are under `neighbor` → `route-refresh`, and `subtype` is one of:
- `query`: a request (subtype 0)
- `begin`: BoRR (subtype 1)
- `end`: EoRR (subtype 2)
- `invalid`: any other value

**Monitor route refresh events:**

```python
#!/usr/bin/env python3
"""Monitor route refresh events via API"""
import sys
import json

while True:
    line = sys.stdin.readline()
    if not line:
        break

    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        continue

    if msg.get('type') != 'refresh':
        continue

    neighbor = msg['neighbor']
    refresh = neighbor['route-refresh']
    family = f"{refresh['afi']}/{refresh['safi']}"
    peer = neighbor['address']['peer']

    if refresh['subtype'] == 'query':
        print(f"REFRESH REQUEST from {peer} for {family}", file=sys.stderr)
    elif refresh['subtype'] == 'begin':
        print(f"BoRR: {peer} starts refreshing {family}", file=sys.stderr)
    elif refresh['subtype'] == 'end':
        print(f"EoRR: {peer} finished refreshing {family}", file=sys.stderr)
```

### Via Logging

**Enable route refresh logging:**

```ini
[exabgp.log]
level = INFO
```

**Log messages:**

These are the route refresh messages in the code
(`src/exabgp/reactor/peer/handlers/route_refresh.py`). Only the message part is shown; the
logger adds its own prefix in front:

```
route-refresh.eorr family=ipv4/unicast purged=3
route-refresh.eorr.without-borr family=ipv4/unicast
route-refresh.borr.before-eor family=ipv4/unicast
route-refresh.ignored subtype=7 family=ipv4/unicast
```

- `route-refresh.eorr` (info): an EoRR closed the peer's refresh, `purged` is how many stale
  routes were removed
- `route-refresh.eorr.without-borr` (warning): an EoRR arrived with no BoRR before it
- `route-refresh.borr.before-eor` (warning): a BoRR arrived before the peer's End-of-RIB
  while it was doing Graceful Restart
- `route-refresh.ignored` (warning): a ROUTE-REFRESH with an unknown subtype

With `level = DEBUG`, each ROUTE-REFRESH sent is logged too (`refresh.sent message=REFRESH`), and with `packets = true` the bytes of every message.

### Verification Checklist

**Verify Route Refresh capability:**

```bash
# Check capability negotiation in logs
grep -i "route-refresh" /var/log/exabgp.log

# Verify capability in OPEN message
# Enable packet logging
[exabgp.log]
packets = true
level = DEBUG
```

**Test route refresh:**

```python
#!/usr/bin/env python3
"""Test route refresh functionality"""
import sys
import time

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

# Request refresh
send("announce route-refresh ipv4 unicast")

print("Route refresh requested - check logs for UPDATE messages", file=sys.stderr)
```

---

## Common Errors and Solutions

### Error 1: Route Refresh Not Supported

**Symptom**: Route refresh request fails or ignored.

ExaBGP only sends the queued ROUTE-REFRESH when `route-refresh` is enabled in the
neighbour's `capability` block; otherwise the request is not sent, and nothing specific is
logged about it.

**Causes**:
1. Peer does not support Route Refresh (RFC 2918)
2. Capability not negotiated during OPEN
3. ExaBGP capability disabled

**Solutions**:

```ini
# Ensure capability enabled in ExaBGP
neighbor 192.168.1.1 {
    capability {
        route-refresh;  # Enable explicitly
    }
}

# Verify peer configuration
# Cisco (should be default):
router bgp 65000
  neighbor 192.168.1.2 activate

# Check OPEN message for capability advertisement
# Capability Code: 2 (Route Refresh)
```

---

### Error 2: AFI/SAFI Not Supported

**Symptom**: Route refresh for specific address family fails.

**Logs** (message part only):
```
the route family (ipv6, unicast) is not configured on neighbor <neighbor>
```

A command ExaBGP cannot parse, such as one with a missing SAFI, is reported as
`api.failure report=Command could not parse route-refresh command : <command>`.

**Causes**:
1. Address family not configured in `family` block
2. Peer does not support requested AFI/SAFI
3. Typo in AFI/SAFI name

**Solutions**:

```ini
# Ensure address family configured
neighbor 192.168.1.1 {
    family {
        ipv4 unicast;   # Must be configured
        ipv6 unicast;   # Must be configured
    }

    capability {
        route-refresh;
    }
}

# Verify API command syntax
# Correct:
announce route-refresh ipv4 unicast
announce route-refresh ipv6 unicast

# Incorrect:
announce route-refresh ipv4          # Missing SAFI
announce route-refresh ipv6-unicast  # Wrong format
```

---

### Error 3: No Routes Received After Refresh

**Symptom**: Route refresh request sent but no UPDATE messages received.

**Causes**:
1. Peer has no routes to advertise
2. All routes filtered by peer's export policy
3. Refresh request not received by peer

**Solutions**:

```bash
# Verify peer has routes
# Cisco:
show bgp ipv4 unicast neighbors 192.168.1.2 advertised-routes

# Juniper:
show route advertising-protocol bgp 192.168.1.2

# Check ExaBGP logs for UPDATE messages
tail -f /var/log/exabgp.log | grep UPDATE

# Enable debug logging
[exabgp.log]
level = DEBUG
packets = true
```

---

### Error 4: Excessive Route Refresh Requests

**Symptom**: Too many route refresh requests causing instability.

ExaBGP does not rate-limit or warn about repeated `announce route-refresh` commands; each
one is sent. Any limit has to live in the API process.

**Causes**:
1. API process bug (refresh loop)
2. Misconfigured automation
3. Policy flapping

**Solutions**:

```python
#!/usr/bin/env python3
"""Rate-limited route refresh"""
import sys
import time

def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + "\n")
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == "done":
            return True
        if answer == "error":
            sys.stderr.write(f"ExaBGP refused: {command}\n")
            return False

class RateLimitedRefresh:
    def __init__(self, min_interval=60):
        self.min_interval = min_interval
        self.last_refresh = 0

    def request_refresh(self, afi, safi):
        """Request refresh with rate limiting"""
        now = time.time()

        if now - self.last_refresh < self.min_interval:
            remaining = self.min_interval - (now - self.last_refresh)
            print(f"Rate limit: wait {remaining:.0f}s before next refresh", file=sys.stderr)
            return False

        send(f"announce route-refresh {afi} {safi}")

        self.last_refresh = now
        return True

# Use rate limiter
refresher = RateLimitedRefresh(min_interval=60)
refresher.request_refresh("ipv4", "unicast")
```

---

## See Also

- [Graceful Restart](Graceful-Restart) - Graceful restart capability
- [API Commands](API-Commands) - All API commands including route-refresh
- [Configuration Syntax](Configuration-Syntax) - Complete configuration reference
- [API Overview](API-Overview) - API architecture and integration

---

## References

### RFCs

- **RFC 2918**: [Route Refresh Capability for BGP-4](https://tools.ietf.org/html/rfc2918)
- **RFC 7313**: [Enhanced Route Refresh Capability for BGP-4](https://tools.ietf.org/html/rfc7313)
- **RFC 4271**: BGP-4 base specification

### ExaBGP Documentation

- [RFC Support](RFC-Information) - All implemented RFCs
- [RFC Information](RFC-Information) - Detailed RFC implementation list

### Implementation

- **Source Code**: `src/exabgp/bgp/message/refresh.py`
- **Capability Type**: 2 (Route Refresh)
- **Enhanced Capability Type**: 70 (Enhanced Route Refresh)
- **ExaBGP Version**: 3.x, 4.x, 5.x/main

---

