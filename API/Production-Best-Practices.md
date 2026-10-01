# Production Best Practices

**Comprehensive guide to deploying ExaBGP in production environments**

---

## Table of Contents

- [Introduction](#introduction)
- [Security Hardening](#security-hardening)
- [Monitoring and Observability](#monitoring-and-observability)
- [High Availability Architecture](#high-availability-architecture)
- [Performance Tuning](#performance-tuning)
- [Logging and Alerting](#logging-and-alerting)
- [Disaster Recovery](#disaster-recovery)
- [Configuration Management](#configuration-management)
- [Real-World Deployment Patterns](#real-world-deployment-patterns)
- [Testing Strategies](#testing-strategies)
- [Capacity Planning](#capacity-planning)
- [Operational Procedures](#operational-procedures)
- [Troubleshooting](#troubleshooting)

---

## Introduction

Deploying ExaBGP in production requires careful attention to security, reliability, and operational excellence. This guide provides battle-tested patterns from real-world deployments.

### Production Readiness Checklist

**Before going to production:**
- ✅ Security hardening applied
- ✅ Monitoring and alerting configured
- ✅ HA architecture tested
- ✅ Disaster recovery plan documented
- ✅ Logging centralized
- ✅ Runbooks created
- ✅ Load testing completed
- ✅ Rollback procedures tested

**Critical reminder:**
> 🔴 **ExaBGP does NOT manipulate RIB/FIB** - ExaBGP is a pure BGP protocol speaker. When your API programs announce/withdraw routes, ExaBGP sends BGP messages. The **router** installs/removes routes in its RIB/FIB. ExaBGP never touches routing tables directly.

---

## Security Hardening

### Process Isolation

**Run ExaBGP as dedicated user:**

```bash
# Create exabgp user
sudo useradd -r -s /bin/false -d /var/lib/exabgp exabgp

# Set ownership
sudo chown -R exabgp:exabgp /etc/exabgp
sudo chown -R exabgp:exabgp /var/log/exabgp
sudo chown -R exabgp:exabgp /var/lib/exabgp

# Restrict permissions
sudo chmod 750 /etc/exabgp
sudo chmod 640 /etc/exabgp/*.conf
```

---

### Systemd Hardening

**Systemd service with security restrictions:**

```ini
[Unit]
Description=ExaBGP BGP Speaker
After=network.target
Documentation=https://github.com/Exa-Networks/exabgp/wiki

[Service]
Type=simple
User=exabgp
Group=exabgp
ExecStart=/usr/local/bin/exabgp /etc/exabgp/exabgp.conf
ExecReload=/bin/kill -USR1 $MAINPID
Restart=on-failure
RestartSec=5s

# Security hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/log/exabgp /var/lib/exabgp
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictRealtime=true
RestrictNamespaces=true
LockPersonality=true
MemoryDenyWriteExecute=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
SystemCallFilter=~@privileged @resources
SystemCallErrorNumber=EPERM

# Resource limits
LimitNOFILE=65536
LimitNPROC=100
MemoryLimit=512M
CPUQuota=100%

[Install]
WantedBy=multi-user.target
```

**Enable and start:**

```bash
sudo systemctl daemon-reload
sudo systemctl enable exabgp
sudo systemctl start exabgp
```

---

### BGP Authentication

**MD5 authentication (recommended for production):**

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    # MD5 authentication
    md5-password "your-strong-password-here";

    # TTL security (GTSM)
    incoming-ttl 255;  # Only accept packets with TTL=255

    family {
        ipv4 unicast;
        ipv4 flow;
    }
}
```

> ⚠️ `incoming-ttl` only started rejecting IPv4 packets in 6.0.0. On earlier versions the
> option lookup failed on every platform and was swallowed, so the session came up with no
> inbound TTL check and no warning. See
> [Security Hardening](Security-Hardening#ttl-security-gtsm).

**Generate strong passwords:**

```bash
# Generate random 32-character password
openssl rand -base64 24
```

**Store passwords securely:**

ExaBGP does not read the password from an environment variable: `md5-password` takes the password itself, so the configuration file holding it should only be readable by the `exabgp` user, as set up in [Process Isolation](#process-isolation).

---

### API Security

**Restrict API programs:**

```ini
process healthcheck {
    # Use absolute paths
    run /usr/local/bin/exabgp-healthcheck.py;
    encoder text;
}
```

The `process` block only accepts `run`, `encoder`, `respawn` and, in 6.0, `on-exit`. The program inherits ExaBGP's working directory and environment, so settings it needs are best given as arguments on the `run` line, or read from a file the program opens itself.

**Validate API program permissions:**

```bash
# API programs should be owned by root, not writable by exabgp
sudo chown root:root /usr/local/bin/exabgp-healthcheck.py
sudo chmod 755 /usr/local/bin/exabgp-healthcheck.py

# Prevent tampering
sudo chattr +i /usr/local/bin/exabgp-healthcheck.py  # Make immutable
```

---

### Network Security

**Firewall rules (iptables):**

```bash
# Allow BGP from specific peers only
sudo iptables -A INPUT -p tcp --dport 179 -s 192.168.1.1 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 179 -j DROP

# Allow established connections
sudo iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Save rules
sudo iptables-save > /etc/iptables/rules.v4
```

**Firewall rules (nftables):**

```bash
# /etc/nftables.conf
table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;

        # Allow established connections
        ct state established,related accept

        # Allow BGP from specific peer
        ip saddr 192.168.1.1 tcp dport 179 accept

        # Drop other BGP
        tcp dport 179 drop
    }
}
```

---

## Monitoring and Observability

### Prometheus Metrics Exporter

**Complete metrics exporter:**

```python
#!/usr/bin/env python3
"""
exabgp_exporter.py - Prometheus metrics for ExaBGP
"""
import sys
import json
import time
from prometheus_client import start_http_server, Counter, Gauge, Histogram

# Metrics
bgp_session_up = Gauge('exabgp_bgp_session_up',
                       'BGP session state (1=up, 0=down)',
                       ['peer', 'local_as', 'peer_as'])

bgp_routes_announced = Counter('exabgp_routes_announced_total',
                                'Total routes announced',
                                ['peer', 'afi', 'safi'])

bgp_routes_withdrawn = Counter('exabgp_routes_withdrawn_total',
                                'Total routes withdrawn',
                                ['peer', 'afi', 'safi'])

bgp_active_routes = Gauge('exabgp_active_routes',
                          'Number of active routes',
                          ['peer', 'afi', 'safi'])

bgp_notifications = Counter('exabgp_notifications_total',
                            'BGP NOTIFICATION messages',
                            ['peer', 'code', 'subcode'])

bgp_update_processing_time = Histogram('exabgp_update_processing_seconds',
                                       'Time to process UPDATE messages',
                                       ['peer'])

# State tracking
route_counts = {}

def log(message):
    """Log to STDERR"""
    sys.stderr.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")
    sys.stderr.flush()

def handle_state(msg):
    """Process STATE messages"""
    peer = msg['neighbor']['address']['peer']
    local_as = msg['neighbor']['asn']['local']
    peer_as = msg['neighbor']['asn']['peer']
    state = msg['neighbor']['state']

    # Update metric
    value = 1 if state == 'up' else 0
    bgp_session_up.labels(peer=peer, local_as=local_as, peer_as=peer_as).set(value)

    log(f"Session {peer}: {state}")

def handle_update(msg):
    """Process UPDATE messages"""
    start_time = time.time()

    peer = msg['neighbor']['address']['peer']
    update = msg['neighbor']['message']['update']

    # Process announcements
    if 'announce' in update:
        # announce: family -> next hop -> list of routes (an End-of-RIB has no "nlri")
        for family, next_hops in update['announce'].items():
            afi_safi = family  # e.g., "ipv4 unicast"
            count = sum(1 for routes in next_hops.values() for route in routes if 'nlri' in route)

            bgp_routes_announced.labels(peer=peer, afi=family.split()[0],
                                       safi=family.split()[1]).inc(count)

            # Update active count
            key = (peer, afi_safi)
            route_counts[key] = route_counts.get(key, 0) + count
            bgp_active_routes.labels(peer=peer, afi=family.split()[0],
                                    safi=family.split()[1]).set(route_counts[key])

    # Process withdrawals: family -> list of routes
    if 'withdraw' in update:
        for family, routes in update['withdraw'].items():
            count = len(routes)

            bgp_routes_withdrawn.labels(peer=peer, afi=family.split()[0],
                                       safi=family.split()[1]).inc(count)

            # Update active count
            key = (peer, family)
            route_counts[key] = max(0, route_counts.get(key, 0) - count)
            bgp_active_routes.labels(peer=peer, afi=family.split()[0],
                                    safi=family.split()[1]).set(route_counts[key])

    # Record processing time
    duration = time.time() - start_time
    bgp_update_processing_time.labels(peer=peer).observe(duration)

def handle_notification(msg):
    """Process NOTIFICATION messages"""
    peer = msg['neighbor']['address']['peer']
    notification = msg['neighbor']['notification']

    code = notification.get('code', 0)
    subcode = notification.get('subcode', 0)

    bgp_notifications.labels(peer=peer, code=code, subcode=subcode).inc()

    log(f"NOTIFICATION from {peer}: code={code} subcode={subcode}")

def main():
    """Main metrics exporter"""
    # Start Prometheus HTTP server
    port = 9101
    start_http_server(port)
    log(f"Prometheus metrics server started on port {port}")

    # Process BGP messages
    while True:
        line = sys.stdin.readline()
        if not line:
            break

        try:
            msg = json.loads(line.strip())
            msg_type = msg.get('type')

            if msg_type == 'state':
                handle_state(msg)
            elif msg_type == 'update':
                handle_update(msg)
            elif msg_type == 'notification':
                handle_notification(msg)

        except Exception as e:
            log(f"Error processing message: {e}")

if __name__ == '__main__':
    main()
```

**ExaBGP configuration:**
The process definition selects the JSON encoder; the neighbor's `api` block attaches the exporter and subscribes it to session state changes, incoming updates and incoming NOTIFICATION messages.

```ini
process prometheus_exporter {
    run /usr/local/bin/exabgp_exporter.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-address 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ prometheus_exporter ];
        neighbor-changes;
        receive {
            parsed;
            update;
            notification;
        }
    }
}
```

---

### Prometheus Scrape Config

```yaml
# /etc/prometheus/prometheus.yml
scrape_configs:
  - job_name: 'exabgp'
    static_configs:
      - targets: ['localhost:9101']
        labels:
          instance: 'bgp-server-1'
          datacenter: 'dc1'
```

---

### Grafana Dashboard

**Key metrics to visualize:**

1. **BGP Session Status**
   - Query: `exabgp_bgp_session_up`
   - Type: Stat panel
   - Alert: Session down

2. **Route Count**
   - Query: `exabgp_active_routes`
   - Type: Graph
   - Alert: Sudden drops

3. **Announcement Rate**
   - Query: `rate(exabgp_routes_announced_total[5m])`
   - Type: Graph
   - Alert: Unusual spikes

4. **NOTIFICATION Messages**
   - Query: `rate(exabgp_notifications_total[5m])`
   - Type: Graph
   - Alert: Any notifications

---

### Health Check Monitoring

**Monitor ExaBGP process:**

```bash
#!/bin/bash
# /usr/local/bin/check_exabgp.sh

# Check if ExaBGP is running
if ! systemctl is-active --quiet exabgp; then
    echo "CRITICAL: ExaBGP is not running"
    exit 2
fi

# Check if BGP session is established
if ! ss -tn | grep -q ':179.*ESTAB'; then
    echo "WARNING: No established BGP sessions"
    exit 1
fi

echo "OK: ExaBGP running with established sessions"
exit 0
```

**Nagios/Icinga check:**

```ini
# /etc/nagios/nrpe.d/exabgp.cfg
command[check_exabgp]=/usr/local/bin/check_exabgp.sh
```

---

### Centralized Logging

**Syslog configuration:**

```ini
# ExaBGP environment variables
export exabgp_log_destination=syslog
export exabgp_log_level=INFO
export exabgp_log_rib=true
export exabgp_log_packets=false  # Disable in production (noisy)
```

**Rsyslog configuration:**

```
# /etc/rsyslog.d/exabgp.conf
if $programname == 'exabgp' then /var/log/exabgp/exabgp.log
& stop
```

**Logrotate:**

```
# /etc/logrotate.d/exabgp
/var/log/exabgp/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0640 exabgp exabgp
    sharedscripts
    postrotate
        systemctl reload rsyslog
    endscript
}
```

---

## High Availability Architecture

### Active-Active HA

**Multiple ExaBGP instances announcing same routes:**

```
┌────────────────────────────────────────────────────────┐
│              Router (ECMP enabled)                     │
└────────────────────────────────────────────────────────┘
         ↑                ↑                ↑
         │ BGP            │ BGP            │ BGP
         │                │                │
    ┌────┴────┐      ┌────┴────┐      ┌────┴────┐
    │ ExaBGP  │      │ ExaBGP  │      │ ExaBGP  │
    │ Server1 │      │ Server2 │      │ Server3 │
    └─────────┘      └─────────┘      └─────────┘
         ↓                ↓                ↓
    ┌─────────┐      ┌─────────┐      ┌─────────┐
    │ Service │      │ Service │      │ Service │
    │ Healthy │      │ Healthy │      │ Healthy │
    └─────────┘      └─────────┘      └─────────┘
```

**Benefits:**
- ✅ No single point of failure
- ✅ Automatic load distribution (ECMP)
- ✅ Fast failover (BGP convergence)
- ✅ Horizontal scaling

**Configuration on each server:**

```ini
neighbor 192.168.1.1 {
    router-id 192.168.1.2;  # Unique per server
    local-address 192.168.1.2;  # Unique per server
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    api {
        processes [ healthcheck ];
    }
}

process healthcheck {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.100/32;
    encoder text;
}
```

The health checker shipped with ExaBGP announces the service address while the check passes; the [Healthcheck](Healthcheck-Module) page describes its options.

---

### Active-Passive HA with MED

**Primary/backup failover:**

The backup announces the same address with a worse MED in every state, so it only receives the traffic while the primary is down or drained:

```ini
# Primary server (low MED)
run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.100/32;
```

```ini
# Backup server (higher MED = backup)
run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 100.10.0.100/32 --up-metric 200 --disabled-metric 600 --down-metric 1100;
```

The [Healthcheck](Healthcheck-Module) page explains the MED used in each state and every other option.

---

### Geographic HA

**Multi-datacenter deployment:**

```
       Internet
           │
    ┌──────┴──────┐
    │   Router    │
    └──────┬──────┘
           │ BGP sessions
    ┌──────┴──────────────┐
    │                     │
┌───▼───┐             ┌───▼───┐
│  DC1  │             │  DC2  │
│       │             │       │
│ExaBGP │             │ExaBGP │
│Service│             │Service│
└───────┘             └───────┘
  MED=100               MED=200
```

**Benefits:**
- ✅ Geographic redundancy
- ✅ Disaster recovery

The router sends all the traffic to DC1, which has the lower MED, and only sends it to DC2 when DC1 withdraws the route.

---

### Keepalived Integration

**Use keepalived for local HA:**

```
# /etc/keepalived/keepalived.conf
vrrp_script check_exabgp {
    script "/usr/local/bin/check_exabgp.sh"
    interval 2
    weight -20
}

vrrp_instance VI_1 {
    state MASTER
    interface eth0
    virtual_router_id 51
    priority 100

    virtual_ipaddress {
        192.168.1.100/24
    }

    track_script {
        check_exabgp
    }

    # Run ExaBGP when becoming MASTER
    notify_master "/usr/local/bin/exabgp_start.sh"
    notify_backup "/usr/local/bin/exabgp_stop.sh"
}
```

---

## Performance Tuning

### System Tuning

**Sysctl parameters:**

```bash
# /etc/sysctl.d/99-exabgp.conf

# Increase connection tracking
net.netfilter.nf_conntrack_max = 262144

# TCP tuning
net.ipv4.tcp_fin_timeout = 30
net.ipv4.tcp_keepalive_time = 60
net.ipv4.tcp_keepalive_intvl = 10
net.ipv4.tcp_keepalive_probes = 3

# Socket buffers
net.core.rmem_max = 134217728
net.core.wmem_max = 134217728
net.ipv4.tcp_rmem = 4096 87380 67108864
net.ipv4.tcp_wmem = 4096 65536 67108864

# Backlog
net.core.netdev_max_backlog = 5000
net.ipv4.tcp_max_syn_backlog = 8192

# Apply
sudo sysctl -p /etc/sysctl.d/99-exabgp.conf
```

---

### ExaBGP Tuning

**Environment variables:**

```bash
# Performance tuning
export exabgp_daemon_daemonize=true
export exabgp_log_packets=false  # Disable packet logging (high overhead)
export exabgp_log_parser=false   # Disable parser logging
export exabgp_tcp_bind=''        # Empty (the default) = do not listen; list the addresses to listen on
# Note: tcp.attempts is internal/debug only - not for production use
# export exabgp_tcp_attempts=0   # (4.x: tcp.once=false) 0=infinite retries

# Cache tuning
export exabgp_cache_attributes=true
export exabgp_cache_nexthops=true

# Performance mode
export exabgp_profile_enable=false  # Disable profiling
```

---

### The Event Loop (ExaBGP 6.0.0+)

ExaBGP has always been asynchronous: a single process serves every peer and every API
process from one event loop, without threads. Up to 5.x that loop was ExaBGP's own, built on
`select.poll()`; in 6.0.0 it runs on Python's `asyncio`. There is nothing to configure, and
no setting to go back.

What matters for an API program is unchanged: ExaBGP reads your stdout without blocking, so a
program which writes slowly delays only itself. Generator callbacks still work, and a callback
can also be a coroutine.

**If you encounter issues:**
1. Report the issue on GitHub with detailed reproduction steps
2. Include debug output: `env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf`
3. Check for any blocking operations in your API scripts

---

### API Process Optimization

**Efficient health checking:**

The health checker shipped with ExaBGP runs the check command at a fixed interval, kills it after `--timeout` seconds, and with `--debounce` only writes to ExaBGP when the state changes:

```ini
process healthcheck {
    run exabgp healthcheck --cmd "nc -z 127.0.0.1 80" --ip 100.10.0.100/32 --timeout 2 --withdraw-on-down --debounce;
    encoder text;
}
```

The [Healthcheck](Healthcheck-Module) page describes every option. When the check needs logic the checker cannot express, [Writing API Programs](Writing-API-Programs) shows how to write your own program.

---

### Resource Limits

**Systemd limits:**

```ini
[Service]
# Limit memory
MemoryLimit=512M
MemoryHigh=400M

# Limit CPU
CPUQuota=50%

# Limit file descriptors
LimitNOFILE=10000

# Limit processes
LimitNPROC=100
```

---

## Logging and Alerting

### Structured Logging

**JSON logging for easy parsing:**

```python
import json
import socket
import sys
import time

def log_json(level, event, **kwargs):
    """Structured JSON logging"""
    entry = {
        'timestamp': time.time(),
        'level': level,
        'event': event,
        'hostname': socket.gethostname(),
        **kwargs
    }
    print(json.dumps(entry), file=sys.stderr)

# Use it
log_json('INFO', 'route_announced', prefix='100.10.0.0/24', nexthop='self')
log_json('ERROR', 'health_check_failed', service='web', port=80, error='timeout')
log_json('CRITICAL', 'bgp_session_down', peer='192.168.1.1', reason='hold_timer')
```

---

### Alertmanager Integration

**Alert on BGP events:**

```yaml
# /etc/prometheus/alerts/exabgp.yml
groups:
  - name: exabgp
    interval: 30s
    rules:
      # BGP session down
      - alert: BGPSessionDown
        expr: exabgp_bgp_session_up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "BGP session down: {{ $labels.peer }}"
          description: "BGP session to {{ $labels.peer }} has been down for 2 minutes"

      # Route count dropped
      - alert: RouteCountDropped
        expr: |
          (exabgp_active_routes - exabgp_active_routes offset 5m)
          / exabgp_active_routes offset 5m < -0.5
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "Route count dropped >50%"

      # High notification rate
      - alert: HighNotificationRate
        expr: rate(exabgp_notifications_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High BGP NOTIFICATION rate"
          description: "Receiving {{ $value }} notifications/sec from {{ $labels.peer }}"

      # No route announcements
      - alert: NoRouteAnnouncements
        expr: rate(exabgp_routes_announced_total[10m]) == 0
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "No routes announced in 15 minutes"
```

---

### PagerDuty Integration

**Alert on critical events:**

```python
import os
import socket

import requests

def alert_pagerduty(severity, summary, details):
    """Send alert to PagerDuty"""
    PAGERDUTY_API_KEY = os.getenv('PAGERDUTY_API_KEY')

    event = {
        'routing_key': PAGERDUTY_API_KEY,
        'event_action': 'trigger',
        'payload': {
            'summary': summary,
            'severity': severity,
            'source': socket.gethostname(),
            'custom_details': details
        }
    }

    try:
        response = requests.post(
            'https://events.pagerduty.com/v2/enqueue',
            json=event,
            timeout=5
        )
        response.raise_for_status()
        log_json('INFO', 'pagerduty_alert_sent', summary=summary)
    except Exception as e:
        log_json('ERROR', 'pagerduty_alert_failed', error=str(e))

# Use it
consecutive_failures = 11
if consecutive_failures > 10:
    alert_pagerduty(
        severity='critical',
        summary='ExaBGP health check failing',
        details={'failures': consecutive_failures, 'service': '100.10.0.100'}
    )
```

---

## Disaster Recovery

### Backup Procedures

**Backup ExaBGP configuration:**

```bash
#!/bin/bash
# /usr/local/bin/backup_exabgp.sh

BACKUP_DIR="/var/backups/exabgp"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup config
tar czf "$BACKUP_DIR/exabgp-config-$DATE.tar.gz" \
    /etc/exabgp/*.conf \
    /etc/exabgp/api/ \
    /etc/systemd/system/exabgp.service

# Backup state (if using stateful mode)
cp -a /var/lib/exabgp "$BACKUP_DIR/exabgp-state-$DATE"

# Keep only last 30 backups
find "$BACKUP_DIR" -name "exabgp-*" -mtime +30 -delete

echo "Backup completed: $BACKUP_DIR/exabgp-config-$DATE.tar.gz"
```

**Automate with cron:**

```cron
# /etc/cron.d/exabgp-backup
0 2 * * * root /usr/local/bin/backup_exabgp.sh
```

---

### Recovery Procedures

**Restore from backup:**

```bash
#!/bin/bash
# /usr/local/bin/restore_exabgp.sh

if [ $# -ne 1 ]; then
    echo "Usage: $0 <backup-file>"
    exit 1
fi

BACKUP_FILE="$1"

# Stop ExaBGP
systemctl stop exabgp

# Restore config
tar xzf "$BACKUP_FILE" -C /

# Verify config (ExaBGP 6.0; 5.x uses "exabgp validate")
exabgp configuration validate /etc/exabgp/exabgp.conf

if [ $? -eq 0 ]; then
    echo "Config valid, starting ExaBGP"
    systemctl start exabgp
else
    echo "ERROR: Invalid config, ExaBGP not started"
    exit 1
fi
```

---

### Disaster Recovery Plan

**Document DR procedures:**

```markdown
# ExaBGP Disaster Recovery Plan

## Scenario 1: ExaBGP Process Crash
**Detection:** Systemd alert, Prometheus metric `up{job="exabgp"}==0`
**Impact:** Routes withdrawn, traffic stops
**Recovery:**
1. Check systemd status: `systemctl status exabgp`
2. Check logs: `journalctl -u exabgp -n 100`
3. Restart: `systemctl restart exabgp`
4. Verify: `exabgp run peer show` (6.0) or `exabgp cli show neighbor` (5.x)

## Scenario 2: BGP Session Down
**Detection:** `exabgp_bgp_session_up==0`
**Impact:** Routes not advertised
**Recovery:**
1. Check peer reachability: `ping <peer-ip>`
2. Check firewall: `iptables -L -n | grep 179`
3. Verify config: `grep <peer-ip> /etc/exabgp/exabgp.conf`
4. Check peer logs
5. Restart session: `systemctl restart exabgp`

## Scenario 3: Server Failure
**Detection:** Host unreachable
**Impact:** Routes withdrawn, traffic fails over to backup
**Recovery:**
1. Verify failover occurred
2. Monitor backup server load
3. Replace/repair failed server
4. Test before returning to service
5. Gradual traffic shift back

## Scenario 4: Configuration Error
**Detection:** ExaBGP fails to start
**Impact:** No BGP announcements
**Recovery:**
1. Validate config: `exabgp configuration validate /etc/exabgp/exabgp.conf` (6.0; `exabgp validate` in 5.x)
2. Check syntax errors in logs
3. Restore from backup: `/usr/local/bin/restore_exabgp.sh`
4. Test restored config
5. Start ExaBGP

## Scenario 5: API Program Crash Loop
**Detection:** Repeated restarts in logs
**Impact:** Inconsistent route announcements
**Recovery:**
1. Check API program logs
2. Test API program standalone
3. Disable API program temporarily
4. Fix bug
5. Deploy fixed version
6. Re-enable
```

---

## Configuration Management

### Version Control

**Store configs in Git:**

```bash
# Initialize repo
cd /etc/exabgp
git init
git add *.conf api/
git commit -m "Initial ExaBGP configuration"

# Add remote
git remote add origin git@github.com:yourorg/exabgp-configs.git
git push -u origin master
```

**Automated deployment:**

```bash
#!/bin/bash
# /usr/local/bin/deploy_exabgp_config.sh

# Pull latest config
cd /etc/exabgp
git pull origin master

# Validate config (ExaBGP 6.0; 5.x uses "exabgp validate")
exabgp configuration validate /etc/exabgp/exabgp.conf

if [ $? -eq 0 ]; then
    # Reload ExaBGP
    systemctl reload exabgp
    echo "Configuration deployed successfully"
else
    # Rollback
    git reset --hard HEAD^
    echo "ERROR: Invalid configuration, rolled back"
    exit 1
fi
```

---

### Ansible Automation

**Ansible playbook:**

```yaml
---
# playbooks/exabgp.yml
- name: Deploy ExaBGP
  hosts: bgp_servers
  become: yes

  vars:
    exabgp_version: "5.0.13"
    service_ip: "100.10.0.100"
    peer_ip: "192.168.1.1"
    local_as: 65001
    peer_as: 65000

  tasks:
    - name: Install ExaBGP
      pip:
        name: "exabgp=={{ exabgp_version }}"
        state: present

    - name: Create exabgp user
      user:
        name: exabgp
        system: yes
        shell: /bin/false
        home: /var/lib/exabgp

    - name: Create directories
      file:
        path: "{{ item }}"
        state: directory
        owner: exabgp
        group: exabgp
        mode: 0750
      loop:
        - /etc/exabgp
        - /etc/exabgp/api
        - /var/log/exabgp
        - /var/lib/exabgp

    - name: Deploy configuration
      template:
        src: templates/exabgp.conf.j2
        dest: /etc/exabgp/exabgp.conf
        owner: exabgp
        group: exabgp
        mode: 0640
      notify: restart exabgp

    - name: Deploy API programs
      copy:
        src: "{{ item }}"
        dest: /etc/exabgp/api/
        owner: root
        group: root
        mode: 0755
      loop:
        - files/healthcheck.py
        - files/exporter.py
      notify: restart exabgp

    - name: Deploy systemd service
      template:
        src: templates/exabgp.service.j2
        dest: /etc/systemd/system/exabgp.service
        mode: 0644
      notify:
        - reload systemd
        - restart exabgp

    - name: Enable ExaBGP service
      systemd:
        name: exabgp
        enabled: yes
        state: started

  handlers:
    - name: reload systemd
      systemd:
        daemon_reload: yes

    - name: restart exabgp
      systemd:
        name: exabgp
        state: restarted
```

---

## Real-World Deployment Patterns

The programs on this page which write commands read ExaBGP's answer after each one, as [Reading the answers](Writing-API-Programs#reading-the-answers) explains. ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

### Pattern 1: Anycast DNS

**Use case:** Global DNS service with anycast IPs

```ini
process watch-dns {
    run exabgp healthcheck --name dns --cmd "dig +time=2 +tries=1 @127.0.0.1 example.com" --ip 1.1.1.1/32 --withdraw-on-down;
    encoder text;
}
```

Each DNS server runs the health checker shipped with ExaBGP, which announces the anycast address while the local resolver answers and withdraws it when it fails; the [Healthcheck](Healthcheck-Module) page describes its options.

---

### Pattern 2: DDoS Scrubbing Center

**Use case:** Redirect attack traffic to scrubbing center via FlowSpec

```python
#!/usr/bin/env python3
"""
DDoS mitigation with FlowSpec
"""
import sys
import time

SCRUBBING_VRF = "65001:999"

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

def announce_flowspec_block(src_prefix, dst_port, protocol):
    """Announce FlowSpec rule to block traffic"""
    rule = (
        f"announce flow route {{ "
        f"match {{ source {src_prefix}; destination-port ={dst_port}; protocol ={protocol}; }} "
        f"then {{ redirect {SCRUBBING_VRF}; }} "
        f"}}"
    )
    return send(rule)

def detect_attack():
    """Detect DDoS attack (integrate with your IDS)"""
    # Example: Read from IDS output
    # Return (source, dest_port, protocol) if attack detected
    return None

time.sleep(2)

while True:
    attack = detect_attack()

    if attack:
        src, port, proto = attack
        if announce_flowspec_block(src, port, proto):
            sys.stderr.write(f"Blocked {src} to port {port}\n")

    time.sleep(1)
```

---

### Pattern 3: Multi-Tier Load Balancing

**Facebook/Meta Katran pattern:**

```
┌─────────────────────────────────────────────────┐
│           Border Router (ECMP)                  │
└─────────────────┬───────────────────────────────┘
                  │
       ┌──────────┼──────────┐
       ▼          ▼          ▼
  ┌─────────┐ ┌─────────┐ ┌─────────┐
  │ ExaBGP  │ │ ExaBGP  │ │ ExaBGP  │
  │ + L4LB  │ │ + L4LB  │ │ + L4LB  │
  │ (XDP)   │ │ (XDP)   │ │ (XDP)   │
  └────┬────┘ └────┬────┘ └────┬────┘
       │           │           │
  ┌────▼───────────▼───────────▼────┐
  │      Backend Servers (ECMP)     │
  └──────────────────────────────────┘
```

---

## Testing Strategies

### Integration Testing

**Test BGP session establishment:**

```bash
#!/bin/bash
# test_bgp_session.sh

# Validate ExaBGP configuration (ExaBGP 6.0; 5.x uses "exabgp validate")
timeout 30 exabgp configuration validate /etc/exabgp/exabgp.conf

if [ $? -eq 0 ]; then
    echo "✓ Configuration valid"
else
    echo "✗ Configuration invalid"
    exit 1
fi

# Start ExaBGP
systemctl start exabgp
sleep 5

# Check BGP session
if ss -tn | grep -q ':179.*ESTAB'; then
    echo "✓ BGP session established"
else
    echo "✗ BGP session not established"
    systemctl stop exabgp
    exit 1
fi

# Verify route announcement
if exabgp run rib show out | grep -q '100.10.0.0/24'; then  # 5.x: exabgp cli show adj-rib out
    echo "✓ Route announced"
else
    echo "✗ Route not announced"
    systemctl stop exabgp
    exit 1
fi

echo "All tests passed"
```

---

### Load Testing

**Simulate high route count:**

```python
#!/usr/bin/env python3
"""
Load test - announce many routes
"""
import sys
import time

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


# Announce 10,000 routes
time.sleep(2)

for i in range(10000):
    prefix = f"100.{i // 256}.{i % 256}.0/24"
    if not send(f"announce route {prefix} next-hop self"):
        sys.stderr.write(f"ExaBGP refused {prefix}\n")

# Keep running
while True:
    time.sleep(60)
```

---

## Capacity Planning

### Route Capacity

**Estimate memory usage:**

```
Memory per route (IPv4 unicast):
- Route: ~100 bytes
- Attributes: ~200 bytes
Total: ~300 bytes per route

Example:
- 100,000 routes = 30 MB
- 1,000,000 routes = 300 MB

Add 100 MB for ExaBGP overhead
Add 50 MB per API process

Total for 1M routes with 2 API processes:
300 + 100 + 100 = 500 MB
```

**System requirements:**

| Routes | RAM | CPU |
|--------|-----|-----|
| 1,000 | 256 MB | 1 core |
| 10,000 | 512 MB | 1 core |
| 100,000 | 1 GB | 2 cores |
| 1,000,000 | 2 GB | 4 cores |

---

### BGP Session Limits

**Sessions per server:**

```
ExaBGP can handle:
- 100+ BGP sessions per server (tested)
- Limited by CPU and network bandwidth
- Use separate ExaBGP instances for isolation
```

---

## Operational Procedures

### Deployment Checklist

**Before deploying to production:**

- [ ] Configuration validated with `exabgp configuration validate` (6.0) or `exabgp validate` (5.x)
- [ ] MD5 authentication configured
- [ ] Firewall rules applied
- [ ] Monitoring configured (Prometheus)
- [ ] Alerts configured (Alertmanager/PagerDuty)
- [ ] Logs centralized (syslog)
- [ ] Backups automated (cron)
- [ ] DR procedures documented
- [ ] Runbooks created
- [ ] Team trained
- [ ] Load testing completed
- [ ] Failover tested
- [ ] Rollback plan tested

---

### Runbook: BGP Session Troubleshooting

```markdown
# Runbook: BGP Session Not Establishing

## Symptoms
- `exabgp_bgp_session_up==0`
- No routes announced
- Log shows: "connection refused" or "timeout"

## Diagnosis

### 1. Check ExaBGP Status
```bash
systemctl status exabgp
journalctl -u exabgp -n 50
```

### 2. Check Network Connectivity
```bash
ping <peer-ip>
traceroute <peer-ip>
```

### 3. Check BGP Port
```bash
# From ExaBGP server
telnet <peer-ip> 179

# Check listening
ss -tlnp | grep 179
```

### 4. Check Firewall
```bash
iptables -L -n -v | grep 179
```

### 5. Verify Configuration
```bash
grep <peer-ip> /etc/exabgp/exabgp.conf
exabgp configuration validate /etc/exabgp/exabgp.conf
```

## Resolution

### If peer unreachable:
- Check network path
- Verify peer is running
- Check firewall on both sides

### If connection refused:
- Verify peer is listening on 179
- Check peer configuration
- Verify MD5 password matches

### If connection timeout:
- Check firewall rules
- Verify routing to peer
- Check MTU/MSS issues

## Escalation
If issue persists after 15 minutes:
1. Page network team
2. Check peer router logs
3. Open vendor support ticket
```

---

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| Routes not announced | API program not running | Check process status |
| Route flapping | No hysteresis in health check | Add consecutive check threshold |
| High CPU usage | Too many routes | Optimize, add caching |
| Memory leak | API program not cleaning up | Fix resource management |
| BGP session flapping | Network issues or MD5 mismatch | Check logs, verify auth |

---

## See Also

- **[API Overview](API-Overview)** - API architecture
- **[Writing API Programs](Writing-API-Programs)** - Program development
- **[Error Handling](Error-Handling)** - Error handling strategies
- **[Service High Availability](Service-High-Availability)** - HA patterns
- **[Monitoring](Monitoring)** - Monitoring guide
- **[Debugging](Debugging)** - Debugging techniques

---

