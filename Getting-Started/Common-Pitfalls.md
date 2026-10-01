# Common Pitfalls

This guide covers the most common mistakes and misunderstandings when using ExaBGP, along with their solutions. Reading this can save you hours of debugging time.

## Table of Contents

- [Critical Misunderstandings](#critical-misunderstandings)
- [Configuration Errors](#configuration-errors)
- [API Programming Mistakes](#api-programming-mistakes)
- [BGP Protocol Issues](#bgp-protocol-issues)
- [Performance Problems](#performance-problems)
- [Security Mistakes](#security-mistakes)
- [Deployment Issues](#deployment-issues)
- [Version-Specific Pitfalls](#version-specific-pitfalls)
- [See Also](#see-also)

---

## Critical Misunderstandings

### Pitfall #1: Thinking ExaBGP is a Router

**❌ Wrong Assumption:**
"I announced a route via ExaBGP, so traffic will be forwarded."

**✅ Reality:**
ExaBGP is a **BGP protocol implementation**, NOT a router. It does NOT:
- Install routes in the kernel routing table (RIB/FIB)
- Forward IP packets
- Handle ARP/NDP
- Create VRFs, VXLAN tunnels, or MPLS labels

**What ExaBGP Actually Does:**
- Sends/receives BGP UPDATE messages
- Provides API for applications to control BGP announcements
- Handles BGP session management

**Solution:**
1. ExaBGP announces route via BGP → Peer router receives it
2. Peer router installs route in its RIB/FIB (if best path)
3. Peer router forwards traffic based on its routing table
4. Your application must handle traffic locally (configure IPs on interfaces, run services, etc.)

**Example:**
```python
# This announces 100.64.1.1/32 via BGP
print("announce route 100.64.1.1/32 next-hop self")

# But you MUST also:
# 1. Configure 100.64.1.1 on a local interface (e.g., loopback)
# 2. Run the actual service on that IP
# 3. Ensure next-hop is reachable
```

```bash
# Configure the service IP on loopback
ip addr add 100.64.1.1/32 dev lo

# Start your service
systemctl start myservice

# Then let ExaBGP announce it
```

---

### Pitfall #2: Forgetting to Flush stdout

**❌ Wrong Code:**
```python
#!/usr/bin/env python3
import sys
import time

print("announce route 100.64.1.0/24 next-hop self")
# Missing sys.stdout.flush()!

time.sleep(60)
```

**Problem:** ExaBGP reads the program's STDOUT line by line. Without flushing, commands buffer and may not be sent immediately.

**✅ Correct Code:**
```python
#!/usr/bin/env python3
import sys
import time

print("announce route 100.64.1.0/24 next-hop self")
sys.stdout.flush()  # Always flush!

time.sleep(60)
```

**Impact:** Routes announced with significant delay or not at all.

**Solution:** **ALWAYS** call `sys.stdout.flush()` after every `print()` statement.

---

### Pitfall #3: Incorrect Next-Hop

**❌ Wrong:**
```python
# Next-hop is not a local IP
print("announce route 100.64.1.0/24 next-hop 203.0.113.1")
```

**Problem:** If 203.0.113.1 is not reachable from the peer router, the route won't be installed in the peer's FIB.

**✅ Correct:**
```python
# Use 'self' (ExaBGP substitutes local-address)
print("announce route 100.64.1.0/24 next-hop self")
```

**Or ensure next-hop is explicitly configured:**
```ini
neighbor 192.0.2.1 {
    local-address 192.0.2.2;  # This becomes 'next-hop self'
    # ...
}
```

**Rule:** Next-hop must be reachable from the receiving router via its routing table.

---

## Configuration Errors

### Pitfall #4: Missing Family Declaration

**❌ Wrong:**
```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;
    # Missing family configuration!
}
```

**Problem:** Without a `family` block, ExaBGP offers every address family it supports (6.0 leaves out `ipv4 rtc`, which has to be listed), and the session carries every family the router also accepts. Listing the families keeps the session to the ones you use.

**✅ Correct:**
```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;   # IPv4 unicast
        ipv4 flow;      # FlowSpec
        l2vpn evpn;           # EVPN
        ipv4 mpls-vpn;       # VPNv4
    }
}
```

**Note:** A `family` block replaces the default set: only the families it lists are negotiated, so a block without `ipv4 unicast` stops IPv4 unicast.

---

### Pitfall #5: Incorrect Indentation

**❌ Wrong:**
```ini
neighbor 192.0.2.1 {
router-id 192.0.2.2;  # No indentation!
    local-address 192.0.2.2;
}
```

**Problem:** None for ExaBGP: its configuration parser ignores indentation, and both versions above load. Inconsistent indentation only makes the configuration harder for people to read.

**✅ Correct:**
```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.2;      # Consistent indentation
    local-address 192.0.2.2;
}
```

**Solution:** Use tabs or consistent spaces (4 spaces recommended). Don't mix.

---

### Pitfall #6: Wrong ASN Format

ExaBGP accepts an AS number as a plain integer or in asdot notation, `<high>.<low>` with each part from 0 to 65535:

```ini
neighbor 192.0.2.1 {
    local-as 65001;      # Plain integer
}
```

**For 4-byte ASNs:**
```ini
local-as 4200000000;  # Integer form
local-as 64086.59904; # The same AS in asdot form
```

The two forms name different AS numbers when the dot is misplaced: `65001.100` is AS 4259905636 (65001 × 65536 + 100), not AS 65001.

---

## API Programming Mistakes

### Pitfall #7: Not Handling stdin EOF

**❌ Wrong:**
```python
while True:
    time.sleep(60)
    # Never checks for ExaBGP shutdown
```

**Problem:** When ExaBGP terminates, your process keeps running as a zombie.

**✅ Correct:**
```python
while True:
    line = sys.stdin.readline()
    if not line:  # EOF - ExaBGP terminated
        break

    # Process messages...
```

**Or for announcement-only scripts:**
```python
import signal
import sys
import time

def signal_handler(signum, frame):
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

while True:
    time.sleep(60)
```

---

### Pitfall #8: Ignoring JSON Parse Errors

**❌ Wrong:**
```python
while True:
    line = sys.stdin.readline()
    msg = json.loads(line)  # Will crash on invalid JSON
```

**Problem:** Invalid JSON crashes your script, taking down your BGP announcements.

**✅ Correct:**
```python
while True:
    line = sys.stdin.readline()
    if not line:
        break

    try:
        msg = json.loads(line)
        # Process message...
    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}", file=sys.stderr)
        continue  # Don't crash, just skip bad message
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        continue
```

---

### Pitfall #9: No Health Check Dampening

**❌ Wrong:**
```python
while True:
    if check_health():
        announce()
    else:
        withdraw()
    time.sleep(1)
```

**Problem:** Transient health check failures cause route flapping.

**✅ Correct (with dampening):**

The health checker shipped with ExaBGP counts consecutive results before changing state, here 3 passes before announcing and 2 failures before withdrawing:

```ini
process watch-service {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.64.1.1/32 --rise 3 --fall 2 --withdraw-on-down;
    encoder text;
}
```

**Why:** Avoids BGP churn from momentary failures. The [Healthcheck](Healthcheck-Module) page describes every option. When the decision needs logic the checker cannot express, [Writing API Programs](Writing-API-Programs) explains how to write your own program.

---

### Pitfall #10: Hardcoded Paths

**❌ Wrong:**
```python
#!/usr/bin/env python3
# Hardcoded path won't work on other systems
import sys
sys.path.append('/home/alice/myproject')
```

**✅ Correct:**
```python
#!/usr/bin/env python3
import sys
import os

# Use relative paths or environment variables
script_dir = os.path.dirname(os.path.realpath(__file__))
sys.path.append(os.path.join(script_dir, 'lib'))
```

---

## BGP Protocol Issues

### Pitfall #11: Mismatched AS Numbers

**❌ Wrong:**
```ini
# ExaBGP config
neighbor 192.0.2.1 {
    local-as 65001;
    peer-as 65002;  # Says peer is AS 65002
}

# But peer router is actually configured as AS 65000!
```

**Problem:** BGP session won't establish. Logs show `OPEN message error`.

**✅ Solution:** Verify peer's ASN:
```bash
# Check peer's actual ASN
show bgp summary  # On router
```

Ensure `peer-as` in ExaBGP matches peer's actual `local-as`.

---

### Pitfall #12: Incorrect Router ID

**❌ Wrong:**
```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.1;  # Same as neighbor!
}

neighbor 192.0.2.2 {
    router-id 192.0.2.1;  # Same router-id for different neighbors!
}
```

**Problem:** BGP router-id must be unique per ExaBGP instance, not per neighbor.

**✅ Correct:**
```ini
# Use same router-id for all neighbors (but unique per ExaBGP instance)
neighbor 192.0.2.1 {
    router-id 192.0.2.100;  # ExaBGP's unique ID
}

neighbor 192.0.2.2 {
    router-id 192.0.2.100;  # Same router-id
}
```

**Rule:** One router-id per ExaBGP process, unique across your network.

---

### Pitfall #13: TCP MD5 Password Mismatch

**❌ Wrong:**
```ini
neighbor 192.0.2.1 {
    md5-password "secret123";
}

# But peer router has "secret456"
```

**Problem:** TCP connection fails silently. No BGP session.

**✅ Solution:**
```ini
neighbor 192.0.2.1 {
    md5-password "secret456";  # Must match peer exactly
}
```

**Verification:**
```bash
# On peer router
show bgp neighbors 192.0.2.2 | include password

# Check logs for TCP connection attempts which time out
env exabgp.log.level=DEBUG exabgp config.ini
```

---

### Pitfall #14: Route Filtering on Peer

**❌ Issue:**
```python
# Announced route
print("announce route 100.64.1.0/24 next-hop self")
```

But peer router has:
```
# Cisco IOS-XR
router bgp 65000
 neighbor 192.0.2.2
  address-family ipv4 unicast
   route-policy BLOCK-ALL in  # Blocks everything!
```

**Problem:** Routes announced but peer rejects them via import policy.

**✅ Solution:** Verify peer's import filters:
```bash
# Check peer's import policy
show bgp neighbor 192.0.2.2 policy

# Or allow ExaBGP routes
route-policy ALLOW-EXABGP
  if as-path passes-through '65001' then
    pass
  endif
end-policy
```

---

## Performance Problems

### Pitfall #15: Excessive Health Check Frequency

**❌ Wrong:**
```python
while True:
    check_health()  # Every 100ms!
    time.sleep(0.1)
```

**Problem:** Excessive CPU usage, doesn't improve convergence (BGP propagation takes seconds anyway).

**✅ Correct:**
```python
while True:
    check_health()
    time.sleep(5)  # 5-10 seconds is reasonable
```

**Why:** BGP convergence typically 5-15 seconds. Checking every 100ms wastes resources.

---

### Pitfall #16: Not Using Route Reflectors

**❌ Wrong (Full Mesh iBGP):**
```
100 ExaBGP instances
↓
100 × 99 / 2 = 4,950 BGP sessions!
```

**✅ Correct (Route Reflector):**
```
100 ExaBGP instances
↓
100 sessions to 2 Route Reflectors
= 100 sessions total
```

**Solution:** Use BGP Route Reflectors for large deployments (>10 speakers).

---

### Pitfall #17: Announcing Too Many Routes

**❌ Wrong:**
```python
# Announcing /32 for every IP in /24
for i in range(1, 255):
    print(f"announce route 100.64.1.{i}/32 next-hop self")
```

**Problem:** Unnecessary churn, large BGP table, slow convergence.

**✅ Correct:**
```python
# Announce aggregate
print("announce route 100.64.1.0/24 next-hop self")
```

**Rule:** Aggregate when possible. Only announce /32 for anycast or specific services.

---

## Security Mistakes

### Pitfall #18: No BGP Authentication

**❌ Wrong:**
```ini
neighbor 192.0.2.1 {
    # No authentication!
}
```

**Problem:** Anyone who can reach your ExaBGP can inject routes.

**✅ Correct:**
```ini
neighbor 192.0.2.1 {
    md5-password "strong-random-password-here";
}
```

**Better (TCP-AO, ExaBGP 6.0):**
```ini
neighbor 192.0.2.1 {
    tcp-ao {
        keyid 1;
        algorithm hmac-sha-256;   # or hmac-sha-1-96, aes-128-cmac-96
        password "strong-random-password-here";
    }
}
```

---

### Pitfall #19: Running API Process as Root

**❌ Wrong:**
```bash
# ExaBGP started as root, keeping its privileges
env exabgp.daemon.drop=false exabgp /etc/exabgp/exabgp.conf
```

**Problem:** If your script has vulnerabilities, attacker gets root access.

A program runs as the user ExaBGP runs as when it starts the program; the `process` block has no setting for it. ExaBGP started as root drops its privileges to the user named by `exabgp.daemon.user` (default `nobody`) before it starts its programs, unless `exabgp.daemon.drop` is false.

**✅ Correct:**
```ini
process route-injector {
    run /opt/exabgp/inject.py;
}
```

```bash
# Create unprivileged user
useradd -r -s /bin/false exabgp
chown exabgp:exabgp /opt/exabgp/inject.py

# ExaBGP drops to this user before starting inject.py
env exabgp.daemon.user=exabgp exabgp /etc/exabgp/exabgp.conf
```

---

### Pitfall #20: Exposing ExaBGP API

**❌ Wrong:**
```bash
# ExaBGP listening on all interfaces
env exabgp_tcp_bind=0.0.0.0 exabgp config.conf
```

**Problem:** Anyone on network can connect to BGP port.

**✅ Correct:**
```bash
# Bind to localhost or a specific interface only
env exabgp_tcp_bind=127.0.0.1 exabgp config.conf

# Or use firewall
iptables -A INPUT -p tcp --dport 179 -s 192.0.2.0/24 -j ACCEPT
iptables -A INPUT -p tcp --dport 179 -j DROP
```

---

## Deployment Issues

### Pitfall #21: No Logging

**❌ Wrong:**
```python
#!/usr/bin/env python3
# No logging at all
if check_health():
    announce()
```

**Problem:** Impossible to troubleshoot when things go wrong.

**✅ Correct:**
```python
#!/usr/bin/env python3
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s',
    filename='/var/log/exabgp-health.log'
)

if check_health():
    logging.info("Health check passed, announcing route")
    announce()
else:
    logging.warning("Health check failed, withdrawing route")
    withdraw()
```

---

### Pitfall #22: Not Monitoring BGP Session State

**❌ Wrong:**
"I announced routes, they must be working."

**Problem:** BGP session might be down, routes not actually advertised.

**✅ Correct:**
```python
# Parse BGP state messages from ExaBGP
def handle_state(msg):
    state = msg.get('neighbor', {}).get('state')
    if state == 'down':
        logging.error("BGP session down!")
        # Alert ops team
    elif state == 'up':
        logging.info("BGP session established")

# In your receiver loop
if msg.get('type') == 'state':
    handle_state(msg)
```

**Better:** Use external monitoring (Prometheus, Grafana) to track BGP state.

---

### Pitfall #23: No Graceful Shutdown

**❌ Wrong:**
```bash
# Kill ExaBGP immediately
kill -9 $(pidof exabgp)
```

**Problem:** Routes withdrawn abruptly, traffic drops.

**✅ Correct:**
```bash
# Graceful shutdown
kill -TERM $(pidof exabgp)

# Or withdraw routes first, through ExaBGP's command line interface
exabgp run peer '*' withdraw route 100.64.1.0/24   # 6.0
exabgp cli withdraw route 100.64.1.0/24             # 5.x

sleep 30  # Wait for BGP convergence
systemctl stop exabgp
```

---

## Version-Specific Pitfalls

### Pitfall #24: Not Reading the Answers

**❌ Wrong:**
```python
import sys
import time

# Send command
print("announce route 100.64.1.0/24 next-hop self")
sys.stdout.flush()

# ExaBGP answers "done" on stdin, and nothing ever reads it
while True:
    time.sleep(60)
```

**Problem:** ExaBGP answers each command a program writes with one line on the program's stdin, `done` or `error`, in 4.x, 5.x and 6.0. These answers are always plain text, whatever the encoder. When the program never reads them, they fill the pipe. In 5.x and 4.x, once the 64 KiB pipe is full, ExaBGP blocks and stops doing anything else, its BGP sessions included. In 6.0 the unread answers accumulate in ExaBGP's memory without limit.

**✅ Solution 1 - Read the answer after each command (recommended):**
```python
import sys


def send(command):
    """Write one command, then read lines until ExaBGP answers it."""
    sys.stdout.write(command + '\n')
    sys.stdout.flush()
    while True:
        line = sys.stdin.readline()
        if not line:  # ExaBGP closed the pipe: it is stopping
            sys.exit(0)
        answer = line.strip()
        if answer == 'done':
            return True
        if answer == 'error':
            return False


if not send("announce route 100.64.1.0/24 next-hop self"):
    sys.stderr.write("ExaBGP refused the command\n")
```

Reading the answer also tells the program whether its command worked.

**✅ Solution 2 - Turn the answers off (no error feedback):**
```bash
# Option A: environment variable, for every program (the only way in 4.x)
export exabgp_api_ack=false
exabgp /etc/exabgp/exabgp.conf

# Option B: a command written by the program itself
# 5.x: disable-ack (answers it with a last "done") or silence-ack (no answer at all)
# 6.0: session ack disable or session ack silence
```

`silence-ack` stops every answer, errors included, so a refused command goes unnoticed.

**See:** [Reading the answers](Writing-API-Programs#reading-the-answers) for details. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

---

## See Also

### Documentation

- [Debugging Guide](Debugging) - Troubleshooting techniques
- [First BGP Session](First-BGP-Session) - Basic setup guide
- [API Overview](API-Overview) - API programming guide
- [Production Best Practices](Production-Best-Practices) - Production deployment

### Getting Help

- **GitHub Issues**: [https://github.com/Exa-Networks/exabgp/issues](https://github.com/Exa-Networks/exabgp/issues)
- **Slack**: [https://exabgp.slack.com/](https://exabgp.slack.com/)
- **Mailing List**: Archive at Google Groups

### Quick Fixes

**Session won't establish?**
1. Check ASNs match (`local-as`, `peer-as`)
2. Check router-id is unique
3. Check TCP MD5 password matches
4. Verify network connectivity (`ping`, `tcpdump`)

**Routes announced but not working?**
1. Verify peer accepts routes (`show bgp neighbor received-routes`)
2. Check next-hop is reachable from peer
3. Verify service IP is configured locally (`ip addr show`)
4. Check peer's import filters

**Health checks flapping?**
1. Add dampening (rise/fall counters)
2. Increase health check interval
3. Check health check logic (timeouts, retries)

---

