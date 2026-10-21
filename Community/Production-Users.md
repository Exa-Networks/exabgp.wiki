# ExaBGP in Production

**Who is using ExaBGP?**

This page lists organisations that have said in public how they use, or used, ExaBGP. Every entry links to its source and says only what that source says.

Each entry carries:

- **Status**: what the source shows
  - **Production**: the source says it ran in production
  - **Prototype/PoC**: a prototype or proof of concept
  - **Testing tool**: used to test other equipment, not to route traffic
  - **Bundled in product**: shipped as a component of a product
  - **Unverified**: the source is dead or unreachable
- **Source year**: when the source was published, so you can judge how old the evidence is

Most sources are several years old. An entry tells you what an organisation did at the time, not what it runs today.

---

## Table of Contents

- [Documented Use Cases](#documented-use-cases)
- [Other Mentions](#other-mentions)
- [Deployment Patterns](#deployment-patterns)
- [Summary](#summary)
- [Add Your Organization](#add-your-organization)

---

## Documented Use Cases

### Meta/Facebook: Katran L4 load balancer
**Status**: Production
**Source year**: 2018
**Source**: [Open-sourcing Katran, a scalable network load balancer](https://engineering.fb.com/2018/05/22/open-source/open-sourcing-katran-a-scalable-network-load-balancer/)

- Both generations of Facebook's L4 load balancer, first based on IPVS and then Katran on XDP/eBPF, used ExaBGP to announce the VIPs each instance is responsible for.
- The switch in front of the load balancers spreads traffic across the instances using ECMP.
- Katran is deployed in Facebook's points of presence.

### Meta/Facebook: DHCP infrastructure
**Status**: Production
**Source year**: 2016 and 2019
**Sources**:
- [dhcplb: an open source load balancer](https://engineering.fb.com/2016/09/13/data-infrastructure/dhcplb-an-open-source-load-balancer/) (2016)
- [dhcplb-server](https://engineering.fb.com/2019/05/28/data-infrastructure/dhcplb-server/) (2019)

- DHCP is used internally to provision data-centre servers: bare-metal OS installation and out-of-band management IPs.
- Each Kea DHCP server advertised a global anycast IP using ExaBGP.
- Anycast with ECMP left the traffic unbalanced, which is why dhcplb was built.
- dhcplb advertises its VIP by talking to ExaBGP from a background goroutine.

### Dailymotion: on-premises Kubernetes networking
**Status**: Production
**Source year**: 2019
**Source**: [How we built our hybrid Kubernetes platform](https://medium.com/dailymotion/how-we-built-our-hybrid-kubernetes-platform-d121ea9cb0bc)

- The network is fully routed: every server announces its own IP with ExaBGP.
- ExaBGP, not Calico, announces the Calico pod subnets to the network.
- Nginx ingress controllers on dedicated servers use ExaBGP to announce public or private IPs.
- The infrastructure is over 2,500 servers across 6 data centres.

### BlaBlaCar: load balancers on containers
**Status**: Production for the load balancers; ExaZK was still in testing
**Source year**: about 2016
**Source**: [BGP routing to containers](http://previous.blablatech.com/blog/bgp-routing-to-containers) ([archived copy](https://web.archive.org/web/20250423133646/http://previous.blablatech.com/blog/bgp-routing-to-containers))

- The load balancers ran nginx, varnish and ExaBGP with the healthcheck plugin, announcing VIPs with different MEDs.
- After the move to rkt containers on CoreOS, a load-balancer pod in each rack ran ExaBGP to announce the VIPs.
- MED was lost across ASNs, so they wrote ExaZK, an ExaBGP plugin that uses ZooKeeper. It was still being tested when the post was written.

### Oracle Dyn: anycast and FlowSpec DDoS response
**Status**: Production
**Source year**: 2017
**Source**: [How Oracle Dyn leveraged open standards and chatbots to better respond to attacks](https://web.archive.org/web/20171216174758/https://dyn.com/blog/how-oracle-dyn-leveraged-open-standards-and-chatbots-to-better-respond-to-attacks/) (archived copy; the original URL now redirects to the Oracle Blogs home page)

- Oracle Dyn used ExaBGP to announce anycast routes from multiple servers and locations.
- They built Flux, a REST API written in Python that drives ExaBGP to send FlowSpec rules to their routers, either to discard or to rate-limit traffic.
- Their NOC calls Flux from chat bots, so stopping or rate-limiting attack traffic takes seconds instead of logging into routers.
- At the time, Oracle Dyn operated 20 data centres on 5 continents.

### BBC: BIDI content distribution
**Status**: Production
**Source year**: 2016
**Source**: [BIDI: The BBC Internet Distribution Infrastructure explained](https://web.archive.org/web/20160927132620/http://www.bbc.co.uk/blogs/internet/entries/8c6c2414-df7a-4ad7-bd2e-dbe481da3633) (archived copy; the original URL now shows a BBC error page)

- BIDI is the BBC's own network of HTTP caches serving content to end users, built on OpenResty.
- The post says "We also use ExaBGP for network related tasks", and gives no further detail.
- BIDI was then in use on selected iPlayer platforms.

### PowerDNS: customer deployments
**Status**: Production (customer deployments)
**Source year**: 2016
**Source**: [An important update on new PowerDNS products](https://blog.powerdns.com/2016/02/23/an-important-update-on-new-powerdns-products)

- Custom PowerDNS configurations delivered to paying customers integrate exabgp among other tools. The listed features include BGP/OSPF/VRRP failover.

### Charter Communications: eBGP FlowSpec peering for DDoS mitigation
**Status**: Prototype/PoC
**Source year**: 2019
**Source**: [eBGP Flowspec Peering for DDoS Mitigation](https://pc.nanog.org/static/published/meetings/NANOG75/1887/20190219_Compton_Ebgp_Flowspec_Peering_v1.pdf) (NANOG 75, Charter Communications) ([archived copy](https://web.archive.org/web/20220119092556/https://pc.nanog.org/static/published/meetings/NANOG75/1887/20190219_Compton_Ebgp_Flowspec_Peering_v1.pdf))

- A proof of concept for FlowSpec between ISPs: a DDoS peer sends rules to rate-limit or block attack traffic towards its own victim IPs.
- The rules travel over an ExaBGP peering session. The receiving ISP's ExaBGP server listens for FlowSpec rules and sends them as JSON to a Python script, which validates them before they are accepted.
- Withdrawals also arrive through ExaBGP and are passed to the script.
- The deck describes it as an ongoing POC, starting with rate-limiting.

### Microsoft: Brain-Slug, a BGP-only SDN for large-scale data centres
**Status**: Prototype/PoC
**Source year**: 2013
**Source**: [Brain-Slug: a BGP-Only SDN for Large-Scale Data-Centers](https://www.nanog.org/sites/default/files/wed.general.brainslug.lapukhov.20.pdf) (NANOG, Microsoft Global Foundation Services) ([archived copy](https://web.archive.org/web/20160406215901/https://www.nanog.org/sites/default/files/wed.general.brainslug.lapukhov.20.pdf))

- The proof of concept for the SDN controller's BGP speaker and listener used open-source ExaBGP.
- The slides say they were implementing a simple C# version to replace it.

### RIPE NCC: next-generation RIS route collector
**Status**: Prototype
**Source year**: 2014
**Source**: [Building the next generation RIS route collectors](https://labs.ripe.net/author/wouter_miltenburg/building-the-next-generation-ris-route-collectors/)

- A prototype built on ExaBGP, feeding RabbitMQ, written by an intern as a bachelor's thesis.
- The article says it needs thorough testing before it can go into production.

### AMS-IX: route-server testing
**Status**: Testing tool
**Source year**: 2012
**Source**: [Follow-up AMS-IX route-server test, Euro-IX, RIPE 64](https://ripe64.ripe.net/presentations/49-Follow_Up_AMS-IX_route-server_test_Euro-IX_20th_RIPE64.pdf)

- A slide from the Euro-IX route-server test-bed working group recommends ExaBGP as a tool to test route servers.
- This is testing, not production routing.

---

## Other Mentions

### Cisco Systems: StarOS
**Status**: Bundled in product
**Source year**: not stated in the document (archived copy from 2024)
**Source**: [Open Source Used In StarOS 21.24](https://web.archive.org/web/20240302123825/https://www.cisco.com/c/dam/en_us/about/doing_business/open_source/docs/StarOS-2124-1688266049.pdf) (archived copy; the original URL now returns 404)

- The list of open-source components shipped in StarOS 21.24 includes exabgp 3.4.17.
- The document does not say what StarOS uses it for.

---

## Deployment Patterns

These patterns are drawn only from the entries above.

### Pattern 1: Announcing service IPs (anycast and VIPs)

**Seen at**: Meta/Facebook (Katran, DHCP), Dailymotion (ingress IPs), BlaBlaCar (load-balancer VIPs), Oracle Dyn (anycast routes)

```
┌─────────────┐
│ Service(s)  │
│ + Health    │
│   Check     │
└──────┬──────┘
       │
       v
  ┌─────────┐      BGP      ┌─────────┐
  │ ExaBGP  │────────────────│ Router  │
  └─────────┘   Announce    └─────────┘
                service IP
                when healthy
```

**Examples from the sources**:
- Load-balancer VIPs (Katran, BlaBlaCar)
- DHCP servers (Meta/Facebook)
- Ingress controller IPs (Dailymotion)

BlaBlaCar's post is the one that says the announcement was tied to a health check, using the ExaBGP healthcheck plugin.

### Pattern 2: FlowSpec DDoS mitigation

**Seen at**: Oracle Dyn, Charter Communications (PoC, between ISPs)

```
┌──────────────┐
│ Operator or  │
│ chat bot     │
└──────┬───────┘
       │ REST API (Flux)
       v
  ┌─────────┐   FlowSpec   ┌─────────┐
  │ ExaBGP  │──────────────│ Router  │
  └─────────┘   Rules      └─────────┘
                            │
                            v
                        Discard or
                        rate-limit
```

### Pattern 3: Routed servers and containers

**Seen at**: Dailymotion, BlaBlaCar

```
┌──────────────────────────┐
│ Server                   │
│ ┌──────┐  ┌──────┐       │
│ │ Pod  │  │ Pod  │       │
│ └──────┘  └──────┘       │
│   pod subnet 10.1.1.0/24 │
└────────────┬─────────────┘
             │
        ┌──────────┐
        │  ExaBGP  │
        └────┬─────┘
             │ Announce server IP
             │ and pod subnet
             v
        ┌─────────┐
        │ Router  │
        └─────────┘
```

**Examples from the sources**:
- Every server announcing its own IP, and ExaBGP announcing the Calico pod subnets (Dailymotion)
- A load-balancer pod per rack announcing VIPs (BlaBlaCar)

### Pattern 4: ECMP across instances

**Seen at**: Meta/Facebook (Katran)

```
Several instances announce the same VIP:

ExaBGP-1 ──┐
ExaBGP-2 ──┼─> Announce VIP ─> Switch (ECMP)
ExaBGP-3 ──┘

The switch spreads traffic across the instances
```

Meta's DHCP posts are a counter-example: anycast with ECMP left DHCP traffic unbalanced, which is why they built dhcplb.

### Pattern 5: Testing and research

**Seen at**: AMS-IX (route-server testing), RIPE NCC (route-collector prototype), Microsoft (SDN proof of concept)

ExaBGP is also used where a scriptable BGP speaker is needed to test equipment or try out a design before building something dedicated.

---

## Summary

### By status

- **Production**: Meta/Facebook (Katran, DHCP), Dailymotion, BlaBlaCar (load balancers), Oracle Dyn, BBC, PowerDNS (customer deployments)
- **Prototype/PoC**: Charter Communications (FlowSpec peering), Microsoft (Brain-Slug), RIPE NCC (RIS route collector)
- **Testing tool**: AMS-IX
- **Bundled in product**: Cisco (StarOS)

### By scale (only where the source gives a figure)

- **Dailymotion**: over 2,500 servers across 6 data centres (2019)
- **Oracle Dyn**: 20 data centres on 5 continents (2017)

The other sources give no figures.

### By geography (where the organisation is based)

- **North America**: Meta/Facebook, Microsoft, Oracle Dyn, Cisco, Charter Communications
- **Europe**: BBC (UK), AMS-IX (NL), RIPE NCC (NL), Dailymotion (FR), BlaBlaCar (FR), PowerDNS (NL)

### By use case

- **Load balancing**: Meta/Facebook (Katran, dhcplb), BlaBlaCar
- **Anycast services**: Meta/Facebook (DHCP), Oracle Dyn
- **DDoS mitigation (FlowSpec)**: Oracle Dyn, Charter Communications (PoC)
- **Data-centre and Kubernetes networking**: Dailymotion, BlaBlaCar
- **Content distribution**: BBC
- **DNS products**: PowerDNS
- **Testing**: AMS-IX
- **Research and prototypes**: Microsoft (SDN), RIPE NCC (route collection)

---

## Add Your Organization

**Using ExaBGP in production?**

Help the community by sharing your use case!

### How to Add Your Organization

1. **Document your use case** (blog post, presentation, or GitHub repo)
2. **Open an issue** at https://github.com/Exa-Networks/exabgp/issues
3. **Include**:
   - Organization name
   - Link to public documentation (blog, presentation, repo)
   - Brief use case description (1-2 sentences)
   - Scale (optional: # of routes, traffic volume, etc.)

We only list what the linked documentation says, so please make sure it describes your use of ExaBGP.

### What to Share (Optional)

- Architecture diagrams
- Configuration examples (anonymized)
- Lessons learned
- Performance metrics
- Integration patterns

**Benefits**:
- Help others learn from your experience
- Show others what ExaBGP can be used for
- Contribute to the community

---

## See Also

- [Community Projects](Projects) - Tools and integrations built with ExaBGP
- [Use Cases: DDoS Mitigation](DDoS-Mitigation) - FlowSpec implementation guide
- [Use Cases: Service High Availability](Service-High-Availability) - Health check patterns
- [Integration: Kubernetes](Kubernetes) - K8s deployment guide

---
