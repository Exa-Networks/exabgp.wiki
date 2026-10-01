# Debugging ExaBGP

**Troubleshooting guide for common ExaBGP issues**

> 🔍 **Most issues are configuration or API process problems** - not ExaBGP bugs

---

## Table of Contents

- [Quick Diagnosis](#quick-diagnosis)
- [Common Issues](#common-issues)
- [Debug Mode](#debug-mode)
- [Logging](#logging)
- [BGP Session Issues](#bgp-session-issues)
- [API Process Issues](#api-process-issues)
- [Route Announcement Issues](#route-announcement-issues)
- [Performance Issues](#performance-issues)
- [Tools and Commands](#tools-and-commands)
- [Getting Help](#getting-help)

---

## Quick Diagnosis

**Start here for fast troubleshooting:**

### 1. Is ExaBGP Running?

```bash
# Check process
ps aux | grep exabgp

# Check with pgrep
pgrep -f exabgp

# Check via systemd
systemctl status exabgp
```

---

### 2. Is BGP Session Established?

```bash
# In ExaBGP logs, look for (6.0 | 5.x):
grep -E "peer.connected|connected to" /var/log/exabgp.log

# On router (Cisco):
show bgp summary | grep 192.168.1.2

# On router (Juniper):
show bgp summary | match 192.168.1.2
```

---

### 3. Are Routes Being Announced?

```bash
# Check ExaBGP process output (the commands of the programs are
# logged with exabgp_log_level=DEBUG and exabgp_log_processes=true)
tail -f /var/log/exabgp.log | grep announce

# Check router (Cisco):
show ip bgp neighbors 192.168.1.2 received-routes

# Check router (Juniper):
show route receive-protocol bgp 192.168.1.2
```

---

### 4. Is API Process Running?

```bash
# Check if health check / API script is running
ps aux | grep healthcheck.py

# The program's standard error appears in ExaBGP's output
tail -f /var/log/exabgp.log
```

---

## Common Issues

### Issue 1: ExaBGP Won't Start

**Symptoms:** ExaBGP exits immediately after starting

**Check logs:**

```bash
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf 2>&1 | tee /tmp/exabgp-debug.log
```

**Common causes:**

#### A. Configuration Syntax Error

**Error message (6.0, which names the file, line and column):**
```
/etc/exabgp/exabgp.conf is not a valid config file: /etc/exabgp/exabgp.conf:2:15: invalid syntax, "192.168.1.2" is not followed by ;
```

**Fix:**
```bash
# Test configuration
exabgp configuration validate /etc/exabgp/exabgp.conf   # 6.0; 5.x: exabgp validate

# Check for common mistakes:
# - Missing semicolons
# - Incorrect indentation
# - Typos in directives
```

**Example error:**
```ini
# ❌ WRONG (missing semicolon)
neighbor 192.168.1.1 {
    router-id 192.168.1.2
    local-as 65001
}

# ✅ CORRECT
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-as 65001;
}
```

---

#### B. API Process Not Found

**Error message:**
```
can not locate the program "/etc/exabgp/healthcheck.py"
```

**Fix:**
```bash
# Verify script exists
ls -l /etc/exabgp/healthcheck.py

# Make executable
chmod +x /etc/exabgp/healthcheck.py

# Test manually
/etc/exabgp/healthcheck.py
```

---

#### C. Python Version Mismatch

**Error message:**
```
python3: No module named exabgp
```

**Fix:**
```bash
# Check Python version
python3 --version

# ExaBGP 5.x requires Python 3.8.1+, ExaBGP 6.0 requires Python 3.12+
# Reinstall if needed
pip install --upgrade exabgp

# Verify installation
python3 -m exabgp version
```

---

### Issue 2: BGP Session Not Establishing

**Symptoms:** BGP session stuck in "Connect" or "Active" state

**Debug:**

```bash
# Run ExaBGP in debug mode
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf 2>&1 | grep -i "neighbor\|tcp"
```

**Common causes:**

#### A. TCP Connection Failure

**Error message:**
```
Connection refused
```

**Check:**

```bash
# Test TCP connection to router
telnet 192.168.1.1 179

# Check if router is listening
# On router (Cisco):
show tcp brief | include 179

# Verify firewall allows BGP
iptables -L -n | grep 179
```

**Fix:**

```cisco
# On router, ensure BGP neighbor configured
router bgp 65000
 neighbor 192.168.1.2 remote-as 65001
```

---

#### B. Authentication Failure

**Symptom:** with an MD5 password mismatch, or a password on one side only, the TCP connection never completes, so no BGP message is exchanged. The router usually logs the bad or missing MD5 digest.

**Check:**

```bash
# Verify MD5 password matches
grep md5-password /etc/exabgp/exabgp.conf
```

**Fix:**

```ini
# ExaBGP config
neighbor 192.168.1.1 {
    md5-password "secret123";  # Must match router
}
```

```cisco
# Router config (must match!)
router bgp 65000
 neighbor 192.168.1.2 password secret123
```

---

#### C. ASN Mismatch

**Error message:**
```
NOTIFICATION sent code 2 subcode 2 (Bad Peer AS)
```

**Fix:**

```ini
# Verify ASNs match
# ExaBGP:
local-as 65001;
peer-as 65000;

# Router:
# router bgp 65000
#  neighbor 192.168.1.2 remote-as 65001
```

---

### Issue 3: Routes Not Being Announced

**Symptoms:** BGP session up, but routes not on router

**Debug:**

```bash
# Watch API process output (exabgp_log_level=DEBUG, exabgp_log_processes=true)
tail -f /var/log/exabgp.log | grep -i "announce\|withdraw"
```

**Common causes:**

#### A. API Process Not Sending Commands

**Check:**

```bash
# Is API process running?
ps aux | grep healthcheck.py

# Test API process manually
/etc/exabgp/healthcheck.py

# Should see output like:
# announce route 100.10.0.100/32 next-hop self
```

**Fix:**

```python
# Common mistake: forgetting to flush stdout
sys.stdout.write("announce route 100.10.0.100/32 next-hop self\n")
sys.stdout.flush()  # ← CRITICAL!
# then read lines from stdin until ExaBGP answers "done" or "error"
```

ExaBGP answers every command with `done` or `error`, and the program has to read these answers, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. An `error` tells you the command was refused, which is the first thing to check when a route does not appear. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

---

#### B. Address Family Not Enabled

**Error:** No error, routes just not visible

**Check:**

```bash
# Verify address family in config
grep "family" /etc/exabgp/exabgp.conf
```

**Fix:**

```ini
neighbor 192.168.1.1 {
    family {
        ipv4 unicast;  # Must be enabled!
    }
}
```

```cisco
# Router must also enable address family
router bgp 65000
 neighbor 192.168.1.2 remote-as 65001
 !
 address-family ipv4 unicast
  neighbor 192.168.1.2 activate
 !
```

---

#### C. Routes Filtered by Router Policy

**Check:**

```cisco
# Cisco - check for route-map
show bgp neighbors 192.168.1.2 | include route-map

# Check if routes rejected
show ip bgp neighbors 192.168.1.2 received-routes
```

**Fix:**

```cisco
# Remove or adjust route-map
router bgp 65000
 neighbor 192.168.1.2 route-map ACCEPT in

route-map ACCEPT permit 10
```

---

### Issue 4: Routes Announced but Not Installed

**Symptoms:** Routes visible in BGP table but not in routing table

**Check:**

```cisco
# Cisco
show ip bgp 100.10.0.100  # Shows in BGP table?
show ip route 100.10.0.100  # Shows in routing table?
```

**Common causes:**

#### A. Invalid Next-Hop

**Error:** Route in BGP table but marked invalid

**Fix:**

```python
# ✅ Use "next-hop self"
announce route 100.10.0.100/32 next-hop self

# Or explicit reachable next-hop
announce route 100.10.0.100/32 next-hop 192.168.1.2
```

---

#### B. Better Path Exists

**Router prefers different route** (lower MED, shorter AS-PATH, etc.)

**Check:**

```cisco
show ip bgp 100.10.0.100
# Look for "best" marker
```

**Fix:**

```python
# Adjust BGP attributes to make route preferred
announce route 100.10.0.100/32 next-hop self local-preference 200
```

---

### Issue 5: API Process Crashes

**Symptoms:** ExaBGP runs but API process keeps exiting

**Check logs:**

```bash
tail -f /var/log/exabgp.log | grep -iE "respawn|Too many death|Traceback"
```

**Common causes:**

#### A. Python Exception

**Error:** the program's own error message (its standard error) appears in ExaBGP's output, and after the program has been restarted too often ExaBGP gives up on it:
```
process.respawn.exceeded process=healthcheck limit=5
```

**Debug:**

```bash
# Run API process manually
python3 /etc/exabgp/healthcheck.py

# Add error handling
import sys
import traceback

try:
    # Your code
    pass
except Exception as e:
    sys.stderr.write(f"ERROR: {e}\n")
    traceback.print_exc(file=sys.stderr)
```

---

#### B. Missing Python Modules

**Error:**
```
ModuleNotFoundError: No module named 'requests'
```

**Fix:**

```bash
# Install missing module
pip install requests

# Or add to requirements
echo "requests" >> requirements.txt
pip install -r requirements.txt
```

---

### Issue 6: FlowSpec Rules Not Applied

**Symptoms:** FlowSpec announced but traffic not filtered

**Check:**

```cisco
# Cisco
show flowspec ipv4
show flowspec ipv4 detail

# Juniper
show firewall filter __flowspec_default_inet__
```

**Common causes:**

#### A. FlowSpec Not Enabled on Router

**Fix:**

```cisco
# Cisco IOS-XR
router bgp 65000
 address-family ipv4 flow
  neighbor 192.168.1.2 activate
 !
!
flowspec
 local-install interface-all
!
```

---

#### B. FlowSpec Validation Failing

**Error:** Rules received but not installed

**Fix:**

```cisco
# Disable validation (testing only!)
flowspec
 validation off  # or "local"
```

---

## Debug Mode

### Enable Full Debugging

**Command line:**

```bash
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf
```

**Environment variables:**

```bash
# Enable all debug logging
export exabgp_log_all=true
export exabgp_log_level=DEBUG

exabgp /etc/exabgp/exabgp.conf
```

---

### Selective Debugging

**Enable specific subsystems:**

```bash
# Debug BGP packets
export exabgp_log_packets=true

# Report route changes on configuration reload
export exabgp_log_message=true

# Debug configuration parsing
export exabgp_log_configuration=true

# Debug process communication
export exabgp_log_processes=true

# Debug network events
export exabgp_log_network=true

exabgp /etc/exabgp/exabgp.conf
```

---

### Decode BGP Messages

**Decode captured BGP packets:**

```bash
# Capture BGP traffic
tcpdump -i eth0 -w bgp.pcap port 179

# Decode with ExaBGP
env exabgp.tcp.bind='' exabgp decode -c /etc/exabgp/exabgp.conf \
  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF0037020000001C40010100400200400304C6336401800404000000C84005040000006418C00002
```

The message is printed as JSON, with the neighbour taken from the configuration, and the
attributes and NLRI under `message.update`.

---

### Developer Debug Options

These options are unsupported and exist to help with development:

```bash
exabgp.debug.configuration  # On a configuration error, start pdb (5.x) or raise
                            # the error with its traceback (6.0)
exabgp.debug.pdb            # Start the python debugger on runtime errors
                            # (be ready to use `killall python` for orphaned processes)
```

Pass them on the command line, for example `env exabgp.debug.pdb=true exabgp /etc/exabgp/exabgp.conf`.

---

## Logging

### Log Levels

```bash
# Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
export exabgp_log_level=DEBUG
```

---

### Log Destinations

**Stdout (default):**

```bash
exabgp /etc/exabgp/exabgp.conf
```

**File:**

```bash
exabgp /etc/exabgp/exabgp.conf > /var/log/exabgp.log 2>&1
```

**Syslog:**

```ini
[exabgp.log]
destination = syslog
level = INFO
```

---

### Useful Log Patterns

**Search for errors:**

```bash
grep -i error /var/log/exabgp.log
```

**Track BGP session state:**

```bash
# 6.0 | 5.x
grep -E "peer.connected|connection.closed|connected to|closed" /var/log/exabgp.log
```

**Monitor route announcements (DEBUG level, with exabgp_log_processes=true):**

```bash
grep "announce\|withdraw" /var/log/exabgp.log
```

**Find programs restarted too often (6.0 | 5.x):**

```bash
grep -E "process.respawn.exceeded|Too many death" /var/log/exabgp.log
```

---

## BGP Session Issues

### Session Won't Establish

**Check TCP connectivity:**

```bash
# Test connection
telnet 192.168.1.1 179

# Check routing
traceroute 192.168.1.1

# Verify firewall
iptables -L -n | grep 179
```

---

### Session Flapping

**Symptoms:** BGP session repeatedly going up/down

**Check:**

```bash
# Monitor session state
watch -n 1 'grep -E "peer.connected|connection.closed" /var/log/exabgp.log | tail'
```

**Common causes:**
- Network instability
- Keepalive/hold-time mismatch
- Process crashes
- Memory/CPU exhaustion
- A NOTIFICATION ExaBGP sent over something in the peer's UPDATE. Check the log, at DEBUG
  level, for `notification.sent` (6.0) or `notification sent` (5.x) before assuming the network

**Fix:**

```ini
# Adjust BGP timers
neighbor 192.168.1.1 {
    hold-time 180;  # Increase if needed
}
```

---

### Session Resets ExaBGP Used to Cause Itself

If you are on 5.x or earlier and a session with a particular peer resets in a way you cannot
explain, ExaBGP may be the one ending it. A list of inputs which used to be answered with a
NOTIFICATION are treated as a bad route in 6.0.0, so the session survives and only the
affected route is withdrawn. Each one costs the peer every route in every family when it
fires, which is why the symptom is usually a large flap rather than a missing prefix.

The ones most likely to be seen in the field:

| What the peer sent | Old behaviour | Now |
|--------------------|---------------|-----|
| A legal RFC 8277 labelled-unicast withdraw whose Compatibility field was not a value ExaBGP recognised | `Notify(3, 10)`, session reset | Decoded. Affects labelled unicast and VPN |
| A non-zero reserved octet in MP_REACH_NLRI | `Notify(3, 0)`, session reset | Ignored, as RFC 4760 section 3 says to |
| An MP_REACH whose attribute flags claim transitive | Routes silently dropped | Session reset with 3/9, as RFC 7606 section 5.3 asks |
| A malformed community | Session reset | The route carrying it is withdrawn |
| A malformed BGP Prefix-SID | Session reset | The Prefix-SID is discarded and the route kept |
| Five bytes of RFC 9012 tunnel encapsulation | Session reset | Withdrawn |
| Two octets of MVPN | Decoder crash | Withdrawn |
| An attribute with a reserved flag bit set | Route withdrawn as unrecognised | Carried, per RFC 4271 section 4.3 |

**Diagnosis on 5.x:** run at DEBUG level, grep for `notification sent` and take the hex from the log into
`exabgp decode`. Use the same configuration as the session, or the decode will not agree with
what the daemon did:

```bash
./sbin/exabgp decode -c /etc/exabgp/exabgp.conf "<hex>"
```

**Fix:** upgrade, or get the peer to stop sending whatever it is. The first is usually easier.

---

## API Process Issues

### Process Not Starting

**Check:**

```bash
# Verify script exists and is executable
ls -l /etc/exabgp/healthcheck.py
chmod +x /etc/exabgp/healthcheck.py

# Test manually
/etc/exabgp/healthcheck.py
```

---

### Process Crashes Immediately

**Debug:**

```bash
# Run with Python directly
python3 /etc/exabgp/healthcheck.py

# Check for:
# - Syntax errors
# - Missing imports
# - Exceptions
```

---

### Process Hangs

**Symptoms:** API process runs but doesn't send commands

**Debug:**

```bash
# Add debug output
sys.stderr.write("[DEBUG] Script started\n")
sys.stderr.write(f"[DEBUG] Service healthy: {is_healthy()}\n")
sys.stderr.write("[DEBUG] Announcing route\n")
sys.stdout.write("announce route 100.10.0.100/32 next-hop self\n")
sys.stdout.flush()
sys.stderr.write("[DEBUG] Route sent, waiting for the answer\n")
```

A program which waits for an answer while the answers are turned off, with `exabgp.api.ack=false`, `session ack disable` or `session ack silence` in 6.0, or `disable-ack` or `silence-ack` in 5.x, blocks forever. The opposite mistake, never reading the answers, also stops things: 5.x and 4.x ExaBGP stop doing anything once the 64 KiB pipe is full, BGP sessions included, and 6.0 keeps the unread answers in its memory without limit. See [Reading the answers](Writing-API-Programs#reading-the-answers).

---

## Route Announcement Issues

### Routes Not Visible on Router

**Checklist:**

1. ✅ BGP session established?
2. ✅ Address family enabled?
3. ✅ API process sending commands?
4. ✅ Commands have newline + flush?
5. ✅ Router policy allowing routes?

---

### Routes Announced but Invalid

**Check next-hop:**

```cisco
show ip bgp 100.10.0.100
# Look for "inaccessible" or "invalid"
```

**Fix:**

```python
# Use next-hop self or reachable IP
announce route 100.10.0.100/32 next-hop self
```

---

## Performance Issues

### High CPU Usage

**Symptoms:** ExaBGP consuming excessive CPU

**Check:**

```bash
# Monitor CPU
top -p $(pgrep -f exabgp)

# Check API process
ps aux | grep healthcheck.py
```

**Common causes:**
- Tight loop in API process
- No sleep in while loop
- Processing large BGP tables

**Fix:**

```python
while True:
    # Your code
    time.sleep(5)  # ← Add sleep!
```

---

### High Memory Usage

**Symptoms:** ExaBGP using excessive RAM

**Check:**

```bash
# Monitor memory
ps aux | grep exabgp | awk '{print $6 " " $11}'
```

**Common causes:**
- Large number of routes
- Memory leak in API process
- Large BGP tables from peers

---

## Tools and Commands

### Useful ExaBGP Commands

```bash
# Test configuration
exabgp configuration validate /etc/exabgp/exabgp.conf   # 6.0; 5.x: exabgp validate

# Show version
exabgp version

# Decode BGP message
exabgp decode -c config.conf <hex>

# Run health check
exabgp healthcheck --help
```

---

### Network Debugging Tools

```bash
# Capture BGP traffic
tcpdump -i eth0 port 179 -w bgp.pcap

# Test TCP connection
telnet 192.168.1.1 179
nc -zv 192.168.1.1 179

# Monitor connections
ss -tan | grep :179
netstat -an | grep :179

# Check routing
ip route get 192.168.1.1
traceroute 192.168.1.1
```

---

### Router Commands

**Cisco IOS/IOS-XR:**

```cisco
! BGP summary
show bgp summary
show ip bgp summary

! Specific neighbor
show bgp neighbors 192.168.1.2
show ip bgp neighbors 192.168.1.2 received-routes
show ip bgp neighbors 192.168.1.2 routes

! Route details
show ip bgp 100.10.0.100

! FlowSpec
show flowspec ipv4
show flowspec ipv4 detail
```

**Juniper Junos:**

```juniper
! BGP summary
show bgp summary

! Specific neighbor
show bgp neighbor 192.168.1.2

! Routes from peer
show route receive-protocol bgp 192.168.1.2

! Route details
show route 100.10.0.100 detail
```

---

## Getting Help

### Before Asking for Help

**Gather this information:**

1. **ExaBGP version**
   ```bash
   exabgp version
   ```

2. **Full debug log**
   ```bash
   env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf 2>&1 | tee debug.log
   ```

3. **Configuration file**
   ```bash
   cat /etc/exabgp/exabgp.conf
   ```

4. **API process code**
   ```bash
   cat /etc/exabgp/healthcheck.py
   ```

5. **Router BGP config** (sanitized)

6. **Error messages** (exact text)

---

### Where to Get Help

**GitHub Issues:**
- https://github.com/Exa-Networks/exabgp/issues
- Search existing issues first
- Include all debug information

**Slack:**
- https://exabgp.slack.com/
- Real-time help during business hours (GMT/BST)
- Share logs/config (pastebin/gist)

**Documentation:**
- [ExaBGP Wiki](https://github.com/Exa-Networks/exabgp/wiki)
- [API Reference](Text-API-Reference)
- [Configuration Reference](Configuration-Syntax)

---

### How to Report Bugs

**Include:**

1. ExaBGP version (`exabgp version`)
2. Python version (`python3 --version`)
3. Operating system (`uname -a`)
4. Full configuration file (sanitized)
5. Complete debug output (`env exabgp.log.level=DEBUG exabgp server`)
6. Steps to reproduce
7. Expected vs actual behavior

**Format:**

```markdown
## Environment
- ExaBGP version: 5.0.13
- Python version: 3.9.2
- OS: Ubuntu 20.04

## Configuration
```ini
neighbor 192.168.1.1 {
    ...
}
```

## Steps to Reproduce
1. Start ExaBGP with config
2. Run health check script
3. Observe...

## Expected Behavior
Routes should be announced

## Actual Behavior
No routes announced, error: ...

## Debug Log
```
<paste debug output>
```
```

---

## Quick Reference

### Checklist for Common Issues

**ExaBGP won't start:**
- [ ] Configuration syntax correct?
- [ ] API process script exists?
- [ ] Script is executable?
- [ ] Python version >= 3.8.1 (5.x) or >= 3.12 (6.0)?

**BGP session won't establish:**
- [ ] TCP connection works? (telnet)
- [ ] ASNs match?
- [ ] MD5 password matches?
- [ ] Address family enabled?

**Routes not announced:**
- [ ] API process running?
- [ ] stdout.flush() called?
- [ ] Address family enabled?
- [ ] Router policy allowing?

**FlowSpec not working:**
- [ ] FlowSpec family enabled?
- [ ] Router supports FlowSpec?
- [ ] FlowSpec locally installed?
- [ ] Validation passing?

---

## Next Steps

### Learn More

- **[Monitoring](Monitoring)** - Monitor ExaBGP in production
- **[API Overview](API-Overview)** - API architecture
- **[Quick Start](Quick-Start)** - Getting started

### Configuration

- **[Configuration Syntax](Configuration-Syntax)** - Config reference
- **[Directives Reference](Directives-Reference)** - A-Z directives

---

**Still stuck?** Join our [Slack community](https://exabgp.slack.com/) or [file an issue](https://github.com/Exa-Networks/exabgp/issues) →

---

