# Prometheus Monitoring

## Table of Contents

- [Overview](#overview)
- [Metrics Export](#metrics-export)
- [ExaBGP Metrics](#exabgp-metrics)
- [Prometheus Configuration](#prometheus-configuration)
- [Exporters](#exporters)
- [Grafana Dashboards](#grafana-dashboards)
- [Alert Rules](#alert-rules)
- [BGP-Specific Metrics](#bgp-specific-metrics)
- [Complete Setup](#complete-setup)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)
- [See Also](#see-also)

## Overview

Monitoring ExaBGP with Prometheus provides visibility into BGP session health, route announcements, and operational metrics. This guide covers metrics export, Prometheus configuration, Grafana dashboards, and alerting.

**Monitoring Strategy:**
- **Session Health**: BGP session state and uptime
- **Route Metrics**: Announced/withdrawn routes, routing table size
- **Performance**: Message processing time, API latency
- **Health Checks**: Application health status via ExaBGP
- **Alerts**: Proactive notification of issues

**Remember**: ExaBGP does NOT manipulate routing tables. It only announces routes via BGP. Monitor the actual route installation on network devices separately.

## Metrics Export

### ExaBGP Native Metrics

ExaBGP doesn't include built-in Prometheus metrics, but you can export metrics via:

1. **Custom API Process**: Python script that exports metrics
2. **External Exporter**: an exporter which receives ExaBGP's messages, as an ExaBGP process (ExaBGP has no network API to read its state from)
3. **Log Parsing**: Parse logs for metrics (not recommended)
4. **Process Metrics**: Generic process metrics (CPU, memory)

### Custom Metrics Process

Create a Python process that exposes metrics:

```python
#!/usr/bin/env python3
# prometheus_exporter.py

"""
ExaBGP process that exports Prometheus metrics
"""

import sys
import json
import time
from prometheus_client import start_http_server, Counter, Gauge, Histogram
from threading import Thread

# Define metrics
bgp_session_state = Gauge(
    'exabgp_bgp_session_state',
    'BGP session state (1=up, 0=down)',
    ['peer', 'local_as', 'peer_as']
)

bgp_messages_received = Counter(
    'exabgp_bgp_messages_received_total',
    'Total BGP messages received',
    ['peer', 'message_type']
)

bgp_messages_sent = Counter(
    'exabgp_bgp_messages_sent_total',
    'Total BGP messages sent',
    ['peer', 'message_type']
)

routes_announced = Gauge(
    'exabgp_routes_announced',
    'Number of routes currently announced',
    ['peer', 'afi', 'safi']
)

routes_received = Gauge(
    'exabgp_routes_received',
    'Number of routes received',
    ['peer', 'afi', 'safi']
)

api_messages_processed = Counter(
    'exabgp_api_messages_processed_total',
    'Total API messages processed',
    ['message_type']
)

health_check_status = Gauge(
    'exabgp_health_check_status',
    'Health check status (1=healthy, 0=unhealthy)',
    ['service']
)

def family_labels(family):
    """'ipv4 unicast' -> ('ipv4', 'unicast')"""
    afi, _, safi = family.partition(' ')
    return afi, safi

def process_exabgp_messages():
    """Read JSON messages from ExaBGP and update metrics"""
    for line in sys.stdin:
        line = line.strip()
        if line in ('done', 'error') or line.startswith('error:'):
            continue  # the answer to a command
        try:
            msg = json.loads(line)
            msg_type = msg.get('type')
            neighbor = msg.get('neighbor', {})
            peer = neighbor.get('address', {}).get('peer')
            direction = neighbor.get('direction')  # 'receive' or 'send'

            if msg_type == 'state':
                # BGP session state change: connected, up or down
                bgp_session_state.labels(
                    peer=peer,
                    local_as=neighbor.get('asn', {}).get('local'),
                    peer_as=neighbor.get('asn', {}).get('peer')
                ).set(1 if neighbor.get('state') == 'up' else 0)

            elif msg_type == 'update':
                # Routes received from the peer, or sent to it
                # (a route announced again is counted again: the gauges are approximate)
                update = neighbor['message']['update']
                gauge = routes_received if direction == 'receive' else routes_announced

                # announce: family -> next hop -> list of routes
                for family, next_hops in update.get('announce', {}).items():
                    afi, safi = family_labels(family)
                    count = sum(1 for routes in next_hops.values() for route in routes if 'eor' not in route)
                    gauge.labels(peer=peer, afi=afi, safi=safi).inc(count)

                # withdraw: family -> list of routes
                for family, routes in update.get('withdraw', {}).items():
                    afi, safi = family_labels(family)
                    gauge.labels(peer=peer, afi=afi, safi=safi).dec(len(routes))

            if msg_type in ('update', 'open', 'keepalive', 'notification') and direction:
                # BGP message counters
                counter = bgp_messages_received if direction == 'receive' else bgp_messages_sent
                counter.labels(peer=peer, message_type=msg_type).inc()

            # Track API message processing
            api_messages_processed.labels(
                message_type=msg_type
            ).inc()

        except json.JSONDecodeError:
            pass
        except Exception as e:
            print(f"Error processing message: {e}", file=sys.stderr)

def main():
    # Start Prometheus HTTP server
    start_http_server(9576)
    print("Prometheus metrics server started on :9576", file=sys.stderr)

    # Process ExaBGP messages in main thread
    process_exabgp_messages()

if __name__ == '__main__':
    main()
```

### ExaBGP Configuration with Metrics

```ini
# exabgp.conf

process metrics-exporter {
    run /opt/scripts/prometheus_exporter.py;
    encoder json;
}

neighbor 192.168.1.1 {
    router-id 10.0.0.1;
    local-address 10.0.0.2;
    local-as 65000;
    peer-as 65001;

    family {
        ipv4 unicast;
        ipv6 unicast;
    }

    api {
        processes [ metrics-exporter ];
        neighbor-changes;
        receive {
            parsed;
            update;
            open;
            keepalive;
            notification;
        }
        send {
            parsed;
            update;
        }
    }

    static {
        route 203.0.113.1/32 next-hop self;
    }
}
```

`neighbor-changes` gives the session state, `receive` the messages received from the peer and `send` the UPDATEs ExaBGP sends, which `routes_announced` counts.

## ExaBGP Metrics

### Core BGP Metrics

```
# Session state (1=up, 0=down)
exabgp_bgp_session_state{peer="192.168.1.1", local_as="65000", peer_as="65001"} 1

# BGP messages
exabgp_bgp_messages_received_total{peer="192.168.1.1", message_type="update"} 1523
exabgp_bgp_messages_received_total{peer="192.168.1.1", message_type="keepalive"} 8492
exabgp_bgp_messages_sent_total{peer="192.168.1.1", message_type="update"} 42
exabgp_bgp_messages_sent_total{peer="192.168.1.1", message_type="keepalive"} 8490

# Routes
exabgp_routes_announced{peer="192.168.1.1", afi="ipv4", safi="unicast"} 5
exabgp_routes_received{peer="192.168.1.1", afi="ipv4", safi="unicast"} 1523
```

### Application Health Metrics

```python
# Add to prometheus_exporter.py
import requests

# Custom health check integration
def check_service_health(service_name, endpoint):
    """Check service health and export metric"""
    try:
        response = requests.get(endpoint, timeout=2)
        if response.status_code == 200:
            health_check_status.labels(service=service_name).set(1)
        else:
            health_check_status.labels(service=service_name).set(0)
    except:
        health_check_status.labels(service=service_name).set(0)

# Schedule health checks
def health_check_loop():
    while True:
        check_service_health('web', 'http://localhost:80/health')
        check_service_health('api', 'http://localhost:8080/health')
        time.sleep(10)

# Start in background thread
Thread(target=health_check_loop, daemon=True).start()
```

### Process Metrics

The Python client library adds `process_*` metrics for the process serving them. In the `exabgp` job, that is the exporter running as an ExaBGP process. ExaBGP's own CPU and memory need an exporter which watches other processes, and `node_exporter` gives the metrics of the host:

```
# CPU usage (of the exporter)
process_cpu_seconds_total{job="exabgp"}

# Memory usage
process_resident_memory_bytes{job="exabgp"}

# Open file descriptors
process_open_fds{job="exabgp"}

# Process uptime
process_start_time_seconds{job="exabgp"}
```

## Prometheus Configuration

### Basic Scrape Config

```yaml
# prometheus.yml

global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  # ExaBGP metrics
  - job_name: 'exabgp'
    static_configs:
      - targets:
          - 'localhost:9576'
        labels:
          instance: 'exabgp-node1'
          environment: 'production'

  # Node exporter for system metrics
  - job_name: 'node'
    static_configs:
      - targets:
          - 'localhost:9100'

  # Additional ExaBGP instances
  - job_name: 'exabgp-cluster'
    static_configs:
      - targets:
          - 'exabgp-node1:9576'
          - 'exabgp-node2:9576'
          - 'exabgp-node3:9576'
        labels:
          cluster: 'primary'
```

### Service Discovery (Kubernetes)

```yaml
scrape_configs:
  - job_name: 'exabgp-k8s'
    kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
            - kube-system

    relabel_configs:
      # Only scrape pods with prometheus.io/scrape=true annotation
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true

      # Use custom port from annotation
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_port]
        action: replace
        target_label: __address__
        regex: (.+)
        replacement: ${1}:9576

      # Add pod name as label
      - source_labels: [__meta_kubernetes_pod_name]
        action: replace
        target_label: pod

      # Add namespace as label
      - source_labels: [__meta_kubernetes_namespace]
        action: replace
        target_label: namespace
```

### Service Discovery (Consul)

```yaml
scrape_configs:
  - job_name: 'exabgp-consul'
    consul_sd_configs:
      - server: 'consul.service.consul:8500'
        services:
          - exabgp

    relabel_configs:
      - source_labels: [__meta_consul_service]
        target_label: service
      - source_labels: [__meta_consul_node]
        target_label: node
```

## Exporters

### Third-Party ExaBGP Exporters

#### 1. Third-party exporters

ExaBGP has no network API: it has no port an exporter could connect to. A third-party exporter has to receive ExaBGP's messages as an ExaBGP process, the way the [custom metrics process](#custom-metrics-process) does; check how the one you choose gets its data before deploying it.

#### 2. Exporter in the ExaBGP Container

The custom metrics process runs inside the ExaBGP container, since ExaBGP starts it, and serves its metrics on the host network:

```yaml
# docker-compose.yml
services:
  exabgp:
    image: ghcr.io/exa-networks/exabgp:latest
    network_mode: host
    volumes:
      - ./exabgp.conf:/etc/exabgp/exabgp.conf:ro
      - ./scripts:/opt/scripts:ro    # prometheus_exporter.py, named in exabgp.conf
    command: /etc/exabgp/exabgp.conf
```

The image has to provide `prometheus_client` to the script, for example by building on it with `pip install prometheus-client`.

### BGP Metrics from Network Devices

For complete visibility, also export BGP metrics from routers:

```yaml
scrape_configs:
  # SNMP exporter for BGP on routers
  - job_name: 'bgp-routers'
    static_configs:
      - targets:
          - router1.example.com
          - router2.example.com
    metrics_path: /snmp
    params:
      module: [bgp4]
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: snmp-exporter:9116
```

## Grafana Dashboards

### ExaBGP Dashboard JSON

```json
{
  "dashboard": {
    "title": "ExaBGP Monitoring",
    "panels": [
      {
        "title": "BGP Session State",
        "type": "stat",
        "targets": [
          {
            "expr": "exabgp_bgp_session_state",
            "legendFormat": "{{peer}}"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "mappings": [
              {"type": "value", "value": "0", "text": "Down", "color": "red"},
              {"type": "value", "value": "1", "text": "Up", "color": "green"}
            ]
          }
        }
      },
      {
        "title": "Routes Announced",
        "type": "graph",
        "targets": [
          {
            "expr": "exabgp_routes_announced",
            "legendFormat": "{{peer}} - {{afi}}/{{safi}}"
          }
        ]
      },
      {
        "title": "BGP Messages Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(exabgp_bgp_messages_received_total[5m])",
            "legendFormat": "RX {{peer}} - {{message_type}}"
          },
          {
            "expr": "rate(exabgp_bgp_messages_sent_total[5m])",
            "legendFormat": "TX {{peer}} - {{message_type}}"
          }
        ]
      },
      {
        "title": "Health Check Status",
        "type": "stat",
        "targets": [
          {
            "expr": "exabgp_health_check_status",
            "legendFormat": "{{service}}"
          }
        ]
      },
      {
        "title": "Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "process_resident_memory_bytes{job='exabgp'}",
            "legendFormat": "{{instance}}"
          }
        ]
      }
    ]
  }
}
```

### Dashboard Panels

**1. BGP Session Overview**

```promql
# Session state
exabgp_bgp_session_state

# Uptime of the exporter, started with ExaBGP
time() - process_start_time_seconds{job="exabgp"}

# Active sessions count
count(exabgp_bgp_session_state == 1)
```

**2. Route Statistics**

```promql
# Total routes announced
sum(exabgp_routes_announced)

# Routes by peer
sum by (peer) (exabgp_routes_announced)

# Route changes
changes(exabgp_routes_announced[5m])
```

**3. BGP Protocol Health**

```promql
# Keepalive messages (should be steady)
rate(exabgp_bgp_messages_received_total{message_type="keepalive"}[5m])

# Update messages
rate(exabgp_bgp_messages_received_total{message_type="update"}[5m])

# Notifications (errors)
rate(exabgp_bgp_messages_received_total{message_type="notification"}[1h])
```

**4. Application Health**

```promql
# Service health status
exabgp_health_check_status

# Unhealthy services count
count(exabgp_health_check_status == 0)
```

**5. Performance Metrics**

```promql
# CPU usage
rate(process_cpu_seconds_total{job="exabgp"}[5m])

# Memory usage
process_resident_memory_bytes{job="exabgp"}

# API message processing rate
rate(exabgp_api_messages_processed_total[5m])
```

### Import Dashboard

Save dashboard JSON and import:

```bash
# Via API
curl -X POST http://admin:admin@localhost:3000/api/dashboards/db \
    -H "Content-Type: application/json" \
    -d @exabgp-dashboard.json

# Via Grafana UI
# Settings → Data Sources → Add Prometheus → Import Dashboard
```

## Alert Rules

### Prometheus Alert Rules

```yaml
# /etc/prometheus/rules/exabgp.yml

groups:
  - name: exabgp_alerts
    interval: 30s
    rules:
      # BGP session down
      - alert: BGPSessionDown
        expr: exabgp_bgp_session_state == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "BGP session down on {{ $labels.instance }}"
          description: "BGP session to {{ $labels.peer }} is down for more than 2 minutes"

      # No routes announced
      - alert: NoRoutesAnnounced
        expr: sum(exabgp_routes_announced) == 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "No routes announced by ExaBGP on {{ $labels.instance }}"
          description: "ExaBGP is not announcing any routes"

      # Route flapping
      - alert: RouteFlapping
        expr: changes(exabgp_routes_announced[5m]) > 10
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Route flapping detected on {{ $labels.instance }}"
          description: "High rate of route changes: {{ $value }} changes in 5 minutes"

      # BGP notification messages (errors)
      - alert: BGPNotifications
        expr: rate(exabgp_bgp_messages_received_total{message_type="notification"}[10m]) > 0
        labels:
          severity: warning
        annotations:
          summary: "BGP notification messages received on {{ $labels.instance }}"
          description: "Receiving BGP error notifications from {{ $labels.peer }}"

      # Service unhealthy
      - alert: ServiceUnhealthy
        expr: exabgp_health_check_status == 0
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "Service {{ $labels.service }} unhealthy on {{ $labels.instance }}"
          description: "Health check failing for {{ $labels.service }}"

      # ExaBGP process down
      - alert: ExaBGPDown
        expr: up{job="exabgp"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "ExaBGP process down on {{ $labels.instance }}"
          description: "ExaBGP is not responding to scrape requests"

      # High memory usage (of the exporter, see Process Metrics)
      - alert: ExaBGPHighMemory
        expr: process_resident_memory_bytes{job="exabgp"} > 1e9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "ExaBGP high memory usage on {{ $labels.instance }}"
          description: "Memory usage: {{ $value | humanize }}B"

      # No keepalive messages
      - alert: NoKeepalives
        expr: rate(exabgp_bgp_messages_received_total{message_type="keepalive"}[5m]) == 0
        for: 3m
        labels:
          severity: critical
        annotations:
          summary: "No BGP keepalives from {{ $labels.peer }}"
          description: "BGP session may be frozen"
```

Load rules:

```yaml
# prometheus.yml
rule_files:
  - '/etc/prometheus/rules/*.yml'
```

### Alertmanager Configuration

```yaml
# alertmanager.yml

global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'instance']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'default'

  routes:
    # Critical alerts go to PagerDuty
    - match:
        severity: critical
      receiver: pagerduty

    # Warnings go to Slack
    - match:
        severity: warning
      receiver: slack

receivers:
  - name: 'default'
    email_configs:
      - to: 'ops@example.com'

  - name: 'pagerduty'
    pagerduty_configs:
      - service_key: '<pagerduty-key>'

  - name: 'slack'
    slack_configs:
      - api_url: '<slack-webhook-url>'
        channel: '#alerts'
        title: 'ExaBGP Alert'
        text: '{{ .CommonAnnotations.description }}'
```

## BGP-Specific Metrics

### Advanced BGP Metrics

```python
# Add to prometheus_exporter.py

# Prefix-specific metrics
prefix_announced = Gauge(
    'exabgp_prefix_announced',
    'Whether specific prefix is announced',
    ['peer', 'prefix']
)

# FlowSpec rules
flowspec_rules_active = Gauge(
    'exabgp_flowspec_rules_active',
    'Number of active FlowSpec rules',
    ['peer']
)

# Session establishment time
bgp_session_established_timestamp = Gauge(
    'exabgp_bgp_session_established_timestamp',
    'Timestamp when BGP session was established',
    ['peer']
)

# Route attributes
route_med = Gauge(
    'exabgp_route_med',
    'MED attribute of announced routes',
    ['peer', 'prefix']
)

# Community tracking
routes_with_community = Gauge(
    'exabgp_routes_with_community',
    'Routes with specific community',
    ['peer', 'community']
)
```

### PromQL Queries for BGP

```promql
# Session duration
time() - exabgp_bgp_session_established_timestamp

# Route churn (changes of the announced routes)
changes(exabgp_routes_announced[5m])

# Average routes per peer
avg(exabgp_routes_announced) by (peer)

# Session flaps (state changes)
changes(exabgp_bgp_session_state[1h])

# Percentage of healthy services
(sum(exabgp_health_check_status) / count(exabgp_health_check_status)) * 100
```

## Complete Setup

### Docker Compose with Monitoring Stack

```yaml
version: '3.8'

services:
  # ExaBGP
  exabgp:
    image: ghcr.io/exa-networks/exabgp:5.0.13
    network_mode: host
    volumes:
      - ./config/exabgp.conf:/etc/exabgp/exabgp.conf:ro
      - ./scripts:/opt/scripts:ro
    restart: unless-stopped

  # Node exporter
  node-exporter:
    image: prom/node-exporter:latest
    network_mode: host
    pid: host
    restart: unless-stopped

  # Prometheus
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./monitoring/rules:/etc/prometheus/rules:ro
      - prometheus-data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
    restart: unless-stopped

  # Alertmanager
  alertmanager:
    image: prom/alertmanager:latest
    ports:
      - "9093:9093"
    volumes:
      - ./monitoring/alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro
    command:
      - '--config.file=/etc/alertmanager/alertmanager.yml'
    restart: unless-stopped

  # Grafana
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana-data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards:ro
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources:ro
    restart: unless-stopped
    depends_on:
      - prometheus

volumes:
  prometheus-data:
  grafana-data:
```

## Troubleshooting

### Metrics Not Appearing

```bash
# Check if exporter is running
curl http://localhost:9576/metrics

# Verify ExaBGP process is sending JSON
docker exec exabgp ps aux | grep prometheus_exporter

# Check Prometheus targets
curl http://localhost:9090/api/v1/targets | jq
```

### Wrong Metric Values

```python
# Enable debug logging in exporter
import logging
logging.basicConfig(level=logging.DEBUG)

# Log all received messages
print(f"DEBUG: Received message: {msg}", file=sys.stderr)
```

### Prometheus Not Scraping

```bash
# Check Prometheus logs
docker logs prometheus

# Verify network connectivity
docker exec prometheus wget -O- http://exabgp:9576/metrics

# Check firewall
iptables -L -n | grep 9576
```

### Grafana Dashboard Issues

```bash
# Test Prometheus data source
curl http://localhost:3000/api/datasources/proxy/1/api/v1/query?query=up

# Check Grafana logs
docker logs grafana
```

## Best Practices

### 1. Scrape Interval

Match scrape interval to BGP timers:

```yaml
# If BGP keepalive is 30s, use 15s scrape
scrape_interval: 15s
```

### 2. Metric Retention

Balance storage vs. history:

```yaml
# Keep 30 days of data
--storage.tsdb.retention.time=30d
```

### 3. High Availability

Run Prometheus in HA mode:

```yaml
# Two Prometheus instances scraping same targets
# Use Thanos or Cortex for long-term storage
```

### 4. Alert Fatigue

Tune alert thresholds:

```yaml
# Require 2 minutes of downtime before alerting
for: 2m
```

### 5. Cardinality

Avoid high-cardinality labels:

```python
# Bad: label per prefix (thousands of prefixes)
prefix_metric.labels(prefix="1.2.3.4/32")

# Good: aggregate by peer
routes_by_peer.labels(peer="192.168.1.1")
```

### 6. Security

Protect metrics endpoint:

```python
# Basic auth on exporter
from werkzeug.security import check_password_hash
```

### 7. Documentation

Document custom metrics:

```python
routes_announced = Gauge(
    'exabgp_routes_announced',
    'Number of routes currently announced via BGP',  # Clear description
    ['peer', 'afi', 'safi']
)
```

## See Also

- [Monitoring Operations](Monitoring) - General monitoring guide
- [Debugging](Debugging) - Troubleshooting ExaBGP
- [Docker Integration](Docker) - Docker deployment
- [Kubernetes Integration](Kubernetes) - Kubernetes monitoring
- [High Availability](Service-High-Availability) - HA patterns

## References

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Prometheus Client Python](https://github.com/prometheus/client_python)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)

---

