# Segment Routing

**Segment Routing (SR)** is a source-based routing paradigm that enables traffic engineering and service chaining by encoding paths as sequences of segments. ExaBGP provides comprehensive Segment Routing support via BGP-LS extensions, enabling SDN controllers and orchestration systems to collect SR topology information and distribute SRv6 (Segment Routing over IPv6) policies.

## Table of Contents

- [What is Segment Routing?](#what-is-segment-routing)
- [Segment Routing Architectures](#segment-routing-architectures)
- [ExaBGP Segment Routing Capabilities](#exabgp-segment-routing-capabilities)
- [SR-MPLS Overview](#sr-mpls-overview)
- [SRv6 Overview (RFC 9514)](#srv6-overview-rfc-9514)
- [BGP-LS SR Extensions](#bgp-ls-sr-extensions)
- [Configuration Examples](#configuration-examples)
- [Use Cases](#use-cases)
- [SRv6 Endpoint Behaviors](#srv6-endpoint-behaviors)
- [Monitoring and Verification](#monitoring-and-verification)
- [Limitations and Considerations](#limitations-and-considerations)
- [See Also](#see-also)
- [References](#references)

---

## What is Segment Routing?

**Segment Routing (SR)** is a **source-based routing** architecture that simplifies traffic engineering and enables programmable network paths. Instead of hop-by-hop routing decisions, the source encodes the entire path as a sequence of "segments" in the packet header.

### Key Concepts

**Segment**: An instruction to perform a specific action on a packet
- **Node Segment**: Forward to a specific router
- **Adjacency Segment**: Forward over a specific link
- **Service Segment**: Forward to a service function

**Segment List**: Ordered sequence of segments defining the path

**Source Routing**: Path determined at ingress router, not hop-by-hop

### How Segment Routing Works

```
Traditional Routing (hop-by-hop):
┌─────┐    ┌─────┐    ┌─────┐    ┌─────┐
│  A  │───▶│  B  │───▶│  C  │───▶│  D  │
└─────┘    └─────┘    └─────┘    └─────┘
Each router makes independent forwarding decision

Segment Routing (source-based):
┌─────┐    ┌─────┐    ┌─────┐    ┌─────┐
│  A  │───▶│  B  │───▶│  C  │───▶│  D  │
└─────┘    └─────┘    └─────┘    └─────┘
  │
  └─ Encodes path: [B, C, D] in packet header
     Routers execute segment instructions
```

**Benefits:**
- ✅ **Traffic Engineering**: Explicit path control
- ✅ **Simplicity**: No per-flow state in network core
- ✅ **Scalability**: State at source only, not intermediate routers
- ✅ **Service Chaining**: Route through service functions
- ✅ **Fast Reroute**: Pre-computed backup paths

---

## Segment Routing Architectures

### 1. SR-MPLS (Segment Routing over MPLS)

**Data Plane**: MPLS label stack
**Control Plane**: IS-IS or OSPF extensions
**Segment Identifier**: MPLS label (20 bits)

**Example:**
```
IPv4 Packet with SR-MPLS:
┌──────────────┬──────────────┬──────────────┬─────────────┐
│ Label: 16003 │ Label: 16002 │ Label: 16001 │ IPv4 Header │
└──────────────┴──────────────┴──────────────┴─────────────┘
     │              │              │
     └─ Segment 3   └─ Segment 2  └─ Segment 1 (Top of Stack)

Forwarding:
- Router 1: Pop 16001, forward to next segment
- Router 2: Pop 16002, forward to next segment
- Router 3: Pop 16003, deliver to destination
```

**Use Cases:**
- MPLS networks
- Traffic engineering in SP core
- Fast reroute

---

### 2. SRv6 (Segment Routing over IPv6)

**Data Plane**: IPv6 Segment Routing Header (SRH)
**Control Plane**: BGP, IS-IS, or OSPF extensions
**Segment Identifier**: IPv6 address (128 bits)

**Example:**
```
IPv6 Packet with SRv6:
┌──────────────┬──────────────────────────────┬─────────────┐
│ IPv6 Header  │ Segment Routing Header (SRH) │ Payload     │
└──────────────┴──────────────────────────────┴─────────────┘
                      │
                      └─ Segment List:
                         - fc00:0:1::1 (Segment 1)
                         - fc00:0:2::1 (Segment 2)
                         - fc00:0:3::1 (Segment 3)

IPv6 Destination Address = Current active segment
```

**Use Cases:**
- IPv6 networks
- Data center fabrics
- 5G mobile networks (Mobile User Plane)
- Service Function Chaining (SFC)

---

## ExaBGP Segment Routing Capabilities

ExaBGP provides **BGP-LS extensions for Segment Routing**:

✅ **SRv6 Support (RFC 9514)**:
- SRv6 SID Information TLV
- SRv6 Capabilities TLV
- SRv6 End.X SID TLV
- SRv6 LAN End.X SID TLV
- SRv6 Locator TLV
- SRv6 Endpoint Behavior sub-TLVs
- SRv6 SID Structure sub-TLVs

✅ **SR-MPLS Support** (via BGP-LS):
- SR Capabilities
- SR Algorithm
- Adjacency Segment Identifier (Adj-SID)
- LAN Adjacency Segment Identifier
- Prefix Segment Identifier (Prefix-SID)

✅ **BGP-LS Integration**:
- Receive SR topology via BGP-LS
- Hand SR information to programs as JSON, to pass on to SDN controllers
- Parse and decode SR TLVs

❌ **Not Supported**:
- ❌ SR Local Block (TLV 1036): passed to programs undecoded, as `generic-lsid-1036`
- ❌ SR policy origination in 5.x. ExaBGP 6.0 can announce SR Policy routes (RFC 9830, `sr-policy` family); BGP-LS remains receive only
- ❌ SR-MPLS label programming (ExaBGP does NOT manipulate MPLS FIB)
- ❌ SRv6 header insertion (ExaBGP is control plane only)

**Key Point**: ExaBGP's role in Segment Routing via BGP-LS is **topology collection**: it decodes what it receives and hands it to programs. It does NOT perform SR forwarding or label/SID programming.

**Implementation**:
- `src/exabgp/bgp/message/update/attribute/bgpls/link/srv6*.py` (SRv6)
- `src/exabgp/bgp/message/update/attribute/bgpls/` (SR-MPLS)
- `src/exabgp/protocol/family.py` (BGP-LS SAFI)

**RFC Compliance**:
- RFC 9514: BGP-LS Extensions for SRv6
- RFC 9085: BGP-LS Extensions for Segment Routing (SR-MPLS)
- RFC 7752: North-Bound Distribution of Link-State and TE Information, and RFC 9552 which obsoletes it
- RFC 9830: SR Policy routes; each one ExaBGP sends needs the NO_ADVERTISE community or an IPv4-address route target, see [SR Policy Neighbor](Address-Families-SRv6-and-MUP#sr-policy-neighbor-60)

---

## SR-MPLS Overview

### SR-MPLS Segments

**Prefix-SID (Prefix Segment Identifier)**:
- Globally unique identifier for a router (node segment)
- Shortest path forwarding to the node
- Example: Router A has Prefix-SID 16001

**Adjacency-SID (Adj-SID)**:
- Identifier for a specific link (adjacency segment)
- Forces traffic over a specific link
- Example: Link A→B has Adj-SID 24001

**Binding-SID**:
- Identifier for a path or policy
- Maps to a segment list
- Example: TE policy has Binding-SID 30001

### SR-MPLS via BGP-LS

ExaBGP receives SR-MPLS topology information via BGP-LS:

```
IGP Speaker (IS-IS/OSPF)      ExaBGP (BGP-LS)           SDN Controller
       │                             │                         │
       │  SR topology:               │                         │
       │  - Prefix-SID 16001         │                         │
       │  - Adj-SID 24001            │                         │
       │                             │                         │
       └─────BGP-LS UPDATE──────────▶│                         │
               (SR TLVs)             │                         │
                                     │                         │
                                     └────JSON to a program───▶│
                                            (SR topology)       │
                                                                │
                                                          Build TE paths
                                                          using SR-MPLS
```

**ExaBGP's Role**:
1. Receive BGP-LS updates with SR-MPLS TLVs from IGP speaker
2. Parse SR Prefix-SID, Adj-SID, SR Capabilities
3. Hand them as JSON to a program, which passes them on to the SDN controller (ExaBGP does not send the routes it receives to other neighbours)
4. SDN controller computes SR-MPLS paths

**ExaBGP does NOT**:
- Program MPLS labels into forwarding plane
- Originate SR-MPLS policies
- Perform SR-MPLS encapsulation

---

## SRv6 Overview (RFC 9514)

### SRv6 Architecture

**SRv6 Segment**: 128-bit IPv6 address with special meaning

**Structure:**
```
┌─────────────────────────┬──────────────┬──────────────┐
│  Locator (variable)     │ Function (var)│ Arg (var)    │
├─────────────────────────┼──────────────┼──────────────┤
│  fc00:0:1::/48          │ ::1          │ ::0          │
└─────────────────────────┴──────────────┴──────────────┘
         │                      │              │
         └─ Network prefix      └─ Behavior    └─ Arguments

Example SRv6 SID: fc00:0:1::1
- Locator: fc00:0:1::/48 (identifies node/locator)
- Function: ::1 (behavior to execute)
- Arguments: ::0 (optional parameters)
```

**Components:**
- **Locator**: IPv6 prefix identifying the node
- **Function**: Identifies the SRv6 endpoint behavior
- **Arguments**: Optional parameters for the function

### SRv6 Endpoint Behaviors

Common SRv6 behaviors (ExaBGP reports the behavior as its number, `"behavior": 57`, and does not name it):

**End (0x01)**: Endpoint function
- Regular SRv6 endpoint
- Pop top SID, process next segment

**End.X (0x05)**: Endpoint with cross-connect
- Layer 3 cross-connect to specific neighbor
- Used for SR policy steering

**End.DT4 (0x13)**: Decapsulation and IPv4 table lookup
- Remove SRv6 header
- Lookup IPv4 destination in specific table

**End.DT6 (0x14)**: Decapsulation and IPv6 table lookup
- Remove SRv6 header
- Lookup IPv6 destination in specific table

**End.DT46 (0x15)**: Decapsulation and IP table lookup
- Remove SRv6 header
- Lookup IPv4 or IPv6 destination

See [SRv6 Endpoint Behaviors](#srv6-endpoint-behaviors) section for complete list.

### SRv6 via BGP-LS

```
IGP Speaker (IS-IS/OSPF)      ExaBGP (BGP-LS)           SDN Controller
       │                             │                         │
       │  SRv6 topology:             │                         │
       │  - Locator fc00:1::/48      │                         │
       │  - End.X SID fc00:1::100    │                         │
       │  - Behavior: End.X          │                         │
       │                             │                         │
       └─────BGP-LS UPDATE──────────▶│                         │
               (SRv6 TLVs)           │                         │
                                     │                         │
                                     └────JSON to a program───▶│
                                            (SRv6 topology)     │
                                                                │
                                                          Compute SRv6
                                                          segment lists
```

**ExaBGP's Role**:
1. Receive BGP-LS updates with SRv6 TLVs from IGP speaker
2. Parse SRv6 SID, Locator, Endpoint Behaviors
3. Hand them as JSON to a program, which passes them on to the SDN controller
4. SDN controller programs SRv6 policies

**ExaBGP does NOT**:
- Insert SRv6 headers into packets
- Program SRv6 SIDs into kernel
- Originate SRv6 policies

---

## BGP-LS SR Extensions

### SRv6 TLVs Supported by ExaBGP

**RFC 9514 defines these TLVs** (all supported by ExaBGP):

#### Link Attribute TLVs

| TLV | Name | Purpose | JSON key |
|-----|------|---------|----------|
| 1106 | SRv6 End.X SID | Layer 3 adjacency SID | `srv6-endx` |
| 1107 | SRv6 LAN End.X SID (IS-IS) | LAN adjacency SID | `srv6-lan-endx-isis` |
| 1108 | SRv6 LAN End.X SID (OSPFv3) | LAN adjacency SID | `srv6-lan-endx-ospf` |

#### Prefix Attribute TLVs

| TLV | Name | Purpose | JSON key |
|-----|------|---------|----------|
| 1162 | SRv6 Locator | SRv6 locator advertisement | `srv6-locators` |

#### Node Attribute TLVs

| TLV | Name | Purpose | JSON key |
|-----|------|---------|----------|
| 1038 | SRv6 Capabilities | Node SRv6 capabilities | `srv6-capabilities` |

#### Sub-TLVs

| Sub-TLV | Name | Purpose | JSON key |
|---------|------|---------|----------|
| 1250 | SRv6 Endpoint Behavior | Behavior code and flags | `srv6-endpoint-behavior` |
| 1252 | SRv6 SID Structure | Locator/Function/Arg lengths | `srv6-sid-structure` |

The SRv6 SID NLRI (`"ls-nlri-type": "bgpls-srv6sid"`) is decoded too.

**Implementation**: `src/exabgp/bgp/message/update/attribute/bgpls/link/srv6*.py`

### SR-MPLS TLVs

| TLV | Name | Purpose | JSON key |
|-----|------|---------|----------|
| 1034 | SR Capabilities | SR-MPLS capabilities | `sr-capability-flags`, `sids` |
| 1035 | SR Algorithm | Supported SR algorithms | `sr-algorithms` |
| 1099 | Adj-SID | Adjacency segment ID | `sr-adjs` |
| 1100 | LAN Adj-SID | LAN adjacency segment ID | `sr-adj-lan` |
| 1158 | Prefix-SID | Prefix segment ID | `sr-prefix-sids` |

These are attributes: in the JSON a program receives, they are under `neighbor.message.update.attribute["bgp-ls"]`, shared by every NLRI of the UPDATE, and the NLRI (node, link or prefix) are under `announce["bgp-ls bgp-ls"][<next-hop>]`.

---

## Configuration Examples

### BGP-LS Configuration for SR Topology

```ini
# ExaBGP receives BGP-LS with SR extensions
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65001;  # iBGP with IGP speaker

    family {
        bgp-ls bgp-ls;  # BGP-LS for topology collection
    }

    api {
        processes [ sr-topology-collector ];
    }
}

process sr-topology-collector {
    run python3 /etc/exabgp/api/sr_topology.py;
    encoder json;
}
```

### API Process for SR Topology Collection

```python
#!/usr/bin/env python3
"""Collect SRv6 and SR-MPLS topology via BGP-LS"""
import sys
import json

def updates():
    """Yield the UPDATEs ExaBGP sends, skipping everything else"""
    for line in sys.stdin:
        line = line.strip()
        if line in ('done', 'error') or line.startswith('error:'):
            continue  # the answer to a command
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if msg.get('type') == 'update':
            yield msg['neighbor']['message']['update']

for update in updates():
    # the BGP-LS attribute holds the SR information, for every NLRI of the UPDATE
    ls = update.get('attribute', {}).get('bgp-ls', {})
    for next_hop, nlris in update.get('announce', {}).get('bgp-ls bgp-ls', {}).items():
        for nlri in nlris:
            kind = nlri['ls-nlri-type']  # bgpls-node, bgpls-link, bgpls-prefix-v4, ...

            # SRv6 End.X SIDs (link)
            for endx in ls.get('srv6-endx', []):
                print(f"{kind}: SRv6 End.X SID {endx['sid']} behavior {endx['behavior']}", file=sys.stderr)

            # SRv6 Locator (prefix: the locator is the prefix of the NLRI)
            if 'srv6-locators' in ls:
                print(f"{kind}: SRv6 Locator {nlri.get('ip-reach-prefix')}", file=sys.stderr)

            # SR-MPLS Adjacency SIDs (link) and Prefix-SIDs (prefix)
            for adj in ls.get('sr-adjs', []):
                print(f"{kind}: SR-MPLS Adj-SID {adj['sids']}", file=sys.stderr)
            for prefix_sid in ls.get('sr-prefix-sids', []):
                print(f"{kind}: SR-MPLS Prefix-SID {prefix_sid['sids']} for {nlri.get('ip-reach-prefix')}", file=sys.stderr)
```

---

## Use Cases

### 1. SDN Controller Topology Collection

**Scenario**: SDN controller collects SR topology via ExaBGP for path computation.

**Architecture:**
```
┌──────────────────────────────────────────────┐
│           SDN Controller / PCE                │
│     (Path Computation Element)                │
│  - Computes SR-MPLS/SRv6 paths               │
│  - Programs SR policies                       │
└───────────────────┬──────────────────────────┘
                    │ JSON, via a program (SR topology)
                    ▼
              ┌──────────┐
              │  ExaBGP  │
              │ BGP-LS   │
              │ Receiver │
              └──────────┘
                    ▲
                    │ BGP-LS (SR TLVs)
                    │
        ┌───────────┼───────────┐
        │           │           │
   ┌────────┐  ┌────────┐  ┌────────┐
   │Router A│  │Router B│  │Router C│
   │ IS-IS  │  │ IS-IS  │  │ IS-IS  │
   │ SRv6   │  │ SRv6   │  │ SRv6   │
   └────────┘  └────────┘  └────────┘
```

**ExaBGP Configuration:**
```ini
neighbor 192.168.1.254 {  # IGP speaker
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65001;

    family {
        bgp-ls bgp-ls;
    }

    api {
        processes [ topology-to-controller ];
    }
}

process topology-to-controller {
    run python3 /etc/exabgp/api/forward_to_controller.py;
    encoder json;
}
```

**API Process:**
```python
#!/usr/bin/env python3
"""Forward SR topology to SDN controller"""
import sys
import json
import requests

CONTROLLER_URL = "http://10.0.0.1:8080/topology"

def forward_to_controller():
    """Forward BGP-LS SR updates to SDN controller"""

    while True:
        line = sys.stdin.readline().strip()
        if not line:
            break

        try:
            msg = json.loads(line)

            if msg.get('type') == 'update':
                # Forward to controller
                response = requests.post(
                    CONTROLLER_URL,
                    json=msg,
                    headers={'Content-Type': 'application/json'}
                )

                print(f"Forwarded to controller: {response.status_code}", file=sys.stderr)

        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)

forward_to_controller()
```

---

### 2. SRv6 Network Monitoring

**Scenario**: Monitor SRv6 SID allocations and endpoint behaviors.

**Example:**

```python
#!/usr/bin/env python3
"""Monitor SRv6 SID allocations"""
import sys
import json

def router_id(descriptors):
    """The router-id among the node descriptors of a BGP-LS NLRI"""
    for descriptor in descriptors:
        if 'router-id' in descriptor:
            return descriptor['router-id']
    return 'unknown'

class SRv6Monitor:
    def __init__(self):
        self.locators = {}
        self.sids = {}

    def process_update(self, update):
        """Process BGP-LS update with SRv6 information"""
        ls = update.get('attribute', {}).get('bgp-ls', {})

        for next_hop, nlris in update.get('announce', {}).get('bgp-ls bgp-ls', {}).items():
            for nlri in nlris:
                # Track locators: a prefix NLRI carrying the SRv6 Locator TLV
                if 'srv6-locators' in ls:
                    locator = nlri.get('ip-reach-prefix')
                    node = router_id(nlri.get('node-descriptors', []))
                    self.locators[locator] = node
                    print(f"Locator: {locator} on {node}", file=sys.stderr)

                # Track SIDs: the End.X SIDs of a link
                for endx in ls.get('srv6-endx', []):
                    self.sids[endx['sid']] = endx['behavior']
                    print(f"SID: {endx['sid']} Behavior: {endx['behavior']}", file=sys.stderr)

    def report(self):
        """Generate monitoring report"""
        print("\n=== SRv6 Topology Report ===", file=sys.stderr)
        print(f"Locators: {len(self.locators)}", file=sys.stderr)
        print(f"SIDs: {len(self.sids)}", file=sys.stderr)

        # Behavior distribution
        behavior_count = {}
        for sid, behavior in self.sids.items():
            behavior_count[behavior] = behavior_count.get(behavior, 0) + 1

        print("\nSID Behaviors:", file=sys.stderr)
        for behavior, count in behavior_count.items():
            print(f"  {behavior}: {count}", file=sys.stderr)

# Run monitor
monitor = SRv6Monitor()

for line in sys.stdin:
    line = line.strip()
    if line in ('done', 'error') or line.startswith('error:'):
        continue  # the answer to a command
    try:
        msg = json.loads(line)
    except ValueError:
        continue
    if msg.get('type') == 'update':
        monitor.process_update(msg['neighbor']['message']['update'])
```

---

### 3. Traffic Engineering Path Computation

**Scenario**: Compute SR-MPLS paths using topology from ExaBGP.

**Example:**

```python
#!/usr/bin/env python3
"""Compute SR-MPLS paths from BGP-LS topology"""
import sys
import json
import networkx as nx

class SRPathComputer:
    def __init__(self):
        self.topology = nx.DiGraph()
        self.prefix_sids = {}
        self.adj_sids = {}

    @staticmethod
    def router_id(descriptors):
        """The router-id among the node descriptors of a BGP-LS NLRI"""
        for descriptor in descriptors:
            if 'router-id' in descriptor:
                return descriptor['router-id']
        return None

    def process_bgpls(self, update):
        """Build topology from a BGP-LS UPDATE (neighbor.message.update)"""

        # the SR information is in the BGP-LS attribute, shared by every NLRI of the UPDATE
        ls = update.get('attribute', {}).get('bgp-ls', {})

        for nexthop, nlri_list in update.get('announce', {}).get('bgp-ls bgp-ls', {}).items():
            for nlri in nlri_list:
                nlri_type = nlri.get('ls-nlri-type')

                # Node NLRI
                if nlri_type == 'bgpls-node':
                    node_id = self.router_id(nlri['node-descriptors'])
                    self.topology.add_node(node_id)

                # Prefix NLRI: the Prefix-SID of the node advertising the prefix
                elif nlri_type in ('bgpls-prefix-v4', 'bgpls-prefix-v6'):
                    node_id = self.router_id(nlri['node-descriptors'])
                    for prefix_sid in ls.get('sr-prefix-sids', []):
                        self.prefix_sids[node_id] = prefix_sid['sids'][0]
                        print(f"Node {node_id} Prefix-SID: {prefix_sid['sids'][0]}", file=sys.stderr)

                # Link NLRI
                elif nlri_type == 'bgpls-link':
                    local_node = self.router_id(nlri['local-node-descriptors'])
                    remote_node = self.router_id(nlri['remote-node-descriptors'])
                    metric = ls.get('igp-metric', 1)

                    self.topology.add_edge(local_node, remote_node, weight=metric)

                    # Extract Adj-SID
                    for adj in ls.get('sr-adjs', []):
                        self.adj_sids[(local_node, remote_node)] = adj['sids'][0]
                        print(f"Link {local_node}->{remote_node} Adj-SID: {adj['sids'][0]}", file=sys.stderr)

    def compute_sr_path(self, source, destination):
        """Compute SR-MPLS path from source to destination"""

        try:
            path = nx.shortest_path(self.topology, source, destination, weight='weight')
            print(f"\nPath from {source} to {destination}: {path}", file=sys.stderr)

            # Build segment list
            segment_list = []

            for i in range(len(path)):
                node = path[i]

                # Add node segment (Prefix-SID)
                if node in self.prefix_sids:
                    segment_list.append(self.prefix_sids[node])

                # Optionally add adjacency segment (Adj-SID)
                if i < len(path) - 1:
                    next_node = path[i + 1]
                    if (node, next_node) in self.adj_sids:
                        adj_sid = self.adj_sids[(node, next_node)]
                        # segment_list.append(adj_sid)  # Uncomment for strict path

            print(f"Segment List: {segment_list}", file=sys.stderr)
            return segment_list

        except nx.NetworkXNoPath:
            print(f"No path from {source} to {destination}", file=sys.stderr)
            return None

# Run path computer
computer = SRPathComputer()

for line in sys.stdin:
    line = line.strip()
    if line in ('done', 'error') or line.startswith('error:'):
        continue  # the answer to a command
    try:
        msg = json.loads(line)
    except ValueError:
        continue
    if msg.get('type') == 'update':
        computer.process_bgpls(msg['neighbor']['message']['update'])

# Example: Compute path
# computer.compute_sr_path("192.0.2.1", "192.0.2.10")
```

---

## SRv6 Endpoint Behaviors

**RFC 8986 defines SRv6 endpoint behaviors**. ExaBGP passes the code to programs as a number, in the `behavior` field:

### Endpoint Behaviors

| Code | Name | Description |
|------|------|-------------|
| 0x01 | End | Endpoint function |
| 0x02 | End with PSP | End with Penultimate Segment Pop |
| 0x03 | End with USP | End with Ultimate Segment Pop |
| 0x04 | End with PSP & USP | End with both PSP and USP |
| 0x05 | End.X | Endpoint with L3 cross-connect |
| 0x06 | End.X with PSP | End.X with PSP |
| 0x07 | End.X with USP | End.X with USP |
| 0x08 | End.X with PSP & USP | End.X with both |
| 0x09 | End.T | Endpoint with specific IPv6 table lookup |
| 0x0A | End.T with PSP | End.T with PSP |
| 0x0B | End.T with USP | End.T with USP |
| 0x0C | End.T with PSP & USP | End.T with both |
| 0x0D | End.B6.Encaps | Endpoint bound to SRv6 encapsulation |
| 0x0E | End.B6.Encaps.Red | End.B6.Encaps with reduced SRH |
| 0x0F | End.BM | Endpoint bound to SRv6 policy |
| 0x10 | End.DX6 | Decapsulation and IPv6 cross-connect |
| 0x11 | End.DX4 | Decapsulation and IPv4 cross-connect |
| 0x12 | End.DX2 | Decapsulation and L2 cross-connect |
| 0x13 | End.DT4 | Decapsulation and IPv4 table lookup |
| 0x14 | End.DT6 | Decapsulation and IPv6 table lookup |
| 0x15 | End.DT46 | Decapsulation and IP table lookup (IPv4/IPv6) |
| 0x16 | End.DT2U | Decapsulation and unicast L2 table lookup |
| 0x17 | End.DT2M | Decapsulation and multicast L2 table lookup |

**Most Common Behaviors:**
- **End**: Basic SRv6 endpoint
- **End.X**: Layer 3 adjacency (like SR-MPLS Adj-SID)
- **End.DT4/DT6**: VPN decapsulation and lookup
- **End.DX4/DX6**: VPN decapsulation and cross-connect

---

## Monitoring and Verification

### Via API (JSON)

```python
#!/usr/bin/env python3
"""Monitor SR topology updates"""
import sys
import json

for line in sys.stdin:
    line = line.strip()
    if line in ('done', 'error') or line.startswith('error:'):
        continue  # the answer to a command
    try:
        msg = json.loads(line)
    except ValueError:
        continue
    if msg.get('type') != 'update':
        continue

    update = msg['neighbor']['message']['update']
    ls = update.get('attribute', {}).get('bgp-ls', {})

    # Check for SR information
    for next_hop, nlris in update.get('announce', {}).get('bgp-ls bgp-ls', {}).items():
        for nlri in nlris:
            # Log SRv6 updates
            if 'srv6-endx' in ls or 'srv6-locators' in ls:
                print(f"SRv6 Update: {json.dumps(nlri, indent=2)}", file=sys.stderr)

            # Log SR-MPLS updates
            if 'sr-prefix-sids' in ls or 'sr-adjs' in ls:
                print(f"SR-MPLS Update: {json.dumps(nlri, indent=2)}", file=sys.stderr)

    # Check for withdrawals: family -> list of NLRI
    withdrawn = update.get('withdraw', {}).get('bgp-ls bgp-ls', [])
    if withdrawn:
        print(f"SR Topology Withdrawal: {json.dumps(withdrawn, indent=2)}", file=sys.stderr)
```

### Via Logging

ExaBGP does not log the content of the BGP-LS attribute: the SR information reaches programs as JSON, as above. With `exabgp_log_level=DEBUG` and `exabgp_log_packets=true`, the messages received are logged in hexadecimal, and `exabgp decode -f "bgp-ls bgp-ls" <hex>` prints the JSON of one of them.

---

## Limitations and Considerations

### ExaBGP Limitations

1. **Receive-Only SR Topology**
   - ExaBGP receives SR information via BGP-LS
   - ExaBGP does NOT originate BGP-LS routes (6.0 can announce SR Policy routes, 5.x cannot)
   - ExaBGP does NOT program SR-MPLS labels

2. **No Forwarding Plane Integration**
   - ExaBGP does NOT insert SRv6 headers
   - ExaBGP does NOT manipulate MPLS forwarding
   - ExaBGP is control plane only (topology collection)

3. **BGP-LS Dependency**
   - SR topology must come from IGP speaker via BGP-LS
   - Requires BGP-LS capable IGP speaker (IS-IS/OSPF with BGP-LS export)

### General SR Considerations

1. **SR-MPLS vs SRv6 Choice**
   - SR-MPLS: MPLS networks, mature, label-based
   - SRv6: IPv6 networks, newer, SID-based
   - Not interoperable (choose one or run both)

2. **SRv6 Overhead**
   - SRv6 header adds packet overhead (variable size)
   - Long segment lists = larger packets
   - Consider MTU implications

3. **Operational Complexity**
   - Requires IGP extensions (IS-IS or OSPF with SR)
   - Requires SID planning and allocation
   - Requires SDN controller for path computation (typically)

### Best Practices

✅ **Do:**
- Use ExaBGP for SR topology collection
- Pass the BGP-LS information from a program to the SDN controller for path computation
- Monitor SR SID allocations
- Document SID allocation scheme

❌ **Don't:**
- Expect ExaBGP to program SR forwarding
- Mix SR-MPLS and SRv6 without careful planning

---

## See Also

- [BGP-LS Overview](BGP-LS-Overview) - BGP-LS for topology collection
- [L3VPN Overview](L3VPN-Overview) - VPN integration with SR
- [API Overview](API-Overview) - API for processing BGP-LS
- [Configuration Syntax](Configuration-Syntax) - Configuration reference

---

## References

### RFCs

- **RFC 9514**: [BGP-LS Extensions for Segment Routing over IPv6 (SRv6)](https://tools.ietf.org/html/rfc9514)
- **RFC 7752**: [North-Bound Distribution of Link-State and TE Information Using BGP](https://tools.ietf.org/html/rfc7752)
- **RFC 8986**: [SRv6 Network Programming](https://tools.ietf.org/html/rfc8986)
- **RFC 8402**: [Segment Routing Architecture](https://tools.ietf.org/html/rfc8402)
- **RFC 9256**: [Segment Routing Policy Architecture](https://tools.ietf.org/html/rfc9256)

### Internet Drafts

- **draft-ietf-spring-sr-yang**: YANG Data Model for Segment Routing
- **draft-ietf-spring-segment-routing-policy**: Segment Routing Policy Architecture

### ExaBGP Documentation

- [RFC Support](RFC-Information) - All implemented RFCs
- [RFC Information](RFC-Information) - Detailed RFC implementation list

### Implementation

- **Source Code**:
  - `src/exabgp/bgp/message/update/attribute/bgpls/link/srv6*.py` (SRv6)
  - `src/exabgp/bgp/message/update/attribute/bgpls/` (SR-MPLS)
  - `src/exabgp/protocol/family.py` (BGP-LS)
- **ExaBGP Version**: 4.x, 5.x/main

### External Resources

- [Segment Routing Architecture](https://www.segment-routing.net/)
- [Cisco SRv6 Documentation](https://www.cisco.com/c/en/us/td/docs/routers/asr9000/software/asr9k-r7-2/segment-routing/configuration/guide/b-segment-routing-cg-asr9000-72x.html)
- [Juniper Segment Routing](https://www.juniper.net/documentation/us/en/software/junos/mpls/topics/concept/segment-routing-intro.html)

---

