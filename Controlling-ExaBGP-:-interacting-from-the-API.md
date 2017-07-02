There are several commands in order to interact with ExaBGP from the API. 
Here some of the possibilities are listed. 

### API to handle ExaBGP
* **_shutdown_** Terminates ExaBGP. > shutdown in progress
* **_reload_** Reload ExaBGP's configuration > reload in progress
* **_restart_** Reloads ExaBGP from scracth > restart in progress
* **_version_** Answers in the shape: > 'exabgp %s' % version
* **_show neighbor [optional neighbor ip] summary_** 
* **_show neighbor [optional neighbor ip] extensive_** 
* **_show neighbor [optional neighbor ip]configuration_** 
* **_show ajd-rib in_ [extensive]** (will be integrated in neighbour)
* **_show ajd-rib out_ [extensive]** (will be integrated in neighbour)
* **_announce watchdog_**
* **_announce route_** (will be deprecated when `announce <afi> <safi>` is introduced)
* **_announce eor_**
* **_announce flow_**
* **_announce operational_**
* **_announce vpls_**
* **_announce route-refresh_**
* **_teardown__**

every `announce` command has it `withdraw` equivalent.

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