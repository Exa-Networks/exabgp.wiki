# ExaBGP Wiki

Welcome to the comprehensive ExaBGP documentation. This wiki covers everything from beginner setup to advanced features and production deployments.

> **⚠️ Documentation Status**
>
> This wiki was authored by Claude (Anthropic AI) and has **not yet been fully reviewed by Thomas Mangin** (ExaBGP author).
>
> While comprehensive and based on ExaBGP source code, RFCs, and community resources, this documentation may contain errors or inaccuracies. Use with appropriate caution and verify critical details against the source code and official RFCs.
>
> Found an issue? Please report it: https://github.com/Exa-Networks/exabgp/issues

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

ExaBGP has different major versions with important differences:

- **4.x (Recommended):** Current stable release. Production-ready. ACK enabled by default.
- **5.x/main (Development):** Same API and config as 4.x. Use for testing new features only.
- **3.x (Deprecated):** No longer maintained. See [Version Differences](Getting-Started-First-BGP-Session#exabgp-version-differences) for upgrade guidance.

**New users:** Start with ExaBGP 4.x for production use. 4.x and 5.x are fully compatible (no breaking changes).

## Quick Navigation

### New to ExaBGP?
- **[5-Minute Quick Start](Getting-Started-Quick-Start)** - Get your first BGP session running
- **[Installation Guide](Getting-Started-Installation-Guide)** - Detailed installation instructions
- **[Building From Source](Getting-Started-Building-From-Source)** - Compile ExaBGP, create .deb/.rpm packages
- **[First BGP Session](Getting-Started-First-BGP-Session)** - Step-by-step walkthrough with version differences
- **[Common Pitfalls](Getting-Started-Common-Pitfalls)** - Avoid frequent mistakes

### ⭐ Most Popular Feature: Health Checks

**Zero-Code Health Checks Built-In!** ExaBGP includes a production-ready `exabgp healthcheck` module - no custom scripting required:

```bash
# Automatically announce/withdraw routes based on service health
exabgp healthcheck --cmd "curl -sf http://localhost/health" --ip 10.0.0.1/32
```

- **[Healthcheck Module](Tools-Healthcheck-Module)** - **Built-in healthcheck tool (zero code required!)** ⭐
- **[Service High Availability](Use-Cases-Service-High-Availability)** - HA with automatic failover
- **[Anycast Management](Use-Cases-Anycast-Management)** - Anycast with health-based route control
- **[Vincent Bernat's Health Check Guide](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability)** - Excellent real-world patterns

**Why health checks matter:** ExaBGP's killer feature is automatic route announcement/withdrawal based on service health. Your application controls its own BGP routing - announce when healthy, withdraw when failing. No manual intervention, no external monitoring required.

### Configuration
- **[Configuration Syntax](Configuration-Configuration-Syntax)** - File format and syntax
- **[Neighbor Configuration](Configuration-Neighbor-Configuration)** - Neighbor settings
- **[Templates & Inheritance](Configuration-Templates-and-Inheritance)** - Template system
- **[Directives Reference](Configuration-Directives-Reference)** - A-Z directive listing

### API Documentation
- **[API Overview](API-API-Overview)** - API concepts, architecture, and ACK feature
- **[Text API Reference](API-Text-API-Reference)** - Text format complete reference
- **[JSON API Reference](API-JSON-API-Reference)** - JSON format complete reference
- **[API Commands](API-API-Commands)** - All commands documented
- **[Writing API Programs](API-Writing-API-Programs)** - Best practices for 4.x and 5.x
- **[Error Handling](API-Error-Handling)** - API error handling
- **[Production Best Practices](API-Production-Best-Practices)** - Production deployment

### Address Families

#### Basic Address Families
- **[IPv4 Unicast](Address-Families-IPv4-Unicast)** - IPv4 unicast routing
- **[IPv6 Unicast](Address-Families-IPv6-Unicast)** - IPv6 unicast routing

#### FlowSpec
- **[FlowSpec Overview](Address-Families-FlowSpec-FlowSpec-Overview)** - Introduction to FlowSpec
- **[Match Conditions](Address-Families-FlowSpec-Match-Conditions)** - All match types
- **[Actions Reference](Address-Families-FlowSpec-Actions-Reference)** - All actions

#### L3VPN
- **[L3VPN Overview](Address-Families-L3VPN-Overview)** - L3VPN/MPLS VPN introduction

#### EVPN
- **[EVPN Overview](Address-Families-EVPN-Overview)** - EVPN introduction and route types

#### BGP-LS
- **[BGP-LS Overview](Address-Families-BGP-LS-Overview)** - Link-State introduction and topology collection

#### Other Address Families
- **[VPLS](Address-Families-VPLS-Overview)** - VPLS/L2VPN guide
- **[IPv4 Multicast](Address-Families-Multicast-IPv4-Multicast)** - IPv4 multicast routing
- **[IPv6 Multicast](Address-Families-Multicast-IPv6-Multicast)** - IPv6 multicast routing
- **[RT Constraint](Address-Families-RT-Constraint)** - Route Target filtering

### Use Cases
- **[DDoS Mitigation](Use-Cases-DDoS-Mitigation)** - Complete DDoS walkthrough with FlowSpec
- **[Anycast Management](Use-Cases-Anycast-Management)** - Anycast patterns with health checks
- **[Service High Availability](Use-Cases-Service-High-Availability)** - HA with health checks
- **[Load Balancing](Use-Cases-Load-Balancing)** - BGP-based load balancing patterns
- **[Traffic Engineering](Use-Cases-Traffic-Engineering)** - Traffic engineering patterns
- **[SDN Integration](Use-Cases-SDN-Integration)** - SDN controller integration

### Features

#### Capabilities
- **[ADD-PATH](Features-ADD-PATH)** - Multi-path advertisement (RFC 7911)
- **[Graceful Restart](Features-Graceful-Restart)** - Graceful restart implementation (RFC 4724)
- **[Route Refresh](Features-Route-Refresh)** - Route refresh capability (RFC 2918)

#### Communities
- **[Communities](Features-Communities)** - Standard, Extended, and Large Communities (RFC 1997, 4360, 8092)

#### Attributes & Other
- **[Segment Routing](Features-Segment-Routing)** - SRv6 and SR-MPLS support (RFC 9514)

### Tools
- **[Healthcheck Module](Tools-Healthcheck-Module)** - **Built-in healthcheck tool (zero code!)** ⭐⭐⭐
- **[Configuration Examples](Reference-Examples-Index#health-checks--high-availability)** - Health check configuration examples

### Operations
- **[Debugging](Operations-Debugging)** - Complete debugging and troubleshooting guide
- **[Monitoring](Operations-Monitoring)** - Prometheus and Grafana integration
- **[Performance Tuning](Operations-Performance-Tuning)** - Optimization guide
- **[Security Hardening](Operations-Security-Hardening)** - Production security best practices
- **[Log Analysis](Operations-Log-Analysis)** - Log interpretation and analysis

### Integration
- **[Docker](Integration-Docker)** - Docker deployment best practices
- **[Kubernetes](Integration-Kubernetes)** - K8s deployment patterns and DaemonSets
- **[Prometheus](Integration-Prometheus)** - Metrics and monitoring setup
- **[Cloud Platforms](Integration-Cloud-Platforms)** - AWS, Azure, GCP integration
- **[MRT Format](Integration-MRT-Format)** - Working with MRT BGP dumps (mrtparse, IOS2ExaBGP)

### Reference
- **[Architecture](Reference-Architecture)** - ExaBGP architecture deep-dive
- **[BGP State Machine](Reference-BGP-State-Machine)** - RFC 4271 Finite State Machine
- **[BGP Communities](Reference-Communities)** - RFC fundamentals (how communities affect BGP)
- **[Extended Communities](Reference-Extended-Communities)** - RFC 4360 specifications and encoding
- **[BGP Ecosystem](Reference-BGP-Ecosystem)** - Alternative BGP implementations comparison
- **[Capabilities](Reference-Capabilities)** - AFI/SAFI support (IPv4/IPv6, Unicast/FlowSpec/EVPN/etc.)
- **[Command Reference](Reference-Command-Reference)** - Complete command reference
- **[Attribute Reference](Reference-Attribute-Reference)** - All BGP attributes
- **[Examples Index](Reference-Examples-Index)** - Browse 98 configuration examples
- **[Glossary](Reference-Glossary)** - Technical terms and definitions

### Migration
- **[Migration Guide](Migration-Migration-Guide)** - Complete upgrade guide for all versions
- **[From 3.x to 4.x](Migration-From-3.4-to-4.x)** - Major breaking changes (configuration, JSON, ACK)
- **[From 4.x to 5.x](Migration-From-4.x-to-5.x)** - Understanding the differences (no breaking changes)
- **[Breaking Changes](Migration-Breaking-Changes)** - Complete breaking changes reference
- **[Version Differences](Getting-Started-First-BGP-Session#exabgp-version-differences)** - Comprehensive 3.x, 4.x, 5.x comparison

### Community
- **[Community Projects](Community-Projects)** - Third-party tools and integrations
- **[Production Users](Community-Production-Users)** - Organizations using ExaBGP (Facebook, Cloudflare, BBC, etc.)

## External Resources

- **[GitHub Repository](https://github.com/Exa-Networks/exabgp)** - Source code
- **[Issue Tracker](https://github.com/Exa-Networks/exabgp/issues)** - Report bugs
- **[Slack Community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ)** - Live chat
- **[Twitter](https://twitter.com/search?q=exabgp)** - Updates and news
- **[Vincent Bernat's Blog](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability)** - Excellent production health check patterns

## Configuration Examples

Browse **[98 configuration examples](Reference-Examples-Index)** organized by:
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
- Practical examples from the 98 configuration files
- Cross-references to related docs
- Common errors and solutions
- Version compatibility notes (4.x vs 5.x)

## RFC Compliance

ExaBGP implements **55+ RFCs** including:
- Core BGP-4 (RFC 4271) - Protocol only, no RIB/FIB manipulation
- Multiprotocol BGP (RFC 4760) - Multiple address families
- FlowSpec (RFC 5575) - Traffic filtering
- EVPN (RFC 7432) - Ethernet VPN
- BGP-LS (RFC 7752) - Link State distribution
- SRv6 (RFC 9514) - Segment Routing over IPv6
- And many more...

See [RFC Information](RFC-Information) for the complete list.

---

**Need Help?** Join our [Slack community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ) or [file an issue](https://github.com/Exa-Networks/exabgp/issues).

---

**👻 Ghost written by Claude (Anthropic AI)**
