# ExaBGP CLI Tool

The ExaBGP command-line interface (CLI) provides tools for running, testing, and managing ExaBGP instances. This guide covers all CLI options and usage patterns.

## Table of Contents

- [Overview](#overview)
- [Basic Usage](#basic-usage)
- [Command-Line Arguments](#command-line-arguments)
- [Shell Completion (6.0.0+)](#shell-completion-600)
- [Configuration Validation](#configuration-validation)
- [Configuration Migration (6.0.0+)](#configuration-migration-600)
- [Environment Variables](#environment-variables)
- [Interactive Mode](#interactive-mode)
- [Enhanced CLI (exabgp cli 6.0.0+)](#enhanced-cli-exabgp-cli-600)
- [Operational Commands](#operational-commands)
- [Debugging Options](#debugging-options)
- [Best Practices](#best-practices)
- [See Also](#see-also)

## Overview

**Important**: ExaBGP does NOT manipulate the routing table (RIB/FIB). The CLI tool is used to start ExaBGP, validate configurations, and control operational behavior.

### Basic Syntax

```bash
exabgp [options] <configuration-file>
```

### Common Use Cases

- **Start ExaBGP**: `exabgp /etc/exabgp/exabgp.conf`
- **Validate config**: `exabgp configuration validate /etc/exabgp/exabgp.conf`
- **Enable debugging**: `env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf`
- **Check version**: `exabgp version`

## Basic Usage

### Starting ExaBGP

```bash
# Start with configuration file
exabgp /etc/exabgp/exabgp.conf

# Start with full path
exabgp /etc/exabgp/exabgp.conf

# Start in foreground (no daemon)
exabgp /etc/exabgp/exabgp.conf

# Start with environment overrides
env exabgp.daemon.daemonize=false exabgp /etc/exabgp/exabgp.conf
```

### Systemd Integration

```bash
# Start via systemd
sudo systemctl start exabgp

# Enable on boot
sudo systemctl enable exabgp

# Check status
sudo systemctl status exabgp

# View logs
sudo journalctl -u exabgp -f
```

### Docker Usage

```bash
# Run ExaBGP in Docker
docker run -v /etc/exabgp:/etc/exabgp:ro \
           -v /var/run/exabgp:/var/run/exabgp \
           --net=host \
           ghcr.io/exa-networks/exabgp:latest \
           /etc/exabgp/exabgp.conf
```

## Command-Line Arguments

### Version Information

```bash
# Display ExaBGP version
exabgp version

# Output (one line each for exabgp, python, the build, uname and the install path):
# ExaBGP : 6.0.0
# Python : 3.13.5 ...
# Build  : python
# Uname  : Linux ...
# From   : /opt/exabgp/lib/python3.13/site-packages/exabgp
```

### Help Information

```bash
# Display help message
exabgp --help

# Display help for a subcommand
exabgp decode --help
```

### Configuration File

```bash
# Specify configuration file (required)
exabgp /etc/exabgp/exabgp.conf

# Using environment variable
export EXABGP_CONF=/etc/exabgp/exabgp.conf
exabgp $EXABGP_CONF
```

### Validation Mode

```bash
# Validate configuration without starting ExaBGP (ExaBGP 5.x)
exabgp configuration validate /etc/exabgp/exabgp.conf

# Only the loading log on stderr on success (exit code 0)
# Error messages printed to stderr on failure (exit code 1)

# Check exit code
if exabgp configuration validate /etc/exabgp/exabgp.conf; then
    echo "Configuration valid"
else
    echo "Configuration invalid"
fi

# For ExaBGP 4.x, use:
# exabgp --test /etc/exabgp/exabgp.conf
```

### Debug Mode

```bash
# Enable debug output
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf

# Enable specific debug categories
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf

# Debug network traffic
env exabgp.log.network=true exabgp /etc/exabgp/exabgp.conf
```

### Decode Mode

```bash
# Decode a BGP message given as hexadecimal
exabgp decode FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF:003C:02:0000001C4001010040020040030465016501800404000000C840050400000064000000002001010101

# Decode with the configuration for context, and an expected family
exabgp decode -c /etc/exabgp/exabgp.conf -f "ipv4 unicast" <hex>

# Read the message from stdin
echo "<hex>" | exabgp decode

# Print the API command which sends the same UPDATE, instead of the JSON (6.0.0+)
exabgp decode --command <hex>
```

With `--command`, decode prints the API command which announces or withdraws what the UPDATE
carries, written as the API reads it, so a captured UPDATE can be given back to ExaBGP by a
helper process. `exabgp encode "route 10.0.0.0/24 next-hop 192.0.2.1 med 200 community 65000:1" | exabgp decode --command`
prints `announce route 10.0.0.0/24 next-hop 192.0.2.1 med 200 community 65000:1`. The
attributes every UPDATE carries when a route gives none (ORIGIN IGP, the AS_PATH of an
originated route, LOCAL_PREF 100 to an internal peer) are left out, because the command sends
them anyway. Routes of one UPDATE which differ only by their prefix are printed as one
`announce attributes ... nlri ...`, and other routes as a `group`; ExaBGP packs several routes
in one UPDATE only for IPv4 unicast and MCAST-VPN, so for the other families a group sends the
same routes in more than one UPDATE. When no command can say what a route holds, decode prints
the JSON instead, after a comment giving the reason.

### Performance Options

```bash
# Run without forking (for containerized environments)
env exabgp.daemon.daemonize=false exabgp /etc/exabgp/exabgp.conf

# Keep root privileges, privileges are always dropped to this user (not recommended)
env exabgp.daemon.user=root exabgp /etc/exabgp/exabgp.conf
```

## Shell Completion (6.0.0+)

ExaBGP 6.0.0 introduces dynamic shell completion for Bash, Zsh, and Fish shells.

The feature is new and has not been extensively tested yet. Feedback and bug reports are
welcome.

### Installation

```bash
# Auto-detect shell and install
exabgp shell install

# Install for specific shell
exabgp shell install bash
exabgp shell install zsh
exabgp shell install fish

# Uninstall (auto-detects the shell, or name it)
exabgp shell uninstall
exabgp shell uninstall bash
```

The completion script is generated when you run the command and installed in your user's
completion directory (for Bash, `~/.local/share/bash-completion/completions/`).

### Manual Installation

`exabgp shell completion <shell>` writes the script to stdout, for you to install it
yourself:

```bash
# Bash
exabgp shell completion bash > ~/.local/share/bash-completion/completions/exabgp
source ~/.local/share/bash-completion/completions/exabgp

# Zsh
mkdir -p ~/.zsh/completions
exabgp shell completion zsh > ~/.zsh/completions/_exabgp
echo 'fpath=(~/.zsh/completions $fpath)' >> ~/.zshrc
autoload -Uz compinit && compinit

# Fish
mkdir -p ~/.config/fish/completions
exabgp shell completion fish > ~/.config/fish/completions/exabgp.fish
```

### Features

After installation, you can:

- Tab-complete subcommands: `exabgp <TAB>`
- Tab-complete the subcommands of `configuration` and `migrate`: `exabgp configuration <TAB>`
- Tab-complete options: `exabgp decode --<TAB>`, `exabgp healthcheck --<TAB>`
- Tab-complete configuration files: `exabgp /etc/exabgp/<TAB>.conf`

The healthcheck options are read from the checker itself when the script is generated, so
they are the ones `exabgp healthcheck --help` lists. Scripts installed from an older build
still offer `validate`, which is now `exabgp configuration validate`: install them again.

### Example

```bash
$ exabgp <TAB>
cli  configuration  decode  encode  env  healthcheck  migrate  run  schema  server  shell  version

$ exabgp configuration <TAB>
example  export  syntax  validate

$ exabgp migrate <TAB>
api  conf

$ exabgp shell <TAB>
completion  install  uninstall

$ exabgp configuration validate /etc/exa<TAB>
/etc/exabgp/exabgp.conf
```

---

## Configuration Migration (6.0.0+)

ExaBGP 6.0.0 includes a built-in migration tool for converting configurations and API commands.

### Configuration Migration

```bash
# Migrate configuration from 5.0 to 6.0 (main)
exabgp migrate conf -f 5 -t main /etc/exabgp/exabgp.conf

# Show what would change (dry run)
exabgp migrate conf -f 5 -t main --dry-run /etc/exabgp/exabgp.conf

# Migrate from 4.x to 5.x
exabgp migrate conf -f 4 -t 5 /etc/exabgp/exabgp.conf

# Migrate in place (creates backup with timestamp)
exabgp migrate conf -f 4 -t main -i /etc/exabgp/exabgp.conf
# Creates: exabgp.conf.20250119-143022.bak

# Show verbose transformation details
exabgp migrate conf -f 4 -t main -v /etc/exabgp/exabgp.conf
```

### API Command Migration

```bash
# Convert the API commands read from stdin (it is not interactive)
exabgp migrate api -f 5 -t main < commands.txt

# Each 5.x command gives its 6.x equivalent:
$ echo 'announce route 10.0.0.0/24 next-hop 1.2.3.4' | exabgp migrate api -f 5 -t main
peer * announce route 10.0.0.0/24 next-hop 1.2.3.4

$ echo 'neighbor 192.0.2.1 announce route 10.0.0.0/24 next-hop self' | exabgp migrate api -f 5 -t main
peer 192.0.2.1 announce route 10.0.0.0/24 next-hop self

$ echo 'show neighbor' | exabgp migrate api -f 5 -t main
peer show
```

### Bridge Mode for Legacy Scripts (--exec)

The `--exec` option allows **legacy scripts to run unchanged** with ExaBGP 6.0.0 by providing bidirectional API transformation:

```bash
# Run legacy v4 script with automatic transformation
exabgp migrate api -f 4 -t main --exec /path/to/legacy-script.py
```

**How it works**:
1. Script outputs v4 commands → Bridge transforms to v6 → ExaBGP receives v6
2. ExaBGP sends v6 JSON → Bridge transforms to v4 → Script receives v4

```
ExaBGP (v6) ←→ [Bridge] ←→ Legacy Script (v4)
```

**Example**: A legacy script that outputs:
```python
print('announce route 10.0.0.0/24 next-hop 1.2.3.4')
print('shutdown')
```

Gets transformed to:
```
peer * announce route 10.0.0.0/24 next-hop 1.2.3.4
daemon shutdown
```

### Automatic Script Wrapping (--wrap-api)

When migrating configurations, use `--wrap-api` to automatically wrap `run` commands with the bridge:

```bash
# Migrate config AND wrap scripts with bridge
exabgp migrate conf -f 4 -t main --wrap-api old-config.conf
```

This transforms:
```
# Before
run /path/to/script.py;

# After
run exabgp migrate api -f 4 -t main --exec /path/to/script.py;
```

**Complete migration workflow**:
```bash
# Migrate config with script wrapping and pipe directly to ExaBGP
exabgp migrate conf -f 4 -t main --wrap-api old-config.conf | exabgp server -
```

### Command Migration Examples

| 5.x Format | 6.0.0 Format |
|------------|--------------|
| `announce route ...` | `peer * announce route ...` |
| `neighbor <ip> announce ...` | `peer <ip> announce ...` |
| `shutdown` | `daemon shutdown` |
| `enable-ack` | `session ack enable` |
| `show neighbor` | `peer show` |

### Migration Tool Options Summary

**`exabgp migrate conf`** - Configuration file migration:
```
Options:
  -f, --from      Source version (3.4, 4, 5)
  -t, --to        Target version (4, 5, main)
  -o, --output    Output file (default: stdout)
  -i, --inplace   Modify in place (creates .YYYYMMDD-HHMMSS.bak)
  -n, --dry-run   Show changes without applying
  -v, --verbose   Show each transformation
  -w, --wrap-api  Wrap run commands with API migration bridge
```

**`exabgp migrate api`** - API command migration:
```
Options:
  -f, --from      Source API version (4, 5)
  -t, --to        Target API version (5, main)
  -v, --verbose   Show each transformation
  -e, --exec      Execute command with bidirectional transformation
```

---

## Configuration Validation

### Basic Validation

```bash
# Validate configuration syntax
exabgp configuration validate /etc/exabgp/exabgp.conf

# Exit codes:
# 0 = configuration valid
# 1 = configuration invalid
```

### Automated Validation

```bash
#!/bin/bash
# /usr/local/bin/validate-and-reload.sh

CONFIG="/etc/exabgp/exabgp.conf"

# Validate configuration
if exabgp configuration validate "$CONFIG"; then
    echo "Configuration valid"
    systemctl reload exabgp
    echo "ExaBGP reloaded"
else
    echo "Configuration invalid - NOT reloading"
    exit 1
fi
```

### Pre-Deployment Validation

```bash
#!/bin/bash
# /usr/local/bin/pre-deploy-check.sh

set -e

CONFIG="/etc/exabgp/staging/exabgp.conf"

echo "=== ExaBGP Configuration Pre-Deployment Check ==="

# 1. Syntax validation
echo -n "Checking syntax... "
if exabgp configuration validate "$CONFIG" > /dev/null 2>&1; then
    echo "✓ PASS"
else
    echo "✗ FAIL"
    exabgp configuration validate "$CONFIG"
    exit 1
fi

# 2. Check for required files
echo -n "Checking included files... "
MISSING=$(grep "^include" "$CONFIG" | awk '{print $2}' | sed 's/;$//' | while read f; do
    [ ! -f "$f" ] && echo "$f"
done)

if [ -z "$MISSING" ]; then
    echo "✓ PASS"
else
    echo "✗ FAIL - Missing files:"
    echo "$MISSING"
    exit 1
fi

# 3. Check for duplicate neighbors
echo -n "Checking for duplicate neighbors... "
DUPLICATES=$(grep -h "^neighbor" "$CONFIG" /etc/exabgp/conf.d/*.conf 2>/dev/null | awk '{print $2}' | sort | uniq -d)
if [ -z "$DUPLICATES" ]; then
    echo "✓ PASS"
else
    echo "✗ FAIL - Duplicate neighbors:"
    echo "$DUPLICATES"
    exit 1
fi

echo "=== All checks passed ==="
```

## Environment Variables

ExaBGP behavior can be controlled via environment variables.

### Logging Variables

```bash
# Enable all logging
export exabgp_log_all=true

# Set log level (CRITICAL, ERROR, WARNING, INFO, DEBUG)
export exabgp_log_level=INFO

# Log to file
export exabgp_log_destination=/var/log/exabgp/exabgp.log

# Enable specific log categories
export exabgp_log_network=true
export exabgp_log_routes=true
export exabgp_log_timers=false
```

### Daemon Variables

```bash
# Disable daemonization (run in foreground)
export exabgp_daemon_daemonize=false

# PID file location
export exabgp_daemon_pid=/var/run/exabgp/exabgp.pid

# User to run as
export exabgp_daemon_user=exabgp
```

### API Variables

```bash
# Enable ACK feature (ExaBGP 5.x)
export exabgp_api_ack=true

# API encoder (text or json)
export exabgp_api_encoder=text
```

### BGP Variables

```bash
# How many seconds to wait for the peer OPEN once the TCP session is established
export exabgp_bgp_openwait=60

# Ignore the peer configuration and make all peers passive
export exabgp_bgp_passive=false
```

### Complete Environment Example

```bash
#!/bin/bash
# /usr/local/bin/exabgp-with-env.sh

# Logging
export exabgp_log_all=true
export exabgp_log_level=INFO
export exabgp_log_destination=/var/log/exabgp/exabgp.log

# Daemon
export exabgp_daemon_daemonize=false
export exabgp_daemon_user=exabgp

# API
export exabgp_api_ack=true
export exabgp_api_encoder=text

# Start ExaBGP
exec exabgp /etc/exabgp/exabgp.conf
```

## Interactive Mode

For an interactive shell, use `exabgp cli` (see below). A script can also send commands over the Unix socket, or through a named pipe.

### Sending Commands to Running ExaBGP

```bash
# ExaBGP listens for commands on a Unix socket, which takes 6.0 commands and the 5.x ones too.
# The socket is run/exabgp.sock under the install prefix, unless the daemon was
# started with exabgp_api_socketpath=/var/run/exabgp/exabgp.sock
echo "peer * announce route 198.51.100.0/24 next-hop 192.0.2.10" | socat - UNIX-CONNECT:/var/run/exabgp/exabgp.sock
```

### Using Named Pipe

```bash
# Create named pipe
mkfifo /var/run/exabgp/commands

# ExaBGP runs a relay which copies the pipe to its stdout (in configuration)
# process commands {
#     run /etc/exabgp/fifo-relay.sh;
# }

# Send commands
echo "announce route 198.51.100.0/24 next-hop self" > /var/run/exabgp/commands
```

The relay has to read ExaBGP's answer to each command it copies, so `cat` alone is not enough: it never reads its input, and the unread answers fill the pipe from ExaBGP. This relay reads the named pipe on file descriptor 3 and the answers on its standard input:

```sh
#!/bin/sh
# /etc/exabgp/fifo-relay.sh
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

while true; do
    while read -r command <&3; do
        send "$command"
    done 3< /var/run/exabgp/commands
done
```

See [Reading the answers](Writing-API-Programs#reading-the-answers). ExaBGP 6.0 writes these commands with a `peer *` selector, see [How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp).

## Enhanced CLI (exabgp cli 6.0.0+)

ExaBGP 6.0.0 significantly improves the `exabgp cli` interactive command-line tool.

### Features

- **Intelligent Tab Completion** - Complete commands and neighbor addresses
- **JSON Pretty-Printing** - Formatted JSON output for responses
- **Command Descriptions** - Help text for all commands
- **Persistent Connection** - One Unix socket connection, checked by a regular ping
- **Inline Help** - Press `?` for context-sensitive help
- **Graceful Signal Handling** - Clean exit with Ctrl+C

### Starting exabgp cli

```bash
# Connect to running ExaBGP (default socket)
exabgp cli

# Connect to a socket at a given path
env exabgp_api_socketpath=/run/exabgp/my-instance.sock exabgp cli

# Show help
exabgp cli --help
```

### Interactive Commands

```bash
$ exabgp cli
(banner with the version)
✓ Connected to ExaBGP daemon (UUID: abc123-def456)

Type 'help' for available commands
Type 'exit' or press Ctrl+D/Ctrl+C to quit
...

# Show daemon status (the daemon answers in JSON, shown as text by default)
exabgp> daemon status
✓ Command sent
pid       : 12345
start_time: 1790849913.79
uptime    : 9015
uuid      : abc123-def456
version   : 6.0.0
peers     :
  neighbor 192.0.2.1 local-ip ... family-allowed in-open: ESTABLISHED

# Health check ping
exabgp> session ping
✓ Command sent
active: true
pong  : abc123-def456

# Show RIB
exabgp> rib show in
...

# Send route announcement
exabgp> peer * announce route 10.0.0.0/24 next-hop self
✓ Command sent
✓ Command accepted

# Get help
exabgp> system help
✓ Command sent
description : Available API commands (v6 format)
commands    :
  command                      neighbor_support  json_support  options
  ...
```

Start a command with `json` to see the raw JSON, or use `set display json` for the session.

The UUID in the pong is how the CLI notices a daemon restart, and it printed a false alarm.
A truncated reply which opened with a brace but did not parse as JSON fell through to the text
parser, which takes the frame's second word as the UUID. A partial pong therefore stored
something like `'"x",'`, produced the full "the daemon has restarted" warning box for a
restart which had not happened, and made the next healthy pong look like a second restart.
Fixed in 6.0.0. The same release makes a lost shutdown signal say so: `os.kill` failing used
to be swallowed after the CLI had already printed "Exiting gracefully", so you read that the
session was over while it carried on.

### Tab Completion Examples

```bash
# Complete commands
exabgp> peer <TAB>
*   192.0.2.1   192.0.2.2   list

# Complete subcommands
exabgp> peer * <TAB>
announce   withdraw   show   teardown   disable   enable

# Complete peer addresses
exabgp> peer 192.<TAB>
192.0.2.1   192.0.2.2
```

### Multiple CLI Instances

A daemon takes one CLI client at a time. To run several ExaBGP instances, give each its own socket.
`exabgp cli` accepts `--pipename` but does not use it: it always connects to the Unix socket.

```bash
# Start ExaBGP with its own socket
env exabgp_api_socketpath=/run/exabgp/production.sock exabgp /etc/exabgp/exabgp.conf

# Connect to that socket
env exabgp_api_socketpath=/run/exabgp/production.sock exabgp cli
```

### Transport Options

`exabgp run` supports both Unix sockets (preferred) and named pipes; `exabgp cli` takes no transport option:

```bash
# Unix socket (default, faster)
exabgp cli

# Named pipe (legacy compatibility), for a single command
exabgp run --pipe peer show summary
```

---

## Operational Commands

### Reloading Configuration

```bash
# Send SIGUSR1 to reload configuration (SIGHUP shuts ExaBGP down)
sudo systemctl reload exabgp

# Or manually
kill -USR1 $(cat /var/run/exabgp/exabgp.pid)
```

### Graceful Shutdown

```bash
# Graceful shutdown via systemd
sudo systemctl stop exabgp

# Or manually
kill -TERM $(cat /var/run/exabgp/exabgp.pid)
```

### Clearing the CLI's Queued Commands

```bash
# Drop the commands the CLI has queued and the daemon has not run yet
exabgp run reset            # or: exabgp run session reset
```

The daemon answers `asynchronous queue cleared`, and `exabgp run` waits for that answer as it
does for any other command, so exit code 0 means the queue was cleared. On 5.x the daemon never
answered `reset`, and the CLI exited 0 as soon as it had sent it.

### Force Kill

```bash
# Force kill (not recommended - may leave routes advertised)
sudo systemctl kill -s KILL exabgp

# Or manually
kill -9 $(cat /var/run/exabgp/exabgp.pid)
```

### Checking Process Status

```bash
# Check if ExaBGP is running and answering: exabgp run exits 1 when it is not
if exabgp run peer show summary > /dev/null; then
    echo "ExaBGP is running"
else
    echo "ExaBGP is not running"
fi

# Check via systemd
systemctl is-active exabgp

# Get process details
ps aux | grep exabgp
```

## Debugging Options

### Enable Debug Logging

```bash
# Debug all categories
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf

# Debug specific categories
env exabgp.log.network=true \
    exabgp.log.routes=true \
    exabgp.log.level=DEBUG \
    exabgp /etc/exabgp/exabgp.conf
```

### Packet Capture

```bash
# Capture BGP packets with tcpdump
sudo tcpdump -i any -n port 179 -w /tmp/bgp-packets.pcap

# Decode a message with ExaBGP (it takes hexadecimal, not a pcap:
# extract the BGP payload from the capture first)
exabgp decode <hex>
```

### Verbose Output

```bash
# Run with verbose output
env exabgp.log.level=DEBUG exabgp /etc/exabgp/exabgp.conf 2>&1 | tee /tmp/exabgp-debug.log
```

### Testing Configuration Changes

```bash
# Test configuration without affecting running instance
exabgp configuration validate /etc/exabgp/exabgp.conf.new

# Compare configurations
diff /etc/exabgp/exabgp.conf /etc/exabgp/exabgp.conf.new
```

## Best Practices

### 1. Always Validate Before Deploying

```bash
# ALWAYS validate first
exabgp configuration validate /etc/exabgp/exabgp.conf

# Only deploy if validation passes
if [ $? -eq 0 ]; then
    systemctl reload exabgp
fi
```

### 2. Use Systemd for Production

```ini
# /etc/systemd/system/exabgp.service
[Unit]
Description=ExaBGP
Documentation=https://github.com/Exa-Networks/exabgp/wiki
After=network.target

[Service]
Type=simple
User=exabgp
Group=exabgp

# Environment variables, with underscores: systemd may refuse a name holding dots,
# and ExaBGP reads exabgp_log_all the same as exabgp.log.all
Environment=exabgp_log_all=true
Environment=exabgp_log_destination=/var/log/exabgp/exabgp.log
Environment=exabgp_daemon_daemonize=false

ExecStart=/usr/local/bin/exabgp /etc/exabgp/exabgp.conf
ExecReload=/bin/kill -USR1 $MAINPID

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 3. Monitor Logs

```bash
# Tail logs in real-time
tail -f /var/log/exabgp/exabgp.log

# Filter for errors
tail -f /var/log/exabgp/exabgp.log | grep -i error

# Monitor via journalctl
journalctl -u exabgp -f
```

### 4. Use Configuration Management

```bash
# Ansible example
- name: Deploy ExaBGP configuration
  template:
    src: exabgp.conf.j2
    dest: /etc/exabgp/exabgp.conf
    validate: 'exabgp configuration validate %s'
  notify: Reload ExaBGP
```

### 5. Implement Health Checks

```bash
#!/bin/bash
# /usr/local/bin/check-exabgp-health.sh

# Ask the daemon: exabgp run exits 1 when no daemon answers
if ! SUMMARY=$(exabgp run peer show summary); then
    echo "CRITICAL: ExaBGP is not running"
    exit 2
fi

# The summary is JSON, one object per neighbor, with "state": "up" or "down"
SESSION_COUNT=$(echo "$SUMMARY" | grep -o '"state": "up"' | wc -l)
if [ "$SESSION_COUNT" -eq 0 ]; then
    echo "WARNING: No BGP sessions established"
    exit 1
fi

echo "OK: ExaBGP is running with $SESSION_COUNT session(s)"
exit 0
```

### 6. Automate Restarts

```bash
# Systemd service with automatic restart
[Service]
Restart=always
RestartSec=10
StartLimitInterval=200
StartLimitBurst=5
```

### 7. Version Control

```bash
# Track configuration changes
cd /etc/exabgp
git init
git add exabgp.conf
git commit -m "Initial configuration"

# Before changes
git diff exabgp.conf

# After changes
git add exabgp.conf
git commit -m "Add new BGP neighbor"
```

## See Also

- [Configuration Syntax](Configuration-Syntax) - Complete configuration reference
- [Debugging](Debugging) - Troubleshooting guide
- [Security Best Practices](Security-Best-Practices) - Security hardening
- [Healthcheck Module](Healthcheck-Module) - Built-in health checking
- [Installation Guide](Installation-Guide) - Installing ExaBGP

---

