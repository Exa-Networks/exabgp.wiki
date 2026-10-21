# BGP Ecosystem - Alternative Implementations

> **Note**: This page compares OTHER BGP implementations in the open source ecosystem. For ExaBGP documentation, see the [Home](Home) page.

> **⚠️ Disclaimer**: This ecosystem overview and implementation analysis was written by Claude (AI assistant), not by the ExaBGP maintainer. The information is based on publicly available documentation and should be independently verified for your specific use case. Implementation choices and recommendations reflect the AI's analysis, not official endorsements.

## Table of Contents

- [Overview](#overview)
- [When to Use What - Quick Decision Guide](#when-to-use-what---quick-decision-guide)
- [Production-Ready Implementations](#production-ready-implementations)
  - [BIRD](#bird)
  - [FRRouting](#frrouting)
  - [ExaBGP](#exabgp)
  - [GoBGP](#gobgp)
  - [OpenBGPD](#openbgpd)
- [Emerging Implementations](#emerging-implementations)
  - [RustyBGP](#rustybgp)
  - [bio-routing](#bio-routing)
  - [CoreBGP](#corebgp)
  - [Ze](#ze)
  - [rustbgpd](#rustbgpd)
  - [Holo](#holo)
- [Language-Specific Options](#language-specific-options)
  - [If You Are a Go Person](#if-you-are-a-go-person)
  - [If You Are a C Person](#if-you-are-a-c-person)
  - [If You Are a Rust Person](#if-you-are-a-rust-person)
  - [If You Are a Java Person](#if-you-are-a-java-person)
  - [If You Are a Ruby Person](#if-you-are-a-ruby-person)
  - [If You Are a Perl Person](#if-you-are-a-perl-person)
  - [If You Are an Erlang Person](#if-you-are-an-erlang-person)
  - [If You Are a Haskell Person](#if-you-are-a-haskell-person)
- [Python Ecosystem](#python-ecosystem)
  - [ExaBGP - The Swiss Army Knife](#exabgp---the-swiss-army-knife)
  - [YABGP - Analysis Focus](#yabgp---analysis-focus)
  - [BaGPipe-BGP - OpenStack Integration](#bagpipe-bgp---openstack-integration)
  - [Ryu - SDN Framework](#ryu---sdn-framework)
  - [PyBal - Wikimedia Load Balancer](#pybal---wikimedia-load-balancer)
  - [pybgp - Twisted Framework](#pybgp---twisted-framework)
- [Specialized Tools](#specialized-tools)
  - [pmacct / pmbmpd - BMP Monitoring](#pmacct--pmbmpd---bmp-monitoring)
  - [pbgp-parser - PCAP Analysis](#pbgp-parser---pcap-analysis)
  - [Piranha - Network Monitoring](#piranha---network-monitoring)
  - [BgpKit - BGP Data Toolkit](#bgpkit---bgp-data-toolkit)
- [Performance Notes](#performance-notes)
- [Ecosystem Summary](#ecosystem-summary)
- [Ecosystem Summary](#ecosystem-summary)
- [See Also](#see-also)

---

## Overview

The BGP ecosystem offers a rich variety of open source implementations, each designed for different use cases and preferences. This guide helps you choose the right BGP implementation for your needs.

**Key Distinction**: Understand the difference between:
- **Full routing daemons** (BIRD, FRR, OpenBGPD) - Manage routing tables, install routes
- **Programmatic BGP tools** (ExaBGP, GoBGP library, CoreBGP) - Automation, API-driven
- **Monitoring tools** (pmacct, YABGP) - Collection and analysis

> ⚠️ **Performance Benchmark Caveat**: Performance benchmarks referenced in this document are from 2021-2022 and may not reflect current performance. Software performance can change significantly over 3-4 years, especially for actively developed projects. Treat benchmark data as historical reference only.

---

## When to Use What - Quick Decision Guide

| Your Need | Options | Characteristics |
|-----------|---------|-----------------|
| **IXP Route Server** | BIRD | Powerful policy language, widely used in IXPs |
| **Full Routing Daemon** | FRRouting, BIRD, OpenBGPD | Complete protocol suites with different focuses |
| **DDoS Mitigation** | ExaBGP, FRRouting, BIRD, GoBGP | FlowSpec support available in multiple implementations |
| **Anycast Services** | ExaBGP, GoBGP | Simple API integration, health check support |
| **Kubernetes/Cloud** | GoBGP | Cloud-native design with gRPC API |
| **Security Focus** | OpenBGPD | OpenBSD security focus, auditable codebase |
| **Network Automation** | ExaBGP, GoBGP, CoreBGP | Programmable interfaces, scriptable |
| **BGP Monitoring** | pmacct/pmbmpd, YABGP | BMP collection and BGP message analysis |
| **Java Environment** | freertr | Full-featured router application with CLI |

---

## Production-Ready Implementations

### BIRD

**Language**: C
**Website**: http://bird.network.cz/
**Status**: Mature, Active

**Description**: A routing daemon offering powerful filtering capabilities and designed for policy-heavy environments like IXPs and route servers.

**Key Features**:
- Multiple routing tables
- Powerful filtering/policy language
- IPv4 and IPv6 support
- BGP, OSPF, RIP, Babel, BFD, RPKI
- Route server capabilities
- FlowSpec support (modern versions)

**Use Cases**:
- IXP route servers
- Large routing tables
- Policy-heavy environments

---

### FRRouting

**Language**: C
**Website**: https://frrouting.org
**Status**: Mature, Active

**Description**: A full-featured open-source routing solution, successor to the Quagga project.

**History**:
- GNU Zebra (abandoned 2005) → Quagga → FRRouting (April 2017 fork)
- Created to enable more open and faster development
- Cumulus Linux 3.4+ replaced Quagga with FRR

**Key Features**:
- Full routing protocol suite (BGP, OSPF, ISIS, RIP, EIGRP, PIM, BFD)
- IPv4 and IPv6 support
- MPLS support
- BGP FlowSpec support (modern versions)
- VRF support
- Graceful restart
- Route maps and prefix lists

**Use Cases**:
- Enterprise routers
- Data center networking
- ISP routing infrastructure
- Linux-based routers

---

### ExaBGP

**Language**: Python
**Website**: https://github.com/Exa-Networks/exabgp
**Status**: Mature, Active

**Description**: A unique, Python-based tool focused on programmatic BGP peering and network automation, rather than being a full routing daemon. "The BGP swiss army knife of networking."

**Key Features**:
- Simple API (STDIN/STDOUT)
- BGP FlowSpec (pioneered open source implementation, now also in GoBGP/FRR/BIRD)
- IPv4, IPv6, MPLS VPN, EVPN, BGP-LS support
- JSON and text encoders
- External process model
- **No RIB/FIB manipulation** - pure protocol implementation

**Philosophy**:
- ExaBGP does NOT install routes in kernel routing table
- External processes handle route installation via API
- Focus on BGP protocol and programmability
- Language-agnostic integration (Python, Bash, Go, Ruby, any language)

**Performance Characteristics**:
- Python implementation
- Not designed for full routing table
- Designed for route injection/collection
- Scales to Facebook/Meta level (Katran L4LB)

**Use Cases**:
- DDoS mitigation with FlowSpec
- Anycast service announcement and management
- Dynamic load balancing
- Route injection and advertisement
- Network automation
- BGP testing and simulation
- Route monitoring and collection
- Automation and orchestration
- BGP as an API
- Integration with existing infrastructure

For complete ExaBGP documentation, see:
- [Getting Started](Quick-Start)
- [API Documentation](API-Overview)
- [FlowSpec Guide](FlowSpec-Overview)

---

### GoBGP

**Language**: Go
**Website**: https://osrg.github.io/gobgp/
**Status**: Mature, Active

**Description**: An open source BGP implementation designed from scratch for modern environments and implemented in Go. Supports modern BGP features and cloud-native deployments.

**Key Features**:
- Modern Go codebase
- gRPC API
- BGP FlowSpec support
- MRT support
- BMP (BGP Monitoring Protocol) support
- Graceful restart
- Cloud-native design
- Can be used as library or daemon

**Performance Characteristics**:
- Multi-core support
- Cloud-native design

**Use Cases**:
- Cloud-native environments
- Container networking
- Kubernetes integration
- Automation via gRPC API
- Modern application integration

---

### OpenBGPD

**Language**: C
**Website**: https://www.openbgpd.org/
**Status**: Mature, Active (OpenBSD project)

**Description**: The routing daemon developed and supported by the OpenBSD project, known for its focus on security, simplicity, and clear configuration.

**Key Features**:
- Security-focused design
- Simple configuration syntax
- IPv4 and IPv6 support
- Prefix filtering
- AS path manipulation
- Route reflector support
- Portable to other BSDs and Linux

**Performance Characteristics**:
- Single process architecture
- Focus on correctness and security

**Use Cases**:
- Security-conscious deployments
- OpenBSD systems
- Simple BGP setups

---

## Emerging Implementations

### RustyBGP

**Language**: Rust
**Website**: https://github.com/osrg/rustybgp
**Status**: Experimental

**Description**: Mission to develop a high-performance and safe BGP implementation. An experiment to implement aged and rusty BGP protocol in a modern language.

**Key Features**:
- Rust memory safety
- Multi-core design
- gRPC APIs (GoBGP compatible)
- High performance potential

**Performance Characteristics**:
- Uses all CPU cores
- Multi-core utilization

**Key Characteristics**:
- Rust memory safety
- GoBGP API compatible
- Experimental status
- Limited policy support

---

### bio-routing

**Language**: Go
**Website**: https://github.com/bio-routing/bio-rd
**Status**: Active

**Description**: A project to create a versatile, fast and reliable routing daemon in Go. bio = BGP + IS-IS + OSPF.

**Key Features**:
- Multi-protocol (BGP, IS-IS, OSPF)
- Modern Go implementation
- Designed for performance
- Modular architecture

**Key Characteristics**:
- Modern Go codebase
- Multi-protocol support
- Well-architected design
- Active development

---

### CoreBGP

**Language**: Go
**Website**: https://github.com/jwhited/corebgp
**Status**: Active

**Description**: A BGP library written in Go that implements the BGP FSM with an event-driven, pluggable model.

**Important**: This is a **library, not a daemon**. It:
- Does NOT manage RIB
- Does NOT send UPDATE messages
- User controls all behavior via plugins

**Use Cases**:
- Building custom BGP applications
- BGP-enabled services
- Research and experimentation

**Key Characteristics**:
- Pluggable architecture
- Full control for developers
- Modern Go library
- Requires custom implementation

---

### Ze

**Language**: Go
**Website**: https://ze-software.net/
**GitHub**: https://github.com/ze-software/ze
**Status**: Pre-release (active development)

**Description**: An open, programmable network OS for Linux built around a native BGP engine, with OSPF, IS-IS and MPLS in the routing core. Designed by an author with a decade of ExaBGP experience as a performant path forward for ExaBGP users.

**Key Features**:
- Native Go BGP engine (IPv4/IPv6 unicast, multicast, VPN, EVPN, FlowSpec, and more)
- YANG configuration with commit/rollback, SSH CLI, and web workbench UI
- Looking glass, Prometheus telemetry, gNMI/OpenConfig
- RPKI validation, graceful restart, modular plugins (Go modules or external processes)

**ExaBGP Compatibility**:
- Existing ExaBGP plugins run unchanged via a bridge
- `ze config migrate` converts ExaBGP configuration

**Key Characteristics**:
- Compiled Go performance vs. the Python tools
- A full network OS rather than a single-purpose BGP tool
- Pre-release: APIs and config may still change

---

### rustbgpd

**Language**: Rust
**GitHub**: https://github.com/lance0/rustbgpd
**Status**: Public alpha

**Description**: "An API-first BGP daemon in Rust for programmable route-server and control-plane use cases." Favours gRPC APIs over a CLI, with no daemon restart needed to change peers, policy, or inject routes.

**Key Features**:
- API-first: native gRPC services, gNMI/OpenConfig telemetry, transaction-backed config
- Wide address-family coverage: IPv4/IPv6 unicast, VPNv4/VPNv6, BGP-LS, EVPN/VXLAN (alpha), labeled-unicast, FlowSpec, RT-Constrain, Add-Path
- Graceful Restart / LLGR, RPKI/RTR + ASPA, BFD, BMP, MRT
- RFC 9107 Optimal Route Reflection (ORR); update-group fanout optimization

**Key Characteristics**:
- Single-owner, lockless routing state
- Modern, API-first design; narrow scope by intent (not a full multi-protocol router)
- Alpha: config and gRPC API may break between minor versions

---

### Holo

**Language**: Rust
**GitHub**: https://github.com/holo-routing/holo
**License**: MIT
**Status**: Active (funded by NLnet / NGI Zero Core)

**Description**: "A suite of routing protocols designed to support high-scale and automation-driven networks." Unlike the single-purpose Rust projects above, Holo aims to be a full multi-protocol routing daemon, and is one of the most complete open-source routing suites written in Rust.

**Key Features**:
- Multi-protocol: BGP-4, OSPFv2/v3, IS-IS, RIPv2/RIPng, BFD, LDP, VRRP, IGMP, BIER
- Automation-first: native YANG modules with gRPC and gNMI management interfaces
- Transactional configuration (atomic commit/rollback)
- Memory-safe Rust; privilege dropping and Linux capability-based security
- Extensive parallelism via the Tokio async runtime (multi-core)
- Record-and-replay for reproducible bug testing

**Key Characteristics**:
- A full routing suite, not just a BGP tool or library
- Modern management model (YANG + gRPC + gNMI) rather than a traditional CLI
- Active development; not yet as battle-tested as BIRD/FRR

---

## Language-Specific Options

### If You Are a Go Person

Go implementations available:

1. **GoBGP** - https://github.com/osrg/gobgp
   - Daemon with gRPC API
   - Full BGP feature set
   - Cloud-native design

2. **bio-routing** - https://github.com/bio-routing/bio-rd
   - Multi-protocol (BGP, IS-IS, OSPF)
   - Well-architected
   - Active development

3. **CoreBGP** - https://github.com/jwhited/corebgp
   - Library for building custom BGP apps
   - Event-driven plugin model

4. **Ze** - https://github.com/ze-software/ze
   - Network OS with a native BGP engine (pre-release)
   - ExaBGP-compatible plugins and config migration
   - SSH CLI, web UI, telemetry

---

### If You Are a C Person

C implementations available:

1. **BIRD** - http://bird.network.cz/
   - IXPs and route servers
   - Powerful policy language

2. **FRRouting** - https://frrouting.org
   - Full routing protocol suite
   - Modern development
   - Enterprise/ISP use

3. **OpenBGPD** - https://www.openbgpd.org/
   - Security-focused
   - OpenBSD quality
   - Simple configuration

---

### If You Are a Rust Person

Rust implementations available:

1. **Holo** - https://github.com/holo-routing/holo
   - Full multi-protocol routing suite (BGP, OSPF, IS-IS, RIP, BFD, LDP, VRRP, and more)
   - YANG-native management via gRPC and gNMI
   - Memory-safe, multi-core (Tokio); MIT licensed

2. **rustbgpd** - https://github.com/lance0/rustbgpd
   - API-first daemon (gRPC + gNMI)
   - Route-server / control-plane focus
   - Public alpha

3. **RustyBGP** - https://github.com/osrg/rustybgp
   - Multi-core support
   - Experimental

4. **bgpd-rs** - https://github.com/thepacketgeek/bgpd-rs
   - Educational/experimental
   - Based on bgp-rs library

5. **bgp-rs** - https://github.com/DevQps/bgp-rs
   - Library for BGP parsing
   - Used by bgpd-rs

6. **ZettaBGP** - https://docs.rs/zettabgp/latest/zettabgp/
   - Comprehensive library for parsing/composing BGP and BMP
   - 15+ address families (IPv4/IPv6, VPN, EVPN, FlowSpec)
   - For building route reflectors, monitoring systems
   - Library only (not a complete daemon)

7. **BgpKit** - https://github.com/bgpkit
   - Toolkit of libraries and tools for BGP/MRT data analysis
   - Not a routing daemon (see Specialized Tools below)

---

### If You Are a Java Person

**freertr** - http://www.freertr.org/
- Full-featured router application with CLI
- Complete routing protocol suite (BGP4, BGP6, OSPF, ISIS, and more)
- P4 integration
- DPDK support
- OS-independent packet handling
- Functions as a complete router, not just a BGP library

---

### If You Are a Ruby Person

1. **BGPFeeder** - https://github.com/BytemarkHosting/bgpfeeder
   - Lightweight static route distribution
   - Production use at Bytemark Hosting
   - Simple anycast setups

2. **bgp4r** - https://github.com/jesnault/bgp4r
   - BGP implementation in Ruby
   - Research before using

---

### If You Are a Perl Person

**bgpsimple** - Historical interest only
```
svn checkout http://bgpsimple.googlecode.com/svn/trunk/ bgpsimple-read-only
```

**Note**: Google Code is archived. Use modern alternatives.

---

### If You Are an Erlang Person

There are implementations here:

1. **eggpd** - https://github.com/ThomasHabets/eggpd
   - BGP implementation in Erlang
   - Experimental

2. **erlang-bgp** - https://github.com/brunorijsman/erlang-bgp
   - Start of an implementation
   - Very early stage

---

### If You Are a Haskell Person

**hBGP** - https://github.com/hdb3/hBGP
- BGP implementation in Haskell
- Academic/research use
- Functional programming approach

---

## Python Ecosystem

### ExaBGP - The Swiss Army Knife

**Website**: https://github.com/Exa-Networks/exabgp

The most popular Python BGP implementation, focused on automation and programmability.

**Use Cases**:
- Network automation
- DDoS mitigation (FlowSpec)
- Anycast management
- Load balancing
- Route injection

See [ExaBGP documentation](Home) for complete details.

---

### YABGP - Analysis Focus

**Website**: https://github.com/smartbgp/yabgp

You could have a look at YABGP (which came after ExaBGP):

**Description**: Yet Another BGP Python Implementation. Can establish BGP connections with routers and receive/parse BGP messages for analysis.

**Key Features**:
- BGP message parsing
- Works with Cisco/Huawei/Juniper routers
- GNS3 simulator support
- Analysis-focused

**Code Heritage**:
- Borrowed from PyBal (Wikimedia) for FSM/protocol
- References ExaBGP for message parsing

**Use Cases**:
- BGP message analysis
- Network testing
- Research and learning

**Note**: Analysis and testing focused.

---

### BaGPipe-BGP - OpenStack Integration

**Website**: https://github.com/Orange-OpenSource/bagpipe-bgp
**Organization**: Orange

If you want something which works with OpenStack:

In 2014, multiple projects started experimenting with BGP for OpenStack. Orange released BaGPipe which uses ExaBGP's classes to write their own BGP route injector with a clear focus on OpenStack. Some of their code has been ported back into ExaBGP - Thank you for the help!

**Key Features**:
- BGP VPN support
- OpenStack Neutron integration
- Based on ExaBGP classes
- EVPN support

**Note**: Designed for OpenStack deployments.

---

### Ryu - SDN Framework

**Website**: https://github.com/osrg/ryu
**Organization**: NTT

If you want something which works with OpenStack but NOT ExaBGP based:

Ok... we got it... no point in getting agitated :-) NTT supports the development of Ryu, which you should have a look at too as it added BGP support in 2014.

**Key Features**:
- SDN controller framework
- BGP support
- OpenFlow integration

**Note**: For SDN use cases.

---

### PyBal - Wikimedia Load Balancer

**Website**: git.wikimedia.org/tree/operations/debs/pybal.git
**Organization**: Wikimedia Foundation

If you want something for your website resilience:

You should look at [healthcheck](Healthcheck-Module) in ExaBGP but as you insist on not using it, the Wikimedia Foundation wrote something cool named PyBal.

**Key Features**:
- BGP-based load balancing
- Health checking
- Service announcement
- Production use at Wikimedia

**Note**: Specific to Wikimedia patterns.

---

### pybgp - Twisted Framework

**Website**: https://code.launchpad.net/pybgp

ExaBGP is not what I am looking for?

You could check pybgp:
```
bzr branch lp:pybgp
```

I am not sure if this project existed when I started ExaBGP or not but I clearly missed it! It does not support many RFCs, but has IPv4 and VPNv4/MPLS. I really like Twisted and use it a lot but did not want a dependency on it for a BGP daemon.

**Key Features**:
- Uses Twisted framework
- IPv4 and VPNv4/MPLS support
- Limited RFC support

**Note**: Limited RFC support.

---

## Specialized Tools

### pmacct / pmbmpd - BMP Monitoring

**Website**: https://github.com/pmacct/pmacct

I am looking for a BMP daemon in another language than Python:

We used to have one but... not anymore. The pmbmpd daemon of pmacct can be used to collect BMP messages, which can then be shipped to Kafka.

**Key Features**:
- BMP (RFC 7854) collector
- BGP prefix/update collection
- NetFlow, IPFIX, sFlow support
- Kafka integration
- Production-grade monitoring

**Use Cases**:
- BGP monitoring
- Network telemetry
- BGP data collection
- ISP-scale monitoring

**Note**: Widely used for BGP monitoring.

---

### pbgp-parser - PCAP Analysis

**Website**: https://github.com/de-cix/pbgp-parser
**Organization**: DE-CIX

I have some PCAP files I need parsing:

You could surely do something with ExaBGP but otherwise pbgp-parser will help you.

**Use Cases**:
- PCAP file analysis
- BGP troubleshooting
- Traffic analysis

---

### Piranha - Network Monitoring

**Website**: https://github.com/spale75/piranha

I want to know what is happening on my network:

You could surely do something with ExaBGP and otherwise Piranha can help you.

**Use Cases**:
- Network monitoring
- BGP visibility

---

### BgpKit - BGP Data Toolkit

**Website**: https://github.com/bgpkit
**Language**: Rust (with Python bindings)
**License**: MIT

An open-source toolkit for BGP/MRT **data analysis**, not routing. **NONE of these are BGP daemons** - they parse, index, and analyse routing data rather than speaking BGP to peers.

**Main projects**:
- **bgpkit-parser** - https://github.com/bgpkit/bgpkit-parser - fast MRT/BGP data parser
- **bgpkit-broker** - metadata index/API for discovering public MRT data files (RouteViews, RIPE RIS)
- **monocle** - CLI to search and analyse BGP data ("see through all BGP data")
- **pybgpkit** - Python bindings for the toolkit
- **oneio** - helper library to read files from local/HTTP/S3/FTP, transparently compressed
- **valley-free** - AS-level path analysis using the valley-free routing model

**Use Cases**:
- BGP data analysis and research
- MRT file parsing and historical route lookups
- Internet routing / security studies

**Note**: A data-analysis toolkit (complementary to ExaBGP), not a routing daemon. For live BGP/BMP monitoring see pmacct above.

---

## Performance Notes

> ⚠️ **Important**: Performance benchmarks referenced in this document are from 2021-2022 and may not reflect current performance. Software performance can change significantly over 3-4 years. Use as historical reference only.

Different implementations have different performance characteristics:

**Multi-Core Support**:
- RustyBGP, GoBGP, rustbgpd, Ze, Holo: Multi-core utilization
- BIRD, FRRouting, OpenBGPD, ExaBGP: Single-core architecture

**Rough Relative Speed** (historical benchmarks; verify for your workload):
- Fastest: BIRD, then FRR (compiled C)
- Middle: RustyBGP, OpenBGPD, then GoBGP
- Slower: freertr (Java), which is faster than the Python tools
- Slowest by far: ExaBGP and YABGP (both Python, not designed for a full table)
- Ze (Go) and rustbgpd (Rust) are compiled and performance-oriented but have no independent benchmarks yet

**Memory and CPU Considerations**:
- Each implementation has different memory and CPU requirements
- Performance varies based on use case (full table, route injection, monitoring)
- Benchmark your specific use case before choosing

---

## Implementation Characteristics

### By Language

| Language | Production-Ready | Experimental | Libraries |
|----------|-----------------|--------------|-----------|
| **C** | BIRD, FRR, OpenBGPD | - | - |
| **Python** | ExaBGP | YABGP, PyBal, pybgp | BaGPipe, Ryu |
| **Go** | GoBGP | bio-routing, Ze | CoreBGP |
| **Rust** | - | Holo, RustyBGP, rustbgpd | ZettaBGP, bgp-rs, BgpKit |
| **Java** | freertr | - | - |
| **Ruby** | - | BGPFeeder, bgp4r | - |
| **Erlang** | - | eggpd, erlang-bgp | - |
| **Haskell** | - | hBGP | - |

### ExaBGP vs. Full Routing Daemons

**ExaBGP Characteristics**:
- Pure BGP protocol implementation (no RIB/FIB manipulation)
- API-driven architecture (STDIN/STDOUT)
- Focus on automation and programmability
- Python ecosystem
- FlowSpec support (pioneered open source implementation)
- Health check integration
- Language-agnostic (any language can use the API)

**Full Routing Daemons (BIRD/FRR/OpenBGPD)**:
- Complete routing stack with RIB/FIB management
- Kernel integration and route installation
- Traditional router replacement
- Multi-protocol support (OSPF, ISIS, etc.)
- Optimized for full routing tables
- System-level integration

---

## Ecosystem Summary

### Maturity Levels

**Production-Grade (Battle-Tested)**:
- ✅ **BIRD** - IXPs worldwide
- ✅ **FRRouting** - Enterprises, ISPs, Linux distros
- ✅ **ExaBGP** - Facebook/Meta, ISPs, enterprises
- ✅ **OpenBGPD** - OpenBSD community

**Production-Ready (Proven)**:
- ✅ **GoBGP** - Cloud deployments
- ✅ **freertr** - Research networks

**Emerging (Active Development)**:
- 🔄 **RustyBGP** - Promising but experimental
- 🔄 **bio-routing** - Active development
- 🔄 **CoreBGP** - Library for developers
- 🔄 **Ze** - Go network OS + BGP engine, pre-release; ExaBGP migration target
- 🔄 **rustbgpd** - API-first Rust BGP daemon, public alpha
- 🔄 **Holo** - Full multi-protocol routing suite in Rust (BGP/OSPF/IS-IS/…), active

**Experimental / Niche**:
- 🧪 **YABGP** - Analysis focus
- 🧪 **bgpd-rs** - Learning project
- 🧪 Erlang/Haskell implementations

---

### Historical Evolution

```
1996: GNU Zebra
  ↓
2003: Quagga fork (Zebra abandoned)
  ↓
2009: ExaBGP created (Python automation)
  ↓
2010: BIRD development accelerates
  ↓
2013: GoBGP created (Go implementation)
  ↓
2017: FRRouting fork (Quagga successor)
  ↓
2018: RustyBGP experimental (Rust)
  ↓
2025: Mature ecosystem with choices for every use case
```

---

### Key Characteristics Summary

**BIRD**:
- IXPs and route servers
- Powerful policy language

**FRRouting**:
- Full routing daemon
- Multi-protocol support

**ExaBGP**:
- Automation and programmability
- Pioneered open source FlowSpec (first implementation, now also in GoBGP/FRR/BIRD)
- Simple automation API (STDIN/STDOUT, any language)
- Used by Facebook/Meta to announce the VIPs of its Katran load balancer (2018)
- Pure BGP protocol focus (no RIB/FIB)

**GoBGP**:
- Cloud-native design
- gRPC API

**OpenBGPD**:
- Security focus
- Simple configuration

**RustyBGP**:
- Rust memory safety
- Experimental status

---

## See Also

**ExaBGP Documentation**:
- [Home](Home) - Main documentation hub
- [Getting Started](Quick-Start) - Quick start guide
- [API Overview](API-Overview) - ExaBGP's unique API
- [FlowSpec](FlowSpec-Overview) - DDoS mitigation
- [Use Cases](Anycast-Management) - Real-world examples

**External Resources**:
- [BIRD Documentation](http://bird.network.cz/)
- [FRRouting Documentation](https://docs.frrouting.org/)
- [GoBGP Documentation](https://osrg.github.io/gobgp/)
- [OpenBGPD Documentation](https://www.openbgpd.org/)

**Performance References**:
- [Elegant Network BGP Testing](https://elegantnetwork.github.io/posts/) - Performance benchmarks
- Justin Pietsch articles on Medium - BGP performance analysis

---

**Still looking?**

Let me know if I missed something. This list is reviewed periodically. In 2012, we found another Python program from 2005 called "announcer", so there is surely still more out there.

http://www.dia.uniroma3.it/~compunet/bgp-probing/

---

