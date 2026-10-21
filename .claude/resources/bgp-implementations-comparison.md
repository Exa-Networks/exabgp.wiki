# Open Source BGP Implementations - Comprehensive Comparison

> **Compiled**: 2025-11-09
> **Updated**: 2026-07-07 (speed ranking corrected; freertr naming; added Ze, rustbgpd, Holo, and the BgpKit toolkit)
> **Purpose**: Complete catalog of open source BGP implementations across all languages
> **Sources**: ExaBGP wiki + web research + performance benchmarks
>
> ⚠️ **IMPORTANT CAVEAT**: Performance benchmarks referenced in this document are from 2021-2022 and may not reflect current performance. Software performance can change significantly over 3-4 years, especially for actively developed projects. Treat benchmark data as historical reference only. Projects like RustyBGP that showed poor performance in 2021 may have improved substantially since then.

## Overview

This document catalogs all known open source BGP implementations, their characteristics, use cases, performance benchmarks, and recommendations. Based on ExaBGP's "Other OSS BGP implementations" wiki page and extensive web research.

---

## 🏆 Major Production-Ready Implementations

### 1. **FRRouting (FRR)** ⭐⭐⭐⭐⭐

**Language**: C
**URL**: https://frrouting.org
**GitHub**: https://github.com/FRRouting/frr
**Status**: Active (Modern Quagga successor)

**Description**: The undisputed modern champion and spiritual successor to the legacy Quagga project, now the standard recommendation for a full-featured open-source routing solution.

**History**:
- GNU Zebra (abandoned 2005) → Quagga → FRRouting (April 2017 fork)
- Created to enable more open and faster development
- Cumulus Linux 3.4+ replaced Quagga with FRR

**Key Features**:
- Full routing protocol suite (BGP, OSPF, ISIS, RIP, EIGRP, PIM, BFD, etc.)
- IPv4 and IPv6 support
- MPLS support
- BGP FlowSpec
- VRF support
- Graceful restart
- Route maps and prefix lists
- Active development and community

**Performance**:
- Single process/core architecture
- Slightly slower than BIRD (competitive)
- FRR 8 faster than FRR 7.5.1
- ~25% slower than BIRD in some tests
- Lower memory usage than GoBGP

**Use Cases**:
- Enterprise routers
- Data center networking
- ISP routing infrastructure
- Full routing stack replacement
- Linux-based routers

**Strengths**:
- ✅ Full-featured routing daemon
- ✅ Active development
- ✅ Good documentation
- ✅ Wide protocol support
- ✅ Industry adoption

**Weaknesses**:
- ❌ C codebase (harder to contribute)
- ❌ Slightly slower than BIRD

**Recommendation**: ⭐⭐⭐⭐⭐ Default choice for full routing daemon

---

### 2. **BIRD (BIRD Internet Routing Daemon)** ⭐⭐⭐⭐⭐

**Language**: C
**URL**: http://bird.network.cz/
**GitHub**: https://gitlab.nic.cz/labs/bird
**Status**: Active

**Description**: Offers unparalleled efficiency and a powerful filtering language for high-performance, policy-heavy environments like IXPs and route servers.

**Key Features**:
- Multiple routing tables
- Powerful filtering/policy language
- IPv4 and IPv6 support
- BGP, OSPF, RIP, Babel, BFD, RPKI
- Route server capabilities
- Extremely fast performance

**Performance**:
- **Fastest BGP implementation** in most benchmarks
- Single process/core architecture
- ~25% faster than FRR
- Lowest memory usage (can fit 1M IPv4 routes in 128MB)
- ~30ns lookup with 1M routes

**Use Cases**:
- **IXP route servers** (most popular)
- High-performance routing
- Large routing tables
- Policy-heavy environments
- Service provider networks

**Strengths**:
- ✅ **Fastest performance**
- ✅ Lowest memory usage
- ✅ Powerful policy language
- ✅ Excellent for route servers
- ✅ Popular at IXPs

**Weaknesses**:
- ❌ Steeper learning curve
- ❌ Configuration syntax differs from Cisco

**Recommendation**: ⭐⭐⭐⭐⭐ Best for IXPs, route servers, high performance

---

### 3. **ExaBGP** ⭐⭐⭐⭐⭐

**Language**: Python
**URL**: https://github.com/Exa-Networks/exabgp
**Status**: Active

**Description**: A unique, Python-based tool focused on programmatic BGP peering and network automation, rather than being a full routing daemon. "The BGP swiss army knife of networking."

**Key Features**:
- Simple API (STDIN/STDOUT)
- BGP FlowSpec (pioneered open source, now also in GoBGP, FRR, BIRD)
- IPv4, IPv6, MPLS VPN support
- JSON and text encoders
- External process model
- No RIB/FIB manipulation

**Performance**:
- **Slowest by far, together with YABGP** (both are Python)
- Not designed to hold a full routing table
- Efficient for route injection/collection, not full-table convergence
- Lightweight resource usage

**Use Cases**:
- **DDoS mitigation with FlowSpec** ⭐
- Anycast service announcement
- Dynamic load balancing
- Route injection
- Network automation
- BGP testing/simulation
- Route monitoring

**Strengths**:
- ✅ **Pioneered open source FlowSpec** (first implementation; now also in GoBGP, FRR, BIRD, and others)
- ✅ Simple API (any language)
- ✅ Easy deployment (Python only)
- ✅ Flexible and scriptable
- ✅ At Facebook scale (Katran)

**Weaknesses**:
- ❌ Slower than C/Go implementations
- ❌ Not a full routing daemon
- ❌ No RIB/FIB

**Recommendation**: ⭐⭐⭐⭐⭐ Best for automation, FlowSpec, anycast

---

### 4. **GoBGP** ⭐⭐⭐⭐

**Language**: Go
**URL**: https://osrg.github.io/gobgp/
**GitHub**: https://github.com/osrg/gobgp
**Status**: Active

**Description**: An open source BGP implementation designed from scratch for modern environments and implemented in Go. Supports modern BGP features and cloud-native deployments.

**Key Features**:
- Modern Go codebase
- gRPC API
- BGP FlowSpec support
- MRT support
- BMP support
- Graceful restart
- Cloud-native design

**Performance**:
- Slow among the compiled daemons, but **faster than freertr and the Python tools (ExaBGP, YABGP)**
- Can use multiple cores
- 24 seconds vs. 3-4 seconds for BIRD/FRR (receiving a full table)
- ~2x more memory than BIRD/FRR
- High CPU usage

**Use Cases**:
- Cloud-native environments
- Container networking
- Kubernetes integration
- Automation via gRPC API
- Modern application integration

**Strengths**:
- ✅ Modern language (Go)
- ✅ gRPC API
- ✅ Easy to contribute
- ✅ Cloud-native design
- ✅ Multi-core support

**Weaknesses**:
- ❌ Slower than BIRD/FRR (though faster than freertr and the Python tools)
- ❌ High memory usage
- ❌ High CPU usage

**Recommendation**: ⭐⭐⭐⭐ Good for cloud/K8s, but consider performance

---

### 5. **OpenBGPD** ⭐⭐⭐⭐

**Language**: C
**URL**: https://www.openbgpd.org/
**GitHub**: Part of OpenBSD
**Status**: Active (OpenBSD project)

**Description**: The routing daemon developed and supported by the OpenBSD project, known for its focus on security, simplicity, and clear configuration.

**Key Features**:
- Security-focused design
- Simple configuration
- IPv4 and IPv6 support
- Prefix filtering
- AS path manipulation
- Route reflector support

**Performance**:
- **Considerably slower** with >10 neighbors (2-3x)
- **Highest memory usage** in tests
- Single process architecture

**Use Cases**:
- Security-conscious deployments
- OpenBSD systems
- Simple BGP setups
- Small to medium deployments

**Strengths**:
- ✅ Security-focused
- ✅ Simple configuration
- ✅ OpenBSD quality
- ✅ Clean codebase

**Weaknesses**:
- ❌ **Slowest performance** (2-3x slower)
- ❌ **Highest memory usage**
- ❌ Limited features vs. FRR/BIRD

**Recommendation**: ⭐⭐⭐⭐ Good for security-focused or small deployments

---

## 🚀 Modern/Experimental Implementations

### 6. **RustyBGP** ⭐⭐⭐

**Language**: Rust
**URL**: https://github.com/osrg/rustybgp
**Status**: Active but experimental

**Description**: Mission to develop a high-performance and safe BGP implementation. An experiment to implement aged and rusty BGP protocol in a modern language.

**Key Features**:
- Rust memory safety
- Multi-core design
- gRPC APIs (GoBGP compatible)
- High performance potential

**Performance**:
- **Slower than BIRD/FRR** in current state
- Uses all CPU cores efficiently
- **Lowest memory usage** in high-neighbor tests
- More efficient than FRR but slower

**Use Cases**:
- Experimental deployments
- Multi-core systems
- Memory-constrained environments

**Strengths**:
- ✅ Rust memory safety
- ✅ Multi-core utilization
- ✅ Low memory usage
- ✅ GoBGP API compatible

**Weaknesses**:
- ❌ Not yet fully formed BGP stack
- ❌ Limited policy support
- ❌ Experimental status
- ❌ Slower than mature implementations

**Recommendation**: ⭐⭐⭐ Promising but not production-ready

---

### 7. **bio-routing (bio-rd)** ⭐⭐⭐

**Language**: Go
**URL**: https://github.com/bio-routing/bio-rd
**Status**: Active

**Description**: A project to create a versatile, fast and reliable routing daemon in Go. bio = BGP + IS-IS + OSPF.

**Key Features**:
- Multi-protocol (BGP, IS-IS, OSPF)
- Modern Go implementation
- Designed for performance
- Modular architecture

**Use Cases**:
- Modern routing implementations
- Go-based infrastructure
- Multi-protocol support

**Strengths**:
- ✅ Modern Go codebase
- ✅ Multi-protocol
- ✅ Well-architected

**Weaknesses**:
- ❌ Less mature than FRR/BIRD
- ❌ Limited adoption

**Recommendation**: ⭐⭐⭐ Interesting but consider maturity

---

### 8. **CoreBGP** ⭐⭐⭐

**Language**: Go
**URL**: https://github.com/jwhited/corebgp
**GitHub**: https://github.com/jwhited/corebgp

**Description**: A BGP library written in Go that implements the BGP FSM with an event-driven, pluggable model.

**Key Features**:
- **Library, not a daemon**
- Event-driven plugin model
- Does NOT manage RIB
- Does NOT send UPDATE messages
- User controls all behavior

**Use Cases**:
- Building custom BGP applications
- BGP-enabled services
- Research and experimentation

**Strengths**:
- ✅ Pluggable architecture
- ✅ Full control for developers
- ✅ Modern Go library

**Weaknesses**:
- ❌ Not a ready-to-use daemon
- ❌ Requires custom implementation

**Recommendation**: ⭐⭐⭐ For developers building BGP apps

---

### 🆕 **Ze** ⭐⭐⭐⭐

**Language**: Go
**URL**: https://ze-software.net/
**GitHub**: https://github.com/ze-software/ze
**Status**: Pre-release (active development, 2026)

**Description**: An open, programmable network OS for Linux built around a native, high-performance BGP engine, with OSPF, IS-IS and MPLS in the routing core. Designed by an author with a decade of ExaBGP experience as a performant path forward for ExaBGP users, and built rapidly with AI coding assistants.

**Key Features**:
- Native Go BGP engine (IPv4/IPv6 unicast, multicast, VPN, EVPN, FlowSpec, and more)
- OSPF, IS-IS, MPLS routing core
- YANG-based configuration with commit/rollback
- SSH CLI (with diff/commit) and web workbench UI
- Looking glass, Prometheus telemetry, gNMI/OpenConfig
- RPKI validation, graceful restart
- Modular plugin architecture (Go modules or external processes)
- MCP server integration for AI assistants
- Zero-copy wire optimizations for performance

**ExaBGP Compatibility**:
- Existing ExaBGP plugins run unchanged via a bridge
- `ze config migrate` converts ExaBGP configuration
- Positioned as a migration target for ExaBGP deployments

**Deployment**:
- Runs on any Linux distro (systemd or other process manager)
- Dedicated bootable image built with gokrazy for appliance-style hardware

**Performance**:
- Compiled Go with zero-copy wire handling; designed for performance
- No independent third-party benchmarks published yet (pre-release)

**Strengths**:
- ✅ Full network OS, not just a BGP tool
- ✅ Native ExaBGP config/plugin migration path
- ✅ Modern operator tooling (CLI, web UI, telemetry)
- ✅ Extensive automated testing (12,800+ unit, 900+ functional, 57 fuzz targets)
- ✅ Compiled performance (Go) vs. the Python tools

**Weaknesses**:
- ❌ Not yet released; APIs and config syntax may still change
- ❌ Limited operational mileage so far
- ❌ Some advanced features still incomplete

**Recommendation**: ⭐⭐⭐⭐ Promising performant successor for ExaBGP users; watch for the first release before production use

---

## 🐍 Python Implementations

### 9. **YABGP** ⭐⭐⭐

**Language**: Python
**URL**: https://github.com/smartbgp/yabgp
**PyPI**: https://pypi.org/project/yabgp/
**Status**: Active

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

**Strengths**:
- ✅ Python (easy to modify)
- ✅ Good for analysis
- ✅ Works with real routers

**Weaknesses**:
- ❌ Not designed for production routing
- ❌ Limited feature set
- ❌ **Among the slowest, with ExaBGP** (both are Python)

**Recommendation**: ⭐⭐⭐ Good for analysis and testing

---

### 10. **PyBal** ⭐⭐

**Language**: Python
**URL**: git.wikimedia.org/tree/operations/debs/pybal.git
**Organization**: Wikimedia Foundation
**Status**: Active (for Wikimedia)

**Description**: BGP-based load balancer for website resilience. Written by Wikimedia Foundation.

**Key Features**:
- BGP-based load balancing
- Health checking
- Service announcement

**Use Cases**:
- Website resilience
- Load balancing with BGP

**Strengths**:
- ✅ Production use at Wikimedia
- ✅ Python codebase

**Weaknesses**:
- ❌ Specific to Wikimedia use case

**Recommendation**: ⭐⭐ Niche use case

---

### 11. **pybgp** ⭐⭐

**Language**: Python
**URL**: https://code.launchpad.net/pybgp
**Status**: Inactive?

**Description**: Another Python BGP implementation. Supports IPv4 and VPNv4/MPLS.

**Key Features**:
- Uses Twisted framework
- IPv4 and VPNv4/MPLS support
- Limited RFC support

**Strengths**:
- ✅ Twisted framework
- ✅ VPNv4 support

**Weaknesses**:
- ❌ Limited RFC support
- ❌ Unclear active status
- ❌ Twisted dependency

**Recommendation**: ⭐⭐ Consider ExaBGP or YABGP instead

---

## 🦀 Rust Implementations

### 🆕 **Holo** ⭐⭐⭐⭐

**Language**: Rust
**URL**: https://github.com/holo-routing/holo
**License**: MIT
**Status**: Active (funded by NLnet / NGI Zero Core)

**Description**: "A suite of routing protocols designed to support high-scale and automation-driven networks." Unlike the Rust libraries and single-purpose daemons below, Holo aims to be a full multi-protocol routing daemon, and is arguably the most complete open-source routing suite written in Rust to date.

**Key Features**:
- Multi-protocol suite: BGP-4, OSPFv2/v3, IS-IS, RIPv2/RIPng, BFD, LDP, VRRP, IGMP, BIER
- Automation-first: native YANG modules exposed over gRPC and gNMI (no traditional CLI)
- Transactional configuration with atomic changes
- Memory-safe Rust; privilege dropping and Linux capability-based security
- DoS protection via isolated, supervised async tasks
- Record-and-replay for reproducible bug testing
- Extensive parallelism via the Tokio runtime (multi-core)

**Performance**:
- Compiled Rust with heavy Tokio-based parallelism; designed for multi-core scale
- No independent third-party BGP benchmarks published in this doc's dataset

**Use Cases**:
- Full multi-protocol routing daemon in a memory-safe language
- Automation-driven networks (YANG/gRPC/gNMI management)
- Operators wanting a Rust alternative to FRR/BIRD

**Strengths**:
- ✅ Full routing suite (not just BGP), memory-safe Rust
- ✅ YANG-native management (gRPC + gNMI)
- ✅ Transactional config, strong security posture
- ✅ Active development with institutional funding (NLnet)

**Weaknesses**:
- ❌ Younger and less battle-tested than FRR/BIRD
- ❌ Management is YANG/gRPC-first (no classic CLI)
- ❌ Smaller ecosystem/community than the C incumbents

**Recommendation**: ⭐⭐⭐⭐ The most complete Rust routing suite; promising FRR/BIRD alternative, maturing

---

### 12. **bgpd-rs** ⭐⭐

**Language**: Rust
**URL**: https://github.com/thepacketgeek/bgpd-rs
**Status**: Experimental

**Description**: BGP Peering Tool in Rust by ThePacketGeek.

**Key Features**:
- Rust implementation
- Uses bgp-rs library
- Learning/experimental

**Use Cases**:
- Learning Rust + BGP
- Experimentation

**Strengths**:
- ✅ Rust safety
- ✅ Educational

**Weaknesses**:
- ❌ Not production-ready
- ❌ Limited features

**Recommendation**: ⭐⭐ Educational/experimental

---

### 13. **bgp-rs (DevQps)** ⭐⭐

**Language**: Rust
**URL**: https://github.com/DevQps/bgp-rs
**Status**: Library

**Description**: BGP library in Rust. Used as base for bgpd-rs.

**Key Features**:
- Library for BGP parsing
- Protocol implementation

**Recommendation**: ⭐⭐ Library for developers

---

### 14. **ZettaBGP** ⭐⭐⭐⭐

**Language**: Rust
**URL**: https://docs.rs/zettabgp/latest/zettabgp/
**Crates.io**: https://crates.io/crates/zettabgp
**Status**: Active library

**Description**: Comprehensive Rust library for parsing and composing BGP and BMP (BGP Monitoring Protocol) messages. Designed for building route reflectors, monitoring systems, and analytics platforms.

**Key Features**:
- BGP message types: Open, Notification, Keepalive, Update
- BMP v3 support (Initiation, Termination, PeerUpNotification, RouteMonitoring)
- 15+ address families: IPv4/IPv6 unicast/multicast/labeled, VPN, EVPN, FlowSpec
- Path attributes: MED, Origin, AS Path, Communities, Extended Communities, Cluster List, Originator ID
- Advanced features: Graceful Restart, LLGR, ADD-PATH
- **FlowSpec**: Both IPv4 and IPv6
- **EVPN**: Full support
- Dual-licensed: MIT or Apache 2.0

**Use Cases**:
- Building BGP route reflectors
- BGP monitoring systems
- BGP analytics platforms
- Protocol parsing/composition toolkit

**Strengths**:
- ✅ Rust memory safety and performance
- ✅ Comprehensive protocol support (BGP + BMP)
- ✅ Modern address families (EVPN, FlowSpec, VPN)
- ✅ Library design (flexible integration)
- ✅ Active maintenance
- ✅ Well-structured API

**Weaknesses**:
- ❌ Library only (not a complete daemon)
- ❌ 43% documentation coverage
- ❌ Requires Rust knowledge
- ❌ No performance benchmarks available

**Comparison**:
- Similar scope to GoBGP library
- More comprehensive than bgp-rs (DevQps)
- Complementary to RustyBGP (library vs. daemon)

**Recommendation**: ⭐⭐⭐⭐ Excellent library for building custom BGP applications in Rust

---

### 🆕 **rustbgpd** ⭐⭐⭐

**Language**: Rust
**URL**: https://github.com/lance0/rustbgpd
**Author**: Lance (lance0)
**Status**: Public alpha (v0.50.0, 2026)

**Description**: "An API-first BGP daemon in Rust for programmable route-server and control-plane use cases." Targets data-center fabrics, IXP route servers, and automation-heavy control planes, favouring gRPC APIs over a traditional CLI (no daemon restart to change peers, policy, or inject routes).

**Key Features**:
- API-first: eleven native gRPC v1 services, gNMI/OpenConfig telemetry, transaction-backed config
- Address families: IPv4/IPv6 unicast, VPNv4/VPNv6 (route-reflector/controller feed), BGP-LS, EVPN/VXLAN (alpha), labeled-unicast, FlowSpec, RT-Constrain (SAFI 132), Add-Path
- Graceful Restart / LLGR
- RPKI/RTR validation and ASPA path verification
- BFD, BMP (RFC 7854/8671/9069), MRT dumps
- RFC 9107 Optimal Route Reflection (ORR) with SPF topology computation
- Update-group fanout optimization (~28x convergence speedup at scale)
- Typed, compiled policy language (`.rpol`) with per-term hit counters

**Architecture**:
- Single-owner routing state, no locks; bounded inter-task channels
- Pure BGP FSM with explicit per-family boundaries

**Performance**:
- Rust, lockless, multicore-friendly; designed for fast convergence
- Interop-tested against FRR 10.3.1, GoBGP and BIRD; no independent speed benchmarks published yet

**Strengths**:
- ✅ Rust memory safety and performance
- ✅ API-first control plane (gRPC + gNMI), no restarts to reconfigure
- ✅ Broad address-family coverage for its age
- ✅ RFC 9107 ORR (uncommon among OSS daemons)

**Weaknesses**:
- ❌ Public alpha; config/gRPC API may break between minor versions
- ❌ EVPN/VXLAN still alpha
- ❌ Narrow scope by design (not a full multi-protocol router)

**Recommendation**: ⭐⭐⭐ Interesting modern, API-first route-server / control-plane daemon; alpha status

---

## 💎 Ruby Implementations

### 15. **BGPFeeder** ⭐⭐⭐

**Language**: Ruby
**URL**: https://github.com/BytemarkHosting/bgpfeeder
**Organization**: Bytemark Hosting
**Status**: Active

**Description**: A BGPv4 daemon to distribute an infrequently-changing set of static routes.

**Key Features**:
- Lightweight static route distribution
- Does NOT listen on port 179
- Discards UPDATE messages
- Simple state machine (not RFC 1771 compliant)

**Use Cases**:
- Static route announcement
- Simple anycast setups

**Strengths**:
- ✅ Simple and lightweight
- ✅ Production use at Bytemark

**Weaknesses**:
- ❌ Not a "proper" BGP daemon
- ❌ Very limited functionality

**Recommendation**: ⭐⭐⭐ For simple static routing only

---

### 16. **bgp4r** ⭐⭐

**Language**: Ruby
**URL**: https://github.com/jesnault/bgp4r
**Status**: Unknown

**Description**: BGP implementation in Ruby.

**Note**: Limited information available.

**Recommendation**: ⭐⭐ Research before using

---

## ☕ Java Implementation

### 17. **freertr** ⭐⭐⭐⭐

**Language**: Java
**URL**: http://www.freertr.org/
**Status**: Active

**Description**: Free, open source router OS process made by network/software engineers (the project's own name is *freertr*, sometimes written freeRouter). Independent of underlying OS capabilities since it handles packets itself.

**Key Features**:
- Full routing protocol suite
- BGP4 and BGP6
- OSPF, ISIS, RIP, EIGRP, RIFT, Babel, OLSR
- PIM, MSDP support
- MPLS, VRF, VPLS
- P4 integration
- DPDK support

**Performance**:
- Handles packets in userspace
- DPDK acceleration available
- Slower than GoBGP, but faster than the Python tools (ExaBGP, YABGP)

**Use Cases**:
- Network simulation
- Research environments
- Java-based infrastructure
- P4 programmable networks

**Strengths**:
- ✅ Full protocol suite
- ✅ OS-independent
- ✅ P4 integration
- ✅ Active development

**Weaknesses**:
- ❌ Java overhead
- ❌ Less mainstream adoption

**Recommendation**: ⭐⭐⭐⭐ Interesting for research/simulation

---

## 🔧 Perl Implementation

### 17. **bgpsimple** ⭐

**Language**: Perl
**URL**: svn checkout http://bgpsimple.googlecode.com/svn/trunk/ bgpsimple-read-only
**Status**: Inactive (Google Code archived)

**Note**: Historical interest only.

**Recommendation**: ⭐ Use modern alternatives

---

## 🧪 Erlang Implementations

### 18. **eggpd** ⭐⭐

**Language**: Erlang
**URL**: https://github.com/ThomasHabets/eggpd
**Author**: Thomas Habets
**Status**: Experimental

**Description**: BGP implementation in Erlang.

**Use Cases**:
- Erlang-based infrastructure
- Experimentation

**Recommendation**: ⭐⭐ Experimental

---

### 19. **erlang-bgp (brunorijsman)** ⭐

**Language**: Erlang
**URL**: https://github.com/brunorijsman/erlang-bgp
**Status**: Start of implementation

**Note**: Very early stage.

**Recommendation**: ⭐ Research project

---

## 📐 Haskell Implementation

### 20. **hBGP** ⭐⭐

**Language**: Haskell
**URL**: https://github.com/hdb3/hBGP
**Status**: Implementation available

**Description**: BGP implementation in Haskell.

**Use Cases**:
- Functional programming research
- Haskell infrastructure

**Recommendation**: ⭐⭐ Academic/research use

---

## 🔍 Related Tools & Libraries

### 21. **BaGPipe-BGP** ⭐⭐⭐

**Language**: Python (ExaBGP-based)
**URL**: https://github.com/Orange-OpenSource/bagpipe-bgp
**Organization**: Orange
**Status**: Active

**Description**: ExaBGP fork with lightweight implementation of BGP VPNs, focused on OpenStack integration.

**Key Features**:
- BGP VPN support
- OpenStack Neutron integration
- Based on ExaBGP classes
- EVPN support

**Use Cases**:
- OpenStack cloud networking
- BGP VPN deployments
- Data center gateway integration

**Strengths**:
- ✅ OpenStack integration
- ✅ Production use at Orange

**Recommendation**: ⭐⭐⭐ For OpenStack deployments

---

### 22. **Ryu (NTT)** ⭐⭐⭐

**Language**: Python
**URL**: https://github.com/osrg/ryu
**Organization**: NTT
**Status**: Active

**Description**: SDN framework with BGP support added in 2014.

**Key Features**:
- SDN controller framework
- BGP support
- OpenFlow integration

**Use Cases**:
- SDN controllers
- BGP + OpenFlow integration

**Recommendation**: ⭐⭐⭐ For SDN use cases

---

### 23. **pmacct / pmbmpd** ⭐⭐⭐⭐

**Language**: C
**URL**: https://github.com/pmacct/pmacct
**Website**: http://www.pmacct.net/
**Status**: Active

**Description**: Passive network monitoring tools with BGP/BMP support. Not a BGP daemon but a BMP (BGP Monitoring Protocol) collector.

**Key Features**:
- BMP (RFC 7854) collector
- BGP prefix/update collection
- NetFlow, IPFIX, sFlow support
- Kafka integration

**Use Cases**:
- BGP monitoring
- Network telemetry
- BGP data collection
- ISP-scale monitoring

**Strengths**:
- ✅ Production-grade monitoring
- ✅ ISP deployments
- ✅ Comprehensive telemetry

**Recommendation**: ⭐⭐⭐⭐ Essential for BGP monitoring

---

### 24. **pbgp-parser (DE-CIX)** ⭐⭐⭐

**Language**: Unknown
**URL**: https://github.com/de-cix/pbgp-parser
**Organization**: DE-CIX
**Status**: Active

**Description**: PCAP file parser for BGP.

**Use Cases**:
- PCAP analysis
- BGP troubleshooting

**Recommendation**: ⭐⭐⭐ Useful tool

---

### 25. **Piranha** ⭐⭐

**Language**: Unknown
**URL**: https://github.com/spale75/piranha
**Status**: Unknown

**Description**: Network monitoring tool.

**Recommendation**: ⭐⭐ Research before using

---

### 26. **BgpKit (BGP Data Toolkit)** 📦

**Language**: Rust (with Python bindings)
**URL**: https://github.com/bgpkit
**License**: MIT
**Status**: Active

**Description**: An open-source organization providing a toolkit for BGP/MRT **data analysis**. **NONE of these are BGP daemons** - they parse, index, and analyse routing data rather than speaking BGP to peers.

**Main projects**:
- **bgpkit-parser** (https://github.com/bgpkit/bgpkit-parser) - fast MRT/BGP data parser library
- **bgpkit-broker** - metadata index/API for discovering public MRT data files (RouteViews, RIPE RIS)
- **monocle** - CLI to search and analyse BGP data ("see through all BGP data")
- **pybgpkit** - Python bindings for the toolkit
- **oneio** - helper library to read files from local/HTTP/S3/FTP, transparently compressed
- **valley-free** - AS-level path analysis using the valley-free routing model

**Use Cases**:
- BGP data analysis and research
- MRT file parsing and historical route lookups
- Internet routing / routing-security studies

**Note**: A data-analysis toolkit, not a routing daemon. Complementary to ExaBGP (which speaks BGP live); overlaps in spirit with pmacct for the collection/analysis side.

**Recommendation**: 📦 Excellent toolkit for BGP/MRT data analysis in Rust or Python

---

## 📊 Performance Comparison Summary

### Speed Ranking (Fastest to Slowest)

1. **BIRD** - ⚡⚡⚡⚡⚡ Fastest
2. **FRR** - ⚡⚡⚡⚡ Very fast (25% slower than BIRD)
3. **RustyBGP** - ⚡⚡⚡ Moderate (multicore, improving)
4. **OpenBGPD** - ⚡⚡ Slow (2-3x slower than BIRD, >10 neighbors)
5. **GoBGP** - ⚡⚡ Slow (24s vs 3-4s), but faster than freertr and the Python tools
6. **freertr** - ⚡ Slower than GoBGP (Java)
7. **ExaBGP** and **YABGP** - 🐢 Slowest by far (both Python; not designed for a full table)

> **Ze** (Go) and **rustbgpd** (Rust) are compiled and designed for performance, but have no independent third-party benchmarks yet (pre-release / alpha), so they are not slotted into this ranking.

### Memory Usage Ranking (Lowest to Highest)

1. **RustyBGP** - Lowest (high neighbor count)
2. **BIRD** - Very low
3. **FRR** - Low
4. **GoBGP** - 2x more than BIRD/FRR
5. **OpenBGPD** - Highest in tests

### Multi-Core Support

- **Multi-core**: RustyBGP, GoBGP, rustbgpd, Ze, Holo
- **Single-core**: BIRD, FRR, OpenBGPD, ExaBGP

---

## 🎯 Use Case Recommendations

### For IXP Route Servers
**Winner**: **BIRD** ⭐⭐⭐⭐⭐
- Fastest performance
- Powerful policy language
- Industry standard for route servers
- Lowest memory usage

---

### For Full Routing Daemon (Enterprise/ISP)
**Winner**: **FRRouting** ⭐⭐⭐⭐⭐
- Modern, actively developed
- Full protocol suite
- Good performance
- Wide adoption
- Excellent documentation

---

### For DDoS Mitigation / FlowSpec
**Winner**: **ExaBGP** ⭐⭐⭐⭐⭐
- Pioneered open source FlowSpec (first implementation; now also in GoBGP, FRR, BIRD)
- Simple API for automation
- Proven at Facebook scale
- Easy integration

---

### For Network Automation / Anycast
**Winner**: **ExaBGP** ⭐⭐⭐⭐⭐
- STDIN/STDOUT API
- Any language integration
- Python flexibility
- Health check integration
- Facebook Katran uses it

---

### For Cloud-Native / Kubernetes
**Winners**:
1. **GoBGP** ⭐⭐⭐⭐ - gRPC API, modern design
2. **ExaBGP** ⭐⭐⭐⭐ - Simple integration
3. **bio-routing** ⭐⭐⭐ - Go-native

---

### For Security-Focused Deployments
**Winner**: **OpenBGPD** ⭐⭐⭐⭐
- OpenBSD security focus
- Simple, auditable code
- Clear configuration

---

### For High-Performance Environments
**Winner**: **BIRD** ⭐⭐⭐⭐⭐
- Fastest BGP implementation
- Lowest memory usage
- Handles full routing tables efficiently

---

### For Research / Experimentation
**Winners**:
1. **freertr** ⭐⭐⭐⭐ - Full features, P4 support
2. **RustyBGP** ⭐⭐⭐ - Modern Rust
3. **YABGP** ⭐⭐⭐ - Analysis focus

---

## 🔥 Quick Decision Matrix

| Need | Choose | Why |
|------|--------|-----|
| IXP Route Server | **BIRD** | Fastest, best policies |
| Full Routing Daemon | **FRRouting** | Modern, complete, supported |
| DDoS Mitigation | **ExaBGP** | Pioneered OSS FlowSpec, simple API |
| Anycast Services | **ExaBGP** | Simple API, proven |
| Kubernetes/Cloud | **GoBGP** | Cloud-native, gRPC |
| Maximum Performance | **BIRD** | Fastest implementation |
| Security First | **OpenBGPD** | OpenBSD security |
| Network Automation | **ExaBGP** | Scriptable, flexible |
| Java Environment | **freertr** | Full-featured Java |
| BGP Monitoring | **pmacct/pmbmpd** | BMP collector |

---

## 📈 Maturity & Adoption Levels

### Production-Grade (Battle-Tested)
- ✅ **BIRD** - IXPs worldwide
- ✅ **FRRouting** - Enterprises, ISPs, Linux distros
- ✅ **ExaBGP** - Facebook, ISPs, enterprises
- ✅ **OpenBGPD** - OpenBSD community

### Production-Ready (Proven)
- ✅ **GoBGP** - Cloud deployments
- ✅ **freertr** - Research networks

### Emerging (Active Development)
- 🔄 **RustyBGP** - Promising but experimental
- 🔄 **bio-routing** - Active development
- 🔄 **CoreBGP** - Library for developers
- 🔄 **Ze** - Go network OS + BGP engine, pre-release; ExaBGP migration target
- 🔄 **rustbgpd** - API-first Rust BGP daemon, public alpha
- 🔄 **Holo** - Full multi-protocol routing suite in Rust (BGP/OSPF/IS-IS/…), active

### Experimental / Niche
- 🧪 **YABGP** - Analysis focus
- 🧪 **bgpd-rs** - Learning project
- 🧪 Erlang/Haskell implementations

---

## 🌐 Ecosystem Overview

### By Language Popularity

**C** (Production Grade):
- BIRD ⭐⭐⭐⭐⭐
- FRRouting ⭐⭐⭐⭐⭐
- OpenBGPD ⭐⭐⭐⭐

**Python** (Automation):
- ExaBGP ⭐⭐⭐⭐⭐
- YABGP ⭐⭐⭐
- PyBal ⭐⭐

**Go** (Cloud-Native):
- GoBGP ⭐⭐⭐⭐
- Ze ⭐⭐⭐⭐ (network OS, pre-release)
- bio-routing ⭐⭐⭐
- CoreBGP ⭐⭐⭐

**Rust** (Emerging):
- Holo ⭐⭐⭐⭐ (full multi-protocol routing suite)
- rustbgpd ⭐⭐⭐ (API-first daemon, alpha)
- RustyBGP ⭐⭐⭐
- ZettaBGP ⭐⭐⭐⭐ (library)
- BgpKit 📦 (data-analysis toolkit)
- bgpd-rs ⭐⭐

**Java** (Specialized):
- freertr ⭐⭐⭐⭐

**Ruby** (Niche):
- BGPFeeder ⭐⭐⭐
- bgp4r ⭐⭐

---

## 📚 Historical Evolution

```
1996: GNU Zebra
  ↓
2003: Quagga fork (Zebra abandoned)
  ↓
2009: ExaBGP created (Python automation)
  ↓
2010: BIRD development
  ↓
2013: GoBGP created (Go implementation)
  ↓
2017: FRRouting fork (Quagga successor)
  ↓
2018: RustyBGP experimental (Rust)
  ↓
2025: Mature ecosystem with choices for every use case
  ↓
2026: rustbgpd (API-first Rust daemon) and Ze (Go network OS, ExaBGP migration path)
```

---

## 🎓 Learning Resources

### For Beginners
1. **ExaBGP** - Simplest to start (Python + API)
2. **FRRouting** - Most documentation
3. **BIRD** - Excellent docs once you learn syntax

### For Research
1. **freertr** - Full features for testing
2. **YABGP** - BGP message analysis
3. **ExaBGP** - Protocol experimentation

### For Contributors
1. **GoBGP** - Modern Go codebase
2. **RustyBGP** - Rust learning
3. **bio-routing** - Active Go project

---

## 💡 Key Takeaways

1. **No single "best" implementation** - depends on use case
2. **BIRD = Performance king** for IXPs and route servers
3. **FRRouting = Default choice** for full routing daemon
4. **ExaBGP = Automation specialist** for FlowSpec/anycast
5. **GoBGP = Cloud-native** but slower
6. **OpenBGPD = Security focus** but slower
7. **Rust/Go = Future** but not yet mature

---

## 🔗 Additional Resources

- **Performance Benchmarks**: https://elegantnetwork.github.io/posts/
- **Justin Pietsch Testing**: Medium articles on BGP performance
- **ExaBGP Wiki**: https://github.com/Exa-Networks/exabgp/wiki
- **BIRD Documentation**: http://bird.network.cz/
- **FRR Documentation**: https://docs.frrouting.org/

---

## 📝 Summary Table

| Implementation | Language | Status | Speed | Memory | Use Case | Rating |
|---------------|----------|--------|-------|--------|----------|--------|
| **BIRD** | C | Mature | ⚡⚡⚡⚡⚡ | Low | IXP/Performance | ⭐⭐⭐⭐⭐ |
| **FRRouting** | C | Mature | ⚡⚡⚡ | Low | Full Daemon | ⭐⭐⭐⭐⭐ |
| **ExaBGP** | Python | Mature | 🐢 | Low | Automation | ⭐⭐⭐⭐⭐ |
| **GoBGP** | Go | Mature | ⚡⚡ | High | Cloud/K8s | ⭐⭐⭐⭐ |
| **OpenBGPD** | C | Mature | ⚡⚡ | High | Security | ⭐⭐⭐⭐ |
| **RustyBGP** | Rust | Experimental | ⚡⚡⚡ | Lowest | Research | ⭐⭐⭐ |
| **Holo** | Rust | Active | N/A* | ? | Multi-protocol routing suite | ⭐⭐⭐⭐ |
| **rustbgpd** | Rust | Alpha | N/A* | ? | API-first daemon | ⭐⭐⭐ |
| **Ze** | Go | Pre-release | ⚡⚡⚡⚡ | ? | Network OS / ExaBGP migration | ⭐⭐⭐⭐ |
| **freertr** | Java | Active | ⚡ | Medium | Research/P4 | ⭐⭐⭐⭐ |
| **bio-routing** | Go | Active | ? | ? | Multi-protocol | ⭐⭐⭐ |
| **YABGP** | Python | Active | 🐢 | ? | Analysis | ⭐⭐⭐ |

\* Compiled and performance-oriented, but no independent benchmarks published yet.

---

**Last Updated**: 2026-07-07
**Total Implementations Documented**: 29+
**Production-Ready**: 6
**Experimental**: 13+
**Languages Covered**: 10 (C, Python, Go, Rust, Java, Ruby, Perl, Erlang, Haskell, PHP)

---

**For Documentation Writers**:

Use this document to:
1. Compare ExaBGP with alternatives
2. Show ExaBGP's unique position (FlowSpec, automation)
3. Recommend alternatives for different use cases
4. Demonstrate ecosystem awareness
5. Link to community resources

**ExaBGP's Unique Value**: Pioneered open source FlowSpec (first implementation) + simplest automation API + documented production use (Facebook/Meta Katran).

