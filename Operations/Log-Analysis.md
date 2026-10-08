# ExaBGP Log Analysis

**Analyzing, troubleshooting, and monitoring ExaBGP logs**

> 📝 **Logs tell the story** - master log analysis for effective troubleshooting

---

## Table of Contents

- [Overview](#overview)
- [Log Levels](#log-levels)
- [Log Configuration](#log-configuration)
- [Log Format](#log-format)
- [Parsing ExaBGP Logs](#parsing-exabgp-logs)
- [Common Log Patterns](#common-log-patterns)
- [Debugging Workflows](#debugging-workflows)
- [Log Aggregation](#log-aggregation)
- [Alerting on Log Events](#alerting-on-log-events)
- [Performance Analysis](#performance-analysis)
- [Best Practices](#best-practices)

---

## Overview

### What ExaBGP Logs

**ExaBGP logs these events (ExaBGP 6.0 log keys, at INFO unless noted):**

```
Event Type              Example
-----------------------------------------
BGP session up          peer.connected peer=peer-3 connection=outgoing-1 192.0.2.1-192.0.2.2
BGP session closed      connection.closed peer=192.0.2.1
Configuration loaded    config.reload version=6.0.0
Process events          process.respawn.exceeded process=healthcheck limit=5
NOTIFICATION sent       notification.sent code=2 subcode=2 ... (DEBUG)
Debug information       BGP messages and packets (DEBUG, with log.packets etc.)
```

ExaBGP 5.x writes sentences instead of keys, for example `connected to peer-1 with outgoing-2 192.0.2.1-192.0.2.2` and `connection to 192.0.2.1 closed`. The commands a program sends and the routes it announces are only logged at DEBUG level, with `exabgp.log.processes=true`.

---

### Log Locations

**Default log destinations:**

```bash
# stdout (default): the log is written on ExaBGP's standard error
exabgp /etc/exabgp/exabgp.conf

# Redirect to file
exabgp /etc/exabgp/exabgp.conf > /var/log/exabgp.log 2>&1

# Systemd journal
journalctl -u exabgp -f

# Written by ExaBGP to a file or to syslog
export exabgp_log_destination=/var/log/exabgp/exabgp.log   # or syslog, stderr, host:<address>
```

---

## Log Levels

### Available Log Levels

**ExaBGP log levels (from most to least verbose):**

```
Level       Purpose
-----------------------------------------
DEBUG       Detailed debugging (BGP messages, commands from programs, internal state)
INFO        Normal operations (session up and closed, configuration loaded)
WARNING     Potential issues
ERROR       Errors
CRITICAL    Critical failures (a program restarted too often, a peer not found)
```

The level filters what is logged, but it is not written in the log line, so a log cannot be searched by level afterwards. On a terminal, the colour of the line shows it.

---

### Configure Log Level

**Environment variables:**

```bash
# Set log level
export exabgp_log_level=INFO        # Default
export exabgp_log_level=DEBUG       # Verbose
export exabgp_log_level=WARNING     # Quiet

exabgp /etc/exabgp/exabgp.conf
```

**Enable specific subsystems:**

```bash
# Log BGP packets
export exabgp_log_packets=true

# Log route changes on configuration reload
export exabgp_log_message=true

# Log configuration parsing
export exabgp_log_configuration=true

# Log process communication
export exabgp_log_processes=true

# Log network events (TCP connections)
export exabgp_log_network=true

# Log received routes
export exabgp_log_routes=true

# Log keepalive timers
export exabgp_log_timers=true

# Enable ALL logging
export exabgp_log_all=true

exabgp /etc/exabgp/exabgp.conf
```

---

## Log Configuration

### Systemd Logging

**Systemd service with logging:**

```ini
# /etc/systemd/system/exabgp.service
[Service]
ExecStart=/usr/local/bin/exabgp /etc/exabgp/exabgp.conf

# Log to file
StandardOutput=append:/var/log/exabgp/exabgp.log
StandardError=append:/var/log/exabgp/exabgp.log

# Name used if the output goes to the journal instead
SyslogIdentifier=exabgp
```

**View logs:**

```bash
# Tail log file
tail -f /var/log/exabgp/exabgp.log

# View systemd journal (when StandardOutput is not redirected to a file)
journalctl -u exabgp -f

# View last 100 lines
journalctl -u exabgp -n 100
```

---

### Syslog Configuration

**Send logs to syslog:**

```bash
# ExaBGP wrapper script
#!/bin/bash
# /usr/local/bin/exabgp-wrapper.sh

exabgp /etc/exabgp/exabgp.conf 2>&1 | logger -t exabgp -p daemon.info
```

ExaBGP can also send its log to the local syslog itself, with `exabgp_log_destination=syslog`, or to a remote one with `exabgp_log_destination=host:<address>`.

**View syslog:**

```bash
# Tail syslog
tail -f /var/log/syslog | grep exabgp

# Search syslog
grep exabgp /var/log/syslog
```

---

### Log Rotation

When `exabgp_log_destination` names a file, ExaBGP rotates it itself, at 1 MiB, keeping three old files. When the log is written by systemd (`StandardOutput=append:`) or by a shell redirection, logrotate has to copy and truncate the file, because the file stays open and a renamed file would keep receiving the log:

```bash
# /etc/logrotate.d/exabgp
/var/log/exabgp/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

**Test rotation:**

```bash
logrotate -f /etc/logrotate.d/exabgp
```

---

## Log Format

### Log Line Anatomy

**ExaBGP writes two formats.** The short one, the default on stdout, stderr and syslog:

```
SOURCE          MESSAGE
```

The long one, with `exabgp_log_short=false`, and always when ExaBGP writes to a file:

```
HH:MM:SS PID    SOURCE          MESSAGE
```

**Examples (ExaBGP 6.0, long format):**

```
10:22:43 3184542 configuration   config.reload version=6.0.0
10:22:43 3184542 reactor         config.loaded
10:22:43 3184542 reactor         peer.connected peer=peer-3 connection=outgoing-1 192.0.2.2-192.0.2.1
10:22:51 3184542 outgoing-1      connection.closing name=outgoing-1 192.0.2.2-192.0.2.1
10:22:51 3184542 outgoing-1      connection.closed peer=192.0.2.1
```

**Components:**

- **Time**: when the event occurred, without the date
- **PID**: process ID of ExaBGP
- **Source**: which part of ExaBGP logged it (`reactor`, `configuration`, `processes`, `network`, or the connection, such as `outgoing-1`), padded to 15 characters
- **Message**: in 6.0, a dotted key followed by `name=value` pairs

There is no level and no date in the line. A file written through systemd or a redirection can be read with `journalctl`, which adds both, or ExaBGP can log to syslog, which time stamps each line.

---

### Debug Log Format

**Debug logs are verbose:**

```
10:24:05 3202253 incoming-1      notification.sent code=2 subcode=2 OPEN Message Error / Bad Peer AS: ASN in OPEN (65001) did not match ASN expected (65009)
10:24:05 3202253 incoming-1      protocol.close reason=peer reset, message [notification sent (2,2)] error[OPEN Message Error / Bad Peer AS: ASN in OPEN (65001) did not match ASN expected (65009)]
```

---

## Parsing ExaBGP Logs

### Using Grep

**Search for specific events (ExaBGP 6.0 keys):**

```bash
# BGP sessions coming up and closing
grep -E "peer.connected|connection.closed" /var/log/exabgp/exabgp.log

# NOTIFICATION sent or received (DEBUG level)
grep -E "notification.sent|notification received" /var/log/exabgp/exabgp.log

# Programs restarted too often
grep "process.respawn.exceeded" /var/log/exabgp/exabgp.log

# Specific neighbor
grep "192.168.1.1" /var/log/exabgp/exabgp.log
```

---

### Using Awk

**Extract specific fields (long format):**

```bash
# Count lines per source
awk '{print $3}' /var/log/exabgp/exabgp.log | sort | uniq -c

# Count the 6.0 log keys
awk '{print $4}' /var/log/exabgp/exabgp.log | sort | uniq -c | sort -rn

# Count events per minute
awk '{print substr($1,1,5)}' /var/log/exabgp/exabgp.log | sort | uniq -c
```

---

### Parsing with Python

**Advanced log parsing (long format):**

```python
#!/usr/bin/env python3
"""
Parse and analyze ExaBGP logs (long format)
"""
import re
from collections import defaultdict

# HH:MM:SS PID SOURCE MESSAGE
LOG_PATTERN = re.compile(
    r'(?P<time>\d{2}:\d{2}:\d{2})\s+'
    r'(?P<pid>\d+)\s+'
    r'(?P<source>\S+)\s+'
    r'(?P<message>.*)'
)

def parse_log_line(line):
    """Parse a log line"""
    match = LOG_PATTERN.match(line)
    if match:
        return match.groupdict()
    return None

def analyze_logs(log_file):
    """Analyze log file"""
    stats = {
        'total_lines': 0,
        'by_source': defaultdict(int),
        'by_key': defaultdict(int),
        'sessions_up': 0,
        'sessions_closed': 0,
        'notifications': [],
    }

    with open(log_file, 'r') as f:
        for line in f:
            stats['total_lines'] += 1

            parsed = parse_log_line(line.strip())
            if not parsed:
                continue

            stats['by_source'][parsed['source']] += 1
            key = parsed['message'].split(' ', 1)[0]
            stats['by_key'][key] += 1

            # Track specific events (ExaBGP 6.0 keys)
            if key == 'peer.connected':
                stats['sessions_up'] += 1
            elif key == 'connection.closed':
                stats['sessions_closed'] += 1
            elif key == 'notification.sent':
                stats['notifications'].append(parsed)

    return stats

# Usage
if __name__ == '__main__':
    stats = analyze_logs('/var/log/exabgp/exabgp.log')

    print(f"Total lines: {stats['total_lines']}")
    print("\nBy source:")
    for source, count in stats['by_source'].items():
        print(f"  {source}: {count}")

    print(f"\nBGP sessions up: {stats['sessions_up']}")
    print(f"BGP sessions closed: {stats['sessions_closed']}")

    if stats['notifications']:
        print(f"\nNOTIFICATIONs sent ({len(stats['notifications'])}):")
        for event in stats['notifications'][:10]:  # Show first 10
            print(f"  {event['time']} {event['message']}")
```

---

## Common Log Patterns

The patterns below are those of ExaBGP 6.0, in the long format.

### BGP Session Established

**Log pattern:**

```
10:22:43 3184542 reactor         peer.connected peer=peer-3 connection=outgoing-1 192.0.2.2-192.0.2.1
```

ExaBGP 5.x: `connected to peer-1 with outgoing-2 192.0.2.2-192.0.2.1`.

**Search:**

```bash
grep "peer.connected" /var/log/exabgp/exabgp.log
```

---

### BGP Session Closed

**Log pattern:**

```
10:22:51 3184542 outgoing-1      connection.closing name=outgoing-1 192.0.2.2-192.0.2.1
10:22:51 3184542 outgoing-1      connection.closed peer=192.0.2.1
```

ExaBGP 5.x: `connection to 192.0.2.1 closed`. At DEBUG level, a `protocol.close` line gives the reason.

**Search:**

```bash
grep "connection.closed" /var/log/exabgp/exabgp.log
grep "protocol.close" /var/log/exabgp/exabgp.log    # DEBUG level
```

---

### Route Announcement and Withdrawal

ExaBGP does not log the routes it announces at INFO level. With `exabgp_log_level=DEBUG` and `exabgp_log_processes=true`, every command a program sends, and the answer it receives, is logged. `exabgp_log_routes=true` logs the routes received from the neighbours.

---

### API Process Events

**Log pattern (a program which keeps exiting):**

```
processes       process.respawn.exceeded process=healthcheck limit=5
```

ExaBGP 5.x: `Too many death for healthcheck (5) terminating program`. What the program itself writes on its standard error appears in ExaBGP's output unchanged, without a time or a source.

**Search:**

```bash
grep "process.respawn.exceeded" /var/log/exabgp/exabgp.log
```

---

### Configuration Reload

**Log pattern:**

```
configuration   config.reload version=6.0.0
reactor         config.loaded
```

**Search:**

```bash
grep -E "config.reload|config.loaded" /var/log/exabgp/exabgp.log
```

---

### BGP NOTIFICATION (Error)

**Log pattern (DEBUG level):**

```
incoming-1      notification.sent code=2 subcode=2 OPEN Message Error / Bad Peer AS: ASN in OPEN (65001) did not match ASN expected (65009)
outgoing-1      protocol.close reason=peer reset, message [notification received (2,2)] error[OPEN Message Error / Bad Peer AS / ASN in OPEN (65001) did not match ASN expected (65009)]
```

**Search:**

```bash
grep -E "notification.sent|notification received" /var/log/exabgp/exabgp.log
```

**Common notification codes:**

```
Code    Subcode     Meaning
-----------------------------------------
1       -           Message Header Error
1       3           Bad Message Type (unrecognised BGP message type)
2       -           OPEN Message Error
2       2           Bad Peer AS
2       4           Unsupported Optional Parameter (unrecognised OPEN parameter)
3       -           UPDATE Message Error
3       9           Optional Attribute Error (a malformed MP attribute)
4       -           Hold Timer Expired
5       -           Finite State Machine Error
6       -           Cease (graceful shutdown)
```

**Subcodes ExaBGP sends changed in 6.0.0.** Four of them were wrong and are corrected, so a
dashboard or alert keyed on the pair will see different numbers for the same event:

| Event | Before | Now |
|-------|--------|-----|
| Unrecognised BGP message type | 1/0 Unspecific | 1/3 Bad Message Type |
| Unrecognised OPEN Optional Parameter | 2/0 Unspecific | 2/4 Unsupported Optional Parameter |
| Bad Message Length | 1/2 with an English sentence in the Data field | 1/2 with the offending length |
| Malformed MP_REACH or MP_UNREACH attribute | 3/0 Unspecific | 3/9 Optional Attribute Error |

2/0 now means an OPEN which was malformed in a way no other subcode names: a parameter which
was recognised and malformed, or octets after the Optional Parameters, which RFC 4271 section
4.1 does not allow and which used to be ignored. The pair 2/0 against 2/4 tells a malformed
parameter from an unrecognised one.

A received UPDATE whose malformed attribute is treated as withdraw, discarded or ignored ends
no session, so the log is the only record of it. Each one is logged once, as an error, with
the reason, its NLRI and the UPDATE in hex (RFC 7606 section 6):

```bash
grep 'update.malformed' /var/log/exabgp.log
```

---

## Debugging Workflows

### Workflow 1: BGP Session Won't Establish

**Step 1: Check for sessions coming up and closing:**

```bash
grep -E "peer.connected|connection.closed" /var/log/exabgp/exabgp.log | tail -10
```

**Step 2: Enable debug logging, which shows the connection attempts and the reason each session closed:**

```bash
export exabgp_log_level=DEBUG
export exabgp_log_network=true
exabgp /etc/exabgp/exabgp.conf 2>&1 | tee debug.log
```

**Step 3: Look for connection failures and NOTIFICATION messages:**

```bash
grep -E "connection.failed|protocol.close|notification.sent" debug.log | tail -10
```

---

### Workflow 2: Routes Not Being Announced

**Step 1: Check whether a program is restarted too often:**

```bash
grep "process.respawn.exceeded" /var/log/exabgp/exabgp.log | tail -5
```

**Step 2: Log the commands the programs send, and ExaBGP's answers:**

```bash
export exabgp_log_level=DEBUG
export exabgp_log_processes=true
exabgp /etc/exabgp/exabgp.conf 2>&1 | tee debug.log
```

**Step 3: Look for the commands ExaBGP refused:**

```bash
grep -E "api.command.unknown|error" debug.log | tail -20
```

---

### Workflow 3: High Memory/CPU Usage

**Step 1: Check for sessions flapping:**

```bash
# Sessions closed per minute (long format)
grep "connection.closed" /var/log/exabgp/exabgp.log | \
    awk '{print substr($1,1,5)}' | \
    uniq -c | \
    sort -rn | \
    head -20
```

**Step 2: Check for API process restarts:**

```bash
grep "process.respawn.exceeded" /var/log/exabgp/exabgp.log
```

---

## Log Aggregation

### ELK Stack (Elasticsearch, Logstash, Kibana)

**Filebeat configuration:**

```yaml
# /etc/filebeat/filebeat.yml
filebeat.inputs:
- type: log
  enabled: true
  paths:
    - /var/log/exabgp/*.log
  fields:
    service: exabgp
    environment: production
  fields_under_root: true

  # Multiline support for stack traces: a log line starts with HH:MM:SS
  multiline.pattern: '^[0-9]{2}:[0-9]{2}:[0-9]{2} '
  multiline.negate: true
  multiline.match: after

processors:
  - add_host_metadata: ~
  - add_cloud_metadata: ~

output.elasticsearch:
  hosts: ["localhost:9200"]
  index: "exabgp-%{+yyyy.MM.dd}"

setup.kibana:
  host: "localhost:5601"
```

**Logstash grok pattern (long format):**

```
# /etc/logstash/conf.d/exabgp.conf
input {
  beats {
    port => 5044
  }
}

filter {
  if [service] == "exabgp" {
    grok {
      match => {
        "message" => "%{TIME:time} %{NUMBER:pid}\s+%{NOTSPACE:source}\s+%{GREEDYDATA:msg}"
      }
    }
  }
}

output {
  elasticsearch {
    hosts => ["localhost:9200"]
    index => "exabgp-%{+YYYY.MM.dd}"
  }
}
```

The line carries no date, so the event keeps the time Filebeat read it at.

**Start services:**

```bash
systemctl start elasticsearch
systemctl start logstash
systemctl start kibana
systemctl start filebeat
```

---

### Splunk Integration

**Splunk forwarder configuration:**

```ini
# /opt/splunkforwarder/etc/system/local/inputs.conf
[monitor:///var/log/exabgp/*.log]
disabled = false
index = exabgp
sourcetype = exabgp

# Field extraction (long format)
[exabgp]
EXTRACT-fields = ^(?<time>\d{2}:\d{2}:\d{2}) (?<pid>\d+)\s+(?<source>\S+)\s+(?<message>.+)
```

**Splunk searches:**

```spl
# All ExaBGP logs
index=exabgp

# BGP session changes (ExaBGP 6.0)
index=exabgp "peer.connected" OR "connection.closed"

# Sessions closed per minute
index=exabgp "connection.closed"
| timechart span=1m count

# Most frequent messages
index=exabgp
| stats count by source
| sort -count
```

---

### Graylog Integration

**Graylog syslog input + rsyslog:**

```bash
# /etc/rsyslog.d/exabgp.conf

# Forward ExaBGP logs to Graylog
if $programname == 'exabgp' then {
    action(type="omfwd"
           target="graylog.example.com"
           port="514"
           protocol="tcp")
}
```

---

## Alerting on Log Events

### Simple Email Alerts

**Alert on sessions closing and programs restarted too often (ExaBGP 6.0):**

```bash
#!/bin/bash
# /usr/local/bin/exabgp-alert.sh
# Alert on events in ExaBGP logs

LOG_FILE="/var/log/exabgp/exabgp.log"
ALERT_EMAIL="ops@example.com"

# Tail log and alert on events
tail -F "$LOG_FILE" | while read line; do
    if echo "$line" | grep -qE "connection.closed|process.respawn.exceeded"; then
        # Send email
        echo "$line" | mail -s "ExaBGP Alert" "$ALERT_EMAIL"
    fi
done
```

**Run as systemd service:**

```ini
# /etc/systemd/system/exabgp-alert.service
[Unit]
Description=ExaBGP Error Alerts
After=exabgp.service

[Service]
ExecStart=/usr/local/bin/exabgp-alert.sh
Restart=always

[Install]
WantedBy=multi-user.target
```

---

### Slack Alerts

**Alert on critical events:**

```python
#!/usr/bin/env python3
"""
Send Slack alerts for ExaBGP events (ExaBGP 6.0 log keys)
"""
import sys
import requests

SLACK_WEBHOOK = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"

def send_slack_alert(message, level='WARNING'):
    """Send alert to Slack"""
    colors = {
        'INFO': '#36a64f',
        'WARNING': '#ff9900',
        'CRITICAL': '#990000',
    }

    payload = {
        "attachments": [{
            "color": colors.get(level, '#808080'),
            "title": f"ExaBGP Alert: {level}",
            "text": message,
            "footer": "ExaBGP Monitoring",
        }]
    }

    requests.post(SLACK_WEBHOOK, json=payload)

# Tail log and send alerts
for line in sys.stdin:
    if 'process.respawn.exceeded' in line:
        send_slack_alert(line.strip(), 'CRITICAL')
    elif 'connection.closed' in line:
        send_slack_alert(line.strip(), 'WARNING')

# Usage: tail -F /var/log/exabgp/exabgp.log | python3 slack-alert.py
```

---

### PagerDuty Integration

**Alert on critical failures:**

```python
#!/usr/bin/env python3
"""
PagerDuty alerts for ExaBGP (ExaBGP 6.0 log keys)
"""
import sys
import requests

PAGERDUTY_KEY = "YOUR_ROUTING_KEY"

def trigger_pagerduty(description, severity='error'):
    """Trigger PagerDuty incident"""
    url = "https://events.pagerduty.com/v2/enqueue"

    payload = {
        "routing_key": PAGERDUTY_KEY,
        "event_action": "trigger",
        "payload": {
            "summary": description,
            "severity": severity,
            "source": "exabgp",
        }
    }

    requests.post(url, json=payload)

# Monitor for critical events
for line in sys.stdin:
    if 'process.respawn.exceeded' in line:
        trigger_pagerduty(line.strip(), severity='critical')
    elif 'connection.closed' in line:
        trigger_pagerduty(line.strip(), severity='error')

# Usage: tail -F /var/log/exabgp/exabgp.log | python3 pagerduty-alert.py
```

---

## Performance Analysis

### Analyze Session Churn

**Count sessions closed per minute (long format):**

```bash
#!/bin/bash
# Analyze session churn

echo "Sessions closed per minute:"
grep "connection.closed" /var/log/exabgp/exabgp.log | \
    awk '{print substr($1,1,5)}' | \
    uniq -c | \
    sort -rn | \
    head -20
```

The rate of route updates is not in the log at INFO level. The [Monitoring](Monitoring) page shows how to count the updates a program receives.

---

### Analyze BGP Session Stability

**Track session up/down events (ExaBGP 6.0, long format):**

```bash
#!/bin/bash
# Track BGP session stability

echo "BGP session state changes:"
grep -E "peer.connected|connection.closed" /var/log/exabgp/exabgp.log | \
    awk '{print $1, $4, $5, $NF}' | \
    tail -50
```

**Calculate uptime:**

```python
#!/usr/bin/env python3
"""
Calculate how long each BGP session stayed up (ExaBGP 6.0, long format)
The log has no date, so the file is expected to cover less than a day.
"""
from datetime import datetime
import re

sessions = {}

with open('/var/log/exabgp/exabgp.log', 'r') as f:
    for line in f:
        match = re.match(r'(\d{2}:\d{2}:\d{2}) \d+\s+\S+\s+(\S+)(.*)', line)
        if not match:
            continue
        timestamp = datetime.strptime(match.group(1), '%H:%M:%S')
        key, rest = match.group(2), match.group(3)

        if key == 'peer.connected':
            # peer.connected peer=peer-3 connection=outgoing-1 192.0.2.2-192.0.2.1
            fields = rest.split()
            connection = fields[1].split('=', 1)[1] + ' ' + fields[2]
            sessions[connection] = {'up': timestamp, 'down': None}
        elif key == 'connection.closing':
            # connection.closing name=outgoing-1 192.0.2.2-192.0.2.1
            connection = rest.strip().split('=', 1)[1]
            if connection in sessions and sessions[connection]['down'] is None:
                sessions[connection]['down'] = timestamp

# Calculate uptime, per connection (name and addresses)
for connection, events in sessions.items():
    if events['up'] and events['down']:
        uptime = events['down'] - events['up']
        print(f"{connection}: {uptime}")
    elif events['up']:
        print(f"{connection}: up since {events['up'].strftime('%H:%M:%S')}")
```

---

## Best Practices

### Logging Best Practices

**1. Use appropriate log levels:**

```bash
# Production: INFO or WARNING
export exabgp_log_level=INFO

# Troubleshooting: DEBUG
export exabgp_log_level=DEBUG

# Quiet: WARNING
export exabgp_log_level=WARNING
```

**2. Rotate logs regularly:**

```bash
# Keep 14 days of logs
rotate 14

# Compress old logs
compress
```

**3. Centralize logs:**

- Send to syslog/ELK/Splunk
- Enable correlation across systems
- Implement retention policies

**4. Monitor log growth:**

```bash
# Check log size
du -sh /var/log/exabgp/

# Alert if growing too fast
watch -n 300 'du -sh /var/log/exabgp/'
```

**5. Secure log files:**

```bash
chmod 640 /var/log/exabgp/*.log
chown exabgp:exabgp /var/log/exabgp/*.log
```

---

### What to Log

**Logged at INFO (the default):**
- BGP session state changes
- API process restarts
- Errors and warnings
- Configuration reloads

**Optionally log (debug only):**
- BGP packets (wire format)
- Commands from programs, and the routes they announce or withdraw
- Timer events
- Process communication

---

### Log Analysis Checklist

**Regular analysis tasks:**

- [ ] Check for errors daily
- [ ] Monitor BGP session stability
- [ ] Track route update rates
- [ ] Review API process health
- [ ] Verify log rotation working
- [ ] Test alerting mechanisms
- [ ] Archive old logs
- [ ] Update log parsing scripts

---

## Next Steps

### Learn More

- **[Debugging](Debugging)** - Troubleshooting guide
- **[Monitoring](Monitoring)** - Production monitoring
- **[Performance Tuning](Performance-Tuning)** - Optimize ExaBGP

### Tools

- **[Kibana](https://www.elastic.co/kibana)** - Log visualization
- **[Grafana Loki](https://grafana.com/oss/loki/)** - Log aggregation
- **[Splunk](https://www.splunk.com/)** - Enterprise log management

---

**Need help with logs?** Join our [Slack community](https://exabgp.slack.com/) →

---

