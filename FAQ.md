# Frequently Asked Questions

## Getting Help

**Where can I ask for help?**

- [GitHub Issues](https://github.com/Exa-Networks/exabgp/issues) — bug reports and feature requests
- [Slack Community](https://exabgp.slack.com/) — real-time chat
- [Google Group](http://groups.google.com/group/exabgp-users/) — mailing list (exabgp-users@googlegroups.com)

---

## General

**What is ExaBGP?**

ExaBGP is a pure BGP protocol implementation. It does **NOT** manipulate the kernel routing table (RIB/FIB). It speaks BGP to routers and provides a simple API for your programs to control route announcements.

**Is this code supported?**

Yes. Report bugs on [GitHub](https://github.com/Exa-Networks/exabgp/issues) and they will be fixed.

**What platforms are supported?**

- **Linux**: Primary deployment target
- **macOS**: Fully supported (development platform)
- **FreeBSD/OpenBSD**: Supported
- **Windows**: Should work, but not actively tested

---

## Connection Issues

**ExaBGP does not listen for incoming connections**

ExaBGP does not listen for incoming connections by default. You must specify the IP to listen to:

```bash
env exabgp.tcp.bind="127.0.0.1" exabgp.tcp.port=1790 exabgp config.conf
```

**"could not connect to peer: timed out"**

Check these in order:
1. Network connectivity — can your machine reach the router? (firewall, routing)
2. MD5 passwords — must match on both sides
3. Multihop — you may need `outgoing-ttl` for non-directly connected peers
4. FreeBSD users — check `/etc/ipsec.conf` has the correct password

**"The client took over N seconds to send the OPEN, closing"**

BGP Connection Collision Detection issue. Either:
- Set ExaBGP's `router-id` **higher** than the peer's router-id, or
- Configure your router for passive mode:
  - Cisco: `neighbor X.X.X.X transport connection-mode passive`
  - Juniper: `set protocols bgp group <group> neighbor <address> passive`

---

## FRRouting / Quagga

**FRRouting rejects the connection**

ExaBGP rejects BGP OPEN messages with `router-id 0.0.0.0` per RFC 6286. This is FRRouting's default. Fix:

```
router bgp 65000
  bgp router-id 192.168.1.1
```

---

## IPv6

**IPv6 routes cause the session to drop**

Enable the IPv6 address family on your router:

```
# Juniper
set protocol bgp group mygroup neighbor <IP> family inet6 unicast
set protocol bgp group mygroup neighbor <IP> family inet unicast
```

If sending both IPv4 and IPv6 routes, you must explicitly enable both families.

---

## Route Issues

**Routes are not installed on the router**

You may need to allow non-directly-connected next-hops:

```
# Juniper
set protocol bgp group mygroup neighbor <IP> accept-remote-nexthop
```

**Does ExaBGP prepend the local AS to the AS-PATH?**

- **eBGP**: Only for a route configured without `as-path`, which is sent with an AS-PATH holding the local ASN alone. A route configured with an `as-path` is sent with exactly that path: ExaBGP does not prepend its ASN to it, so the path should start with the local ASN.
- **iBGP**: The AS-PATH is sent as configured, and empty when none is configured

---

## Configuration

**How do I reload the configuration?**

Send `SIGUSR1`:

```bash
kill -USR1 $(pidof exabgp)
```

ExaBGP compares the old and new configurations, tears down removed peers, sets up new ones, and announces/withdraws changed routes.

**What is the `split` feature?**

```ini
route 10.0.0.0/16 next-hop 1.2.3.4 split /24;
```

This announces 256 individual /24 routes that make up the /16. Useful when you need more specific routes to override less specific ones.

**Can I save the PID for scripts?**

```bash
env exabgp.daemon.pid="/var/run/exabgp.pid" exabgp config.conf
```

---

## Protocol

**Juniper rejects hold-time below 20 seconds**

Juniper requires hold-time >= 6 seconds (hidden command to lower it):

```
set minimum-hold-time 6
```

**Why does ExaBGP support Graceful Restart?**

For services announcing IPs without backup: during reboots, the service IP remains routed. Set `graceful-restart` to a value higher than your reboot time (default 180s is often too low for servers).

**Can ExaBGP work behind NAT?**

Yes. Set `local-address` to your LAN IP and `router-id` to the NAT's public IP.

---

## TCP MD5

**"ExaBGP has no MD5 support for Darwin"**

ExaBGP sets TCP MD5 signatures on Linux and FreeBSD only, and refuses an `md5-password` on any other system, macOS included. Use a different OS if you need MD5 authentication. On Linux, "This linux machine does not support TCP_MD5SIG" means the kernel was built without TCP MD5 support.

**FreeBSD MD5 setup**

FreeBSD requires MD5 keys to be configured via `/etc/ipsec.conf`. Add `md5-password kernel;` to the neighbour in your ExaBGP config and follow the FreeBSD documentation.

---

## Performance

**How many peers can one instance handle?**

Depends on route volume, but under normal use (even thousands of routes) a single instance works fine. Deployments with 160+ peers (low route volume) and single-peer with 20+ updates/second have been reported.

ExaBGP 5.x uses `select()` for non-blocking I/O, and 6.0 runs on Python's asyncio event loop. If concerned, run one instance per peer.

---

## See Also

- [Common Pitfalls](Common-Pitfalls) — avoid frequent mistakes
- [Debugging](Debugging) — troubleshooting guide
- [API Overview](API-Overview) — API documentation
