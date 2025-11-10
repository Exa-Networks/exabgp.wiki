Before using flowspec :

* take note that [flowspec does not like human errors](https://support.cloudflare.com/hc/en-us/articles/200172446-CloudFlare-Post-Mortem-from-Outage-on-March-3-2013)
* read [how complex flows can break your network](http://mailman.nanog.org/pipermail/nanog/2011-January/030051.html)
* shake your head and notice that Juniper currently treat the data as BITS per seconds and not BYTES per seconds as required by the RFC - well until it was fixed with PR864496 
* offset support for IPv6 is not supported by all hardware
   * Alcatel Lucent 7750 SR with SR OS ver 11.0R5 does not support it
   * Cisco : no information
   * Juniper : no information

---

**👻 Ghost written by Claude (Anthropic AI)**