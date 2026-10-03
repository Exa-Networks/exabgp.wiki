# Healthcheck

ExaBGP ships with a health checker, `exabgp healthcheck`, which runs a command at a regular interval and announces a service address to your BGP peers according to whether that command succeeds. It covers the most common reason people write an API program, keeping an anycast or load-balanced address announced only from the machines where the service works, and when it fits your case it saves writing and maintaining a script of your own.

This page describes the program and every option it accepts. When the checker cannot express what you need, [Writing API Programs](Writing-API-Programs) explains how to write your own program against the ExaBGP API.

The options and their defaults are the same in 5.x and 6.0. The commands the checker writes differ with the API of each version, `neighbor * announce ...` in 5.x and `peer * announce ...` in 6.0, which only shows when it is run by hand.

## Table of Contents

- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Which addresses are announced](#which-addresses-are-announced)
- [What is announced in each state](#what-is-announced-in-each-state)
- [Draining a service](#draining-a-service)
- [Running a command on a state change](#running-a-command-on-a-state-change)
- [Configuration file](#configuration-file)
- [Examples](#examples)
- [Option reference](#option-reference)
- [Testing and troubleshooting](#testing-and-troubleshooting)
- [Writing your own program instead](#writing-your-own-program-instead)

---

## How it works

ExaBGP starts the checker as one of its processes, from a `process` block in its configuration. The checker runs the command given with `--cmd` every `--interval` seconds (5 by default) and counts an exit code of zero as a pass. Anything else, including a command still running after `--timeout` seconds, is a failure.

A single result does not change the state of the service. The checker counts consecutive results, and moves the service up after `--rise` passes and down after `--fall` failures, three of each by default. While a change is pending it checks every `--fast-interval` seconds (1 by default), so the decision is reached quickly. These are the states it moves through:

| State | Meaning |
|-------|---------|
| `INIT` | Just started, no result yet |
| `RISING` | Passing, but fewer than `--rise` times in a row |
| `UP` | Passed `--rise` times in a row |
| `FALLING` | Failing, but fewer than `--fall` times in a row |
| `DOWN` | Failed `--fall` times in a row |
| `DISABLED` | The file named by `--disable` exists |
| `EXIT` | Stopped by SIGTERM or Ctrl-C |

Nothing is sent while the service is `INIT`, `RISING` or `FALLING`. While it is `UP`, `DOWN` or `DISABLED`, the checker writes one command per address to ExaBGP after every check, and reads ExaBGP's answer to each command before writing the next. Repeating the announcement means a peer which reconnected is told again; `--debounce` limits it to state changes. When the checker is stopped with SIGTERM, it withdraws every address before exiting.

## Quick start

```ini
process watch-web {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --withdraw-on-down;
    encoder text;
}

neighbor 198.51.100.1 {
    router-id 198.51.100.2;
    local-address 198.51.100.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ watch-web ];
    }
}
```

With this configuration, `192.0.2.10/32` is announced to `198.51.100.1`, with the local address of the session as next hop, once the health URL has answered three times in a row. It is withdrawn once the URL has failed three times in a row. Without `--withdraw-on-down` the address would stay announced while the service is down, with a worse MED, as [What is announced in each state](#what-is-announced-in-each-state) explains.

ExaBGP looks for the program named on the `run` line when it loads its configuration, and refuses a configuration where it cannot find it. When `exabgp` is not on its `PATH`, `run /usr/bin/python3 -m exabgp healthcheck ...` starts the same checker through an explicit interpreter. Quoted arguments are kept together, but an argument cannot hold the other quote character: inside double quotes a single quote is dropped and becomes the quote which closes the argument, the other way round too, so `--cmd "mysql -u check -e 'SELECT 1'"` is refused. A command needing quotes of its own belongs in a [configuration file](#configuration-file), which passes it to the shell untouched.

The checker also adds the addresses it announces to the loopback interface, which needs root, as the next section explains.

## Which addresses are announced

The addresses come from one of three places:

- `--ip` names an address or a network, and can be repeated.
- `--label` selects the addresses already configured on the loopback whose label starts with `lo:` followed by the given value. With `--label web`, addresses labelled `lo:web`, `lo:web1` or `lo:web-api` match. `--label-exact-match` only accepts `lo:web`.
- With neither option, every address on the loopback is announced, except `127.0.0.0/8` and `::1`.

The addresses on the loopback are read with `ip -o address show dev lo` on Linux and `ifconfig lo0` on macOS and the BSDs. Labels are only read on Linux. When no address is found the checker logs `No IP found` and exits.

```bash
ip address add 192.0.2.10/32 dev lo label lo:web1
ip address add 192.0.2.11/32 dev lo label lo:web2
```

Unless `--no-ip-setup` is given, the checker adds any `--ip` address missing from the loopback when it starts, and removes it when it exits. On Linux an address is added with `ip address add` (with its label) and removed with `ip address delete`; on macOS and the BSDs it is an `ifconfig lo0 inet ... alias`, removed with `-alias`, and has no label. Adding an address requires root, or `--sudo` with a sudo rule allowing those commands. An address which could not be added stops the checker at startup, with the reason, for example `could not add 192.0.2.10/32 to lo0 (ifconfig: ioctl (SIOCAIFADDR): permission denied): run as root, or with --sudo`. A checker which carried on would announce an address the host does not answer for. When it starts as root, `--user` and `--group` drop its privileges once the addresses are in place. `--ip-ifname 192.0.2.10/32%eth1` sets an address up on another interface, and the same address must also be given with `--ip`.

`--dynamic-ip-setup` goes further and removes the addresses while the service is down or disabled, adding them back when it comes up. A service listening on the service address then stops receiving traffic at once, even from a router still holding the old route.

## What is announced in each state

By default the checker never withdraws a route while it runs. It announces every address in each of the `UP`, `DOWN` and `DISABLED` states, with a multi-exit discriminator (MED) which tells the routers how much to prefer it:

| State | MED (default) | Option |
|-------|---------------|--------|
| `UP` | 100 | `--up-metric` |
| `DISABLED` | 500 | `--disabled-metric` |
| `DOWN` | 1000 | `--down-metric` |

A router comparing announcements of the same address from the same neighbouring AS prefers the lowest MED, so a healthy server is preferred over a failed one, while the failed one remains a last resort. When several addresses are announced, each gets the MED of the one before it plus `--increase` (1 by default), which gives the routers a consistent order between them. `--start-ip N` rotates the list to start from the Nth address, so each server of a group can prefer a different address, as in [Two servers sharing two addresses](#two-servers-sharing-two-addresses).

Routers only compare MED between routes from the same neighbouring AS, unless they are configured otherwise. When the MED does not suit your network, `--withdraw-on-down` withdraws the addresses while the service is down or disabled, and the routes disappear instead.

The announcement can also carry:

| Option | Attribute |
|--------|-----------|
| `--next-hop IP` | Next hop, `self` (the local address of the session) when not given |
| `--local-preference P` | LOCAL_PREF, for iBGP |
| `--community C` | Communities, replaced by `--disabled-community` while down or disabled |
| `--extended-community EC` | Extended communities |
| `--large-community LC` | Large communities |
| `--as-path ASPATH` | AS_PATH in every state |
| `--up-as-path`, `--down-as-path`, `--disabled-as-path` | AS_PATH for one state, replacing `--as-path` |
| `--path-id ID` | ADD-PATH path identifier |
| `--neighbor IP` | Announce only to this neighbour (repeatable, `*` for all) |

These options take one value each, so several communities go in one quoted string, `--community "65001:100 65001:200"`. When an option is repeated only the last value is kept.

## Draining a service

`--disable FILE` makes the service `DISABLED` while the file exists, whatever the check says, which takes a server out of rotation without stopping anything:

```bash
touch /var/run/exabgp-web.disabled    # drain
rm /var/run/exabgp-web.disabled       # back in service
```

Once the file is removed the checker starts again from `INIT`, and the service needs `--rise` passes before it is `UP` again.

## Running a command on a state change

`--execute CMD` runs a command on every state change, and `--up-execute`, `--down-execute` and `--disabled-execute` on a change to one state. Each can be repeated. The command runs through the shell with the new state in the `STATE` environment variable, and its output is discarded.

```ini
run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --execute "logger -t healthcheck web is now $STATE";
```

## Configuration file

`--config FILE` reads the options from a file, one per line, written as the long option name without its dashes. A line starting with `#` is a comment. Options given on the command line are read after the file and override it, except repeatable ones such as `--ip`, which add to it.

```ini
# /etc/exabgp/healthcheck-web.conf
name = web
interval = 5
fast-interval = 1
timeout = 3
command = curl -sf -H "Host: www.example.com" http://127.0.0.1/health
ip = 192.0.2.10/32
withdraw-on-down
syslog-facility = local0
```

```ini
process watch-web {
    run exabgp healthcheck --config /etc/exabgp/healthcheck-web.conf;
    encoder text;
}
```

## Examples

### Anycast DNS, withdrawn when down

```ini
process watch-dns {
    run exabgp healthcheck --name dns --cmd "dig +time=1 +tries=1 @127.0.0.1 example.com" --ip 192.0.2.53/32 --withdraw-on-down --rise 2 --fall 2;
    encoder text;
}
```

### Two servers sharing two addresses

Each server announces both addresses but prefers a different one, so traffic is split while both are up and either server takes all of it when the other fails.

```ini
# server A: 192.0.2.10 with MED 100, 192.0.2.11 with MED 101
process watch-web {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --ip 192.0.2.11/32;
    encoder text;
}
```

```ini
# server B: 192.0.2.11 with MED 100, 192.0.2.10 with MED 101
process watch-web {
    run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --ip 192.0.2.11/32 --start-ip 1;
    encoder text;
}
```

### Primary and backup

The backup announces the same address with a worse MED in every state, so it only receives the traffic while the primary is down or drained.

```ini
# primary
run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32;
```

```ini
# backup
run exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --up-metric 200 --disabled-metric 600 --down-metric 1100;
```

### Several services on one host

Each service gets its own process, with its own name, addresses and drain file. The database check quotes its query, so its options live in a [configuration file](#configuration-file).

```ini
# /etc/exabgp/healthcheck-db.conf
name = db
command = mysql -u check -e 'SELECT 1'
label = db
disable = /var/run/exabgp-db.disabled
```

```ini
process watch-web {
    run exabgp healthcheck --name web --cmd "curl -sf http://127.0.0.1/health" --label web --disable /var/run/exabgp-web.disabled;
    encoder text;
}

process watch-db {
    run exabgp healthcheck --config /etc/exabgp/healthcheck-db.conf;
    encoder text;
}

neighbor 198.51.100.1 {
    router-id 198.51.100.2;
    local-address 198.51.100.2;
    local-as 65001;
    peer-as 65000;

    api {
        processes [ watch-web watch-db ];
    }
}
```

## Option reference

Every option `exabgp healthcheck --help` lists, grouped as it groups them, with its advertising options split into addresses and announcement.

### General

| Option | Default | Description |
|--------|---------|-------------|
| `--name NAME`, `-n` | | Name used in the log messages |
| `--config FILE`, `-F` | | Read options from a file, see [Configuration file](#configuration-file) |
| `--pid FILE`, `-p` | | Write the process ID to FILE |
| `--user USER` | | Switch to USER once the addresses are set up |
| `--group GROUP` | | Switch to GROUP once the addresses are set up |
| `--sudo` | off | Use sudo to add and remove addresses |
| `--no-ack`, `-a` | off | Do not read ExaBGP's answer after each command, for an ExaBGP running with `exabgp.api.ack=false` |
| `--debug`, `-d` | off | Log debugging messages |
| `--silent`, `-s` | off | Do not log to the console |
| `--syslog-facility [FACILITY]`, `-sF` | `daemon` | Syslog facility |
| `--no-syslog` | off | Do not log to syslog |

`--silent`, `--syslog-facility` and `--no-syslog` cannot be combined.

### Checking

| Option | Default | Description |
|--------|---------|-------------|
| `--command CMD`, `--cmd`, `-c` | | Command to run through the shell, a zero exit code is a pass. Without it every check passes |
| `--interval N`, `-i` | 5 | Seconds between checks. `0` announces once and exits |
| `--fast-interval N`, `-f` | 1 | Seconds between checks while `RISING` or `FALLING` |
| `--timeout N`, `-t` | 5 | Seconds before a running check is killed and counted as a failure |
| `--rise N` | 3 | Consecutive passes before `UP` |
| `--fall N` | 3 | Consecutive failures before `DOWN` |
| `--disable FILE` | | While FILE exists, the service is `DISABLED` |

### Addresses

| Option | Default | Description |
|--------|---------|-------------|
| `--ip IP` | | Address or network to announce, repeatable |
| `--ip-ifname IP%IFNAME` | | Interface to set IP up on, instead of the loopback |
| `--label LABEL` | | Use the loopback addresses whose label starts with `lo:LABEL` |
| `--label-exact-match` | off | The label must be exactly `lo:LABEL` |
| `--deaggregate-networks` | off | Announce each address of an `--ip` network separately |
| `--start-ip N` | 0 | Start the list of addresses at the Nth one |
| `--no-ip-setup` | off | Do not add missing addresses to the interfaces |
| `--dynamic-ip-setup` | off | Remove the addresses while down or disabled, restore them when up |

### Announcement

| Option | Default | Description |
|--------|---------|-------------|
| `--next-hop IP`, `-N` | `self` | Next hop |
| `--up-metric M` | 100 | MED of the first address while `UP` |
| `--down-metric M` | 1000 | MED of the first address while `DOWN` |
| `--disabled-metric M` | 500 | MED of the first address while `DISABLED` |
| `--increase M` | 1 | Added to the MED for each following address |
| `--withdraw-on-down` | off | Withdraw while down or disabled, instead of announcing with a worse MED |
| `--local-preference P` | | LOCAL_PREF |
| `--community C` | | Communities |
| `--disabled-community C` | | Communities while down or disabled |
| `--extended-community EC` | | Extended communities |
| `--large-community LC` | | Large communities |
| `--as-path ASPATH` | | AS_PATH |
| `--up-as-path ASPATH` | | AS_PATH while `UP` |
| `--down-as-path ASPATH` | | AS_PATH while `DOWN` |
| `--disabled-as-path ASPATH` | | AS_PATH while `DISABLED` |
| `--path-id ID` | | ADD-PATH path identifier |
| `--neighbor IP` | all | Neighbour to announce to, repeatable, `*` for all |
| `--debounce` | off | Announce on state changes only, instead of after every check |

### State changes

| Option | Description |
|--------|-------------|
| `--execute CMD` | Run CMD on every state change |
| `--up-execute CMD` | Run CMD when the service becomes `UP` |
| `--down-execute CMD` | Run CMD when the service becomes `DOWN` |
| `--disabled-execute CMD` | Run CMD when the service becomes `DISABLED` |

## Testing and troubleshooting

The checker can be run by hand, outside ExaBGP, to see the commands it would send. Started from a terminal, it prints them and does not wait for answers:

```bash
exabgp healthcheck --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --ip 192.0.2.11/32 --no-ip-setup --rise 1 --interval 0
```

```
peer * announce route 192.0.2.10/32 next-hop self med 100
peer * announce route 192.0.2.11/32 next-hop self med 101
```

Under ExaBGP, its log goes to syslog with the facility `daemon`, tagged `healthcheck-NAME` with the name given by `--name`. With `--debug` it logs to the console only, not to syslog.

After each command the checker reads one line from ExaBGP and takes it as the answer, so its process must receive nothing else. The `api` block naming the checker should therefore not ask for `receive`, `send` or `neighbor-changes` messages, and other programs need a process of their own. When ExaBGP runs with `exabgp.api.ack=false` it sends no answer, and the checker needs `--no-ack` or it waits forever after its first command.

When nothing is announced, the usual causes are a check which never passes (run the command by hand and look at `echo $?`), a checker which stopped at startup because it could not add an address to the loopback (its log says why), and a process missing from the neighbour's `api` block.

## Writing your own program instead

The checker makes one decision from the exit code of one command. A program of your own fits better when the decision depends on more than that: several services weighted together, a value read from the service, an external controller, or routes other than a fixed set of addresses. [Writing API Programs](Writing-API-Programs) explains how such a program talks to ExaBGP, including reading the answer ExaBGP sends after each command.

## See Also

- [Writing API Programs](Writing-API-Programs), for your own programs
- [Health Checks](Health-Checks), for what to check and how to choose rise and fall
- [Service High Availability](Service-High-Availability) and [Anycast Management](Anycast-Management), for the designs the checker is used in
- [Vincent Bernat, High availability with ExaBGP](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability), the article describing this checker and the designs above
