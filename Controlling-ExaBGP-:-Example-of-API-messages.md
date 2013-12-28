### What does the messages look like

This is the current format of ExaBGP message, this documentation SHOULD valid for exabgp >= 3.0.17.  
Please update this page if you find that the latest version format differ.

### tcp connection established

	neighbor 192.168.0.1 connected

***

	{
	   "exabgp": "2.0",
	   "time": 1363100691,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "state": "connected"
	   }
	}

### tcp connection closed

	neighbor 192.168.0.1 down

***

	{
	   "exabgp": "2.0",
	   "time": 1363100831,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "state": "down",
	      "reason": ""
	   }
	}

### BGP negociation succesful (openconfirm state)

	neighbor 192.168.0.1 up

***

	{
	   "exabgp": "2.0",
	   "time": 1363100691,
	   "neighbor": {
	      "ip": "192.168.0.1",
	       "state": "up"
	   }
	}

### receive-routes (announcement)

	neighbor 192.168.0.1 update start
	neighbor 192.168.0.1 announced route 1.1.0.0/16 next-hop 192.168.0.1 origin igp as-path [ 1 2 ]
	neighbor 192.168.0.1 announced route 1.2.0.0/16 next-hop 192.168.0.1 origin igp as-path [ 1 2 ]
	neighbor 192.168.0.1 update end

***

	{
	   "exabgp": "2.0",
	   "time": 1363100691,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "update": {
	         "attribute": {
	            "origin": "igp",
	            "as-path": [ 1, 2 ],
	            "atomic-aggregate": false
	          },
	          "announce": {
	            "ipv4 unicast": {
	               "1.1.0.0/16": { 
	                  "next-hop": "192.168.0.1"
	               },
	               "1.2.0.0/16": {
	                  "next-hop": "192.168.0.1"
	               }
	            }
	         }
	      }
	   }
	}

### receive-routes (withdrawal)

TEXT MISSING

***

	{
	   "exabgp": "2.0",
	   "time": 1363100816,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "update" : {
	         "withdraw": {
	            "ipv4 unicast": [ "110.0.0.0/24", "110.0.1.0/24" ]
	         }
	      }
	   }
	}

### End of Rib

	neighbor 192.168.0.1 update start
	neighbor 192.168.0.1 update end

***

	JSON MISSING

### Sent Packets

	TEXT MISSING

***

	{
	   "exabgp": "2.0",
	   "time": 1363100691,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "update": {
	         "sent": 1,
	         "header": "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF007F01",
	         "body": "04000300B4C0A86501620220401E80B40001028000028080000104800001858000020180000180800001018002060104000100010206010400010002020601040001000402060104000100800206010400010085020601040002000102060104000200800206410400000003"
	      }
	   }
	}


### Received Packets

TEXT MISSING

***

	{
	   "exabgp": "2.0",
	   "time": 1363100691,
	   "neighbor": {
	      "ip": "192.168.0.1",
	      "update": {
	         "received": 2,
	         "header": "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF003202",
	         "body": "0000001440010100400206020100000001400304C0A8650F18010001100101"
	      }
	   }
	}


### Closing

TEXT MISSING

***

	{
	   "exabgp": "2.0",
	   "time": 1363100832,
	   "notification": "shutdown"
	}

