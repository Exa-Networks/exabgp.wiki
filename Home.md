# ExaBGP overview

For years, ISP have been using BGP and custom code to perform BGP route injections. ExaBGP was designed to be that tool, a BGP based SDN application which does not get in the way.

ExaBGP is a versatile tool which is best suited for :
 * providing cross data centers failover solutions migrating /32 service IP.
 * mitigating network attacks, centrally deploying network level filters (blackhole and/or flowspec) 
 * gathering network information ( using BGP-LS, or BGP with Add-Path)

It is used on our (Exa Networks) own network to make our services resilient to localised problems and to inject Flow routes when we are under DDOS.

Like every application, the software is not without fault but has seen large scale deployment.

# Learn more about it

You should read about the following use cases presented below to see how it could help you:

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