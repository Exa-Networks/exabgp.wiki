There are several commands in order to interact with ExaBGP from the API. 
Here some of the possibilities are listed. 

**Please notice that you can check all of the possible options in the [schedule function within the reactor](https://github.com/Exa-Networks/exabgp/blob/master/lib/exabgp/reactor/__init__.py)**
***
###API to handle ExaBGP
* **_shutdown_** Terminates ExaBGP. > shutdown in progress
* **_reload_** Reload ExaBGP's configuration > reload in progress
* **_restart_** Reloads ExaBGP from scracth > restart in progress
* **_version_** Answers in the shape: > 'exabgp %s' % version
* **_show neighbors_** 
* **_show routes_**
* **_show routes extensive_**
* **_announce watchdog_**
* **_withdraw watchdog_**

***
###API to handle neighbors
* **_announce route ..._** 
`neighbor 10.0.0.1 , neighbor 10.0.0.2  announce route 1.0.0.0/16 next-hop 101.1.101.1 split /16`
* **_flush route ..._**
* **_withdraw route ..._**
* **_announce attribute ..._**
* **_withdraw attribute ..._**
* **_announce flow ..._**
* **_withdraw flow ..._**
* **_teardown ..._**
* **_announce route-refresh ..._**
* **_operational ..._**