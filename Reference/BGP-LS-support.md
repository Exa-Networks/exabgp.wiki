# BGP-LS Support

This page has been superseded by the comprehensive BGP-LS documentation.

## Current Documentation

Please refer to the current BGP-LS documentation:

**[Address Families / BGP-LS / Overview](BGP-LS-Overview)**

## What is BGP-LS?

BGP Link-State (BGP-LS) is a BGP address family (AFI/SAFI 16388/71) that distributes network topology information. It enables:

- Network topology collection for SDN controllers
- Traffic engineering path computation
- Network visualization and monitoring
- Integration with PCE (Path Computation Element) systems

## Migration Note

This page exists for historical compatibility. All BGP-LS documentation has been consolidated into the Address Families section for better organization and discoverability.

### Updated Documentation Includes

The new BGP-LS documentation includes:

- **Comprehensive Overview**: Architecture, use cases, and capabilities
- **Configuration Examples**: Neighbor setup and NLRI types
- **API Integration**: Text and JSON API examples
- **SDN Integration**: OpenDaylight, ONOS, proprietary controller examples
- **Troubleshooting**: Common issues and debugging techniques
- **Production Deployment**: Best practices and monitoring

## Quick Links

### BGP-LS Documentation
- [BGP-LS Overview](BGP-LS-Overview) - Main documentation
- [Address Families Overview](Address-Families-Overview) - All supported address families

### Related Use Cases
- [SDN Integration](SDN-Integration) - SDN controller integration patterns
- [Traffic Engineering](Traffic-Engineering) - TE with BGP-LS
- [Network Monitoring](Use-Cases-Network-Monitoring) - Topology collection use cases

### Configuration
- [Configuration Syntax](Configuration-Syntax) - General configuration guide
- [Neighbor Configuration](Neighbor-Configuration) - BGP neighbor setup

### API Documentation
- [API Overview](API-Overview) - API architecture
- [Text API Reference](Text-API-Reference) - Text format examples
- [JSON API Reference](JSON-API-Reference) - JSON format examples

## RFC Reference

BGP-LS is defined in:
- **RFC 7752**: North-Bound Distribution of Link-State and Traffic Engineering (TE) Information Using BGP
- **RFC 9552**: its revision, which obsoletes RFC 7752 and which ExaBGP follows for the Protocol-IDs and for skipping a malformed NLRI

See also:
- [RFC Support](RFC-Information) - All implemented RFCs
- [RFC Information](RFC-Information) - Detailed RFC implementation list

## ExaBGP and BGP-LS

**Important**: ExaBGP does NOT manipulate the routing table (RIB) or forwarding table (FIB). It is a pure BGP protocol implementation that:

- Receives BGP-LS topology information from routers
- Passes topology data to external programs via the API

ExaBGP only receives BGP-LS: it cannot originate BGP-LS routes.

Your external application (SDN controller, monitoring system, etc.) must handle the topology processing and decision-making.

## Historical Context

This page was previously used for BGP-LS reference. The documentation has been reorganized to provide:

- Better organization under Address Families
- More comprehensive examples
- Integration with use case documentation
- Improved navigation and cross-references

## See Also

### Getting Started
- [Quick Start](Quick-Start)
- [Installation Guide](Installation-Guide)
- [First BGP Session](First-BGP-Session)

### Advanced Topics
- [Segment Routing](Segment-Routing) - SR-MPLS and SRv6
- [Traffic Engineering](Traffic-Engineering) - TE strategies
- [EVPN Overview](EVPN-Overview) - EVPN for data centers

---

