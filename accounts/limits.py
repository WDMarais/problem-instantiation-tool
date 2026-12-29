"""How many emails may go out, so the forms can't be used to mail strangers in bulk.

Every request counts, whether or not a mail was sent for it: a login for an address
with no account sends nothing, and must not look different by never running out.

Addresses and clients are counted under a keyed hash, and a count is dropped once no
window reaches back to it (``store.purge``).
"""

from __future__ import annotations

import ipaddress

HOUR = 3600
DAY = 24 * HOUR

# what is being sent -> (who is counted, at most this many, in this many seconds)
LIMITS: dict[str, tuple[tuple[str, int, int], ...]] = {
    # a class behind one school address logs in within minutes of each other
    "login": (("address", 6, HOUR), ("address", 20, DAY), ("client", 60, HOUR)),
    "tutor": (("address", 3, DAY), ("client", 10, HOUR)),
    "adult": (("address", 3, DAY), ("client", 10, HOUR)),
    # to a parent, who may never have heard of us: the strictest
    "confirm": (("address", 2, DAY), ("client", 20, HOUR), ("account", 40, DAY)),
    # to a student, at the address their parent typed
    "welcome": (("address", 3, DAY), ("account", 6, DAY)),
}
# over everything: the most that a hole in the limits above can cost
ALL_PER_DAY = 500


def client_of(host: str) -> str:
    """Who a request counts as: the IPv4 address, or an IPv6 address's /64, since one
    home or phone holds a whole /64. Anything else (a test client) as it is."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip)
