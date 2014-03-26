In order to use route refresh you must first enable the capability :

    capabilities {
        route-refresh;
    }

Then you can use the following API call to ask for the remote peer to resend the routes.

    announce route-refresh ipv4 unicast
    announce route-refresh ipv6 unicast

The request must include the AFI/SAFI
