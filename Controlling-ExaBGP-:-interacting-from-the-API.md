There are several commands in order to interact with ExaBGP from the API. 
Here some of the possibilities are listed. 

### API to handle ExaBGP
* **_shutdown_** Terminates ExaBGP. > shutdown in progress
* **_reload_** Reload ExaBGP's configuration > reload in progress
* **_restart_** Reloads ExaBGP from scratch > restart in progress
* **_reset_** Reset clears the queue of pending command not yet completed
* **_version_** Show exabgp's version
* **_show neighbor [optional neighbor ip] summary_** 
* **_show neighbor [optional neighbor ip] extensive_** 
* **_show neighbor [optional neighbor ip] configuration_** 
* **_show adj-rib in_ [extensive]** (will be integrated in neighbor)
* **_show adj-rib out_ [extensive]** (will be integrated in neighbor)
* **_announce watchdog_**
* **_announce route_** (will be deprecated when `announce <afi> <safi>` is introduced)
* **_announce eor_**
* **_announce flow_**
* **_announce operational_**
* **_announce vpls_**
* **_announce route-refresh_**
* **_teardown_**

every `announce` command has it `withdraw` equivalent.

### Examples
##### announce
* `exabgpcli announce route 10.0.0.1/24 next-hop 192.0.2.1 community [no-export]`
* `exabgpcli announce route 10.0.0.1/24 next-hop 192.0.2.1 community [666:666]`
* `exabgpcli neighbor 1.2.3.4 announce route 10.0.0.1/24 next-hop 192.0.2.1 extended-community [123456:666]`
* `exabgpcli neighbor \* announce route 10.0.0.1/24 next-hop 192.0.2.1 extended-community [123456:666]`

##### withdraw
* `exabgpcli withdraw route 10.0.0.1/24 next-hop 192.0.2.1 community [666:666]`
* `exabgpcli neighbor 1.2.3.4 withdraw route 10.0.0.1/24 next-hop 192.0.2.1 extended-community [123456:666]`
* `exabgpcli neighbor 1.2.3.4 withdraw route 10.0.0.1/24`



### Show version

Answers in the shape: `exabgp <version>` where version can be in the form of the release `3.4.20` or the git version like `exabgp master-2583e388ee833897b15cb6a653d255b718c183fc`

### API to handle neighbors

* **_announce route ..._** 
`neighbor 10.0.0.1 , neighbor 10.0.0.2  announce route 1.0.0.0/16 next-hop 101.1.101.1 split /16`

### BGP Cease Status Codes for Teardown

The ExaBGP "teardown" feature requires the correct/specific status code to notify the "other end" the reason for the teardown. For example, syntax to notify the remote end of a max prefix trip
`neighbor 10.0.0.1 teardown 1 `

See list below:

	1	Maximum Number of Prefixes Reached
	2	Administrative Shutdown
	3	Peer De-configured
	4	Administrative Reset
	5	Connection Rejected
	6	Other Configuration Change
	7	Connection Collision Resolution
	8	Out of Resources

---

**👻 Ghost written by Claude (Anthropic AI)**