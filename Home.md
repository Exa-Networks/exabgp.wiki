# ExaBGP Wiki

Welcome to the comprehensive ExaBGP documentation. This wiki covers everything from beginner setup to advanced features and production deployments.

## Important Notice

**ExaBGP does NOT manipulate the RIB (Routing Information Base) or FIB (Forwarding Information Base).**

ExaBGP is a pure BGP protocol implementation that:
- Implements the BGP-4 protocol and modern extensions
- Provides JSON/text API for external process communication
- Maintains internal routing information
- **Does NOT** install routes into the kernel routing table
- **Does NOT** modify forwarding tables

If you need FIB manipulation, consider alternatives like [BIRD](http://bird.network.cz/), [FRRouting](https://frrouting.org/), or [Quagga](http://www.quagga.net/).

## Quick Navigation

### New to ExaBGP?
- **[5-Minute Quick Start](Getting-Started-Quick-Start)** - Get your first BGP session running
- **[Installation Guide](Getting-Started-Installation-Guide)** - Detailed installation instructions
- **[First BGP Session](Getting-Started-First-BGP-Session)** - Step-by-step walkthrough
- **[Architecture Overview](Getting-Started-Architecture-Overview)** - ExaBGP design and components
- **[Common Pitfalls](Getting-Started-Common-Pitfalls)** - Avoid frequent mistakes

### Configuration
- **[Configuration Syntax](Configuration-Configuration-Syntax)** - File format and syntax
- **[Neighbor Configuration](Configuration-Neighbor-Configuration)** - Neighbor settings
- **[Static Routes](Configuration-Static-Routes)** - Route announcements
- **[Templates & Inheritance](Configuration-Templates-and-Inheritance)** - Template system
- **[Environment Variables](Configuration-Environment-Variables)** - All environment variables
- **[Signal Handling](Configuration-Signal-Handling)** - Signal reference
- **[Directives Reference](Configuration-Directives-Reference)** - A-Z directive listing

### API Documentation
- **[API Overview](API-API-Overview)** - API concepts and architecture
- **[Text API Reference](API-Text-API-Reference)** - Text format complete reference
- **[JSON API Reference](API-JSON-API-Reference)** - JSON format complete reference
- **[API Commands](API-API-Commands)** - All commands documented
- **[Writing API Programs](API-Writing-API-Programs)** - Best practices
- **[Error Handling](API-Error-Handling)** - API error handling
- **[Production Best Practices](API-Production-Best-Practices)** - Production deployment

### Address Families

#### Basic Address Families
- **[IPv4 & IPv6 Unicast](Address-Families-IPv4-IPv6-Unicast)** - Basic unicast routing

#### FlowSpec
- **[FlowSpec Overview](Address-Families-FlowSpec-FlowSpec-Overview)** - Introduction to FlowSpec
- **[Match Conditions](Address-Families-FlowSpec-Match-Conditions)** - All match types
- **[Actions Reference](Address-Families-FlowSpec-Actions-Reference)** - All actions
- **[DDoS Mitigation](Address-Families-FlowSpec-DDoS-Mitigation)** - DDoS use case

#### L3VPN
- **[VPN Overview](Address-Families-L3VPN-VPN-Overview)** - L3VPN introduction
- **[Route Distinguishers](Address-Families-L3VPN-Route-Distinguishers)** - RD types explained
- **[Route Targets](Address-Families-L3VPN-Route-Targets)** - RT usage

#### EVPN
- **[EVPN Overview](Address-Families-EVPN-EVPN-Overview)** - EVPN introduction
- **[Route Types](Address-Families-EVPN-Route-Types)** - EVPN route types 1-5
- **[MAC-IP Advertisement](Address-Families-EVPN-MAC-IP-Advertisement)** - Practical guide

#### BGP-LS
- **[BGP-LS Overview](Address-Families-BGP-LS-BGP-LS-Overview)** - Link-State introduction
- **[Topology Collection](Address-Families-BGP-LS-Topology-Collection)** - Receive-only mode
- **[Attributes Reference](Address-Families-BGP-LS-Attributes-Reference)** - BGP-LS attributes

#### Other Address Families
- **[VPLS](Address-Families-VPLS)** - VPLS/L2VPN guide
- **[MVPN](Address-Families-MVPN)** - Multicast VPN guide
- **[SRv6 and MUP](Address-Families-SRv6-and-MUP)** - Segment Routing

### Use Cases
- **[DDoS Mitigation](Use-Cases-DDoS-Mitigation)** - Complete DDoS walkthrough
- **[Anycast Management](Use-Cases-Anycast-Management)** - Anycast patterns
- **[Service High Availability](Use-Cases-Service-High-Availability)** - HA with healthcheck
- **[Cross-DC Failover](Use-Cases-Cross-DC-Failover)** - Multi-DC patterns
- **[BGP-LS Visualization](Use-Cases-BGP-LS-Visualization)** - Topology collection
- **[CDN Route Injection](Use-Cases-CDN-Route-Injection)** - CDN use case
- **[Traffic Engineering](Use-Cases-Traffic-Engineering)** - TE patterns

### Features

#### Capabilities
- **[ADD-PATH](Features-Capabilities-ADD-PATH)** - Multi-path advertisement
- **[Graceful Restart](Features-Capabilities-Graceful-Restart)** - GR implementation
- **[Route Refresh](Features-Capabilities-Route-Refresh)** - Route refresh
- **[Extended Message](Features-Capabilities-Extended-Message)** - Large messages
- **[Four-Byte ASN](Features-Capabilities-Four-Byte-ASN)** - 4-byte ASN support

#### Communities
- **[Standard Communities](Features-Communities-Standard-Communities)** - RFC 1997
- **[Extended Communities](Features-Communities-Extended-Communities)** - RFC 4360
- **[Large Communities](Features-Communities-Large-Communities)** - RFC 8092

#### Attributes
- **[Well-Known Attributes](Features-Attributes-Well-Known-Attributes)** - Mandatory attributes
- **[Optional Attributes](Features-Attributes-Optional-Attributes)** - Optional attributes
- **[Generic Attributes](Features-Attributes-Generic-Attributes)** - Generic attribute support

#### Other Features
- **[Route Reflection](Features-Route-Reflection)** - IBGP route reflection

### Tools
- **[Healthcheck Module](Tools-Healthcheck-Module)** - Built-in healthcheck
- **[ExaBGP CLI](Tools-ExaBGP-CLI)** - CLI tool
- **[Message Decoder](Tools-Message-Decoder)** - Decode tool
- **[Configuration Validator](Tools-Configuration-Validator)** - Validation

### Operations
- **[Deployment Patterns](Operations-Deployment-Patterns)** - Production deployment
- **[Monitoring and Metrics](Operations-Monitoring-and-Metrics)** - Monitoring guide
- **[Performance Tuning](Operations-Performance-Tuning)** - Optimization
- **[Debugging Guide](Operations-Debugging-Guide)** - Debug methodology
- **[Log Analysis](Operations-Log-Analysis)** - Log interpretation
- **[Security Best Practices](Operations-Security-Best-Practices)** - Security hardening
- **[Capacity Planning](Operations-Capacity-Planning)** - Scaling guide

### Integration
- **[Docker Deployment](Integration-Docker-Deployment)** - Docker best practices
- **[Kubernetes](Integration-Kubernetes)** - K8s deployment
- **[FRRouting Integration](Integration-FRRouting-Integration)** - FRR integration
- **[BIRD Integration](Integration-BIRD-Integration)** - BIRD integration
- **[Prometheus & Grafana](Integration-Prometheus-Grafana)** - Monitoring setup
- **[Ansible Automation](Integration-Ansible-Automation)** - Automation examples

### Development
- **[Architecture](Development-Architecture)** - ExaBGP architecture
- **[Contributing](Development-Contributing)** - Contribution guide
- **[Testing](Development-Testing)** - Test framework
- **[Code Structure](Development-Code-Structure)** - Codebase layout
- **[Extending ExaBGP](Development-Extending-ExaBGP)** - Plugin development

### Reference
- **[Configuration A-Z](Reference-Configuration-A-Z)** - All directives
- **[API Commands A-Z](Reference-API-Commands-A-Z)** - All API commands
- **[Environment Variables A-Z](Reference-Environment-Variables-A-Z)** - All env vars
- **[Error Codes](Reference-Error-Codes)** - Error reference
- **[RFC Compliance](Reference-RFC-Compliance)** - 55+ RFCs implemented
- **[Examples Index](Reference-Examples-Index)** - Browse 98 configuration examples

### Migration
- **[From 3.4 to 4.x](Migration-From-3.4-to-4.x)** - 3.4 migration guide
- **[From 4.2 to 5.0](Migration-From-4.2-to-5.0)** - 5.0 migration guide
- **[Breaking Changes](Migration-Breaking-Changes)** - All breaking changes
- **[Version Comparison](Migration-Version-Comparison)** - Feature comparison

## External Resources

- **[GitHub Repository](https://github.com/Exa-Networks/exabgp)** - Source code
- **[Issue Tracker](https://github.com/Exa-Networks/exabgp/issues)** - Report bugs
- **[Slack Community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ)** - Live chat
- **[Twitter](https://twitter.com/search?q=exabgp)** - Updates and news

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

## RFC Compliance

ExaBGP implements **55+ RFCs** including:
- Core BGP-4 (RFC 4271) - Protocol only, no RIB/FIB manipulation
- Multiprotocol BGP (RFC 4760) - Multiple address families
- FlowSpec (RFC 5575) - Traffic filtering
- EVPN (RFC 7432) - Ethernet VPN
- BGP-LS (RFC 7752) - Link State distribution
- SRv6 (RFC 9514) - Segment Routing over IPv6
- And many more...

See **[RFC Compliance](Reference-RFC-Compliance)** for the complete list.

## Contributing to Documentation

Documentation improvements are genuinely welcomed! Even small contributions help. See our **[Contributing Guide](Development-Contributing)** to get started.

---

**Need Help?** Join our [Slack community](https://join.slack.com/t/exabgp/shared_invite/enQtNTM3MTU5NTg5NTcyLTMwNmZlMGMyNTQyNWY3Y2RjYmQxODgyYzY2MGFkZmYwODMxNDZkZjc4YmMyM2QzNzA1YWM0MmZjODhlYThjNTQ) or [file an issue](https://github.com/Exa-Networks/exabgp/issues).

---

**👻 Ghost written by Claude (Anthropic AI)**
