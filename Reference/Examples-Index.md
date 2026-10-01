# Configuration Examples Index

**Comprehensive index of ExaBGP configuration examples**

This index organizes configuration examples from the `etc/exabgp/` directory of the repository to help you quickly find the right example for your use case. The main branch holds 112 of them, and not all of them are listed here.

---

## Table of Contents

- [Quick Navigation](#quick-navigation)
  - [By Experience Level](#by-experience-level)
  - [By Use Case](#by-use-case)
  - [By Address Family](#by-address-family)
  - [By Feature](#by-feature)
- [Complete Examples Catalog](#complete-examples-catalog)
  - [Beginner Examples](#beginner-examples)
  - [API Examples](#api-examples)
  - [Configuration Examples](#configuration-examples)
  - [Parsing & Testing Examples](#parsing--testing-examples)
- [Example Details](#example-details)
- [How to Use Examples](#how-to-use-examples)

---

## Quick Navigation

### By Experience Level

#### 🟢 Beginner (Getting Started)
Perfect for your first ExaBGP deployment.

| Example | Description | Link |
|---------|-------------|------|
| `parse-simple-v4.conf` | Minimal IPv4 static routes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v4.conf) |
| `parse-simple-v6.conf` | Minimal IPv6 static routes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v6.conf) |
| `example-healthcheck.conf` | Health check with service monitoring | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/example-healthcheck.conf) |
| `api-ipv4.conf` | Basic IPv4 API announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv4.conf) |
| `api-ipv6.conf` | Basic IPv6 API announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv6.conf) |

#### 🟡 Intermediate (Common Use Cases)
Standard production patterns.

| Example | Description | Link |
|---------|-------------|------|
| `api-flow.conf` | FlowSpec DDoS mitigation via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow.conf) |
| `conf-flow.conf` | FlowSpec static configuration | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow.conf) |
| `api-announce.conf` | Dynamic route announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce.conf) |
| `api-add-remove.conf` | Add/remove routes dynamically | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-add-remove.conf) |
| `conf-template.conf` | Configuration templates | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-template.conf) |
| `parse-md5.conf` | MD5 authentication | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-md5.conf) |
| `parse-ttl.conf` | TTL security | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-ttl.conf) |

#### 🔴 Advanced (Complex Deployments)
Advanced features and multi-service scenarios.

| Example | Description | Link |
|---------|-------------|------|
| `conf-bgpls.conf` | BGP-LS topology collection | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-bgpls.conf) |
| `conf-srv6-mup.conf` | SRv6 Mobile User Plane | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-srv6-mup.conf) |
| `conf-mvpn.conf` | Multicast VPN (MVPN) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-mvpn.conf) |
| `api-mvpn.conf` | MVPN via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-mvpn.conf) |
| `conf-l2vpn.conf` | L2VPN/VPLS | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-l2vpn.conf) |
| `api-vpls.conf` | VPLS via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpls.conf) |
| `api-multi-neighbor.conf` | Multiple BGP neighbors | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-multi-neighbor.conf) |

---

### By Use Case

#### 🛡️ DDoS Mitigation & Security
FlowSpec-based traffic filtering and security.

| Example | Description | Address Family | Link |
|---------|-------------|----------------|------|
| `conf-flow.conf` | Comprehensive FlowSpec rules | IPv4/IPv6 FlowSpec | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow.conf) |
| `api-flow.conf` | Dynamic FlowSpec via API | IPv4 FlowSpec | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow.conf) |
| `api-flow-merge.conf` | Merge multiple FlowSpec rules | IPv4 FlowSpec | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow-merge.conf) |
| `conf-flow-redirect.conf` | FlowSpec traffic redirect | IPv4 FlowSpec | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow-redirect.conf) |
| `api-broken-flow.conf` | FlowSpec error testing | IPv4 FlowSpec | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-broken-flow.conf) |
| `api-blocklist.conf` | IP blocklist announcements | IPv4 Unicast | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-blocklist.conf) |

**Use case**: Block DDoS attacks, implement traffic filtering, redirect malicious traffic.

**See also**: [DDoS Mitigation Guide](DDoS-Mitigation), [FlowSpec Overview](FlowSpec-Overview)

---

#### <a name="health-checks--high-availability"></a>🏥 Health Checks & High Availability
Service monitoring and failover.

| Example | Description | Link |
|---------|-------------|------|
| `example-healthcheck.conf` | Built-in health check module | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/example-healthcheck.conf) |
| `api-check.conf` | Custom health check script | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-check.conf) |
| `api-watchdog.conf` | Watchdog process monitoring | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-watchdog.conf) |
| `api-fast.conf` | Fast failover configuration | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-fast.conf) |

**Use case**: Anycast service availability, automatic failover, service health monitoring.

**See also**: [Service High Availability](Service-High-Availability), [Anycast Management](Anycast-Management)

---

#### 🌐 VPN & MPLS
L2VPN, L3VPN, and VPLS configurations.

| Example | Description | Type | Link |
|---------|-------------|------|------|
| `conf-vpn.conf` | L3VPN/VPNv4 static routes | L3VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-vpn.conf) |
| `api-vpnv4.conf` | VPNv4 via API | L3VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpnv4.conf) |
| `conf-l2vpn.conf` | L2VPN/VPLS configuration | L2VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-l2vpn.conf) |
| `api-vpls.conf` | VPLS via API | L2VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpls.conf) |
| `conf-mvpn.conf` | Multicast VPN | MVPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-mvpn.conf) |
| `api-mvpn.conf` | MVPN via API | MVPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-mvpn.conf) |
| `api-attributes-vpn.conf` | VPN attributes via API | L3VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes-vpn.conf) |

**Use case**: Enterprise WAN, service provider MPLS networks, data center interconnect.

**See also**: [L3VPN Overview](L3VPN-Overview)

---

#### 🔄 Route Reflection & IBGP
Route reflection and IBGP configurations.

| Example | Description | Link |
|---------|-------------|------|
| `api-rr.conf` | Route reflector | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rr.conf) |
| `api-rr-rib.conf` | Route reflector with RIB | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rr-rib.conf) |
| `api-rib.conf` | RIB-only mode (receive routes) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rib.conf) |

**Use case**: IBGP scaling, route reflection, topology collection.

**See also**: [Route Reflection](Route-Reflection)

---

#### 📊 Topology & SDN
BGP-LS for SDN controllers and network visualization.

| Example | Description | Link |
|---------|-------------|------|
| `conf-bgpls.conf` | BGP-LS topology collection | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-bgpls.conf) |

**Use case**: SDN controllers, network topology visualization, traffic engineering.

**See also**: [BGP-LS Overview](BGP-LS-Overview)

---

#### 🚀 Advanced Routing Features
Segment Routing, SRv6, and advanced path attributes.

| Example | Description | Link |
|---------|-------------|------|
| `conf-prefix-sid.conf` | Prefix SID (Segment Routing) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-prefix-sid.conf) |
| `conf-prefix-sid-srv6.conf` | SRv6 Prefix SID | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-prefix-sid-srv6.conf) |
| `conf-srv6-mup.conf` | SRv6 Mobile User Plane (draft-03) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-srv6-mup.conf) |
| `conf-srv6-mup-v3.conf` | SRv6 MUP v3 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-srv6-mup-v3.conf) |
| `conf-addpath.conf` | ADD-PATH capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-addpath.conf) |
| `conf-path-information.conf` | Path information attribute | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-path-information.conf) |

**Use case**: Traffic engineering, 5G mobile networks, segment routing deployments.

**See also**: [SRv6 and MUP](Address-Families-SRv6-and-MUP)

---

### By Address Family

#### IPv4 Unicast
| Example | Type | Description | Link |
|---------|------|-------------|------|
| `parse-simple-v4.conf` | Static | Minimal IPv4 routes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v4.conf) |
| `api-ipv4.conf` | API | IPv4 via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv4.conf) |
| `api-blocklist.conf` | API | IP blocklist | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-blocklist.conf) |
| `api-announce.conf` | API | Dynamic announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce.conf) |
| `conf-new-v4.conf` | Static | New-style IPv4 config | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-new-v4.conf) |
| `conf-ipself4.conf` | Static | Next-hop self IPv4 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipself4.conf) |

**See also**: [IPv4 Unicast](IPv4-Unicast)

---

#### IPv6 Unicast
| Example | Type | Description | Link |
|---------|------|-------------|------|
| `parse-simple-v6.conf` | Static | Minimal IPv6 routes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v6.conf) |
| `api-ipv6.conf` | API | IPv6 via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv6.conf) |
| `conf-new-v6.conf` | Static | New-style IPv6 config | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-new-v6.conf) |
| `conf-ipself6.conf` | Static | Next-hop self IPv6 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipself6.conf) |
| `conf-ipv6grouping.conf` | Static | IPv6 route grouping | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipv6grouping.conf) |
| `extended-nexthop.conf` | Static | Extended next-hop | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/extended-nexthop.conf) |

**See also**: [IPv6 Unicast](IPv6-Unicast)

---

#### FlowSpec (IPv4/IPv6)
| Example | FlowSpec Version | Description | Link |
|---------|------------------|-------------|------|
| `conf-flow.conf` | IPv4/IPv6 | Comprehensive FlowSpec examples | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow.conf) |
| `api-flow.conf` | IPv4 | FlowSpec via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow.conf) |
| `api-flow-merge.conf` | IPv4 | Merge multiple rules | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow-merge.conf) |
| `conf-flow-redirect.conf` | IPv4 | Traffic redirect | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow-redirect.conf) |
| `api-broken-flow.conf` | IPv4 | Error testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-broken-flow.conf) |

**See also**: [FlowSpec Overview](FlowSpec-Overview)

---

#### L3VPN/VPNv4/VPNv6
| Example | Type | Description | Link |
|---------|------|-------------|------|
| `conf-vpn.conf` | Static | L3VPN static routes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-vpn.conf) |
| `api-vpnv4.conf` | API | VPNv4 via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpnv4.conf) |
| `api-attributes-vpn.conf` | API | VPN attributes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes-vpn.conf) |

**See also**: [L3VPN Overview](L3VPN-Overview)

---

#### L2VPN/VPLS
| Example | Type | Description | Link |
|---------|------|-------------|------|
| `conf-l2vpn.conf` | Static | L2VPN/VPLS configuration | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-l2vpn.conf) |
| `api-vpls.conf` | API | VPLS via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpls.conf) |

**See also**: [VPLS Configuration](vpls)

---

#### BGP-LS (Link State)
| Example | Description | Link |
|---------|-------------|------|
| `conf-bgpls.conf` | BGP-LS topology collection | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-bgpls.conf) |

**See also**: [BGP-LS Overview](BGP-LS-Overview)

---

#### MVPN (Multicast VPN)
| Example | Type | Description | Link |
|---------|------|-------------|------|
| `conf-mvpn.conf` | Static | Multicast VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-mvpn.conf) |
| `api-mvpn.conf` | API | MVPN via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-mvpn.conf) |

---

### By Feature

#### 🔌 API & Process Control
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| Basic API | `api-api.conf` | Multiple API processes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-api.conf) |
| Process matching | `api-announce-processes-match.conf` | Selective announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce-processes-match.conf) |
| Multiple processes | `parse-multiple-process.conf` | Multiple process config | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-multiple-process.conf) |
| Multi-session | `api-multisession.conf` | Multiple BGP sessions | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-multisession.conf) |
| EOR | `api-eor.conf` | End-of-RIB marker | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-eor.conf) |
| Manual EOR | `api-manual-eor.conf` | Manual EOR control | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-manual-eor.conf) |
| No respawn | `api-no-respawn.conf` | Disable process respawn | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-no-respawn.conf) |
| Reload | `api-reload.1.conf`, `api-reload.2.conf` | Config reload testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-reload.1.conf) |

**See also**: [API Overview](API-Overview), [Process Configuration](Process)

---

#### 🏷️ BGP Attributes & Communities
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| All attributes | `conf-attributes.conf` | Complete attribute showcase | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-attributes.conf) |
| API attributes | `api-attributes.conf` | Attributes via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes.conf) |
| Path attributes | `api-attributes-path.conf` | AS path attributes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes-path.conf) |
| Communities | `parse-community.conf` | BGP communities | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-community.conf) |
| Large communities | `conf-largecommunity.conf` | RFC 8092 large communities | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-largecommunity.conf) |
| Extended attributes | `conf-extended-attributes.conf` | Extended communities | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-extended-attributes.conf) |
| Generic attributes | `conf-generic-attribute.conf` | Generic attribute support | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-generic-attribute.conf) |
| Aggregator | `conf-aggregator.conf` | AGGREGATOR attribute | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-aggregator.conf) |

**See also**: [BGP Attributes](Attribute-Reference), [Communities](Communities)

---

#### ⚙️ BGP Capabilities
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| ADD-PATH | `conf-addpath.conf` | Multiple paths advertisement | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-addpath.conf) |
| 4-byte ASN | `conf-no-asn4.conf` | Disable 4-byte ASN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-no-asn4.conf) |
| Software version | `conf-cap-software-version.conf` | Software version capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-cap-software-version.conf) |
| Unknown capability | `conf-unknowncap.conf` | Unknown capability handling | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-unknowncap.conf) |
| Hostname | `conf-hostname.conf` | Hostname capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-hostname.conf) |

**See also**: [Capabilities](Capabilities)

---

#### 🔐 Security & Authentication
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| MD5 authentication | `parse-md5.conf` | TCP MD5 authentication | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-md5.conf) |
| TTL security | `parse-ttl.conf` | TTL security (GTSM) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-ttl.conf) |

**See also**: [Security Best Practices](Security-Best-Practices)

---

#### 🎯 Next-Hop & Routing
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| Next-hop self | `api-nexthop-self.conf` | Next-hop self via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-nexthop-self.conf) |
| Next-hop control | `api-nexthop.conf` | Next-hop manipulation | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-nexthop.conf) |
| Extended next-hop | `extended-nexthop.conf` | Extended next-hop capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/extended-nexthop.conf) |

---

#### 📝 Configuration Management
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| Templates | `conf-template.conf` | Configuration templates | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-template.conf) |
| Groups | `conf-group.conf` | Neighbor groups | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-group.conf) |
| Group limits | `conf-group-limit.conf` | Group with limits | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-group-limit.conf) |
| Split config | `conf-split.conf` | Split configuration | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-split.conf) |
| Names | `conf-name.conf` | Named configurations | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-name.conf) |

**See also**: [Templates and Inheritance](Templates-and-Inheritance)

---

#### 🧪 Testing & Debugging
| Feature | Example | Description | Link |
|---------|---------|-------------|------|
| EBGP testing | `conf-ebgp.conf` | EBGP session | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ebgp.conf) |
| Parity testing | `conf-parity.conf` | Configuration parity | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-parity.conf) |
| OPEN messages | `api-open.conf` | OPEN message testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-open.conf) |
| NOTIFICATION | `api-notification.conf` | NOTIFICATION messages | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-notification.conf) |
| Teardown | `api-teardown.conf` | Session teardown | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-teardown.conf) |
| Unknown messages | `unknown-message.conf` | Unknown message handling | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/unknown-message.conf) |

**See also**: [Debugging Guide](Debugging)

---

## Complete Examples Catalog

### Beginner Examples

**Start here if you're new to ExaBGP.**

| File | Description | Lines | Complexity |
|------|-------------|-------|------------|
| `parse-simple-v4.conf` | Minimal IPv4 static routes with communities | 37 | ⭐ |
| `parse-simple-v6.conf` | Minimal IPv6 static routes | 12 | ⭐ |
| `example-healthcheck.conf` | Health check with curl to nginx service | 24 | ⭐ |
| `api-ipv4.conf` | Basic IPv4 route announcement via API | 23 | ⭐ |
| `api-ipv6.conf` | Basic IPv6 route announcement via API | 23 | ⭐ |
| `parse-process.conf` | Single process configuration | 31 | ⭐ |

**Learning path:**
1. Start with `parse-simple-v4.conf` to understand basic BGP config
2. Try `example-healthcheck.conf` for real-world anycast use case
3. Move to `api-ipv4.conf` to learn dynamic route control
4. Explore `api-flow.conf` for DDoS mitigation

---

### API Examples

**Examples using the ExaBGP API for dynamic route control.**

All API examples require a companion process script (usually in `/etc/exabgp/run/`).

| File | Category | Description | Link |
|------|----------|-------------|------|
| `api-add-remove.conf` | Basic | Add and remove routes dynamically | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-add-remove.conf) |
| `api-announce.conf` | Basic | Dynamic route announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce.conf) |
| `api-announce-star.conf` | Advanced | Wildcard announcements | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce-star.conf) |
| `api-announce-processes-match.conf` | Advanced | Selective process matching | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announce-processes-match.conf) |
| `api-announcement.conf` | Basic | Basic announcement structure | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-announcement.conf) |
| `api-api.conf` | Advanced | Multiple API processes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-api.conf) |
| `api-attributes.conf` | Intermediate | BGP attributes via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes.conf) |
| `api-attributes-path.conf` | Intermediate | AS path attributes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes-path.conf) |
| `api-attributes-vpn.conf` | Advanced | VPN attributes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-attributes-vpn.conf) |
| `api-blocklist.conf` | Intermediate | IP blocklist management | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-blocklist.conf) |
| `api-broken-flow.conf` | Testing | FlowSpec error testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-broken-flow.conf) |
| `api-check.conf` | Intermediate | Custom health check | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-check.conf) |
| `api-eor.conf` | Advanced | End-of-RIB marker | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-eor.conf) |
| `api-fast.conf` | Intermediate | Fast failover | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-fast.conf) |
| `api-flow.conf` | Intermediate | FlowSpec via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow.conf) |
| `api-flow-merge.conf` | Advanced | Merge FlowSpec rules | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-flow-merge.conf) |
| `api-ipv4.conf` | Basic | IPv4 unicast via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv4.conf) |
| `api-ipv6.conf` | Basic | IPv6 unicast via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-ipv6.conf) |
| `api-manual-eor.conf` | Advanced | Manual EOR control | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-manual-eor.conf) |
| `api-multi-neighbor.conf` | Advanced | Multiple BGP neighbors | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-multi-neighbor.conf) |
| `api-multiple-api.conf` | Advanced | Multiple API endpoints | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-multiple-api.conf) |
| `api-multisession.conf` | Advanced | Multiple BGP sessions | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-multisession.conf) |
| `api-mvpn.conf` | Advanced | Multicast VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-mvpn.conf) |
| `api-nexthop.conf` | Intermediate | Next-hop manipulation | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-nexthop.conf) |
| `api-nexthop-self.conf` | Intermediate | Next-hop self | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-nexthop-self.conf) |
| `api-no-respawn.conf` | Advanced | Disable process respawn | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-no-respawn.conf) |
| `api-notification.conf` | Testing | NOTIFICATION messages | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-notification.conf) |
| `api-open.conf` | Testing | OPEN message testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-open.conf) |
| `api-reload.1.conf` | Testing | Config reload test 1 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-reload.1.conf) |
| `api-reload.2.conf` | Testing | Config reload test 2 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-reload.2.conf) |
| `api-rib.conf` | Advanced | RIB-only mode | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rib.conf) |
| `api-rr.conf` | Advanced | Route reflector | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rr.conf) |
| `api-rr-rib.conf` | Advanced | Route reflector with RIB | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-rr-rib.conf) |
| `api-teardown.conf` | Testing | Session teardown | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-teardown.conf) |
| `api-vpls.conf` | Advanced | VPLS via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpls.conf) |
| `api-vpnv4.conf` | Advanced | VPNv4 via API | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-vpnv4.conf) |
| `api-watchdog.conf` | Intermediate | Watchdog monitoring | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/api-watchdog.conf) |

**API examples listed**: 37 (the main branch has 49 `api-*.conf` files)

**See also**: [API Overview](API-Overview), [Writing API Programs](Writing-API-Programs)

---

### Configuration Examples

**Static configuration examples (no API required).**

| File | Category | Description | Link |
|------|----------|-------------|------|
| `conf-addpath.conf` | Capabilities | ADD-PATH capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-addpath.conf) |
| `conf-aggregator.conf` | Attributes | AGGREGATOR attribute | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-aggregator.conf) |
| `conf-attributes.conf` | Attributes | Complete attributes showcase | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-attributes.conf) |
| `conf-bgpls.conf` | BGP-LS | BGP-LS topology collection | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-bgpls.conf) |
| `conf-cap-software-version.conf` | Capabilities | Software version capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-cap-software-version.conf) |
| `conf-ebgp.conf` | Basic | EBGP session | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ebgp.conf) |
| `conf-extended-attributes.conf` | Attributes | Extended communities | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-extended-attributes.conf) |
| `conf-flow.conf` | FlowSpec | Comprehensive FlowSpec examples | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow.conf) |
| `conf-flow-redirect.conf` | FlowSpec | FlowSpec traffic redirect | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-flow-redirect.conf) |
| `conf-generic-attribute.conf` | Attributes | Generic attribute support | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-generic-attribute.conf) |
| `conf-group.conf` | Templates | Neighbor groups | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-group.conf) |
| `conf-group-limit.conf` | Templates | Group with limits | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-group-limit.conf) |
| `conf-hostname.conf` | Capabilities | Hostname capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-hostname.conf) |
| `conf-ipself4.conf` | IPv4 | Next-hop self IPv4 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipself4.conf) |
| `conf-ipself6.conf` | IPv6 | Next-hop self IPv6 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipself6.conf) |
| `conf-ipv46routes4family.conf` | Mixed | IPv4/IPv6 routes, IPv4 family | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipv46routes4family.conf) |
| `conf-ipv46routes6family.conf` | Mixed | IPv4/IPv6 routes, IPv6 family | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipv46routes6family.conf) |
| `conf-ipv6grouping.conf` | IPv6 | IPv6 route grouping | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-ipv6grouping.conf) |
| `conf-l2vpn.conf` | L2VPN | L2VPN/VPLS | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-l2vpn.conf) |
| `conf-largecommunity.conf` | Communities | Large communities (RFC 8092) | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-largecommunity.conf) |
| `conf-mvpn.conf` | MVPN | Multicast VPN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-mvpn.conf) |
| `conf-name.conf` | Templates | Named configurations | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-name.conf) |
| `conf-new-v4.conf` | IPv4 | New-style IPv4 config | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-new-v4.conf) |
| `conf-new-v6.conf` | IPv6 | New-style IPv6 config | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-new-v6.conf) |
| `conf-no-asn4.conf` | Capabilities | Disable 4-byte ASN | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-no-asn4.conf) |
| `conf-parity.conf` | Testing | Configuration parity testing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-parity.conf) |
| `conf-path-information.conf` | Attributes | Path information attribute | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-path-information.conf) |
| `conf-prefix-sid.conf` | Segment Routing | Prefix SID | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-prefix-sid.conf) |
| `conf-prefix-sid-srv6.conf` | SRv6 | SRv6 Prefix SID | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-prefix-sid-srv6.conf) |
| `conf-split.conf` | Templates | Split configuration | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-split.conf) |
| `conf-srv6-mup.conf` | SRv6 | SRv6 Mobile User Plane | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-srv6-mup.conf) |
| `conf-srv6-mup-v3.conf` | SRv6 | SRv6 MUP v3 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-srv6-mup-v3.conf) |
| `conf-template.conf` | Templates | Configuration templates | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-template.conf) |
| `conf-unknowncap.conf` | Capabilities | Unknown capability handling | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-unknowncap.conf) |
| `conf-vpn.conf` | L3VPN | L3VPN/VPNv4 | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/conf-vpn.conf) |

**Static configuration examples listed**: 35 (the main branch has 49 `conf-*.conf` files)

---

### Parsing & Testing Examples

**Examples for parsing validation and testing.**

| File | Purpose | Description | Link |
|------|---------|-------------|------|
| `parse-simple-v4.conf` | Validation | Minimal IPv4 parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v4.conf) |
| `parse-simple-v6.conf` | Validation | Minimal IPv6 parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-simple-v6.conf) |
| `parse-community.conf` | Validation | Community parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-community.conf) |
| `parse-dual-neighbor.conf` | Validation | Dual neighbor parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-dual-neighbor.conf) |
| `parse-md5.conf` | Validation | MD5 authentication | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-md5.conf) |
| `parse-multiple-process.conf` | Validation | Multiple processes | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-multiple-process.conf) |
| `parse-multisession.conf` | Validation | Multi-session parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-multisession.conf) |
| `parse-process.conf` | Validation | Process parsing | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-process.conf) |
| `parse-ttl.conf` | Validation | TTL security | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/parse-ttl.conf) |
| `unknown-message.conf` | Testing | Unknown message handling | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/unknown-message.conf) |
| `extended-nexthop.conf` | Testing | Extended next-hop capability | [View](https://github.com/Exa-Networks/exabgp/blob/main/etc/exabgp/extended-nexthop.conf) |

**Total parsing/testing examples**: 11

**See also**: [Debugging Guide](Debugging)

---

## Example Details

### Understanding Example Naming

ExaBGP examples follow a naming convention:

- **`api-*.conf`** - Requires API process (dynamic control)
- **`conf-*.conf`** - Static configuration (no API)
- **`parse-*.conf`** - Configuration parsing validation
- **`example-*.conf`** - Complete use case examples

---

### Configuration Structure

Most examples follow this structure:

```ini
# Process definition (if API example)
process process-name {
    run /path/to/script;
    encoder text;  # or json
}

# Neighbor definition
neighbor 127.0.0.1 {
    router-id 1.2.3.4;
    local-address 127.0.0.1;
    local-as 65001;
    peer-as 65000;

    # Address families
    family {
        ipv4 unicast;
        ipv4 flow;
    }

    # Static routes (conf-* examples)
    static {
        route 10.0.0.0/24 next-hop 192.168.1.1;
    }

    # FlowSpec rules (conf-flow* examples)
    flow {
        route rule-name {
            match { source 10.0.0.0/8; }
            then { discard; }
        }
    }

    # API configuration (api-* examples)
    api {
        processes [ process-name ];
    }
}
```

---

### Common Example Patterns

#### Pattern 1: Health Check + Anycast

**Example**: `example-healthcheck.conf`

**Purpose**: Announce service IP when healthy, and make it less preferred when unhealthy.

**Components**:
- Built-in healthcheck module, see [Healthcheck](Healthcheck-Module)
- Curl-based service check
- Route re-announced with a worse MED (1000 by default) on failure, or withdrawn when the checker is given `--withdraw-on-down`

**Use case**: High availability anycast services (DNS, load balancers, CDN).

---

#### Pattern 2: FlowSpec DDoS Mitigation

**Example**: `conf-flow.conf`, `api-flow.conf`

**Purpose**: Block or redirect malicious traffic using FlowSpec.

**Components**:
- Match conditions (source, destination, port, protocol)
- Actions (discard, rate-limit, redirect)
- Extended community support

**Use case**: DDoS mitigation, traffic filtering, security automation.

---

#### Pattern 3: L3VPN/MPLS

**Example**: `conf-vpn.conf`, `api-vpnv4.conf`

**Purpose**: Advertise VPN routes with route distinguishers and targets.

**Components**:
- Route distinguishers (RD)
- Route targets (RT)
- VPNv4/VPNv6 address families

**Use case**: Enterprise WAN, service provider MPLS networks.

---

#### Pattern 4: Route Reflection

**Example**: `api-rr.conf`, `api-rr-rib.conf`

**Purpose**: Reflect routes between IBGP peers without full mesh.

**Components**:
- Route reflector configuration
- RIB maintenance
- IBGP peering

**Use case**: IBGP scaling, topology collection.

---

## How to Use Examples

### Step 1: Choose Your Example

1. **New to ExaBGP?** Start with [Beginner Examples](#beginner-examples)
2. **Need dynamic control?** Check [API Examples](#api-examples)
3. **Static configuration?** See [Configuration Examples](#configuration-examples)
4. **Specific use case?** Browse [By Use Case](#by-use-case)

---

### Step 2: Copy and Adapt

**Basic workflow:**

```bash
# Copy example
cp /etc/exabgp/parse-simple-v4.conf /etc/exabgp/myconfig.conf

# Edit configuration
vim /etc/exabgp/myconfig.conf

# Change:
# - Neighbor IP (127.0.0.1 → your BGP neighbor)
# - Local AS / Peer AS
# - Router ID
# - Routes to announce

# Validate configuration (6.0; 5.x: exabgp validate)
exabgp configuration validate /etc/exabgp/myconfig.conf

# Run ExaBGP
exabgp /etc/exabgp/myconfig.conf
```

---

### Step 3: Test Configuration

**Validate syntax before running:**

```bash
# Check configuration syntax (6.0; 5.x: exabgp validate)
exabgp configuration validate /etc/exabgp/myconfig.conf

# Check with verbose output
exabgp configuration validate -v /etc/exabgp/myconfig.conf
```

**See also**: [Debugging Guide](Debugging)

---

### Step 4: Run and Monitor

```bash
# Run in foreground (for testing)
exabgp /etc/exabgp/myconfig.conf

# Run with every log category on
exabgp server -v /etc/exabgp/myconfig.conf

# Run in background (production)
exabgp /etc/exabgp/myconfig.conf &
```

**See also**: [Monitoring Guide](Monitoring)

---

## Example Combinations

### Combine Multiple Patterns

You can combine multiple examples in one configuration:

**Example: Health check + FlowSpec + Multiple neighbors**

```ini
# Health check process
process healthcheck {
    run python3 -m exabgp healthcheck --cmd "curl http://localhost";
    encoder text;
}

# FlowSpec process
process flowspec {
    run /etc/exabgp/scripts/ddos-detect.py;
    encoder text;
}

# Neighbor 1: Announce anycast IP when healthy
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-as 65001;
    peer-as 65001;

    family { ipv4 unicast; }
    api { processes [ healthcheck ]; }
}

# Neighbor 2: Announce FlowSpec rules
neighbor 192.168.2.1 {
    router-id 192.168.1.2;
    local-as 65001;
    peer-as 65001;

    family { ipv4 flow; }
    api { processes [ flowspec ]; }
}
```

**See also**: [Production Best Practices](Production-Best-Practices)

---

## Quick Reference Summary

| Category | Count | Description |
|----------|-------|-------------|
| **Total Examples** | **112** | All configuration examples in `etc/exabgp` (main branch) |
| API Examples | 37 listed (49 in main) | Dynamic route control via API |
| Static Config | 35 listed (49 in main) | No API required |
| Parsing/Testing | 11 | Validation and testing |
| Beginner | 6 | Easy getting started |
| Intermediate | 15 | Common production patterns |
| Advanced | 20+ | Complex multi-service scenarios |

---

## See Also

### Documentation
- [Quick Start Guide](Quick-Start) - 5-minute tutorial
- [Configuration Syntax](Configuration-Syntax) - Complete syntax reference
- [API Overview](API-Overview) - API architecture
- [Directives Reference](Directives-Reference) - A-Z directives

### Use Cases
- [DDoS Mitigation](DDoS-Mitigation) - FlowSpec-based security
- [Anycast Management](Anycast-Management) - Service availability
- [Service High Availability](Service-High-Availability) - Health checks and failover

### Address Families
- [FlowSpec Overview](FlowSpec-Overview) - DDoS mitigation
- [L3VPN Overview](L3VPN-Overview) - MPLS VPNs
- [BGP-LS Overview](BGP-LS-Overview) - Topology collection
- [EVPN Overview](EVPN-Overview) - Data center fabrics

### Operations
- [Debugging Guide](Debugging) - Troubleshooting
- [Monitoring Guide](Monitoring) - Production monitoring

---

