# Kubernetes Integration

## Table of Contents

- [Overview](#overview)
- [Architecture Patterns](#architecture-patterns)
- [DaemonSet Deployment](#daemonset-deployment)
- [StatefulSet Deployment](#statefulset-deployment)
- [Configuration Management](#configuration-management)
- [Service Mesh Integration](#service-mesh-integration)
- [MetalLB Comparison](#metallb-comparison)
- [Pod Networking with BGP](#pod-networking-with-bgp)
- [Complete Examples](#complete-examples)
- [Operators and Controllers](#operators-and-controllers)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## Overview

ExaBGP integrates seamlessly with Kubernetes to provide BGP-based networking, load balancing, and service advertisement. ExaBGP runs as pods (typically DaemonSets) and announces Kubernetes services to external BGP peers.

**Key Use Cases:**
- **Load Balancer IP Advertisement**: Announce LoadBalancer service IPs via BGP
- **Pod Network Routing**: BGP-based pod networking (alternative to overlay networks)
- **Service Discovery**: BGP-based service advertisement to external networks
- **Multi-Cluster Networking**: BGP for cluster-to-cluster communication
- **Bare Metal Load Balancing**: Alternative to cloud provider load balancers

**Important**: ExaBGP does NOT manipulate the node's routing table. It only announces routes via BGP. Route installation is handled by the network fabric or external routers.

## Architecture Patterns

### Pattern 1: Service IP Advertisement (Most Common)

```
┌─────────────────────────────────────────┐
│          Kubernetes Cluster             │
│                                         │
│  ┌──────────┐  ┌──────────┐           │
│  │   Pod    │  │   Pod    │           │
│  │ (app)    │  │ (app)    │           │
│  └────┬─────┘  └────┬─────┘           │
│       │             │                  │
│  ┌────▼─────────────▼─────┐           │
│  │  Service (LoadBalancer) │           │
│  │  IP: 203.0.113.10      │           │
│  └────────────┬────────────┘           │
│               │                        │
│  ┌────────────▼────────────┐          │
│  │  ExaBGP DaemonSet       │          │
│  │  (announces service IP)  │          │
│  └────────────┬────────────┘          │
└───────────────┼────────────────────────┘
                │ BGP
        ┌───────▼────────┐
        │  Network Fabric │
        │  (BGP Routers)  │
        └─────────────────┘
```

### Pattern 2: Pod CIDR Advertisement

```
┌─────────────────────────────────────────┐
│          Kubernetes Cluster             │
│                                         │
│  Pod CIDR: 10.244.0.0/16               │
│                                         │
│  ┌──────────────────────────────┐      │
│  │  ExaBGP on each node         │      │
│  │  Announces node's pod CIDR   │      │
│  │  (e.g., 10.244.1.0/24)       │      │
│  └──────────────┬───────────────┘      │
└─────────────────┼──────────────────────┘
                  │ BGP
          ┌───────▼────────┐
          │  Network Fabric │
          │  Routes to pods │
          └─────────────────┘
```

### Pattern 3: Multi-Cluster BGP

```
┌─────────────┐         BGP        ┌─────────────┐
│  Cluster 1  │◄──────────────────►│  Cluster 2  │
│             │                    │             │
│  ExaBGP     │                    │  ExaBGP     │
│  Announces  │                    │  Announces  │
│  Services   │                    │  Services   │
└─────────────┘                    └─────────────┘
```

## DaemonSet Deployment

### Basic DaemonSet

Deploy ExaBGP on every node:

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: exabgp
  namespace: kube-system
  labels:
    app: exabgp
    component: network
spec:
  selector:
    matchLabels:
      app: exabgp
  template:
    metadata:
      labels:
        app: exabgp
    spec:
      # Use host network for BGP
      hostNetwork: true
      dnsPolicy: ClusterFirstWithHostNet

      # Tolerate master node taints
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      - key: node-role.kubernetes.io/master
        operator: Exists
        effect: NoSchedule

      serviceAccountName: exabgp

      containers:
      - name: exabgp
        image: ghcr.io/exa-networks/exabgp:5.0.13
        args:
          - /etc/exabgp/exabgp.conf

        env:
        - name: NODE_NAME
          valueFrom:
            fieldRef:
              fieldPath: spec.nodeName
        - name: POD_IP
          valueFrom:
            fieldRef:
              fieldPath: status.podIP

        volumeMounts:
        - name: exabgp-config
          mountPath: /etc/exabgp
          readOnly: true
        - name: exabgp-scripts
          mountPath: /opt/scripts
          readOnly: true

        resources:
          requests:
            cpu: 100m
            memory: 128Mi
          limits:
            cpu: 500m
            memory: 512Mi

        securityContext:
          capabilities:
            add:
            - NET_ADMIN
            - NET_RAW

      volumes:
      - name: exabgp-config
        configMap:
          name: exabgp-config
          defaultMode: 0644
      - name: exabgp-scripts
        configMap:
          name: exabgp-scripts
          defaultMode: 0755
```

### RBAC Configuration

```yaml
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: exabgp
  namespace: kube-system

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: exabgp
rules:
- apiGroups: [""]
  resources: ["services", "endpoints", "nodes"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: exabgp
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: exabgp
subjects:
- kind: ServiceAccount
  name: exabgp
  namespace: kube-system
```

## StatefulSet Deployment

For a pair of dedicated BGP speakers (ExaBGP does not pass the routes it receives from one neighbour on to another, so it is not a route reflector):

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: exabgp-rr
  namespace: kube-system
spec:
  serviceName: exabgp-rr
  replicas: 2
  selector:
    matchLabels:
      app: exabgp-rr
  template:
    metadata:
      labels:
        app: exabgp-rr
    spec:
      hostNetwork: true
      serviceAccountName: exabgp

      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchExpressions:
              - key: app
                operator: In
                values:
                - exabgp-rr
            topologyKey: kubernetes.io/hostname

      containers:
      - name: exabgp
        image: ghcr.io/exa-networks/exabgp:5.0.13
        args: ["/etc/exabgp/exabgp.conf"]

        env:
        - name: POD_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name

        volumeMounts:
        - name: config
          mountPath: /etc/exabgp

      volumes:
      - name: config
        configMap:
          name: exabgp-config
```

ExaBGP keeps no state on disk, so the StatefulSet needs no persistent volume, and it reads no router-id from the environment: each pod uses the configuration it is given (the `router-id` defaults to the local address).

## Configuration Management

### ConfigMap for Configuration

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: exabgp-config
  namespace: kube-system
data:
  exabgp.conf: |
    process k8s-controller {
        run /opt/scripts/k8s_controller.py;
        encoder json;
    }

    neighbor 192.168.1.1 {
        router-id 10.0.0.1;
        local-address 192.168.1.10;
        local-as 65000;
        peer-as 65001;

        family {
            ipv4 unicast;
            ipv6 unicast;
        }

        api {
            processes [ k8s-controller ];
        }
    }

  exabgp.env: |
    [exabgp.daemon]
    user = 'nobody'

    [exabgp.log]
    all = false
    configuration = true
    network = true
    packets = false
    rib = true
    message = true
    timers = false

    [exabgp.api]
    ack = true
```

The image reads its own environment file, `/opt/exabgp/etc/exabgp/exabgp.env`. To use the `exabgp.env` of this ConfigMap, start the container with `args: ["--env-file", "/etc/exabgp/exabgp.env", "/etc/exabgp/exabgp.conf"]`.

### ConfigMap for Scripts

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: exabgp-scripts
  namespace: kube-system
data:
  k8s_controller.py: |
    #!/usr/bin/env python3
    """
    Kubernetes controller that watches LoadBalancer services
    and announces their IPs via ExaBGP
    """
    import sys
    import time
    import json
    import os
    from kubernetes import client, config, watch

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

    def main():
        # Load in-cluster config
        config.load_incluster_config()
        v1 = client.CoreV1Api()

        # Get node name
        node_name = os.getenv('NODE_NAME')

        # Watch for LoadBalancer services
        w = watch.Watch()

        # Track announced routes
        announced = {}

        for event in w.stream(v1.list_service_for_all_namespaces):
            service = event['object']
            event_type = event['type']

            # Only process LoadBalancer services
            if service.spec.type != 'LoadBalancer':
                continue

            # Get service name
            svc_name = f"{service.metadata.namespace}/{service.metadata.name}"

            # Get ingress IPs
            ingress_ips = []
            if service.status.load_balancer.ingress:
                for ingress in service.status.load_balancer.ingress:
                    if ingress.ip:
                        ingress_ips.append(ingress.ip)

            # Handle service events
            if event_type in ['ADDED', 'MODIFIED']:
                for ip in ingress_ips:
                    route_key = f"{svc_name}/{ip}"

                    # Skip if already announced
                    if route_key in announced and announced[route_key]:
                        continue

                    # Announce route
                    if not send(f'announce route {ip}/32 next-hop self'):
                        print(f"ExaBGP refused: {ip}/32 for service {svc_name}", file=sys.stderr)
                        continue

                    announced[route_key] = True
                    print(f"Announced: {ip}/32 for service {svc_name}", file=sys.stderr)

            elif event_type == 'DELETED':
                for ip in ingress_ips:
                    route_key = f"{svc_name}/{ip}"

                    # Skip if not announced
                    if route_key not in announced:
                        continue

                    # Withdraw route
                    send(f'withdraw route {ip}/32')

                    del announced[route_key]
                    print(f"Withdrew: {ip}/32 for service {svc_name}", file=sys.stderr)

    if __name__ == '__main__':
        try:
            main()
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
```

ExaBGP answers each command with `done` or `error`, and these scripts read that answer after each command, see [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

## Service Mesh Integration

### With Istio

ExaBGP announces Istio ingress gateway IPs:

```yaml
# Istio ingress gateway with LoadBalancer
apiVersion: v1
kind: Service
metadata:
  name: istio-ingressgateway
  namespace: istio-system
  labels:
    app: istio-ingressgateway
spec:
  type: LoadBalancer
  loadBalancerIP: 203.0.113.100
  selector:
    app: istio-ingressgateway
  ports:
  - name: http2
    port: 80
    targetPort: 8080
  - name: https
    port: 443
    targetPort: 8443
```

The controller of [ConfigMap for Scripts](#configmap-for-scripts) announces 203.0.113.100 via BGP once the service has this address.

### With Linkerd

Similar pattern - ExaBGP announces Linkerd ingress:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: linkerd-ingress
  namespace: linkerd
spec:
  type: LoadBalancer
  loadBalancerIP: 203.0.113.101
  selector:
    app: linkerd-ingress
  ports:
  - port: 80
  - port: 443
```

## MetalLB Comparison

### ExaBGP vs MetalLB

| Feature | ExaBGP | MetalLB |
|---------|--------|---------|
| **Purpose** | General BGP engine | Kubernetes-specific LB |
| **Flexibility** | Highly flexible | K8s-focused |
| **Configuration** | Python/API scripting | CRDs/ConfigMaps |
| **FlowSpec** | Full support | No support |
| **Learning Curve** | Steeper | Easier for K8s |
| **Customization** | Unlimited | Limited |
| **Protocol Support** | 55+ RFCs | Basic BGP |
| **Health Checks** | Built-in (`exabgp healthcheck`, see [Healthcheck](Healthcheck-Module)) | Built-in |

### When to Use ExaBGP Over MetalLB

Choose ExaBGP when you need:
- **FlowSpec support** for DDoS mitigation
- **Custom logic** in route announcements
- **Integration** with existing ExaBGP deployments
- **Advanced BGP features** (communities, AS-path manipulation)
- **Multi-purpose** (not just Kubernetes)
- **Fine-grained control** over BGP behavior

### When to Use MetalLB

Choose MetalLB when you need:
- **Simple Kubernetes load balancing**
- **Quick setup** with minimal configuration
- **Standard BGP** without advanced features
- **K8s-native** CRD-based configuration
- **ARP mode** (Layer 2) option

### Running Both (Complementary)

You can run ExaBGP and MetalLB together:
- **MetalLB**: Standard service load balancing
- **ExaBGP**: FlowSpec for DDoS, advanced routing, custom logic

## Pod Networking with BGP

### Calico-Style BGP Pod Networking

ExaBGP can announce pod CIDRs for BGP-based pod networking:

```yaml
# ConfigMap with pod CIDR announcement script
apiVersion: v1
kind: ConfigMap
metadata:
  name: exabgp-pod-cidr
  namespace: kube-system
data:
  announce_pod_cidr.py: |
    #!/usr/bin/env python3
    """
    Announce node's pod CIDR via BGP
    """
    import sys
    import os
    from kubernetes import client, config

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

    def get_pod_cidr():
        config.load_incluster_config()
        v1 = client.CoreV1Api()

        node_name = os.getenv('NODE_NAME')
        node = v1.read_node(node_name)

        return node.spec.pod_cidr

    def main():
        pod_cidr = get_pod_cidr()
        print(f"Pod CIDR: {pod_cidr}", file=sys.stderr)

        # Announce pod CIDR
        if not send(f'announce route {pod_cidr} next-hop self'):
            print(f"ExaBGP refused: {pod_cidr}", file=sys.stderr)

        # Keep running until ExaBGP closes the pipe
        while sys.stdin.readline():
            pass

    if __name__ == '__main__':
        main()
```

### ExaBGP Configuration for Pod Networking

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: exabgp-pod-network-config
  namespace: kube-system
data:
  exabgp.conf: |
    process pod-cidr-announcer {
        run /opt/scripts/announce_pod_cidr.py;
        encoder json;
    }

    # {{ NODE_IP }} is not expanded by ExaBGP: replace it before ExaBGP
    # starts, for example from an init container
    neighbor 192.168.1.1 {
        router-id {{ NODE_IP }};
        local-address {{ NODE_IP }};
        local-as 65000;
        peer-as 65001;

        family {
            ipv4 unicast;
        }

        api {
            processes [ pod-cidr-announcer ];
        }
    }
```

## Complete Examples

### Example 1: Basic LoadBalancer Service Advertisement

**1. Deploy ExaBGP DaemonSet:**

```yaml
# exabgp-daemonset.yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: exabgp
  namespace: kube-system
spec:
  selector:
    matchLabels:
      app: exabgp
  template:
    metadata:
      labels:
        app: exabgp
    spec:
      hostNetwork: true
      serviceAccountName: exabgp
      containers:
      - name: exabgp
        image: ghcr.io/exa-networks/exabgp:5.0.13
        args: ["/etc/exabgp/exabgp.conf"]
        env:
        - name: NODE_NAME
          valueFrom:
            fieldRef:
              fieldPath: spec.nodeName
        volumeMounts:
        - name: config
          mountPath: /etc/exabgp
        - name: scripts
          mountPath: /opt/scripts
      volumes:
      - name: config
        configMap:
          name: exabgp-config
      - name: scripts
        configMap:
          name: exabgp-scripts
          defaultMode: 0755
```

**2. Create LoadBalancer Service:**

```yaml
# app-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: my-app
  namespace: default
spec:
  type: LoadBalancer
  loadBalancerIP: 203.0.113.10
  selector:
    app: my-app
  ports:
  - port: 80
    targetPort: 8080
```

**3. Deploy Application:**

```yaml
# app-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
  namespace: default
spec:
  replicas: 3
  selector:
    matchLabels:
      app: my-app
  template:
    metadata:
      labels:
        app: my-app
    spec:
      containers:
      - name: app
        image: nginx:latest
        ports:
        - containerPort: 8080
```

**Result**: ExaBGP announces 203.0.113.10/32 via BGP. External routers route traffic to Kubernetes nodes, which forward to pods via kube-proxy.

### Example 2: Multi-Cluster Service Discovery

**Cluster 1 announces service:**

```yaml
# cluster1-exabgp-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: exabgp-config
  namespace: kube-system
data:
  exabgp.conf: |
    neighbor 10.0.1.1 {
        router-id 10.0.1.10;
        local-address 10.0.1.10;
        local-as 65001;
        peer-as 65000;

        static {
            # Announce service to cluster 2
            route 203.0.113.10/32 next-hop self community [65001:100];
        }
    }
```

**Cluster 2 receives announcement** and creates external service:

```yaml
# cluster2-external-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cluster1-app
  namespace: default
spec:
  type: ExternalName
  externalName: 203.0.113.10
```

### Example 3: FlowSpec DDoS Mitigation

```yaml
# flowspec-controller-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: flowspec-controller
  namespace: kube-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: flowspec-controller
  template:
    metadata:
      labels:
        app: flowspec-controller
    spec:
      serviceAccountName: exabgp
      containers:
      - name: controller
        image: myorg/flowspec-controller:latest
        volumeMounts:
        - name: commands
          mountPath: /run/exabgp-cmd

      - name: exabgp
        image: ghcr.io/exa-networks/exabgp:5.0.13
        args: ["/etc/exabgp/flowspec.conf"]
        volumeMounts:
        - name: config
          mountPath: /etc/exabgp

      volumes:
      - name: config
        configMap:
          name: flowspec-config
      - name: commands
        emptyDir: {}
```

ExaBGP has no network API: the controller gives its commands to ExaBGP through a named pipe on the volume both containers share, read by a process of ExaBGP, as in [Custom Kubernetes Operator](#custom-kubernetes-operator) (the `exabgp` container also mounts `commands`).

## Operators and Controllers

### Custom Kubernetes Operator

Build a Kubernetes operator for ExaBGP. ExaBGP has no network API, so the operator runs as a second container in the ExaBGP pod, and writes its commands to a named pipe on a volume both containers share. A process of ExaBGP reads the pipe and passes each command to ExaBGP:

```python
#!/usr/bin/env python3
# exabgp_operator.py

import os

import kopf

COMMAND_PIPE = '/run/exabgp-cmd/commands'  # read by the relay process of ExaBGP

def send(command):
    """Write one command for ExaBGP to the named pipe, one line per command"""
    if not os.path.exists(COMMAND_PIPE):
        os.mkfifo(COMMAND_PIPE)
    with open(COMMAND_PIPE, 'w') as pipe:  # waits until the relay reads the pipe
        pipe.write(command + '\n')

@kopf.on.create('v1', 'services')
@kopf.on.update('v1', 'services')
def service_created_or_updated(spec, status, namespace, name, **kwargs):
    """
    Watch for LoadBalancer services and announce via ExaBGP
    """
    if spec.get('type') != 'LoadBalancer':
        return

    # Get LoadBalancer IP
    if not status.get('loadBalancer') or not status['loadBalancer'].get('ingress'):
        return

    for ingress in status['loadBalancer']['ingress']:
        if ingress.get('ip'):
            ip = ingress['ip']
            # Send to ExaBGP
            announce_route(ip, namespace, name)

@kopf.on.delete('v1', 'services')
def service_deleted(spec, status, namespace, name, **kwargs):
    """
    Withdraw route when service is deleted
    """
    if spec.get('type') != 'LoadBalancer':
        return

    if status.get('loadBalancer') and status['loadBalancer'].get('ingress'):
        for ingress in status['loadBalancer']['ingress']:
            if ingress.get('ip'):
                ip = ingress['ip']
                withdraw_route(ip, namespace, name)

def announce_route(ip, namespace, name):
    """Send announce command to ExaBGP"""
    send(f'announce route {ip}/32 next-hop self')
    print(f"Announcing {ip}/32 for {namespace}/{name}")

def withdraw_route(ip, namespace, name):
    """Send withdraw command to ExaBGP"""
    send(f'withdraw route {ip}/32')
    print(f"Withdrawing {ip}/32 for {namespace}/{name}")
```

The relay is the process ExaBGP runs (`process relay { run /opt/scripts/fifo-relay.sh; }`, named in the neighbour's `api { processes [ relay ]; }`). It is the relay of the [FastNetMon](FastNetMon#pipe-relay) page, waiting for the operator to create the pipe:

```sh
#!/bin/sh
# /opt/scripts/fifo-relay.sh
PIPE=/run/exabgp-cmd/commands
send() {
    echo "$1"
    while read -r answer; do
        case "$answer" in
            done) return 0 ;;
            error) echo "refused: $1" >&2; return 1 ;;
        esac
    done
    exit 0   # ExaBGP closed the pipe: it is stopping
}

while [ ! -p "$PIPE" ]; do sleep 1; done
while true; do
    while read -r command <&3; do
        send "$command"
    done 3< "$PIPE"
done
```

ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

### Deploy Operator

The operator is a second container in the pod of the ExaBGP DaemonSet, sharing the `commands` volume:

```yaml
      containers:
      - name: exabgp
        image: ghcr.io/exa-networks/exabgp:5.0.13
        args: ["/etc/exabgp/exabgp.conf"]
        volumeMounts:
        - name: config
          mountPath: /etc/exabgp
        - name: scripts
          mountPath: /opt/scripts
        - name: commands
          mountPath: /run/exabgp-cmd
      - name: operator
        image: myorg/exabgp-operator:latest
        env:
        - name: PYTHONUNBUFFERED
          value: "1"
        volumeMounts:
        - name: commands
          mountPath: /run/exabgp-cmd
      volumes:
      - name: commands
        emptyDir: {}
      # ... config and scripts volumes as in the DaemonSet above
```

## Best Practices

### 1. Use DaemonSets for Node-Local Announcements

Deploy ExaBGP as DaemonSet when announcing node-specific information (pod CIDRs, node IPs).

### 2. Use Deployments for Centralized Control

Deploy ExaBGP as Deployment/StatefulSet for centralized route controllers.

### 3. Leverage ConfigMaps for Configuration

Store configs in ConfigMaps for easy updates without rebuilding images.

### 4. Set Resource Limits

```yaml
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi
```

### 5. Use Service Accounts with RBAC

Grant minimal permissions for Kubernetes API access.

### 6. Health Checks

```yaml
livenessProbe:
  exec:
    command:
    - pgrep
    - -f
    - exabgp
  initialDelaySeconds: 30
  periodSeconds: 30
```

### 7. Anti-Affinity for Redundancy

Spread ExaBGP pods across nodes:

```yaml
affinity:
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
    - weight: 100
      podAffinityTerm:
        labelSelector:
          matchExpressions:
          - key: app
            operator: In
            values:
            - exabgp
        topologyKey: kubernetes.io/hostname
```

### 8. Logging

Set the log level (ExaBGP reads its environment variables in lower case, and has no JSON log format):

```yaml
env:
- name: exabgp_log_level
  value: INFO
```

### 9. Network Policies

Restrict ExaBGP pod network access:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: exabgp-policy
  namespace: kube-system
spec:
  podSelector:
    matchLabels:
      app: exabgp
  policyTypes:
  - Egress
  egress:
  - to:
    - ipBlock:
        cidr: 192.168.1.0/24  # BGP peers
    ports:
    - protocol: TCP
      port: 179
  - to:  # Kubernetes API
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443
```

### 10. Version Control Manifests

Store all Kubernetes manifests in Git for GitOps workflows.

## Troubleshooting

### ExaBGP Pod Not Starting

```bash
# Check pod status
kubectl get pods -n kube-system -l app=exabgp

# View logs
kubectl logs -n kube-system -l app=exabgp

# Describe pod
kubectl describe pod -n kube-system -l app=exabgp
```

### BGP Session Not Establishing

```bash
# Check if BGP port is accessible from pod
kubectl exec -n kube-system <exabgp-pod> -- netstat -tlnp | grep 179

# Test connectivity to peer
kubectl exec -n kube-system <exabgp-pod> -- ping -c 3 192.168.1.1

# Check BGP session state
kubectl exec -n kube-system <exabgp-pod> -- netstat -tn | grep :179
```

### Configuration Errors

```bash
# Validate config
kubectl exec -n kube-system <exabgp-pod> -- \
    exabgp validate /etc/exabgp/exabgp.conf   # 5.x image; 6.0: exabgp configuration validate

# Check ConfigMap
kubectl get configmap -n kube-system exabgp-config -o yaml
```

### Script Not Executing

```bash
# Check script exists and is executable
kubectl exec -n kube-system <exabgp-pod> -- ls -la /opt/scripts/

# Test script independently
kubectl exec -n kube-system <exabgp-pod> -- python3 /opt/scripts/k8s_controller.py
```

### RBAC Issues

```bash
# Check service account
kubectl get sa -n kube-system exabgp

# Check permissions
kubectl auth can-i get services --as=system:serviceaccount:kube-system:exabgp

# View role bindings
kubectl get clusterrolebinding -l app=exabgp
```

### Routes Not Announced

```bash
# Enable debug logging
kubectl set env daemonset/exabgp -n kube-system exabgp_log_level=DEBUG exabgp_log_processes=true

# Watch logs for announcements
kubectl logs -n kube-system -l app=exabgp -f | grep announce

# Check services
kubectl get svc --all-namespaces -o wide | grep LoadBalancer
```

## See Also

- [Docker Integration](Docker) - Docker deployment patterns
- [Prometheus Integration](Prometheus) - Monitoring and metrics
- [Cloud Platforms](Cloud-Platforms) - AWS, GCP, Azure integration
- [Service High Availability](Service-High-Availability) - HA patterns
- [Configuration Syntax](Configuration-Syntax) - ExaBGP configuration
- [API Overview](API-Overview) - Control ExaBGP programmatically
- [Debugging](Debugging) - Troubleshooting guide

## References

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [MetalLB](https://metallb.universe.tf/) - Alternative BGP load balancer
- [Calico](https://www.projectcalico.org/) - BGP-based pod networking
- [kube-vip](https://kube-vip.io/) - Another BGP alternative
- [Facebook Katran](https://github.com/facebookincubator/katran) - L4 load balancer using ExaBGP

---

