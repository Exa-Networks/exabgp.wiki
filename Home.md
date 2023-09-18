[![License](https://img.shields.io/pypi/l/exabgp.svg)](https://github.com/Exa-Networks/exabgp/blob/main/LICENCE.txt)
[![CI](https://github.com/Exa-Networks/exabgp/actions/workflows/ci.yaml/badge.svg)](https://github.com/Exa-Networks/exabgp/actions/workflows/ci.yaml)
[![PyPI Status](https://img.shields.io/pypi/status/exabgp.svg)](https://pypi.python.org/pypi/exabgp)
[![PyPI](https://img.shields.io/pypi/v/exabgp.svg)](https://pypi.python.org/pypi/exabgp)
[![PyPI Wheel](https://img.shields.io/pypi/wheel/exabgp.svg)](https://pypi.python.org/pypi/exabgp)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

# Overview

For years, ISPs have used BGP and custom code to perform dynamic network changes. ExaBGP was designed to be an easy to script BGP based SDN application that does not get in the way.

It has been used to:
 * provide cross data centers failover solutions migrating /32 service IP.
 * mitigate network attacks, centrally deploying network-level filters (blackhole and/or flowspec) 
 * gather network information ( using BGP-LS, or BGP with Add-Path)

Like every application, the software is not without fault but has seen large scale deployment.

# Introduction

[ExaBGP](https://github.com/Exa-Networks/exabgp) provides a convenient way to implement [Software Defined Networking](https://en.wikipedia.org/wiki/Software-defined_networking) by transforming [BGP messages](http://thomas.mangin.com/data/pdf/UKNOF%2015%20-%20Mangin%20-%20Naked%20BGP.pdf) into friendly plain [text or JSON](https://github.com/Exa-Networks/exabgp/wiki/Controlling-ExaBGP-:-API-for-received-messages), which can then be easily handled by simple scripts or your BSS/OSS.

It is routinely used to improve service resilience and provide protection against network or service failures. For example, thanks to the `healthcheck` backend included, anycasted DNS service failures can be detected and handled [gracefully](http://blog.iweb-hosting.co.uk/blog/2012/01/27/using-bgp-to-serve-high-availability-dns/). To help you get started, [Vincent Bernat](https://github.com/vincentbernat) put forward a full lab [explaining](https://vincent.bernat.ch/en/blog/2013-exabgp-highavailability)  how to best use this feature.

Also, [alone](http://perso.nautile.fr/prez/fgabut-flowspec-frnog-final.pdf) or in conjunction with [FastNetMon](https://github.com/pavel-odintsov/fastnetmon) or [WanGuard](https://www.andrisoft.com/software/wanguard), it provides network operators a cost effective DDOS protection solution.

Thanks to modern routers' flow balancing, ExaBGP can also be used to save you money on [load balancers](https://tech.shutterstock.com/2014/05/22/stop-buying-load-balancers), some good information can be found [here](https://vincent.bernat.ch/en/blog/2018-multi-tier-loadbalancer) too.

Other uses include keeping an eye on network changes done as was done by [RIPE](https://labs.ripe.net/Members/wouter_miltenburg/researching-next-generation-ris-route-collectors) or by other networks with [GIXLG](https://github.com/dpiekacz/gixlg/wiki/GIXLG-wiki).

# Want to learn more?

You should read the following use cases presented below to see if it could help you:

 * [High Availability with ExaBGP](http://vincent.bernat.im/en/blog/2013-exabgp-highavailability.html) Vincent Bernat, September 2013
 * [FlowSpec with ExaBGP](https://web.archive.org/web/20160313030453if_/http://perso.nautile.fr/prez/fgabut-flowspec-frnog-final.pdf) Frédéric Gabut-Deloraine, December 2011
 * [The benefits of BGP for every service provider](http://thomas.mangin.com/data/pdf/UKUUG%20Spring%202011%20-%20Mangin%20-%20BGP.pdf) Thomas Mangin, March 2011
 * [Stop buying load balancers ...](https://tech.shutterstock.com/2014/05/22/stop-buying-load-balancers-and-start-controlling-your-traffic-flow-with-software/) Allan Feid, May 2014
 * [Global Routing with Anycasted DNS. Teardown: NSONE](http://www.scalescale.com/global-routing-with-anycasted-dns-teardown-nsone/) Chris Ueland, November 2014.

# Documentation

You may find on this [wiki](https://github.com/Exa-Networks/exabgp/wiki/_pages) the information you are looking for, if not, please feel free to report the issue on the [issue tracker](https://github.com/Exa-Networks/exabgp/issues) but feel free to contribute.

A list of all the wiki [pages](https://github.com/Exa-Networks/exabgp/wiki/_pages).

# Migration

The configuration format of ExaBGP changed between 3.4 and 4.0 - more information [here](https://github.com/Exa-Networks/exabgp/wiki/Migration-from-3.4-to-4.0)

# Other BGP implementation

Perhaps ExaBGP is not what you need, in that case, please consider:
* [RustyBGP](https://github.com/osrg/rustybgp) (Rust) Fantastic BGP implementation 👏!
* [BioRouting](https://github.com/bio-routing) (Golang) BGP, IS-IS, OSPF - very robust implementation
* [Bird](http://bird.network.cz/) (C) trusted around the world, powerful route filtering language
* [FRR](http://frrouting.org/) (C) was Quagga, Zebra. If you do not already know it, you should
* [More](https://github.com/Exa-Networks/exabgp/wiki/Other-OSS-BGP-implementations) of known open source BGP implementation
