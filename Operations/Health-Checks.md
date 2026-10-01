# Health Checks with ExaBGP

A health check decides when a server announces a service address and when it stops, which makes it the part of an anycast or high availability design that decides where traffic goes. This page is about running health checks well: what to check, how the timers translate into failover time, and how to find out why an address is or is not announced. ExaBGP itself does not install routes on the server it runs on; it only tells its BGP neighbours, and the routers install the routes.

The checking itself is done by a program ExaBGP starts. In most deployments that program is the health checker shipped with ExaBGP, described on the [Healthcheck](Healthcheck-Module) page with all its options. When a check needs logic the checker cannot express, [Writing API Programs](Writing-API-Programs) explains how to write your own, with templates which handle ExaBGP's answers correctly.

## Table of Contents

- [What to check](#what-to-check)
- [Failover time](#failover-time)
- [Starting up](#starting-up)
- [Maintenance](#maintenance)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)
- [See Also](#see-also)

## What to check

The check should answer the question the routers are asking on behalf of the clients: whether this server can serve a request now. A check on the local service, such as `curl -sf http://127.0.0.1/health` or a query to the local resolver, answers it. A check on a shared dependency does not, because when the shared database fails every server withdraws at once and the service disappears everywhere, where announcing from all of them would at least have served what did not need the database.

A health endpoint in the application is usually the best target, because the application knows which of its components it needs and can check them on every request to the endpoint. It should answer quickly and with an HTTP error status when something it needs is missing, since the checker only looks at the exit code of `curl -sf`.

The check must finish within its timeout. A check which hangs is counted as a failure when the timeout expires, which is the right answer, but a timeout longer than the interval between checks delays every decision.

## Failover time

The health checker moves a service down after `--fall` consecutive failures. The first failure is noticed at the next check, up to `--interval` seconds after the service fails, and the following checks run every `--fast-interval` seconds. With the defaults (interval 5, fast interval 1, fall 3), the routes change at most about 7 seconds after the failure, plus the time the checks themselves take, which can reach `--timeout` seconds each when the service hangs instead of refusing connections.

Recovery works the same way with `--rise`. A short interval and a fall of 1 react faster, and react to every transient error as well, which withdraws and announces the address over and over. Values of 2 or 3 for rise and fall avoid that at the cost of a few seconds. The routers then add their own delay: the time for the UPDATE to propagate and for the forwarding tables to change, which depends on the routers and not on ExaBGP.

## Starting up

The checker announces nothing until the service has passed `--rise` checks in a row, so a server which starts before its service does not attract traffic it cannot serve. A program of your own should behave the same way, and only announce after its first successful checks.

## Maintenance

The health checker's `--disable FILE` option drains a server without stopping anything: while the file exists, the address is announced with a worse MED, or withdrawn with `--withdraw-on-down`, whatever the check says. Creating the file before maintenance and removing it afterwards moves traffic away and back, and the service needs `--rise` passes after the file is removed before it is preferred again.

Stopping ExaBGP also withdraws the addresses, since its BGP sessions close (with graceful restart negotiated, the routers keep the routes until the restart time expires), but it does so all at once and without the routers having moved traffic beforehand. Draining first and stopping once the traffic has gone avoids dropping the requests in flight.

## Monitoring

The state worth monitoring is what the routers see, since ExaBGP installs nothing on its own server: the route to the service address in the router's BGP table, and which server it points to. On the server, the checker logs every state change to syslog under the name given with `--name`, and `--execute` can run a command on each change, to notify a monitoring system or a chat channel:

```ini
run exabgp healthcheck --name web --cmd "curl -sf http://127.0.0.1/health" --ip 192.0.2.10/32 --execute "logger -t healthcheck web is now $STATE";
```

The ExaBGP process and its BGP sessions are worth watching as well, since an address is only announced while both are up. [Monitoring](Monitoring) covers ExaBGP itself.

## Troubleshooting

When an address is not announced, the causes are usually one of these, in this order:

1. The check fails. Running the command by hand and looking at `echo $?` shows what the checker sees.
2. The checker has not started or has exited. Its syslog messages, or `exabgp healthcheck ... --debug` run by hand, show why; an address it could not add to the loopback because it is not root is a common cause.
3. The process is not attached to the neighbour. It has to be named in the `api { processes [ ... ]; }` block of each neighbour it should announce to.
4. The BGP session is not established, which the ExaBGP log shows.
5. The routers receive the route and prefer another path, which their BGP table shows.

Running ExaBGP with `exabgp.log.level=DEBUG` and `exabgp.log.processes=true` logs every command a program sends and the answer ExaBGP gives it. A command answered with `error` was refused, and with ExaBGP 6.0 the usual reason is a program written for 5.x, whose commands need `peer *` in front of them, as [Writing API Programs](Writing-API-Programs#how-a-program-talks-to-exabgp) explains.

When an address keeps being announced and withdrawn, the check is passing and failing in turn. Raising rise and fall, or making the check itself more reliable, stops it; the checker's log shows the state changes and their timing.

## See Also

- [Healthcheck](Healthcheck-Module), the health checker and all its options
- [Writing API Programs](Writing-API-Programs), for checks the health checker cannot express
- [Service High Availability](Service-High-Availability) and [Anycast Management](Anycast-Management), the designs health checks are used in
- [Monitoring](Monitoring) and [Debugging](Debugging), for ExaBGP itself
