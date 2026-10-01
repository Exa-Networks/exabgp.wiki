# ExaBGP Wiki

Welcome to the comprehensive ExaBGP documentation. This wiki covers everything from beginner setup to advanced features and production deployments.

## 🚨 Common Problem - Pipe Filling

> Many ExaBGP program examples found online never read the answers ExaBGP sends back. ExaBGP answers each command a program writes with one line on the program's standard input, `done` or `error`, and the program has to read it. In 5.x and 4.x, once the 64 KiB pipe is full, ExaBGP blocks and stops doing anything else, its BGP sessions included. In 6.0 the unread answers accumulate in ExaBGP's memory without limit.
>
> A program should read the answer after each command, which also tells it whether the command worked. When it has no use for the answers, it can turn them off for itself (`disable-ack` in 5.x, `session ack disable` in 6.0), or they can be turned off for every program with `export exabgp_api_ack=false`, which is the only way in 4.x.
>
> The built-in [health checker](Healthcheck-Module) reads its answers. See [Reading the answers](Writing-API-Programs#reading-the-answers) for programs which do it correctly.


## Important Notice

**ExaBGP does NOT manipulate the RIB (Routing Information Base) or FIB (Forwarding Information Base).**

ExaBGP is a pure BGP protocol implementation that:
- Implements the BGP-4 protocol and modern extensions
- Provides JSON/text API for external process communication
- Maintains internal routing information
- **Does NOT** install routes into the kernel routing table
- **Does NOT** modify forwarding tables

If you need FIB manipulation, consider alternatives like [BIRD](http://bird.network.cz/) or [FRRouting](https://frrouting.org/).

## Version Compatibility

- **5.0 (stable):** The released version (5.0.13), installed by `pip`, `pipx` and most OS packages. SRv6, BGP-MUP, security fixes. Python 3.8+.
- **`main` (development):** Will become 6.0, but it is not 6.0 yet and nothing is tagged. Work in progress towards the asyncio engine, interactive CLI, shell completion and health monitoring API. The message code can also be compiled with mypyc for 1.4 to 2.1 times the speed, experimentally: see [Compiled Build](Compiled-Build). The full unit and functional test suites run on every commit. **Python 3.12+ required**. See [5.x to 6.0.0 Migration](From-5.x-to-6.x).
- **4.x (End of Life):** Critical fixes only. Python 3.6+. See [4.x to 5.0.0 Migration Guide](From-4.x-to-5.x).

Both 5.0 and `main` are supported. **If you have no preference, use 5.0** (`git checkout 5.0`, or `pip install exabgp`). Use `main` if you want the features being built for 6.0 and run Python 3.12 or later.

Note that `git clone` and `docker pull ghcr.io/exa-networks/exabgp:latest` both give you `main`, as it is the repository default branch.

**Existing 5.x users:** 6.0.0 has breaking changes (Python 3.12+, BGP-LS JSON, and the removal of `role { otc disable; }` and the per-route `otc none`, which stops a configuration using either from loading at all). It also changes some of the bytes ExaBGP puts on the wire against an unchanged peer, and makes `incoming-ttl` enforce the IPv4 inbound TTL check it never actually installed before. A route from an EBGP neighbour whose AS_PATH does not start with its AS is now treated as withdrawn, so the neighbour of a route server needs `enforce-first-as false;`, and API programs reading the capabilities of an OPEN by their code, or the text of a received NOTIFICATION from `data`, need a small change. See [5.x to 6.0.0 Migration Guide](From-5.x-to-6.x).

## Quick Navigation

### New to ExaBGP?
- **[5-Minute Quick Start](Quick-Start)** - Get your first BGP session running
- **[Installation Guide](Installation-Guide)** - Detailed installation instructions
- **[Building From Source](Building-From-Source)** - Compile ExaBGP, create .deb/.rpm packages
- **[First BGP Session](First-BGP-Session)** - Step-by-step walkthrough with version differences
- **[Common Pitfalls](Common-Pitfalls)** - Avoid frequent mistakes

### ⭐ Most Popular Feature: Health Checks

**Zero-Code Health Checks Built-In!** ExaBGP includes a production-ready `exabgp healthcheck` module - no custom scripting required:

```bash
# Automatically announce/withdraw routes based on service health
exabgp healthcheck --cmd "curl -sf http://localhost/health" --ip 10.0.0.1/32
```

- **[Healthcheck Module](Healthcheck-Module)** - **Built-in healthcheck tool (zero code required!)** ⭐
- **[Service High Availability](Service-High-Availability)** - HA with automatic failover
- **[Anycast Management](Anycast-Management)** - Anycast with health-based route control
- **[Vincent Bernat's Health Check Guide](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability)** - Excellent real-world patterns

**Why health checks matter:** ExaBGP's killer feature is automatic route announcement/withdrawal based on service health. Your application controls its own BGP routing - announce when healthy, withdraw when failing. No manual intervention, no external monitoring required.

### Configuration
- **[Configuration Syntax](Configuration-Syntax)** - File format and syntax
- **[Neighbor Configuration](Neighbor-Configuration)** - Neighbor settings
- **[Templates & Inheritance](Templates-and-Inheritance)** - Template system
- **[Directives Reference](Directives-Reference)** - A-Z directive listing
- **[Syntax Reference](Syntax-Reference)** - Every keyword, generated from the parser

### API Documentation
- **[API Overview](API-Overview)** - API concepts, architecture, and ACK feature
- **[Text API Reference](Text-API-Reference)** - Text format complete reference
- **[JSON API Reference](JSON-API-Reference)** - JSON format complete reference
- **[API Commands](API-Commands)** - All commands documented
- **[Writing API Programs](Writing-API-Programs)** - Best practices for all versions
- **[Error Handling](Error-Handling)** - API error handling
- **[Production Best Practices](Production-Best-Practices)** - Production deployment

### Address Families

#### Basic Address Families
- **[IPv4 Unicast](IPv4-Unicast)** - IPv4 unicast routing
- **[IPv6 Unicast](IPv6-Unicast)** - IPv6 unicast routing

#### FlowSpec
- **[FlowSpec Overview](FlowSpec-Overview)** - Introduction to FlowSpec
- **[Match Conditions](Match-Conditions)** - All match types
- **[Actions Reference](Actions-Reference)** - All actions

#### L3VPN
- **[L3VPN Overview](L3VPN-Overview)** - L3VPN/MPLS VPN introduction

#### EVPN
- **[EVPN Overview](EVPN-Overview)** - EVPN introduction and route types

#### BGP-LS
- **[BGP-LS Overview](BGP-LS-Overview)** - Link-State introduction and topology collection

#### Other Address Families
- **[VPLS](VPLS-Overview)** - VPLS/L2VPN guide
- **[IPv4 Multicast](IPv4-Multicast)** - IPv4 multicast routing
- **[IPv6 Multicast](IPv6-Multicast)** - IPv6 multicast routing
- **[RT Constraint](RT-Constraint)** - Route Target filtering

### Use Cases
- **[DDoS Mitigation](DDoS-Mitigation)** - Complete DDoS walkthrough with FlowSpec
- **[Anycast Management](Anycast-Management)** - Anycast patterns with health checks
- **[Service High Availability](Service-High-Availability)** - HA with health checks
- **[Load Balancing](Load-Balancing)** - BGP-based load balancing patterns
- **[Traffic Engineering](Traffic-Engineering)** - Traffic engineering patterns
- **[SDN Integration](SDN-Integration)** - SDN controller integration

### Features

#### Capabilities
- **[ADD-PATH](ADD-PATH)** - Multi-path advertisement (RFC 7911)
- **[Graceful Restart](Graceful-Restart)** - Graceful restart implementation (RFC 4724)
- **[Route Refresh](Route-Refresh)** - Route refresh capability (RFC 2918)

#### Communities
- **[Communities](Communities)** - Standard, Extended, and Large Communities (RFC 1997, 4360, 8092)

#### Attributes & Other
- **[Segment Routing](Segment-Routing)** - SRv6 and SR-MPLS support (RFC 9514)

### Tools
- **[Healthcheck Module](Healthcheck-Module)** - **Built-in healthcheck tool (zero code!)** ⭐⭐⭐
- **[Configuration Examples](Examples-Index#health-checks--high-availability)** - Health check configuration examples

### Operations
- **[Debugging](Debugging)** - Complete debugging and troubleshooting guide
- **[Monitoring](Monitoring)** - Prometheus and Grafana integration
- **[Performance Tuning](Performance-Tuning)** - Optimization guide
- **[Compiled Build (mypyc)](Compiled-Build)** - Route processing 1.4 to 2.1 times as fast on `main`, experimental
- **[Security Hardening](Security-Hardening)** - Production security best practices
- **[Log Analysis](Log-Analysis)** - Log interpretation and analysis

### Integration
- **[Docker](Docker)** - Docker deployment best practices
- **[Kubernetes](Kubernetes)** - K8s deployment patterns and DaemonSets
- **[Prometheus](Prometheus)** - Metrics and monitoring setup
- **[Cloud Platforms](Cloud-Platforms)** - AWS, Azure, GCP integration
- **[MRT Format](MRT-Format)** - Working with MRT BGP dumps (mrtparse, IOS2ExaBGP)

### Reference
- **[Architecture](Architecture)** - ExaBGP architecture deep-dive
- **[BGP State Machine](BGP-State-Machine)** - RFC 4271 Finite State Machine
- **[BGP Communities](Communities)** - RFC fundamentals (how communities affect BGP)
- **[Extended Communities](Extended-Communities)** - RFC 4360 specifications and encoding
- **[BGP Ecosystem](BGP-Ecosystem)** - Alternative BGP implementations comparison
- **[Capabilities](Capabilities)** - AFI/SAFI support (IPv4/IPv6, Unicast/FlowSpec/EVPN/etc.)
- **[Command Reference](Command-Reference)** - Complete command reference
- **[Attribute Reference](Attribute-Reference)** - All BGP attributes
- **[Examples Index](Examples-Index)** - Browse configuration examples
- **[Glossary](Glossary)** - Technical terms and definitions

### Migration
- **[Migration Guide](Migration-Guide)** - Complete upgrade guide for all versions
- **[From 5.x to 6.0.0](From-5.x-to-6.x)** - ⚠️ **Breaking changes** (Python 3.12+, event loop on asyncio, BGP-LS JSON)
- **[From 4.x to 5.0.0](From-4.x-to-5.x)** - Breaking changes (Python 3.8+, JSON API, config syntax)
- **[From 3.x to 4.x](From-3.4-to-4.x)** - Major breaking changes (configuration, JSON, ACK)
- **[Breaking Changes](Breaking-Changes)** - Complete breaking changes reference

### Community
- **[Community Projects](Projects)** - Third-party tools and integrations
- **[Production Users](Production-Users)** - Organizations using ExaBGP (Facebook, Cloudflare, BBC, etc.)

## External Resources

- **[GitHub Repository](https://github.com/Exa-Networks/exabgp)** - Source code
- **[Issue Tracker](https://github.com/Exa-Networks/exabgp/issues)** - Report bugs
- **[Slack Community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ)** - Live chat
- **[Twitter](https://twitter.com/search?q=exabgp)** - Updates and news
- **[Vincent Bernat's Blog](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability)** - Excellent production health check patterns

## Configuration Examples

Browse **[configuration examples](Examples-Index)** organized by:
- User experience level (Beginner/Intermediate/Advanced)
- Use case (DDoS/Anycast/VPN/etc)
- Feature (FlowSpec/EVPN/BGP-LS/etc)
- Protocol family (IPv4/IPv6/VPN/etc)

## About This Documentation

This documentation is organized to help users at all levels:
- **Beginners**: Start with Getting Started
- **Operators**: Focus on Use Cases and Operations
- **Developers**: Explore API and Development sections
- **Reference**: Use the A-Z indices for quick lookups

Every document includes:
- Clear table of contents
- Practical examples from the configuration files
- Cross-references to related docs
- Common errors and solutions
- Version compatibility notes

## RFC Compliance

ExaBGP has code for **55+ RFCs** including:
- Core BGP-4 (RFC 4271) - Protocol only, no RIB/FIB manipulation
- Multiprotocol BGP (RFC 4760) - Multiple address families
- FlowSpec (RFC 8955 and RFC 8956) - Traffic filtering
- EVPN (RFC 7432) - Ethernet VPN
- BGP-LS (RFC 9552) - Link State distribution
- SRv6 (RFC 9514) - Segment Routing over IPv6
- And many more...

`main` also carries a requirement ledger: for 24 of those RFCs, every normative sentence is
recorded verbatim, checked against the published text on every test run, and joined to the
tests which prove it. 207 of 213 binding requirements are proven, and the six which are not
are named. Read
[doc/RFC_COMPLIANCE.md](https://github.com/Exa-Networks/exabgp/blob/main/doc/RFC_COMPLIANCE.md)
for a per-sentence answer to "does ExaBGP do X", and
[RFC Information](RFC-Information) for the full list of documents and where each one lives in
the source.
The ledger is a concept taken from [Ze](https://github.com/ze-software/ze), the successor of ExaBGP, and backported
here in a simpler form.

---

**Need Help?** Join our [Slack community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ) or [file an issue](https://github.com/Exa-Networks/exabgp/issues).

---

