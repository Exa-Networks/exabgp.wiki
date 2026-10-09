# Migration from ExaBGP 5.x to 6.0.0

**Complete guide for upgrading from ExaBGP 5.x to 6.0.0 (main branch)**

> ⚠️ **BREAKING CHANGES**: ExaBGP 6.0.0 introduces **breaking changes** from 5.x
>
> **ExaBGP 6.0.0** brings modernization and new features, but requires careful migration planning.
>
> **Key Changes**:
> - ❌ Python 3.8-3.11 dropped (Python 3.12+ required)
> - ❌ `role { otc disable; }` and the per-route `otc none`, which only 6.0.0 development
>   snapshots had, removed. A configuration using either **will not load**
> - ⚠️ BGP-LS JSON API field changes (ip-reachability-tlv, sr-adj, remote-te-router-id)
> - ⚠️ Several changes to the bytes ExaBGP puts on the wire, against an unchanged peer
> - ⚠️ `incoming-ttl` (GTSM) enforces the IPv4 inbound check for the first time, and is checked
>   against each neighbour's own minimum rather than the last one configured on a shared listener
> - ❌ An SR Policy route must carry the NO_ADVERTISE community or a Route Target in IPv4-address
>   format, and its Tunnel Encapsulation, or the configuration **will not load**; receiving one
>   over EBGP needs `tunnel-encapsulation accept;`
> - ❌ More routes are refused by the configuration: a second flow destination or source, a next
>   hop which is the peer's address, raw `attribute [ ]` codes 14, 15, 17 and 18, the AIGP maximum,
>   l2info control flags other than C and S, a MUP TEID of 0, a MUP prefix longer than its address,
>   a flow `fragment` number with a reserved bit, a link-local next hop to a multihop neighbour
> - ⚠️ A labelled unicast or VPN route is withdrawn with the RFC 8277 Compatibility field in
>   place of its labels
> - ⚠️ AIGP is on by default towards iBGP peers and members of our confederation
> - ⚠️ Several NOTIFICATIONs ExaBGP sends change code, subcode or Data field
> - ⚠️ `teardown` takes a code as well as a subcode (one number means what it did)
> - ⚠️ The routes an API process using the 6.0 commands announced are withdrawn when it exits
> - ⚠️ A received route with an AS_SET or AS_CONFED_SET is treated as withdrawn (RFC 9774)
> - ⚠️ JSON API 6: the capabilities of an OPEN are keyed by name, the `data` of a received
>   NOTIFICATION is the Data field in hex (a program on API 4 is written the 5.x shape)
> - ⚠️ Routes from an EBGP neighbour must start with its AS, and the attributes it may not
>   send (LOCAL_PREF, ORIGINATOR_ID, CLUSTER_LIST, Tunnel Encapsulation) are dropped
> - ⚠️ A labelled route is sent with one label unless the peer announced Multiple Labels
> - ⚠️ Lines and commands 5.x accepted and then ignored or got wrong now do what they say, or
>   are refused (`multi-session`, `split`, `announce ipv4 mpls-vpn`, `path-information`, ...)
> - ✅ Two new JSON keys
> - ✅ New shell completion (Bash, Zsh, Fish)
> - ✅ Enhanced interactive CLI
> - ✅ Health monitoring API commands
> - ✅ Migration tool for config and API conversion

---

## Table of Contents

- [Overview](#overview)
- [Should You Upgrade?](#should-you-upgrade)
- [What Changed](#what-changed)
- [Breaking Changes](#breaking-changes)
  - [Python Version Requirements](#python-version-requirements)
  - [BGP-LS JSON API Changes](#bgp-ls-json-api-changes)
  - [Only-to-Customer (OTC) Options Removed](#only-to-customer-otc-options-removed)
  - [JSON API: What a Parser Has to Change](#json-api-what-a-parser-has-to-change)
  - [What Changes on the Wire](#what-changes-on-the-wire)
  - [NOTIFICATIONs and Route Refresh](#notifications-and-route-refresh)
  - [teardown Takes a Code and a Subcode](#teardown-takes-a-code-and-a-subcode)
  - [Only prefix-limit May Follow a Family](#only-prefix-limit-may-follow-a-family)
  - [ttl-security Now Actually Runs on IPv4](#ttl-security-now-actually-runs-on-ipv4)
  - [FlowSpec Rules Match One Address Family](#flowspec-rules-match-one-address-family)
  - [IPv6 FlowSpec Redirect](#ipv6-flowspec-redirect)
  - [Route Targets with a Four Octet AS](#route-targets-with-a-four-octet-as)
  - [FlowSpec Redirect to an IP Address](#flowspec-redirect-to-an-ip-address)
  - [Routes of a Process Which Exits Are Withdrawn](#routes-of-a-process-which-exits-are-withdrawn)
  - [AS_SET and AS_CONFED_SET Are Treated as Withdrawn](#as_set-and-as_confed_set-are-treated-as-withdrawn)
  - [AS Paths Print the Way the Configuration Writes Them](#as-paths-print-the-way-the-configuration-writes-them)
  - [Routes from an EBGP Neighbour Must Start with Its AS](#routes-from-an-ebgp-neighbour-must-start-with-its-as)
  - [Attributes an EBGP Neighbour May Not Send](#attributes-an-ebgp-neighbour-may-not-send)
  - [Labelled Routes Carry One Label Unless the Peer Takes More](#labelled-routes-carry-one-label-unless-the-peer-takes-more)
  - [FlowSpec: No Next Hop, and Rules Which Cannot Match](#flowspec-no-next-hop-and-rules-which-cannot-match)
  - [Routes Passed from One Neighbour to Another](#routes-passed-from-one-neighbour-to-another)
  - [SR Policy Routes Need a Route Target or NO_ADVERTISE](#sr-policy-routes-need-a-route-target-or-no_advertise)
  - [More Routes the Configuration Refuses](#more-routes-the-configuration-refuses)
  - [AIGP Is On by Default for iBGP](#aigp-is-on-by-default-for-ibgp)
  - [A Peer Connecting Again, and Connection Collisions](#a-peer-connecting-again-and-connection-collisions)
  - [What the API Is Given for Received Routes](#what-the-api-is-given-for-received-routes)
  - [Smaller Changes to What Is Accepted](#smaller-changes-to-what-is-accepted)
  - [What 5.x Accepted and Did Not Do](#what-5x-accepted-and-did-not-do)
  - [Templates Give Defaults](#templates-give-defaults)
  - [Configuration Mistakes Which Are Now Refused](#configuration-mistakes-which-are-now-refused)
  - [Configuration Lines Read Differently](#configuration-lines-read-differently)
- [New Features in 6.0.0](#new-features-in-600)
  - [No `;` Needed at the End of a Line](#no--needed-at-the-end-of-a-line)
  - [BGP Role and Only to Customer](#bgp-role-and-only-to-customer)
  - [RT-Constraint](#rt-constraint)
  - [Disabling a Neighbour](#disabling-a-neighbour)
  - [ADD-PATH for FlowSpec](#add-path-for-flowspec)
  - [Requiring a Capability](#requiring-a-capability)
  - [Prefix Limit per Family](#prefix-limit-per-family)
  - [Confederations](#confederations)
  - [Flow Validation](#flow-validation)
  - [Graceful Restart Keeps the Routes of a Peer](#graceful-restart-keeps-the-routes-of-a-peer)
  - [An OPEN Refused for Its Capabilities Is Sent without Them](#an-open-refused-for-its-capabilities-is-sent-without-them)
  - [api.terminate Notices a Process Which Exits](#apiterminate-notices-a-process-which-exits)
  - [The Event Loop Runs on asyncio](#the-event-loop-runs-on-asyncio)
  - [Shell Completion](#shell-completion)
  - [Enhanced Interactive CLI](#enhanced-interactive-cli)
  - [Health Monitoring API](#health-monitoring-api)
  - [Type Annotations](#type-annotations)
- [Migration Tool](#migration-tool)
  - [Configuration Migration](#configuration-migration)
  - [API Command Migration](#api-command-migration)
  - [Bridge Mode (--exec)](#bridge-mode---exec)
- [Migration Steps](#migration-steps)
- [Testing Your Migration](#testing-your-migration)
- [Rollback Plan](#rollback-plan)
- [Common Issues](#common-issues)

---

## Overview

**Release**: ExaBGP 6.0.0 (main branch)

**Severity**: 🟡 **MEDIUM** - Breaking changes, but migration tools available

**Timeline**: ExaBGP 6.0.0 becomes the new development branch. ExaBGP 5.0 remains the stable release.

**Changes**: Python 3.12+, two configuration options removed, routes the RFCs forbid refused by the configuration (SR Policy without its markers, a repeated flow component, a next hop which is the peer's address), stricter checks on routes from EBGP neighbours, JSON API changes (OPEN capabilities, NOTIFICATION data, BGP-LS), new CLI features

---

## Should You Upgrade?

### ✅ YES - Upgrade to 6.0.0 If:

- ✅ You want to write API callbacks as coroutines on Python's **asyncio** loop
- ✅ You need **shell completion** (Bash, Zsh, Fish)
- ✅ You want **enhanced CLI** with tab completion and JSON pretty-printing
- ✅ You need **health monitoring API** commands
- ✅ You're already on Python 3.12+
- ✅ You can test thoroughly before production deployment

### ⏸️ WAIT - Stay on 5.x If:

- ⏸️ You cannot upgrade to Python 3.12+
- ⏸️ You're using BGP-LS JSON API (field names changed - see below)
- ⏸️ Your API programs read the capabilities of an OPEN by their code (see below)
- ⏸️ You need guaranteed stability for production
- ⏸️ You cannot test the migration thoroughly

5.x never had `role { otc disable; }`, so it is no reason to stay on 5.x: the option is gone
because RFC 9234 forbids it, and it is not coming back.

**Recommendation**: Test 6.0.0 in staging first. ExaBGP 5.x remains the stable release.

---

## What Changed

### Breaking Changes Summary

| Area | Change | Impact |
|------|--------|--------|
| **Python** | 3.12+ required (3.8-3.11 dropped) | 🔴 **CRITICAL** - System upgrade needed |
| **BGP-LS JSON** | `ip-reachability-tlv` gains the prefix length (CIDR notation) | 🔴 **HIGH** - Parser updates required |
| **BGP-LS JSON** | `sr-adj` → `sr-adjs` (array) | 🔴 **HIGH** - Parser updates required |
| **BGP-LS JSON** | `remote-te-router-id` → `remote-router-ids` (array) | 🔴 **HIGH** - Parser updates required |
| **Configuration** | `role { otc disable; }` and `otc none` (6.0.0 snapshots only) removed | 🟢 **LOW** - 5.x never had them |
| **Wire format** | MP_REACH first, announce and withdraw split, one Capabilities parameter, NOTIFICATION subcodes corrected | 🟡 **MEDIUM** - Review NOTIFICATION alerting |
| **Security** | `incoming-ttl` installs the IPv4 inbound check for the first time | 🟡 **MEDIUM** - A peer further away than your minimum allows will now fail |
| **JSON API** | `link-local-next-hop` and `enlp-name` added | 🟢 **LOW** - Additive |
| **JSON API 6** | The capabilities of an OPEN are keyed by name, with `code` inside each one | 🟢 **LOW** - API 6 only: a program on API 4 still finds `capabilities["65"]` |
| **JSON API** | The `data` of a received NOTIFICATION is the Data field in hex, as for a sent one | 🟢 **LOW** - Read `message` for the text |
| **BGP-LS JSON** | A sub-TLV repeated in an SRv6 End.X or LAN End.X SID is an array | 🟢 **LOW** - The second occurrence used to be lost |
| **FlowSpec** | A rule mixing IPv4 and IPv6 prefixes is refused, in the configuration and on the API | 🔴 **HIGH** - Configuration will not load, API announce returns an error |
| **FlowSpec** | IPv6 redirect encoded as RFC 8956 type 0x000d and printed `redirect [address]:number` | 🟢 **LOW** - Text of one extended community changes |
| **Extended communities** | `target:` and `origin:` with a four octet AS use type 0x02 (RFC 5668), not the IPv4 address type | 🟡 **MEDIUM** - The route target a peer receives changes |
| **Families** | No `family` block no longer negotiates `ipv4 rtc` (RFC 4684) | 🟢 **LOW** - Add `ipv4 rtc` if you read RT membership from the API |
| **FlowSpec** | `redirect <ip>` and `copy <ip>` use the IETF redirect-to-IP community, not the Simpson next hop | 🟡 **MEDIUM** - A router which only knows the Simpson draft needs `redirect-simpson` |
| **NOTIFICATION** | Unconfigured peer gets 6/5, OPEN wait gets 4/0, Data field holds what the RFCs define, IANA names in the log | 🟡 **MEDIUM** - Review NOTIFICATION alerting |
| **Route refresh** | BoRR/EoRR handled per RFC 7313, unknown subtype ignored | 🟢 **LOW** - No more full replay on a BoRR |
| **API** | `teardown` accepts a code and a subcode, and text | 🟢 **LOW** - One number sends what it did |
| **Configuration** | Only `prefix-limit N` may follow a family | 🟢 **LOW** - `ipv4 unicast foo;` no longer loads |
| **API processes** | The routes a process using the 6.0 commands announced are withdrawn when it exits, respawned or not | 🟢 **LOW** - A 5.x helper using 5.x commands keeps its routes; a 6.0 one which announces and exits needs `on-exit keep;` |
| **RFC 9774** | A received AS_SET or AS_CONFED_SET makes the route a withdrawal | 🟡 **MEDIUM** - Route collectors add `as-set accept;` |
| **Configuration** | AS paths print `[ ]` for a sequence and `( )` for a set; confederation segments are `confed-sequence [ ]` / `confed-set [ ]` | 🟢 **LOW** - Scripts parsing the printed path see the brackets swap |
| **EBGP** | A route whose AS_PATH does not start with the neighbour's AS is treated as withdrawn | 🟡 **MEDIUM** - The neighbour of a route server needs `enforce-first-as false;` |
| **EBGP** | LOCAL_PREF, ORIGINATOR_ID and CLUSTER_LIST from an EBGP neighbour are discarded, the Tunnel Encapsulation attribute filtered | 🟢 **LOW** - `tunnel-encapsulation accept;` keeps the last |
| **Labels** | A route configured with several labels is sent with the first only, unless both ends sent the Multiple Labels Capability | 🟡 **MEDIUM** - Add `capability { multiple-labels N; }` where the peer supports RFC 8277 |
| **FlowSpec** | A flow route is sent with a next hop length of 0; one matching an ICMP type or code with a port is not announced | 🟢 **LOW** - Look for the warning in the log |
| **Configuration and API** | Lines and commands 5.x ignored or got wrong now do what they say or are refused; `multi-session` opens one session per family | 🟡 **MEDIUM** - Validate the configuration, check the answers your helper gets |
| **SR Policy** | A route without NO_ADVERTISE or an IPv4-address Route Target, or without its Tunnel Encapsulation, is refused, and treated as withdrawn on receipt (RFC 9830 4.2.1) | 🔴 **HIGH** - Configuration will not load; add `community [ no-advertise ]` or `extended-community [ target:<ipv4>:<n> ]` |
| **SR Policy over EBGP** | The default `tunnel-encapsulation auto` drops the attribute an SR Policy route needs | 🟡 **MEDIUM** - `tunnel-encapsulation accept;` on that neighbour |
| **FlowSpec** | A second `destination` or `source` in one flow route is refused (RFC 8955 4.2) | 🟡 **MEDIUM** - Configuration will not load, API announce returns an error |
| **Next hop** | A route whose next hop is an address of the peer it is sent to is refused (RFC 4271 5.1.3) | 🟡 **MEDIUM** - Configuration will not load; the API skips that peer |
| **Raw attributes** | `attribute [ ]` refuses codes 14, 15, 17 and 18 | 🟢 **LOW** - ExaBGP builds those attributes itself |
| **AIGP** | `aigp 18446744073709551615` refused; AIGP on by default for iBGP and confederation members | 🟡 **MEDIUM** - iBGP peers now receive and send AIGP; `aigp disable;` to stop it |
| **Extended communities** | l2info with a control flag other than C or S refused; look-alike types shown as hex | 🟢 **LOW** - Use flags 0 to 3 |
| **MUP** | TEID 0 refused; Type 1 Session Transformed routes sent with the Source Address Length octet | 🟢 **LOW** - The -05 encoding is sent, the -02 one still accepted |
| **Security** | `incoming-ttl` checked per neighbour on the accepted connection, and on the global listener | 🟡 **MEDIUM** - A neighbour sharing a listener now gets its own minimum |
| **Capabilities** | Software Version sent in the current draft format | 🟢 **LOW** - Both formats are accepted on receipt |
| **BGP-LS** | Protocol-ID 4 is Direct and 5 Static; several TLV values decoded differently; a bad NLRI is skipped rather than resetting | 🟢 **LOW** - Programs keyed on `protocol-id` or those TLVs |
| **Graceful Restart** | A peer which reconnects while established replaces its session after a valid OPEN, its routes kept stale | 🟢 **LOW** - No more refused reconnection |
| **Labels** | A labelled unicast or VPN route is withdrawn with one Compatibility field (0x800000) in place of its labels (RFC 8277 2.4) | 🟢 **LOW** - The withdrawal a peer receives changes |
| **MUP** | An ISD or Type 1 Session Transformed prefix longer than its address, or of the other family, is refused | 🟢 **LOW** - Configuration will not load |
| **FlowSpec** | A `fragment` number setting a reserved bit is refused; flags joined with `+` are OR-ed, where `syn+syn` was sent as `rst` | 🟢 **LOW** - Use the flag names |
| **Extended communities** | A 0x8208 redirect with an AS below 65536 reads `redirect:<asn>L:<n>`, and `redirect <asn>L:<n>` builds it | 🟢 **LOW** - Programs matching the redirect text |
| **Next hop** | An IPv6 next hop for an IPv4 route is accepted for each family our OPEN offered (RFC 8950 4); an empty Extended Next Hop capability is no longer sent | 🟢 **LOW** - Fewer refused routes, one capability fewer in a capture |
| **Sessions** | An OPEN with octets after its Optional Parameters is refused with 2/0; an UPDATE sent restarts the keepalive timer | 🟢 **LOW** - Fewer KEEPALIVEs while UPDATEs flow |
| **Received routes** | Confederation segments from an EBGP neighbour are malformed without a confederation; a malformed NEXT_HOP is ignored when the routes are all in MP_REACH_NLRI; one error line per malformed UPDATE | 🟢 **LOW** - Look for `update.malformed` in the log |
| **Templates** | A value set both in a template and in the neighbor inheriting it is the neighbor's; templates are found wherever they are written | 🔴 **HIGH** - Sessions use the neighbor's value where 5.x used the template's |
| **Configuration** | Mistakes 5.x accepted and lost or misread are refused: a stray `}`, a missing one, `10.0.0.0/x`, a prefix of the other family, an api naming no defined process, two `next-hop` | 🟡 **MEDIUM** - Configuration will not load; `exabgp configuration validate` lists them |
| **Configuration** | Lines read differently: a boolean given alone is true, `add-path { all; }` is every family, two `family` blocks add their limits | 🟢 **LOW** - Check `add-path { all; }` and booleans written alone |

### New Major Features

- ✅ **No `;` at the End of a Line** - the end of a line ends a statement
- ✅ **asyncio Event Loop** - the reactor runs on Python's asyncio
- ✅ **Shell Completion** - Bash, Zsh, Fish support
- ✅ **Enhanced CLI** - Tab completion, JSON pretty-printing, inline help
- ✅ **Health Monitoring** - `session ping` and `daemon status` commands
- ✅ **BGP Role** - RFC 9234, `role { local customer; }`, with Only to Customer marking on unicast
- ✅ **Disable/Enable a Neighbour** - `neighbor <ip> disable` / `enable`, and `shutdown true;`
- ✅ **ADD-PATH for FlowSpec** - `path-information` on flow routes
- ✅ **Required Capabilities** - `asn4 require;` and friends
- ✅ **Prefix Limit** - `ipv4 unicast prefix-limit 10000;`
- ✅ **Confederations** - RFC 5065, `confederation { identifier; members; }`
- ✅ **Flow Validation** - `flow-validation enable;` holds back a flow route with no matching unicast route (RFC 8955 6)
- ✅ **Graceful Restart** - the routes of a peer whose session is lost are kept, stale, until its End-of-RIB (RFC 4724)
- ✅ **Multiple Labels** - `capability { multiple-labels N; }` (RFC 8277)
- ✅ **Migration Tool** - Automatic config and API conversion
- ✅ **Type Annotations** - Better IDE support and type safety
- ✅ **Python 3.12/3.13/3.14** - Full support for latest Python versions

---

## Breaking Changes

### Python Version Requirements

#### ExaBGP 5.x
- ✅ Python 3.8+ minimum
- ✅ Python 3.13 supported

#### ExaBGP 6.0.0
- ❌ **Python 3.8-3.11 dropped**
- ✅ Python 3.12+ **minimum**
- ✅ Python 3.13 and 3.14 supported

#### Migration Action

```bash
# Check your Python version
python3 --version

# If < 3.12, upgrade Python first
# Ubuntu/Debian:
sudo apt install python3.12

# RHEL/CentOS/Fedora:
sudo dnf install python3.12

# macOS:
brew install python@3.12

# Verify
python3.12 --version
```

**Impact**: If you're on Python 3.8-3.11, you **must upgrade Python** before upgrading ExaBGP.

---

### BGP-LS JSON API Changes

#### 1. IP Reachability TLV

**ExaBGP 5.x (Old)**:
```json
{
  "ip-reachability-tlv": "10.134.2.88",
  "ip-reach-prefix": "10.134.2.88/30"
}
```

**ExaBGP 6.0.0 (New)**:
```json
{
  "ip-reachability-tlv": "10.134.2.88/30",
  "ip-reach-prefix": "10.134.2.88/30"
}
```

**Changes**:
- `ip-reachability-tlv` now includes the prefix length in CIDR notation

#### 2. Adjacency SID

**ExaBGP 5.x (Old - duplicate keys)**:
```json
{
  "bgp-ls": {
    "sr-adj": {"flags": {"F": 0, "B": 0, "V": 1, "L": 1, ...}, "sids": [299792], "weight": 0, "undecoded-sids": []},
    "sr-adj": {"flags": {"F": 0, "B": 1, "V": 1, "L": 1, ...}, "sids": [299776], "weight": 0, "undecoded-sids": []}
  }
}
```

**ExaBGP 6.0.0 (New - array)**:
```json
{
  "bgp-ls": {
    "sr-adjs": [
      {"flags": {"F": 0, "B": 0, "V": 1, "L": 1, ...}, "sids": [299792], "weight": 0, "undecoded-sids": []},
      {"flags": {"F": 0, "B": 1, "V": 1, "L": 1, ...}, "sids": [299776], "weight": 0, "undecoded-sids": []}
    ]
  }
}
```

**Changes**:
- Key renamed from `sr-adj` to `sr-adjs`
- Now outputs as array of objects instead of duplicate keys
- Valid JSON (no duplicate keys)

#### 3. Remote Router ID

**ExaBGP 5.x (Old - duplicate keys)**:
```json
{
  "bgp-ls": {
    "remote-te-router-id": "192.0.2.1",
    "remote-te-router-id": "2001:db8::1"
  }
}
```

**ExaBGP 6.0.0 (New - array)**:
```json
{
  "bgp-ls": {
    "remote-router-ids": ["192.0.2.1", "2001:db8::1"]
  }
}
```

**Changes**:
- Key renamed from `remote-te-router-id` to `remote-router-ids`
- IPv4 and IPv6 router IDs merged into single array
- Valid JSON (no duplicate keys)

#### Migration Action

Update your BGP-LS JSON parsers:

```python
# Old 5.x parser
ip_prefix = data['ip-reachability-tlv']  # address only
adj_sid = data['bgp-ls']['sr-adj']  # Only gets last duplicate
router_id = data['bgp-ls']['remote-te-router-id']  # Only gets last duplicate

# New 6.0.0 parser
ip_prefix = data['ip-reachability-tlv']  # Now includes /length
adj_sids = data['bgp-ls']['sr-adjs']  # Array of all SIDs
for sid in adj_sids:
    print(f"SIDs: {sid['sids']}, Flags: {sid['flags']}")
router_ids = data['bgp-ls']['remote-router-ids']  # Array of all IDs
```

---

### Only-to-Customer (OTC) Options Removed

This only concerns a configuration written for a 6.0.0 development snapshot: 5.x has no
`role` block and no OTC attribute, so no 5.x configuration uses either.

#### What Changed

`role { otc disable; }` and the per-route `otc none` are gone, with no deprecation period.
A configuration using either is refused at startup:

```
/etc/exabgp/exabgp.conf:8:13: 'role otc' was removed in 6.0.0: RFC 9234 section 5
says the operator MUST NOT have the ability to modify the Only-to-Customer procedures.
Delete the line; the egress marking is unconditional for IPv4 and IPv6 unicast.
```

#### Why

RFC 9234 section 5 ends with "The operator MUST NOT have the ability to modify the
procedures defined in this section". Those two options were that ability, twice over: one
for a whole neighbour, one for a single route. RFC 9234 prevents route leaks, and a leak
prevention mechanism an operator can switch off is switched off in exactly the deployments
which most need it. The development snapshot already knew it was doing the wrong thing; it logged
`role.otc.disabled ... rfc9234=nonconformant` as it declined to mark.

Refusing the configuration was chosen over ignoring the keyword. Accepting a file and then
doing the opposite of what it says is worse than refusing it, and here the difference is
whether route leaks are prevented.

#### Migration Action

```bash
# Find them
grep -rn 'otc' /etc/exabgp/
```

Delete the `otc disable` line from any `role` block, and the `otc none` from any route.
Nothing replaces them. Egress OTC marking is now unconditional when sending IPv4 or IPv6
unicast to a customer, peer or route-server client. Other address families are untouched,
as the same section of the RFC requires, and an explicit OTC value you set on a route is
still honoured.

If your reason for `otc disable` was that a peer was rejecting marked routes, the fix is on
the peer or in the role you configured, not here: check that `role { local ...; }` describes
the relationship you actually have with that neighbour.

---

### JSON API: What a Parser Has to Change

Outside BGP-LS, UPDATE messages keep their shape, so a program reading unicast, VPN or
FlowSpec routes from 5.x output keeps working. Two keys are added, and three things change
shape: two of them are in other messages, the third in BGP-LS.

**The capabilities of an OPEN are keyed by their name, in API 6.** 5.x keyed a received OPEN by
the capability code (`"1"`, `"65"`) and a sent one by the name, without the code. API 6 uses the
name for both, and the code is inside each capability as `code`. A program on API 4, which
writes the 5.x commands or runs with `exabgp_api_version=4`, is still given the code as key:

```json
"capabilities": {
  "multiprotocol": { "code": 1, "name": "multiprotocol", "families": [ "ipv4/unicast" ] },
  "asn4": { "code": 65, "name": "asn4", "asn4": 1 },
  "extended-message": { "code": 6, "name": "extended-message", "size": 65535 }
}
```

**The `data` of a received NOTIFICATION is its Data field.** For a NOTIFICATION ExaBGP sends
it always was: the octets in hex, with `message` holding the same octets as text. For a
received one 5.x put a display string there instead, so a Shutdown Communication came through as
`Shutdown Communication: "..."` in `message`, and as that text in hex in `data`. Both directions are now the same:

```json
"notification": { "code": 6, "subcode": 2, "data": "0x0B6D61696E74656E616E6365", "message": "\u000bmaintenance" }
```

The first octet of a Shutdown Communication is its length, which is why `message` starts
with `\u000b`.

**A sub-TLV repeated inside a BGP-LS SRv6 End.X or LAN End.X SID is an array** of every
occurrence. 5.x kept the first and lost the others. The other BGP-LS changes are in
[BGP-LS JSON API Changes](#bgp-ls-json-api-changes).

The two added keys:

- **`link-local-next-hop`** on an IPv6 route entry, the second address of an RFC 2545 32
  octet next hop. ExaBGP used to decode it and throw it away, which made a 32 octet next hop
  indistinguishable from a 16 octet one. `next-hop` still means the global address. The key
  is absent when the peer sent 16 octets, so use `.get()`.
- **`enlp-name`** beside the existing numeric `enlp` in an SR Policy tunnel encapsulation.
  `enlp` is still an integer.

See [JSON API Reference](JSON-API-Reference#changed-in-600).

#### Migration Action

```python
# 5.x, a received OPEN
asn4 = message['neighbor']['open']['capabilities']['65']['asn4']

# 6.0.0, sent or received
asn4 = message['neighbor']['open']['capabilities']['asn4']['asn4']

# or by code, which works on both versions for a received OPEN
by_code = {str(value.get('code', key)): value for key, value in capabilities.items()}
asn4 = by_code['65']['asn4']
```

A program which reads the text of a received NOTIFICATION reads `message`; one which reads
`data` gets hex, as it already did for the NOTIFICATIONs ExaBGP sends.

---

### What Changes on the Wire

These change the bytes ExaBGP puts on an existing session with a peer you have not touched.
None of them requires a configuration change, and none is known to break a peer, but they
are the first thing to look at if a session behaves differently after the upgrade, and they
will show up in a packet capture or a diff of your monitoring.

| Change | Why | What you might notice |
|--------|-----|-----------------------|
| Path attributes go out in ascending type order, MP_REACH_NLRI and MP_UNREACH_NLRI first | RFC 7606 5.1 wants MP_REACH_NLRI first, RFC 4271 5 the others in ascending order (AS4_PATH, AS4_AGGREGATOR and OTC included); ExaBGP emitted ORIGIN and AS_PATH first | Attribute order in a capture |
| No attribute is sent twice | RFC 4271 5 | A raw `attribute [ ]` copy of one ExaBGP builds is refused, see [More Routes the Configuration Refuses](#more-routes-the-configuration-refuses) |
| The keepalive interval and the connection retry delay are jittered, by a factor between 0.75 and 1 | RFC 4271 10 | KEEPALIVEs and reconnection attempts come a little earlier than the configured interval |
| The Software Version capability is sent in the current draft format, the version string with no length octet of its own | draft-abraitis-bgp-version-capability | The capability's bytes in a capture. Both formats are accepted from a peer, and an empty or undecodable value is ignored rather than refusing the session |
| A MUP Type 1 Session Transformed route carries its Source Address Length octet, 0 when it has no source | draft-mpmz-bess-mup-safi-05 | The NLRI bytes. The -02 form without it is still accepted |
| An SR Policy route with an IPv4 next hop under AFI 2 is sent with a 4 octet next hop | RFC 9830 2.1 | The next hop length in a capture. Either AFI accepts a 4, 16 or 32 octet next hop |
| An OTC naming a member AS of our confederation is sent as the confederation identifier to peers outside it | RFC 9234 5 | The OTC value an external peer receives |
| Non-transitive IPv6 address specific extended communities (attribute 25) are removed towards external peers | As non-transitive extended communities already were | Those communities no longer reach an EBGP peer |
| AIGP is sent to iBGP peers and confederation members unless `aigp disable;` | RFC 7311 3.3 | See [AIGP Is On by Default for iBGP](#aigp-is-on-by-default-for-ibgp) |
| `teardown` and `disable` send their Cease when Graceful Restart is negotiated | RFC 4486 4 | The peer receives a NOTIFICATION, where the session used to close silently and the peer kept our routes as stale |
| ROUTE-REFRESH, OPERATIONAL and a manual End-of-RIB are only sent to a peer which negotiated them, for its negotiated families | RFC 2918 4, RFC 4760 8, the operational draft | The API answers `error` when no selected peer can take one |
| An announce and a withdrawal of the same family no longer share one UPDATE | RFC 7606 5.1 forbids it | One more UPDATE where both used to travel together. Withdrawals go first, so ordering is preserved, and batching is unchanged |
| The OPEN carries one Capabilities parameter, not one per capability | RFC 5492 4 | Parameter count in a capture. Same capabilities, same order |
| NOTIFICATION subcodes corrected | RFC 4271 6.1 and 6.2 | Different code/subcode pairs in your logs and alerts: 1/3 for an unrecognised message type (5.0.13 already sends it, earlier 5.0 releases sent 1/0), 2/4 for an unrecognised OPEN parameter, and a Bad Message Length now carries the length rather than a sentence |
| A non-zero reserved octet in MP_REACH no longer ends the session | RFC 4760 3 says ignore it | A session which used to reset against certain peers stops resetting |
| A labelled-unicast label stack is bounded by the NLRI length, not by a sentinel value | RFC 8277 2.4: the Compatibility field MUST be ignored | A legal RFC 8277 withdraw used to get a NOTIFICATION and reset the session. If you saw unexplained resets on a labelled or VPN session, this is a likely cause |
| An attribute with a reserved flag bit set keeps its route | RFC 4271 4.3 | Routes which used to vanish from a peer that set a reserved bit now arrive |
| The Graceful Restart Restart State bit is set on the first OPEN a process sends, not on every reconnection | RFC 4724 4.2 allows it only after a restart | A reconnection no longer tells the peer ExaBGP restarted. The `restart` command and a reload which changed the neighbour still set it |
| A labelled unicast or VPN route (SAFI 4, 128) is withdrawn with one Compatibility field of 0x800000 in place of its labels, whatever the Multiple Labels Capability says | RFC 8277 2.4 | 5.x withdrew a route with the labels it was announced with, which a receiver reads as part of the prefix once there is more than one label |
| Sending an UPDATE restarts the keepalive timer | RFC 4271 8.2.2 | A KEEPALIVE only goes out after an interval in which nothing else was sent, where 5.x sent one every interval |
| The Extended Next Hop Encoding capability is not sent when it has no family to list | RFC 8950 4 | 4.2 and 5.0 sent it empty with `nexthop` enabled and no entry for an IPv4 family |
| Flags joined with `+` in a flow `fragment` or `tcp-flags` are OR-ed | A flag named twice is that flag | 5.x added them: `syn+syn` was sent as `rst`, `is-fragment+is-fragment` as `first-fragment` |
| Routes which differ only by `path-information` are one route to a peer which did not negotiate ADD-PATH for the family | RFC 4271 9.2 | The first is sent, another replaces it when it is withdrawn, and the prefix is withdrawn with the last |

#### Migration Action

If you alert on NOTIFICATION code and subcode pairs, review the thresholds. Otherwise
nothing to do; capture a session in staging if you want to see the framing change.

---

### NOTIFICATIONs and Route Refresh

Several NOTIFICATIONs ExaBGP sends now carry what the RFCs define, and route refresh follows
RFC 7313. Nothing here needs a configuration change, but a peer's log, and any monitoring
matching on code, subcode or text, will see the difference.

| Situation | 5.x | 6.0.0 |
|-----------|-----|-------|
| Connection from a peer no neighbour matches | 6/3 Peer De-configured | 6/5 Connection Rejected (RFC 4486 section 4). A neighbour a reload just removed still gets 6/3 |
| No OPEN received in time | 1/1 Connection Not Synchronised, a Message Header Error | 4/0 Hold Timer Expired (RFC 4271 section 8) |
| API process cannot be told the session is up | 6/0, reserved by IANA | 6/8 Out of Resources |
| ROUTE-REFRESH with a subtype other than 0, 1 or 2 | 7/2, from an expired draft, closing the session | Ignored and logged (RFC 7313 section 5) |
| BoRR or EoRR received | Taken for a refresh request: every route we send was replayed | A BoRR marks the peer's routes for that family stale in the adj-rib-in, the EoRR removes those not sent again and withdraws them to the API (RFC 7313 section 4). Routes kept for a Graceful Restart are tracked apart, so neither end marker removes the other's |
| Shutdown Communication received, 129 to 255 octets | Reported invalid | Read (RFC 9003) |
| Shutdown Communication sent with a non-ASCII character | Could raise instead of being sent | UTF-8, cut to 128 octets on a character boundary |

The Data field of a NOTIFICATION holds what the RFCs define: a Bad Message Type carries the type
octet, an Unsupported Version Number the version we support, an Invalid Message Length for a
ROUTE-REFRESH the whole message, and an UPDATE error about an attribute the attribute as received.
The English sentence those used to carry is now only in ExaBGP's log. Where no RFC defines the
field the peer still gets the sentence; with no sentence the field is empty, where it used to
repeat the subcode name.

The names of codes and subcodes in the log and on the API follow the IANA registry, e.g.
"Finite State Machine Error" rather than "State machine error".

Around Graceful Restart, a BoRR from the peer before its End-of-RIB is ignored, and ExaBGP no
longer sends a BoRR before its own End-of-RIB. `rib flush out` only brackets the refresh with
BoRR and EoRR when the peer advertised Enhanced Route Refresh; it used to go by ExaBGP's own
configuration. A ROUTE-REFRESH, BoRR, EoRR or End-of-RIB received for a family we did not
negotiate is ignored, and ExaBGP only sends a ROUTE-REFRESH, an OPERATIONAL message or a manual
End-of-RIB to a peer which negotiated it, for the families negotiated with that peer. The API
answers `error` when no selected peer can take one.

#### Migration Action

If you alert on NOTIFICATION code and subcode pairs, on the text a peer logs, or on the names in
ExaBGP's log or API output, update the patterns. In particular, a stray connection now shows as
6/5 on the peer rather than 6/3.

---

### teardown Takes a Code and a Subcode

The documentation said the number given to `teardown` was the error code. The code always sent
Cease with the number as the **subcode**, so `teardown 6` sent Cease / Other Configuration Change.
One number keeps that meaning, so existing scripts send what they sent before. What changes is
everything 5.x refused or mishandled:

| Command | 5.x | 6.0.0 |
|---------|-----|-------|
| `teardown` | Error | 6/2 Administrative Shutdown |
| `teardown 4` | 6/4 Administrative Reset | Unchanged |
| `teardown 6` | 6/6 Other Configuration Change, not code 6 | Unchanged |
| `teardown 3 1` | Error | 3/1, any code and subcode from 0 to 255 |
| `teardown 2 "[TICKET-1] upgrade, back in 2h"` | Error | 6/2 with the text as the RFC 9003 Shutdown Communication |
| `teardown 300` | Session closed without a NOTIFICATION | Refused with an error |

Two numbers are the code and the subcode, for anyone testing how another implementation reacts; a
value IANA does not assign is logged as a warning. Text after the numbers is the Shutdown
Communication for 6/2 and 6/4 (UTF-8, cut to 128 octets) and the Data field for anything else.
Quote it if it starts with a digit, or it is read as a number.

#### Migration Action

None if your scripts pass one number. If you followed the old documentation and wrote
`teardown 6` meaning code 6, you got 6/6 then and still do.

---

### Only prefix-limit May Follow a Family

A family line accepted anything after the SAFI and ignored it. Now only `prefix-limit N` may
follow (see [Prefix Limit per Family](#prefix-limit-per-family)), so `ipv4 unicast foo;` is a
configuration error.

#### Migration Action

```bash
exabgp configuration validate /etc/exabgp/exabgp.conf
```

Delete whatever follows the SAFI on any line it reports.

---

### ttl-security Now Actually Runs on IPv4

If you have `incoming-ttl` configured, read this. On 5.0.13 and earlier the IPv4 inbound TTL
check was not installed on any platform. ExaBGP asked Python's `socket` module for the
`IP_MINTTL` option by name, CPython exports that constant on no platform, and the failed
lookup was swallowed. So the session came up, nothing was logged, and no arriving packet was
checked against the minimum. IPv6 used a hardcoded `IPV6_MINHOPCOUNT` and did work, which is
why the same neighbour block protected the IPv6 session and not the IPv4 one.

6.0.0 takes the option number from the kernel headers and installs the check on Linux and
FreeBSD. macOS has no such option, so ExaBGP logs
`ttl-security.inbound.unavailable` and brings the session up without the inbound half rather
than refusing to start.

Two related fixes change behaviour for the same configuration:

- A session ExaBGP opens now installs `incoming-ttl`. It never did before, so every session
  this side initiated had no inbound check whatever you configured.
- A session the peer opens now gets `outgoing-ttl`. Before, the listening socket set the
  sending TTL to the `incoming-ttl` minimum instead, which accepted sockets inherited. For
  the usual `incoming-ttl 255` that is the same value, so a working GTSM pair does not change.

The minimum is also no longer set on the listening socket. That socket is shared by every
neighbour listening on the same address and port, so whichever neighbour was configured last
decided the minimum for all of them, and a connection reaching the global listener was not
checked at all. `incoming-ttl` is now checked on each accepted connection once it is matched to
its neighbour, against that neighbour's own value (RFC 5082 3). On Linux the TTL of the
connection's SYN is read back from the kernel and a connection below the minimum is closed.
FreeBSD keeps no SYN, so there the listening socket carries the minimum when every neighbour
which can connect to it asks for the same one, which checks the handshake; when they differ,
or one asks for none, it carries none, ExaBGP warns `listener.ttl.minimum.unset`, and only the
segments after the handshake are checked. A neighbour no longer needs a listening address of
its own to get its own minimum.

#### Migration Action

```bash
# After starting 6.0.0, look for the platform warning
grep 'ttl-security.inbound' /var/log/exabgp.log
```

If it fires, that host has no IPv4 GTSM and never did. Decide whether you need a packet
filter in front of it. If it does not fire, GTSM is now enforcing for the first time, so
confirm the peer really does send with a TTL at or above your minimum: a peer further away
than you thought will now fail to establish where it used to work.

If several neighbours share a listening address with different `incoming-ttl` values, each one
is now held to its own value where they all used to get the last one configured, so check the
neighbours whose minimum went up.

---

### FlowSpec Rules Match One Address Family

A flow route is either IPv4 (RFC 8955) or IPv6 (RFC 8956), so all its source and destination
prefixes must be of the same family. 5.x did not check, and changed the rule rather than refusing it:

| You wrote | 5.x announced | 6.0.0 |
|-----------|---------------|-------|
| `source 10.0.0.0/24; destination 2001:db8::/32;` in a `match` block, or `flow route ...` on the API | `source 10.0.0.0/24` alone: the rule matched every destination | Refused |
| `destination 10.1.0.0/24; destination 2001:db8::/32;` | One rule holding both prefixes | Refused |
| `announce ipv4 flow source 10.0.0.0/24 destination 2001:db8::/32 discard` | An IPv6 prefix inside an IPv4 flow NLRI | Refused |
| `announce ipv4 flow destination 2001:db8::/32 discard` | An IPv6 prefix inside an IPv4 flow NLRI | Refused |
| `destination 10.1.0.0/24; flow-label 2013;` | Type 13 in an IPv4 NLRI, which the peer treats as malformed | Refused |
| `destination 2001:db8::/32; dscp 46;` | Type 11 with the value 46, under the IPv4 keyword | Refused, use `traffic-class`, the IPv6 name of type 11, read as the six bit DSCP (RFC 8956 3) |
| `destination 2001:db8::/32; fragment dont-fragment;` | A Don't Fragment bit IPv6 does not have | Refused |
| `destination 2001:db8::/32; protocol tcp;` | Type 3, the same as `next-header` | Still accepted |

The first row is the dangerous one: a `discard` meant for traffic to one IPv6 network became a
`discard` of everything from `10.0.0.0/24`. The refusal names the line and both prefixes:

```
destination-ipv6 2001:db8::/32/0 cannot be combined with source-ipv4 10.0.0.0/24, a flow route matches one address family
```

#### Migration Action

```bash
# A configuration holding a mixed rule no longer loads; this finds it
exabgp configuration validate /etc/exabgp/exabgp.conf
```

Split each mixed rule in two, one per family. If your program sends flow routes over the API,
check the answer to each announce: a mixed rule now gets an error where 5.x said it succeeded, and
a program which ignores the answer will simply be missing the rule.

---

### IPv6 FlowSpec Redirect

The IPv6 route-target redirect of RFC 8956 section 6.1 could not be configured on 5.x:
`redirect [2001:db8::1]:100;` was a syntax error. The code behind it also encoded the wrong
community (type 0x0002, a plain route-target, rather than 0x000d) in the wrong attribute (16
rather than 25), and set the address as the route's next-hop. 6.0.0 fixes all four, so the
syntax is new rather than changed.

What an API program receives changes for the IPv6 extended community:

| Received community | 5.x JSON `string` | 5.x text encoder and logs | 6.0.0, JSON and text |
|--------------------|-------------------|---------------------------|----------------------|
| type 0x000d, RFC 8956 | `""` (empty) | `0x000D2001...0064` (hex) | `redirect [2001:db8::1]:100` |
| type 0x800b, pre-RFC draft | `0x800B2001...0064` (hex) | `0x800B2001...0064` (hex) | `0x800B2001...0064` (hex) |

#### Migration Action

The text encoder of 5.x printed both values as hex. On 6.0.0 the RFC 8956 value reads
`redirect [<address>]:<number>`, the address in brackets, and the draft 0x800b value is still
hex. A JSON program gains a `string` where it used to get an empty one.

---

### Route Targets with a Four Octet AS

A route target or route origin names its global administrator as a two octet AS, an IPv4
address, or a four octet AS: types 0x00 and 0x01 of RFC 4360, and 0x02 of RFC 5668. 5.x only
knew the first two, and sent anything which was not a two octet AS as an address:

| Written | 5.x on the wire | 6.0.0 on the wire |
|---------|-----------------|-------------------|
| `target:4200000000:100` | `target:250.86.234.0:100` (type 0x01) | `target:4200000000:100` (type 0x02) |
| `target:120000L:123` | `target:0.1.212.192:123` (type 0x01) | `target:120000:123` (type 0x02) |
| `origin:130000:1234` | type 0x01, the address 0.1.251.208 and the number 1234 | `origin:130000:1234` (type 0x02) |
| `target:65001:100`, `target:192.0.2.1:100` | unchanged | unchanged |

#### Migration Action

```bash
# route targets and origins with an AS above 65535, or an L suffix
grep -rnE '(target|origin):([0-9]{6,}|[0-9]+L):' /etc/exabgp/
```

For each, check what the receiving router imports. If it was configured to match the address
5.x sent by mistake, it needs the real route target now.

---

### FlowSpec Redirect to an IP Address

draft-ietf-idr-flowspec-redirect-ip replaced draft-simpson-idr-flowspec-redirect, and 6.0.0 uses it
by default. Simpson put the address in the MP_REACH_NLRI next hop, which RFC 8955 section 4 says
MUST be empty for a flow route; the IETF draft carries it in an extended community instead.

| Written | 5.x | 6.0.0 |
|---------|-----|-------|
| `redirect <ip>` | Simpson: next hop `<ip>`, flag community | IETF community (0x010C, or 0x000C for IPv6), empty next hop |
| `copy <ip>` | Simpson, with copy | IETF community with the copy bit, empty next hop |
| `redirect-to-nexthop <ip>` | Simpson flag only, the address silently ignored | Same as `redirect <ip>` |
| `redirect-to-nexthop` (bare) | Simpson flag | Unchanged; also `redirect-to-nexthop-simpson` |
| `redirect-simpson <ip>`, `copy-simpson <ip>` | not accepted | The 5.x bytes |
| `redirect-to-nexthop-ietf <ip>` | IETF community | Unchanged |

On the API side, `extended-community [redirect-to-nexthop-ietf <ip>]` and
`[copy-to-nexthop-ietf <ip>]` can now be written, and the JSON `string` of the copy form no longer
ends in "(with copy)", so it can be sent back as it is received.

#### Migration Action

`redirect <ip>` and `copy <ip>` log one warning per process naming the `-simpson` spelling. If a
router only understands the Simpson draft, write `redirect-simpson <ip>` or `copy-simpson <ip>` for
it; otherwise nothing to do.

---

### Routes of a Process Which Exits Are Withdrawn

In 5.x a process which announced routes and then died left them announced, with nothing
left to withdraw them: a crashed DDoS detector kept its blackholes up (issue #304). In 6.0.0,
when a process using the 6.0 commands (API 6) exits, the routes it announced are withdrawn
from every neighbor. A process using the commands of 4.x and 5.x (API 4) keeps its routes, as
before, so a 5.x helper which announces and exits works unchanged. A process which never sent
a command showing its version has its routes withdrawn. The API version is
`exabgp.api.version` when set, otherwise detected from the first command of each process, and
an explicit `on-exit keep;` or `on-exit withdraw;` always wins. ExaBGP logs, when a process
exits, whether its routes were kept or withdrawn and why.

When the routes are withdrawn:

- It happens when the process is respawned too: the new process starts with nothing
  announced and announces its routes again, so they flap once.
- If the process had replaced a route from the configuration with one for the same prefix,
  the configured route is announced again.
- Routes sent from the CLI are never withdrawn this way.

#### Migration Action

A helper still using the 5.x commands needs nothing. A process using the 6.0 commands which
announces its routes and exits on purpose, or one whose routes must survive a respawn, needs:

```ini
process announcer {
    run /etc/exabgp/announce.py;
    encoder text;
    on-exit keep;
}
```

`exabgp migrate conf -f 5 -t main` writes `on-exit keep;` in every process block which does
not set `on-exit`, because `--wrap-api` moves the helper to API 6 through the
`exabgp migrate api` bridge. Remove it from a process whose routes should go when it dies.

See [When a Process Exits](Process#when-a-process-exits-600).

---

### AS_SET and AS_CONFED_SET Are Treated as Withdrawn

RFC 9774 deprecates both AS_PATH segment types. A route received with either in its AS_PATH,
or in the AS4_PATH of a peer without four octet AS support, is now treated as withdrawn, as
RFC 7606 describes: the API sees a withdrawal where 5.x passed on an announcement.

#### Migration Action

A route collector, or anything else which wants to see these routes, adds to the neighbor:

```ini
as-set accept;
```

Routes ExaBGP sends are unchanged: a set is sent when a route is written with one.

---

### AS Paths Print the Way the Configuration Writes Them

5.x printed an AS_SEQUENCE in `( )` and an AS_SET in `[ ]`, the other way round from the
configuration, so a route shown by ExaBGP and given back to it swapped the two. 6.0.0 prints
them as the configuration writes them:

| Path | 5.x printed | 6.0.0 prints |
|------|-------------|--------------|
| AS_SEQUENCE 65001 65002 | `( 65001 65002 )` | `[ 65001 65002 ]` |
| AS_SET 65003 | `[ 65003 ]` | `( 65003 )` |
| AS_CONFED_SEQUENCE 65010 | `{( 65010 )}` | `confed-sequence [ 65010 ]` |
| AS_CONFED_SET 65011 | `{[ 65011 ]}` | `confed-set [ 65011 ]` |

The configuration now reads the confederation segments with those keywords. The `{ }` form
the parser used to claim never worked, as braces delimit sections of the configuration. A
segment must close with the bracket which opened it, and can not be empty (`as-path [ ]`
alone is the empty path).

#### Migration Action

Scripts which parse the text form of a route's `as-path` are affected. In the JSON, the
`element` of a confederation segment is now `as-confed-sequence` or `as-confed-set`, where 5.x
called both `as-sequence`; `as-sequence` and `as-set` are unchanged.

---

### Routes from an EBGP Neighbour Must Start with Its AS

A route received from an EBGP neighbour whose AS_PATH does not start with that neighbour's AS
is treated as withdrawn (RFC 4271 6.3, and RFC 8955 6 for flow routes). 5.x accepted it. A
route server does not put its own AS in the path of the routes it passes on, so every route
it sends fails this check.

#### Migration Action

On the neighbour of a route server, and of anything else which does not prepend:

```ini
neighbor 192.0.2.1 {
    enforce-first-as false;
}
```

---

### Attributes an EBGP Neighbour May Not Send

LOCAL_PREF, ORIGINATOR_ID and CLUSTER_LIST received from an EBGP neighbour are discarded and
the rest of the UPDATE is processed, as RFC 7606 7.5, 7.9 and 7.10 require. The API no longer
shows `local-preference`, `originator-id` or `cluster-list` on those routes. A neighbour in
another Member-AS of our confederation is not EBGP for this purpose and keeps them.

The Tunnel Encapsulation attribute of RFC 9012 is removed from the UPDATEs an EBGP neighbour
sends, as its section 11 requires. `tunnel-encapsulation` on the neighbour decides:

| Value | Effect |
|-------|--------|
| `auto` (default) | removed from an EBGP neighbour's routes, kept from an IBGP one or another Member-AS of our confederation |
| `accept` | always kept |
| `filter` | always removed, IBGP included |

#### Migration Action

If an API program uses the Tunnel Encapsulation attribute from an EBGP neighbour, add
`tunnel-encapsulation accept;` to that neighbour. The three other attributes have no option:
the RFC leaves none, and a value set by another AS means nothing in ours.

---

### Labelled Routes Carry One Label Unless the Peer Takes More

A labelled unicast or VPN route configured with more than one label is sent with its first
label only, unless both ends sent the Multiple Labels Capability of RFC 8277, and never with
more labels than the peer said it can take. 5.x sent the whole stack, which a peer without the
capability reads as part of the prefix: a prefix too long for its family is an error, which
RFC 8277 section 7 expects to reset the session, and a short one becomes a different, longer
route than the one announced.

#### Migration Action

Nothing if your routes carry one label. If they carry a stack and the peer supports RFC 8277,
tell it ExaBGP does too:

```ini
neighbor 192.0.2.1 {
    capability {
        multiple-labels 3;
    }
}
```

The number, 2 to 255, is sent in the capability for every labelled family of the neighbour.
The capability is off by default.

A withdrawal carries no label stack at all: RFC 8277 2.4 puts one Compatibility field of
0x800000 in place of the labels, whether or not the Multiple Labels Capability was sent, and
6.0.0 withdraws a labelled unicast or VPN route that way. 5.x withdrew it with the labels it
was announced with.

---

### FlowSpec: No Next Hop, and Rules Which Cannot Match

- A flow route is sent with a next hop length of 0, as RFC 8955 section 4 asks, unless it
  carries the draft-simpson redirect-to-next-hop community, which needs one.
- The IPv6 flow label is always encoded in four octets (RFC 8956 3.7).
- A flow route matching an ICMP type or code together with a port is not announced, and a
  warning is logged: no packet carries both (RFC 8955 4.2). 5.x sent it, and it matched
  nothing on the router either.
- A flow route with no match at all is refused, on the API (`announce flow route discard`,
  `announce ipv4 flow discard`) and in the configuration (`flow { route discard; }`). 5.x
  sent it: a flow route with no component matches every packet, so its `discard` or
  `rate-limit` applied to all the traffic the peer forwards. The `route { }` block already
  refused it.

#### Migration Action

After the upgrade, look in the log for the warning about ICMP and ports: each one is a rule
which never filtered anything, so the intent behind it needs another look. A helper which
announced a flow route with no match now gets `error`: give the route the match it was
meant to have.

---

### Routes Passed from One Neighbour to Another

A route received from one peer and sent on to another neighbour now honours the RFC 1997
communities NO_EXPORT, NO_ADVERTISE and NO_EXPORT_SUBCONFED, loses its non-transitive
extended communities when it goes to another AS (RFC 4360), and is sent under an ADD-PATH
identifier ExaBGP chose rather than the one it arrived with (RFC 7911). Routes from the
configuration or the API are not affected: a configured `community no-export` still goes
to an EBGP neighbour, as you asked.

#### Migration Action

None, unless you relied on ExaBGP passing on a route its communities told it to keep.

---

### SR Policy Routes Need a Route Target or NO_ADVERTISE

RFC 9830 4.2.1 has a receiver treat an SR Policy update as withdrawn unless it carries the
NO_ADVERTISE community or a Route Target in IPv4-address format, and a Tunnel Encapsulation
attribute with at least one sub-TLV. 5.x sent SR Policy routes with neither marker, and the
`sr-policy` statement ignored any `community` or `extended-community` written on it, so a peer
following the RFC dropped every SR Policy route it received from ExaBGP. 6.0.0 reads both, and
refuses an `sr-policy` route which has neither:

```
an SR Policy update with neither the NO_ADVERTISE community nor a Route Target in IPv4-address format (RFC 9830 4.2.1): an sr-policy route needs at least one sub-TLV, and community [ no-advertise ] or extended-community [ target:<ipv4>:<number> ]
```

A received SR Policy update missing either is treated as withdrawn, and the API sees a
withdrawal.

Over EBGP there is a second step. The default `tunnel-encapsulation auto` removes the Tunnel
Encapsulation attribute from an EBGP neighbour's UPDATEs (RFC 9012 11, see
[Attributes an EBGP Neighbour May Not Send](#attributes-an-ebgp-neighbour-may-not-send)), and an
SR Policy route without it is treated as withdrawn, so SR Policy received from an external peer
only reaches the API with `tunnel-encapsulation accept;` on that neighbour.

#### Migration Action

Add the Route Target the headend imports, or `community [ no-advertise ]`, to each `sr-policy`
route:

```
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;
    tunnel-encapsulation accept;
    family {
        ipv4 sr-policy;
    }
    announce {
        ipv4 {
            sr-policy distinguisher 0 color 100 endpoint 10.1.1.1 next-hop 192.0.2.2 preference 100 binding-sid mpls 24000 segment-list weight 1 segment type-a mpls 16001 extended-community [ target:192.0.2.2:100 ];
        }
    }
}
```

`tunnel-encapsulation accept;` is only needed to receive SR Policy from an EBGP neighbour.

---

### More Routes the Configuration Refuses

Each of these was accepted by 5.x and put on the wire something a peer following the RFC
discards, or something ExaBGP already builds itself. They are now refused when the
configuration loads, so `exabgp configuration validate` finds them all.

| You wrote | 5.x | 6.0.0 | What to write |
|-----------|-----|-------|---------------|
| A second `destination` or a second `source` in one flow route | Sent with the component twice | Refused, in the configuration and from the API, 5.0 commands included: RFC 8955 4.2 allows each component type once. A received one is treated as withdrawn | One flow route per destination or source prefix |
| A `next-hop` which is an address of the peer the route is sent to | Sent | Refused (RFC 4271 5.1.3). From the API, that peer is skipped with a warning and the other selected peers still get the route; the command fails only when no selected peer can take it. A peer of a passive range is checked when it connects: a route of the range whose next hop is its address is not sent to it, with a warning | The address of the router the peer should forward to, often `self` |
| `attribute [ 0x0e ... ]`, `0x0f`, `0x11` or `0x12` (MP_REACH_NLRI, MP_UNREACH_NLRI, AS4_PATH, AS4_AGGREGATOR) | Sent next to the one ExaBGP builds, so twice, or AS4_PATH between four octet speakers where RFC 6793 4.1 forbids it | Refused | Delete it, ExaBGP builds these from the route |
| `aigp 18446744073709551615` | Sent | Refused: RFC 7311 3.2 has a receiver discard the maximum, and ExaBGP now discards it on receipt | A value up to 18446744073709551614 |
| An `l2info` extended community with a control flag other than C (2) or S (1) | Sent with the extra bits | Refused (RFC 4761 3.2.4, the other bits must be zero) | A control value from 0 to 3 |
| A MUP Type 1 Session Transformed route with TEID 0, or a Type 2 with a TEID of 0 and a non-zero length | Sent | Refused: the MUP draft makes TEID 0 malformed | A non-zero TEID |
| A `mup-isd` or `mup-t1st` prefix longer than its address, `mup-isd 10.0.1.0/255`, or of the other family | Sent | Refused (draft-mpmz-bess-mup-safi-05 3.1.1 and 3.1.3) | A prefix of the route's family, up to /32 for IPv4 and /128 for IPv6 |
| A flow `fragment` given as a number which sets a bit the family does not define, `fragment 255` | Sent with the reserved bits set, and `fragment 256` as two octets | Refused (RFC 8955 4.2.2.12, RFC 8956 3.6) | The flag names, or a number made of 1, 2, 4 and 8 (no 1 for IPv6) |
| A link-local `next-hop` on a neighbour with `outgoing-ttl` above 1 | Sent | Refused, in the configuration and from the API (draft-ietf-idr-linklocal-capability 4) | A global next hop |
| An `sr-policy` with a second `preference`, `binding-sid`, `priority`, `policy-name` or `candidate-path-name`, a `binding-sid mpls` label from 0 to 15, or `endpoint-behavior` lengths totalling more than 128 | SR Policy is new in 6.0.0 | Refused (RFC 9830 2.4, 2.4.2 and 2.4.4.2.4) | One of each, a label from 16, lengths within 128 bits |

The refusal of a second destination names both prefixes, and the others say what is wrong:

```
destination-ipv4 10.1.0.0/24 cannot be added to destination-ipv4 10.0.0.0/24, a flow route matches one destination and one source prefix at most, the type is present once
prefix length 255 is past the 32 bits of an ipv4 address
fragment 255 sets a reserved bit, the fragment bits are 0x0f (dont-fragment is-fragment first-fragment last-fragment)
route 2001:db8:100::/48: next-hop fe80::1 is link-local and can not reach the multihop peer 2001:db8::1
Preference sub-TLV may appear only once
```

#### Migration Action

```bash
exabgp configuration validate /etc/exabgp/exabgp.conf
```

An API helper announcing flow routes or routes to several peers reads the answer to each
command: a second destination now gets `error`, and a next hop which is one peer's address gets
a warning for that peer.

---

### AIGP Is On by Default for iBGP

RFC 7311 3.3 enables AIGP by default between iBGP peers and between members of a
confederation. 5.x sent the attribute there but discarded it on receipt. With `aigp` left unset
in the `capability` block, 6.0.0 sends and accepts AIGP towards iBGP peers and members of our
confederation, and still not towards external peers. `aigp disable;` now stops it being sent as
well as received, and an AIGP received on a session where it is disabled is logged. An unset
`aigp` is no longer printed as `aigp disable`.

#### Migration Action

An API program on an iBGP session may now see `aigp` on received routes. If you do not want
AIGP exchanged with an iBGP peer, set `aigp disable;` in its `capability` block.

---

### A Peer Connecting Again, and Connection Collisions

A peer which advertised Graceful Restart and connects again while its session is established
replaces that session, as RFC 4724 4.2 describes, once the new connection has sent an OPEN the
session would accept. The old session is closed without a NOTIFICATION and the peer's routes
are kept as stale until its End-of-RIB. Before 6.0.0 the new connection was refused. A
connection which never sends a valid OPEN changes nothing, so a stray SYN from the peer's address
can not reset the session. ExaBGP sends its own OPEN first on such a connection, and on one held
in a collision, so a peer waiting for it does not stall. When the peer restarts again before
its End-of-RIB, the routes still stale from the previous restart are deleted rather than kept.

A connection collision in OpenSent is decided once the OPEN of the new connection is read, by
comparing BGP Identifiers and then AS numbers when the identifiers are equal (RFC 4271 6.8,
RFC 6286 2.3). Before 6.0.0 every new connection replaced ours.

End-of-RIB is recognised from the message as the peer sent it, the Partial bit included, so an
UPDATE left empty after ExaBGP discarded its content no longer ends a Graceful Restart early.

#### Migration Action

None. A peer which used to see its reconnection refused now gets its session back.

---

### What the API Is Given for Received Routes

These change what an API program reads, for UPDATEs from a peer you have not touched.

| Change | 5.x | 6.0.0 |
|--------|-----|-------|
| Extended community types which share a class with an unrelated one (Source AS, BGP Data Collection, L2VPN Identifier, Route Aggregation) | Read as a traffic mark, redirect or rate, and a value that reading could not decode withdrew the route | Decoded by their whole type, ignoring only the transitive bit: shown as hex, the route kept |
| Redirect to an IPv4 address (0x8108) | Not decoded | Decoded; `redirect:<ipv4>:<n>` and `redirect:<large asn>:<n>` build the 0x8108 and 0x8208 forms |
| Redirect in the four octet AS form (0x8208) with an AS below 65536 | `redirect:<asn>:<n>`, which reads back as 0x8008 | `redirect:<asn>L:<n>` (RFC 8955 7.4), which reads back as itself; the flow `redirect <asn>L:<n>` action builds it |
| BGP-LS Protocol-ID 4 and 5 | 227 used for Static | 4 is Direct and 5 Static (RFC 9552); 227 is kept for freertr |
| A malformed NLRI inside a correctly framed BGP-LS NLRI | Session reset | That NLRI skipped, in MP_REACH_NLRI and MP_UNREACH_NLRI |
| BGP-LS SRv6 Capabilities O flag, Link Protection Type flags, one octet IGP metric, three octet labels, OSPF Adj-SID SID, empty SR-Algorithm | Read from the wrong bit or length | The O flag 0 or 1 from the right bit, the protection flags in their RFC order, the metric without its top two bits, labels as 20 bits, the SID by its length, and `[]` where `[0]` was invented |
| MUP route types and architectures the draft does not define | Passed to the API | Ignored |
| A malformed MUP route, SRv6 Service TLV, PMSI Tunnel of an undefined type or identifier size, more labels than we announced, an AIGP at its maximum | Session reset, or accepted | The route withdrawn or skipped, or the attribute discarded, as the RFC asks |
| A 12 octet VPLS NLRI (BGP-AD, RFC 6074) | Session reset | Skipped. Any other VPLS NLRI shorter than 17 octets resets the session with 3/10 (RFC 7606 5.3) |
| A malformed NEXT_HOP in an UPDATE whose routes are all in MP_REACH_NLRI | The routes withdrawn | The NEXT_HOP ignored, the routes kept: they carry their own next hop (RFC 4760 3) |
| AS_CONFED_SEQUENCE or AS_CONFED_SET segments from an EBGP neighbour, no confederation configured | Accepted | The routes treated as withdrawn (RFC 5065 5). Internal neighbours unchanged |
| An UPDATE with a malformed attribute, or whose routes are withdrawn for a missing mandatory attribute or a rejected AS_PATH | Logged at debug level, or not at all | One error line, `update.malformed`, with the reason, the NLRI and the UPDATE in hex (RFC 7606 6) |
| An MCAST-VPN route whose Originating Router's IP is neither 4 nor 16 octets | Session reset, or accepted | Refused (RFC 6515) |
| An attribute with the Partial bit set | An ORIGIN with it set was treated as withdrawn | The Partial bit is ignored on receipt (RFC 7606 3(c)) |

#### Migration Action

A program which keys on BGP-LS `protocol-id` 227 for static routes, or on one of the BGP-LS
values above, needs updating. A program which matched the traffic actions of a received
extended community no longer sees the look-alike types as actions.

---

### Smaller Changes to What Is Accepted

| Change | 5.x | 6.0.0 |
|--------|-----|-------|
| The AS of a peer which sent the four octet AS capability | The capability only when the OPEN's My Autonomous System field is AS_TRANS | Always the capability (RFC 6793 4.1). A peer whose two fields disagree is checked against `peer-as` by the capability |
| A BGP Prefix-SID without a Label-Index TLV on a labelled unicast route | Kept | Discarded, the route kept (RFC 8669). Other families unchanged |
| An OPERATIONAL message too short for its own header | 5/0 | 1/2 Bad Message Length, from the header check |
| An OPEN with octets after its Optional Parameters | The extra octets ignored | Refused with 2/0 OPEN Message Error (RFC 4271 4.1) |
| An IPv4 route with an IPv6 next hop | Accepted when both OPENs listed the family in the Extended Next Hop capability, refused with a NOTIFICATION otherwise | Accepted when our OPEN listed it, whatever the peer's (RFC 8950 4). What we send still needs both |
| An API route, EOR or route-refresh for a family no selected peer carries | `done`, and nothing sent | `error`, with the family named. A selector which takes in one peer carrying the family still gets `done` |
| A route sent to an external peer whose AS_PATH does not start with our AS, `as-path [ ]` included | Sent, nothing said | Still sent as given, with a warning in the log (RFC 4271 5.1.2) |

No action is needed for any of these unless a peer was relying on the old behaviour. A helper
which announced to every peer whatever their families now gets `error` for a family none of
them carries: select the peers which carry it, or add the family to them.

---

### What 5.x Accepted and Did Not Do

Every configuration and API command of the 4.2 and 5.0 tests was replayed against 6.0.0, and
what reached the peer compared. Most behave as they did. The ones below do not, because 5.x
accepted them and then did something other than what they say, often nothing at all: 6.0.0
does what they say, or refuses them so the mistake shows.

| You wrote | 5.x | 6.0.0 | What to write |
|-----------|-----|-------|---------------|
| `multi-session;` on a neighbour with several families | One session carrying every family, the draft capability sent twice and naming no capability | One session per family, each advertising its own family alone, as the multisession draft intends | Nothing, but expect one TCP session per family from the same address, and a peer which accepts them |
| `router-id 10.0.0.1 local-as 65000;` on one line | The router-id, the rest of the line ignored, so the local-as was lost | Refused: `'local-as' follows the value of router-id, which ends before it` | `router-id 10.0.0.1;` and `local-as 65000;`, one per line |
| `source-interface` with a name longer than 15 characters | Accepted, the `<...>` placeholder of the documentation included | Refused, no interface name can be that long (IFNAMSIZ) | The name of a real interface |
| `attributes ... nlri ...` in a `static` block | Nothing announced | Each prefix announced with those attributes, as the API command of the same words does | Delete the line if you did not mean to announce them |
| `announce ipv4 mpls-vpn ...` or `announce ipv6 mpls-vpn ...` on the API | Packed in the unicast NLRI field, where the peer read the label and the route distinguisher as part of the prefix | A VPN route, SAFI 128, as `announce route ... rd ... label` sends | Nothing |
| `split /25` in `announce ipv4 <family> ...` or `announce ipv6 <family> ...` | Accepted and ignored, the prefix sent whole | The more specifics, as `announce route ... split` always did | Remove `split` to keep sending the prefix whole |
| `path-information` with no value | Ignored | Refused, in the configuration and on the API | `path-information <id>`, or nothing |
| `next-hop` given twice in an API command | The first for IPv4 unicast, the last for the multiprotocol families | The first, for every family | One `next-hop` |
| A link-local next-hop (`fe80::...`) on the API, without the link-local next-hop capability | Sent, where RFC 2545 wants a global address | Refused | A global next-hop, or `link-local-nexthop enable;` in the `capability` block |
| A VPN route announced on the API without a `label` | Sent with no label field, so the peer read the route distinguisher as the label | Refused; a withdrawal without a label carries the RFC 8277 Compatibility field | Give the route its label |

The text encoder of API 4 also writes an operational advisory as its message, where 5.0 wrote
the representation of Python bytes: `advisory "b'a message'"`.

#### Migration Action

```bash
# the configuration lines refused now
exabgp configuration validate /etc/exabgp/exabgp.conf

# lines which change what is announced without being refused
grep -rnE 'multi-session|^\s*attributes .* nlri ' /etc/exabgp/
```

For an API helper, read the answer to each command: a command 5.x answered `done` and then
ignored may now get an error, and a helper which ignores the answer just misses the route.

---

### Templates Give Defaults

A template gives the neighbors inheriting it their defaults, and what a neighbor says itself
wins. ExaBGP 5.x did the opposite: when a template and a neighbor inheriting it both set a
value, the template's was used and the neighbor's discarded without a word.

```
template {
    neighbor edge {
        hold-time 60;
    }
}

neighbor 192.0.2.1 {
    inherit edge;
    hold-time 30;   # 5.x: 60, the template's; 6.0.0: 30
    ...
}
```

With several templates, what is set first wins: the neighbor, then each template in the order
`inherit` lists them, a template's own values before those of the templates it inherits. 5.x
let the last template listed win, and ignored an `inherit` inside a template. A template is now
found wherever it is written, where 5.x ignored one written below the neighbor, and inheriting a
template which does not exist logs a warning:

```
inherit edge-typo: no template has this name, nothing is inherited
```

Lists add up as before: the routes, families and API processes of a neighbor and its templates
are all kept, the neighbor's first.

#### Migration Action

Look for a value set both in a template and in a neighbor using it. A configuration written for
5.x which relied on the template winning, by accident or not, now uses the neighbor's value.

---

### Configuration Mistakes Which Are Now Refused

Each of these loaded with 5.x and lost or misread what was written. They are refused when the
configuration loads, with the line, the column and the reason, so `exabgp configuration
validate` finds them all.

| You wrote | 5.x | 6.0.0 | What to write |
|-----------|-----|-------|---------------|
| A `}` which closes no section | The rest of the file was not read | Refused | Remove it |
| A section not closed at the end of the file | Closed as if the file said so | Refused | Add the `}` |
| `process {`, `process a b {`, `process p$ {` | A process called `{`, `a`, or `p$` | Refused | A name of letters, digits, `.`, `-` and `_` |
| `neighbor 127.0.0.1 extra {`, `capability x {` | The extra word ignored | Refused | Remove the word |
| `api { processes [ undefined ]; }`, or a `processes-match` matching no process | The neighbor loaded and told no program anything | Refused, and a reload refused for it keeps what was running | Define the process, or correct the name |
| `family { ipv4 unicast; all; }` | Every family | Refused | `all` alone, or the families |
| `route 10.0.0.0/x` | The host route 10.0.0.0/32 | Refused | A mask which is a number |
| A prefix of the other family in `announce { ipv4 { ... } }` or `ipv6`, or mixed in `attributes ... nlri` | A route of the block's family no one could show; in `nlri`, `10.0.0.0/24` sent as a00::/24 | Refused | Each prefix in its own family |
| A word `bgp-prefix-sid` does not expect | Skipped | Refused | `[ <index> ]` or `[ <index>, [ ( <base>,<size> ) ... ] ]` |
| A word after the sub-TLVs of an `sr-policy` | Dropped, a `med 5` included | Refused | Only sub-TLVs, `community` and `extended-community` |
| `port 80&` | `port 80` | Refused (it was in brackets only) | `port 80` |
| An rd on an `announce ipv4 flow` line | A flow route carrying an rd, which no statement printed back | Refused | `announce ipv4 flow-vpn` |
| `origin egp;` in the `l2vpn` section, outside a `vpls` route | Added to the last route read, a static one included | Refused | The attribute inside the `vpls` route |
| A route with two `next-hop` | The first kept, the second dropped | Refused, as any attribute given twice; an API command keeps the first and logs the other | One `next-hop` |
| Two `family` blocks giving one family two prefix limits | The last block's limits replaced the others | Refused | One limit |
| `ab"cd"` | `abcd` | Refused | `"abcd"` |
| An operational message with a word it does not name | The word dropped | Refused; an advisory of several words is quoted | The values the message takes |

#### Migration Action

```bash
exabgp configuration validate /etc/exabgp/exabgp.conf
```

---

### Configuration Lines Read Differently

These still load, and do what they say where 5.x did something else:

| You wrote | 5.x | 6.0.0 |
|-----------|-----|-------|
| `adj-rib-in;`, `adj-rib-out;`, `manual-eor;`, `shutdown;`, `software-version;`, `md5-base64;` | False | True: a boolean given alone is true, as `passive;` and `respawn;` always were |
| `add-path { all; }` | ADD-PATH for no family | ADD-PATH for every family the neighbor negotiates |
| `description "it's";` | The quote never closed | `it's`: inside quotes the other quote character is a character |
| Two `family` blocks with prefix limits | The last block's limits only | Both blocks' limits |
| `rpcq afi ipv4 safi unicast router-id 1.2.3.4 sequence 5;` | Refused | The message, its values read by name in any order |
| Two `operational` blocks | The second replaced the first | Both blocks' messages |
| `advisory "hello world"` from the API | `"hello`, its first word with the quote | `hello world` |
| `route-distinguisher` on a one-line flow route | The route refused | The rd, as in a route block |
| Two IPv6 flow actions, `copy` and `redirect-to-nexthop-ietf` | One dropped, or the route refused | Both sent |
| `md5-ip` with `local-address auto` | Dropped | Kept |
| An IPv6 flow route after an IPv4 static route | A flow-label refused for the static route's family | The flow route's own family |
| A file ending on a continuation line (`\`) | The last line read twice | Read once |

#### Migration Action

Check any `add-path { all; }` and any boolean written alone: both now do the opposite of 5.x.

---

## New Features in 6.0.0

### No `;` Needed at the End of a Line

The end of a line ends a statement, as a `;` does, and the words before a `}` are a statement:

```
neighbor 192.0.2.1 {
    router-id 10.0.0.1
    local-as 65001
    peer-as 65002
    hold-time 30 }
```

A `;` is still accepted, and separates two statements written on one line. 5.x refused a line
without its `;`, and ignored the words before a `}`, so `hold-time 30 }` set nothing.

### BGP Role and Only to Customer

RFC 9234. On an EBGP session, `role { local <role>; }` sends the BGP Role capability in the
OPEN, the role being `provider`, `customer`, `rs`, `rs-client` or `peer`:

```
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65000;
    role {
        local customer;
        strict enable;
    }
}
```

The roles must pair up: provider with customer, rs with rs-client, peer with peer. Any other
pair closes the session with 2/11 Role Mismatch. Without `strict enable;` a peer which sends no
role is accepted and assumed to hold the matching one; with it, that peer is refused with 2/11
too. `role` needs `local-as` and `peer-as` written out, and different: a configuration using it
on an IBGP session is refused.

Once roles are agreed, IPv4 and IPv6 unicast routes follow the Only to Customer rules on the
way out. A route sent to a customer, a peer or a route server client gets an OTC attribute with
our AS when it has none. A route which already carries OTC is not sent to a provider, a peer or
a route server. This marking cannot be turned off, as the RFC requires (see
[Only-to-Customer (OTC) Options Removed](#only-to-customer-otc-options-removed)). Routes take
`otc <asn>` or `otc self` in the configuration and on the API, and `add-meta enable;` gives
both roles to the API programs with the routes they receive.

On the way in, ExaBGP reports a received route which looks like a leak, but it does not add
OTC to it or drop it: an API program which passes routes on owns that part of the RFC.

### RT-Constraint

RFC 4684 route target membership (AFI 1, SAFI 132) can be enabled with `family { ipv4 rtc; }`
and announced from the configuration or the API with
`announce ipv4 rtc origin-as <asn> route-target <rt> next-hop self`. ExaBGP signals membership;
it does not filter the VPN routes it sends by what its peer announces. See
[RT Constraint](RT-Constraint).

A neighbor with no `family` block no longer negotiates RTC. On 5.x it did, and a route reflector
with RTC enabled then sent no VPN routes to a speaker which never announced membership. If you
read a peer's RT membership from the API, add `ipv4 rtc` to the family block (or use
`family { all; }`, which still includes it).

### Disabling a Neighbour

Issue #1013. `neighbor <ip> disable [<text>]` (or `peer <ip> disable` on the v6 API) closes the
session with Cease / Administrative Shutdown, the text being the RFC 9003 Shutdown Communication,
and ExaBGP does not open another until `neighbor <ip> enable`. A connection from the peer
meanwhile is refused with 6/5 Connection Rejected, and `show neighbor` reports it as `disabled`.

The peer keeps its routes, and what the API announces to it while it is down is sent when it
comes back. `shutdown true;` in the neighbor section starts it disabled, so an API process can
load its routes before the session exists. A reload only acts on `shutdown` when its value
changed, so it does not undo what the API did.

```bash
exabgp> neighbor 10.0.0.1 disable "[TICKET-1] upgrade, back in 2h"
exabgp> neighbor 10.0.0.1 enable
```

### ADD-PATH for FlowSpec

Issue #1140. On 5.x, `add-path { ipv4 flow; }` and the other flow families were accepted and then
left out of the capability, so ADD-PATH was never negotiated for them. They are now, and a flow
route takes `path-information <id>`, in a route block, in the one line form and on the API:

```
flow {
    route first-path {
        path-information 1;
        match { destination 10.0.0.0/24; }
        then { discard; }
    }
}
```

The identifier is sent in front of the NLRI once ADD-PATH is negotiated. Two routes with the same
match and different identifiers are two paths, where one used to replace the other.

**Check this if you use ADD-PATH and FlowSpec on one neighbor.** With `capability { add-path
send/receive; }` and no `add-path { }` block, every family of the neighbor is offered. On 5.x the
flow families were dropped from that list without a word; on 6.0.0 they are offered, so a peer
which also offers ADD-PATH for flow now receives a four octet path identifier (0 when none is
configured) in front of every flow NLRI. To keep flow without ADD-PATH, list the families you
want in an `add-path { }` block:

```
add-path {
    ipv4 unicast;
    ipv6 unicast;
}
```

### Requiring a Capability

`require` as the value of a capability advertises it and refuses a peer which does not:

```
capability {
    asn4 require;
}
```

A peer whose OPEN lacks it gets Unsupported Capability (RFC 5492), the Data field listing our
capabilities it left out, and is not reconnected until the configuration is reloaded. Accepted by
`asn4`, `route-refresh`, `route-refresh-normal`, `route-refresh-enhanced`, `extended-message`, `operational`, `software-version`, `nexthop` and
`link-local-nexthop`. Without `require`, a missing capability is logged and the session runs
without it, as before.

### Prefix Limit per Family

`prefix-limit N` after a family caps how many prefixes the peer may hold with us in that family:

```
family {
    ipv4 unicast prefix-limit 10000;
}
```

The route which takes it past the limit closes the session with Cease / Maximum Number of Prefixes
Reached (RFC 4486), carrying the family and the limit. The limit is local, so a reload changes it
without dropping the session.

The count is of address prefixes (RFC 4486 4): with ADD-PATH the paths of one prefix count once,
until the last of them is withdrawn. The withdrawn routes of an UPDATE are processed before its
NLRI (RFC 4271 9), so a peer at its limit which replaces one prefix by another in one UPDATE is
not cut off. With `flow-validation`, a flow route held back counts once it becomes feasible, and
the session ends with 6/1 past the limit then; one which is no longer feasible stops counting.

### Confederations

ExaBGP can be a member of an RFC 5065 confederation (issue #96). `local-as` is the
Member-AS, and a `confederation` block names the identifier and the other members:

```ini
neighbor 192.0.2.1 {
    router-id 192.0.2.2;
    local-address 192.0.2.2;
    local-as 65001;
    peer-as 65002;
    confederation {
        identifier 65000;
        members [ 65002 65003 ];
    }
}
```

The OPEN carries the identifier to a peer outside and the Member-AS to a peer inside, a route
without an AS_PATH gets the one RFC 5065 gives an originated route, LOCAL_PREF goes to the
other members, and confederation segments never reach a peer outside. See
[Confederations](Neighbor-Configuration#confederations-600).

### Flow Validation

`flow-validation` on a neighbour validates the flow routes it sends, as RFC 8955 section 6
describes. A flow route without the longest matching unicast route from the same neighbour
and the same originator is held back from the API and the adj-rib-in, and handed to the API
when a unicast route makes it valid. `relaxed` also accepts a flow route with no destination.
It is off by default. A flow route sent again which is not feasible replaces the one received
before it (RFC 4271 9): the older one is withdrawn, the API is told, and the new one is held
until it is feasible.

```ini
neighbor 192.0.2.1 {
    flow-validation enable;
}
```

### Graceful Restart Keeps the Routes of a Peer

When the TCP session of a neighbour which advertised Graceful Restart is lost, its routes stay
in the adj-rib-in, marked stale (RFC 4724 4.2), where 5.x cleared them when the session came
back. They are withdrawn, with a withdrawal to the API, at its End-of-RIB, when its new OPEN
drops the family or its Forwarding State bit, or once its Restart Time has passed.

A peer which reconnects while its session is still established replaces it once the new
connection has sent a valid OPEN, and its routes are kept stale the same way, see
[A Peer Connecting Again, and Connection Collisions](#a-peer-connecting-again-and-connection-collisions).

### An OPEN Refused for Its Capabilities Is Sent without Them

A peer which answers our OPEN with Unsupported Optional Parameter (2/4) is sent OPENs with no
capabilities from then on, as RFC 5492 section 3 describes, rather than the same refused OPEN
again and again.

### api.terminate Notices a Process Which Exits

`exabgp.api.terminate=true` is meant to stop ExaBGP when a process dies. In 5.x it only did
so once writing to the dead process failed: a process which simply exited was never noticed.
In 6.0.0 ExaBGP shuts down as soon as a process exits, closing every session, and exits with
1. With it set, a process which dies is no longer respawned.

### The Event Loop Runs on asyncio

This is not a breaking change: nothing changes for a user. ExaBGP has been asynchronous
since its first version, one process handling every peer and every API process through an
event loop. Up to 5.x that loop was ExaBGP's own, built on `select.poll()` driving Python
generators. In 6.0.0 the same reactor runs on Python's `asyncio` (`asyncio.run()`), with no
setting to go back to the old loop.

The configuration, the API and the behaviour are the same, API callbacks written as
generators still work inside the new loop, and a callback can also be a coroutine. The full
unit and functional suites run on every commit.

### Shell Completion

Dynamic completion generation for Bash, Zsh, and Fish:

```bash
# Auto-detect shell and install
exabgp shell install

# Or specify shell
exabgp shell install bash
exabgp shell install zsh
exabgp shell install fish

# Manual installation
exabgp shell completion bash > ~/.local/share/bash-completion/completions/exabgp
```

**Features**:
- Complete subcommands and options
- Complete .conf files
- Auto-detects current shell

### Enhanced Interactive CLI

The interactive CLI, `exabgp cli`, has been significantly improved:

```bash
# Start CLI
exabgp cli

# Features:
# - Intelligent tab completion for commands and neighbors
# - JSON pretty-printing for responses
# - Command descriptions and help text
# - '?' key for inline help
# - Graceful signal handling (Ctrl+C)
```

**Dual Transport Support**:
- Unix sockets (default)
- Named pipes (for legacy compatibility)

### Health Monitoring API

New API commands for health monitoring:

```python
# Health check ping - lightweight, responds with pong + daemon UUID
sys.stdout.write("session ping\n")
sys.stdout.flush()
# Response: {"pong": "daemon-uuid", "active": true}

# Daemon status - full status info
sys.stdout.write("daemon status\n")
sys.stdout.flush()
# Response includes: version, UUID, PID, uptime, peer states
```

### Type Annotations

Comprehensive type annotations have been added throughout the codebase:

- Better IDE support (autocomplete, error detection)
- Static type checking with mypy
- Improved documentation
- Fewer runtime type errors

---

## Migration Tool

ExaBGP 6.0.0 includes a built-in migration tool for automatic conversion:

### Configuration Migration

```bash
# Migrate configuration file
exabgp migrate conf -f 5 -t main /etc/exabgp/exabgp.conf

# Show what would change (dry run)
exabgp migrate conf -f 5 -t main --dry-run /etc/exabgp/exabgp.conf

# Migrate and wrap API scripts with bridge (see Bridge Mode below)
exabgp migrate conf -f 4 -t main --wrap-api old-config.conf
```

### API Command Migration

```bash
# Migrate API commands
exabgp migrate api -f 5 -t main

# Commands are read from stdin, or given as an argument
$ echo 'announce route 10.0.0.0/24 next-hop 1.2.3.4' | exabgp migrate api -f 5 -t main
peer * announce route 10.0.0.0/24 next-hop 1.2.3.4

$ echo 'neighbor 192.0.2.1 announce route 10.0.0.0/24 next-hop self' | exabgp migrate api -f 5 -t main
peer 192.0.2.1 announce route 10.0.0.0/24 next-hop self
```

<a id="bridge-mode-exec"></a>

### Bridge Mode (--exec)

The `--exec` option enables **bidirectional API transformation**, allowing legacy scripts to run **unchanged** with ExaBGP 6.0.0. This is the recommended approach when you have complex scripts that would be difficult to modify.

#### How Bridge Mode Works

```
ExaBGP 6.0.0 (main)
    │
    │ sends v6 JSON events
    ▼
[stdin: reverse transform v6 → v4]
    │
    ▼
old-script.py (expects v4 format)
    │
    │ outputs v4 commands
    ▼
[stdout: forward transform v4 → v6]
    │
    ▼
ExaBGP 6.0.0 (main)
```

**Key benefit**: Your legacy v4/v5 scripts work without any code changes.

#### Using Bridge Mode

```bash
# Run legacy script with bidirectional transformation
exabgp migrate api -f 4 -t main --exec /path/to/legacy-script.py

# This will:
# 1. Transform script's v4 output → v6 commands for ExaBGP
# 2. Transform ExaBGP's v6 JSON → v4 JSON for the script
```

#### Example: Legacy v4 Script

Your original v4 script might look like this:

```python
#!/usr/bin/env python3
import sys
import json

# Output v4-style commands (no peer selector)
print('announce route 10.0.0.0/24 next-hop 1.2.3.4', flush=True)
print('withdraw route 10.0.1.0/24', flush=True)
print('shutdown', flush=True)

# Read v4-style JSON input
for line in sys.stdin:
    if line.strip() in ('done', 'error') or line.startswith('error:'):
        continue  # the plain text answer to a command, never JSON
    data = json.loads(line)
    # Process v4 format JSON...
```

With bridge mode, this script works unchanged:

```bash
exabgp migrate api -f 4 -t main --exec /path/to/legacy-script.py
```

The bridge transforms:
- **Output**: `announce route ...` → `peer * announce route ...`
- **Output**: `shutdown` → `daemon shutdown`
- **Input**: v6 JSON keys → v4 JSON keys (e.g., `sr-capability-flags` → `sr_capability_flags`)

#### Automatic Configuration Wrapping (--wrap-api)

The `--wrap-api` flag automatically wraps `run` commands in your configuration with the bridge:

```bash
# Migrate config AND wrap scripts with bridge
exabgp migrate conf -f 4 -t main --wrap-api old-config.conf | exabgp server -
```

This transforms configuration entries:
```
# Before (in 4.x config)
run /path/to/script.py;

# After (migrated with --wrap-api)
run exabgp migrate api -f 4 -t main --exec /path/to/script.py;
```

#### Bridge Transformation Details

**Forward Transform (script output → ExaBGP)**:

| v4 Command | v6 Command |
|------------|------------|
| `announce route ...` | `peer * announce route ...` |
| `withdraw route ...` | `peer * withdraw route ...` |
| `neighbor 1.2.3.4 announce ...` | `peer 1.2.3.4 announce ...` |
| `shutdown` | `daemon shutdown` |
| `reload` | `daemon reload` |
| `show adj-rib out` | `rib show out` |
| `show neighbor` | `peer show` |

**Reverse Transform (ExaBGP JSON → script)**:

| v6 JSON Key | v4 JSON Key | Context |
|-------------|-------------|---------|
| `sr-capability-flags` | `sr_capability_flags` | bgp-ls |
| `interface-addresses` | `interface-address` | bgp-ls |
| `neighbor-addresses` | `neighbor-address` | bgp-ls |
| `prefix` | `ip` | ip-reachability-tlv |

#### When to Use Bridge Mode

✅ **Use bridge mode when**:
- You have complex legacy scripts that are difficult to modify
- You need to migrate quickly with minimal risk
- You want to test 6.0.0 without modifying working scripts
- Your scripts use BGP-LS JSON that needs key transformation

⚠️ **Consider updating scripts instead when**:
- Scripts are simple and easy to modify
- You want to eliminate the bridge overhead
- You're starting fresh with no legacy code

### API Command Format Changes

ExaBGP 6.0.0 uses a "target-first" command format:

| 5.x Command | 6.0.0 Command |
|-------------|---------------|
| `announce route 10.0.0.0/24...` | `peer * announce route 10.0.0.0/24...` |
| `neighbor 192.0.2.1 announce...` | `peer 192.0.2.1 announce...` |
| `shutdown` | `daemon shutdown` |
| `enable-ack` | `session ack enable` |
| `disable-ack` | `session ack disable` |
| `silence-ack` | `session ack silence` |
| `show neighbor` | `peer show` |
| `show adj-rib in` | `rib show in` |
| `show adj-rib out` | `rib show out` |

**Note:** The 5.x format is still accepted. By default (`exabgp.api.version` is `auto`) each process is held to API 4 or 6 by the first command it writes, and a process on API 4 gets the 5.x text or JSON its `encoder` asks for. A process which never writes a command, a 5.x helper which only reads, stays undecided and gets API 6 JSON with `encoder json`: start ExaBGP with `env exabgp_api_version=4` for it. API 6 is JSON only. To hold every process to one version, start ExaBGP with `env exabgp_api_version=4` (or `6`), or use `system api version 4` at runtime, which applies to processes started afterwards. Wrapping a script with `exabgp migrate api -f 5 -t main --exec <script>` also works.

---

## Migration Steps

### Step 1: Verify Python Version

```bash
# Check Python version
python3 --version

# Must be 3.12 or higher
# Recommended: 3.12 or 3.13
```

If Python < 3.12, **upgrade Python first**.

### Step 2: Backup Configuration

```bash
# Backup current config
cp /etc/exabgp/exabgp.conf /etc/exabgp/exabgp.conf.5.x.bak

# Backup API programs
cp -r /etc/exabgp/programs /etc/exabgp/programs.5.x.bak
```

### Step 3: Run Migration Tool

```bash
# Migrate configuration in place (without -i it prints to stdout)
exabgp migrate conf -f 5 -t main -i /etc/exabgp/exabgp.conf

# Review changes
diff /etc/exabgp/exabgp.conf.5.x.bak /etc/exabgp/exabgp.conf
```

### Step 4: Update JSON Parsers (If Using BGP-LS)

If you're using BGP-LS with JSON encoder, update your parsers for the new field names:

```python
# Update field names
# ip-reachability-tlv: now with the prefix length
# sr-adj -> sr-adjs
# remote-te-router-id -> remote-router-ids
```

### Step 5: Install ExaBGP 6.0.0

```bash
# From PyPI (when released)
pip install --upgrade exabgp

# Or from source (main branch)
git clone https://github.com/Exa-Networks/exabgp.git
cd exabgp
git checkout main
pip install .
```

### Step 6: Validate Configuration

```bash
# Validate configuration
exabgp configuration validate /etc/exabgp/exabgp.conf
```

### Step 7: Test in Staging

```bash
# Start ExaBGP with updated config
exabgp /etc/exabgp/exabgp.conf

# Monitor logs for errors
tail -f /var/log/exabgp.log

# Verify BGP sessions establish
exabgp run peer show
```

### Step 8: Test Under Load

```bash
# run your real configuration and API programs, with real traffic
exabgp /etc/exabgp/exabgp.conf
```

### Step 9: Install Shell Completion (Optional)

```bash
# Install shell completion
exabgp shell install
```

### Step 10: Deploy to Production

Only after thorough testing:

```bash
# Deploy to production
# Monitor closely for first 24 hours
# Have rollback plan ready
```

---

## Testing Your Migration

### Configuration Testing Checklist

- [ ] Configuration syntax valid: `exabgp configuration validate /etc/exabgp/exabgp.conf`
- [ ] No deprecated syntax
- [ ] No `otc disable` in a `role` block and no `otc none` on a route: `grep -rn otc /etc/exabgp/`
- [ ] Migration tool ran successfully
- [ ] If `incoming-ttl` is set, the log has no `ttl-security.inbound.unavailable` warning and
      sessions still establish

### API Testing Checklist

- [ ] JSON parsers handle new BGP-LS field names (if applicable)
- [ ] ACK handling still works
- [ ] Route announcements work
- [ ] Route withdrawals work
- [ ] Error handling works

### Reactor Testing Checklist

- [ ] Sessions and API programs behave as on 5.x
- [ ] No performance regressions
- [ ] Report any issues on GitHub

### Integration Testing Checklist

- [ ] BGP sessions establish successfully
- [ ] Routes announced correctly
- [ ] Health checks work (if using healthcheck module)
- [ ] CLI commands work (`exabgp cli`, `exabgp run`)
- [ ] Monitoring/alerting still works, including anything matching NOTIFICATION codes or text

---

## Rollback Plan

If issues occur, rollback to 5.x:

```bash
# 1. Stop ExaBGP 6.0.0
systemctl stop exabgp

# 2. Restore 5.x configuration
cp /etc/exabgp/exabgp.conf.5.x.bak /etc/exabgp/exabgp.conf

# 3. Reinstall 5.x
pip install exabgp==5.0.13

# 4. Restart ExaBGP
systemctl start exabgp

# 5. Verify sessions (5.x CLI)
exabgp cli show neighbor summary
```

**Important**: Keep your 5.x configuration backed up until 6.0.0 is validated in production.

---

## Common Issues

### Issue 1: Python Version Too Old

**Symptom**:
```
exabgp requires python3.12 or later
```

**Cause**: Python < 3.12

**Solution**:
```bash
# Upgrade Python to 3.12+
# Ubuntu/Debian:
sudo apt install python3.12
pip install exabgp
```

### Issue 2: BGP-LS JSON Parser Fails

**Symptom**:
```python
ValueError: '10.134.2.88/30' does not appear to be an IPv4 or IPv6 address
```

**Cause**: `ip-reachability-tlv` now includes the prefix length

**Solution**:
```python
# Update parser
prefix = data['ip-reachability-tlv']  # Now "10.134.2.88/30"
```

### Issue 3: BGP-LS Adjacency SID Missing

**Symptom**:
```python
KeyError: 'sr-adj'
```

**Cause**: Field renamed to `sr-adjs` (array)

**Solution**:
```python
# Update parser
adj_sids = data['bgp-ls']['sr-adjs']  # Now an array
for sid in adj_sids:
    print(sid)
```

### Issue 4: Remote Router ID Missing

**Symptom**:
```python
KeyError: 'remote-te-router-id'
```

**Cause**: Field renamed to `remote-router-ids` (array)

**Solution**:
```python
# Update parser
router_ids = data['bgp-ls']['remote-router-ids']  # Now an array
```

---

## Version Compatibility Matrix

| Feature | 5.x | 6.0.0 | Compatible? |
|---------|-----|-------|-------------|
| **Configuration** | 5.x syntax | 6.0.0 syntax | ✅ Compatible (migration tool available) |
| **Text API** | Text encoder | Text encoder | ✅ Compatible |
| **JSON API** | 5.x JSON | 6.0.0 JSON | ⚠️ BGP-LS fields, OPEN capabilities and NOTIFICATION data changed |
| **Python** | 3.8+ | 3.12+ only | ❌ 3.8-3.11 removed |
| **Reactor** | Own loop on `select.poll()` | Python `asyncio` | ✅ Generator callbacks still work |

---

## Upgrade Decision Matrix

| Your Situation | Recommendation | Action |
|----------------|----------------|--------|
| Python < 3.12 | ⏸️ **Wait** | Upgrade Python first |
| Using BGP-LS JSON | ⚠️ **Test carefully** | Update parsers before upgrading |
| Using Text API only | ✅ **Safe to upgrade** | Test your API programs |
| Need shell completion | ✅ **Upgrade** | Only in 6.0.0 |
| Need health monitoring API | ✅ **Upgrade** | Only in 6.0.0 |
| Production-critical | ⏸️ **Test first** | Validate in staging |

---

## Recommendation

**For New Deployments**: Use ExaBGP 6.0.0 (latest development)

**For Existing 5.x Users**:
1. ✅ **Test thoroughly in staging environment**
2. ⚠️ **Update BGP-LS JSON parsers if using JSON encoder**
3. ✅ **Upgrade Python to 3.12+ if needed**
4. ✅ **Test your sessions and API programs under load**
5. ✅ **Deploy to production with rollback plan ready**

**ExaBGP 6.0.0 is the development branch**. ExaBGP 5.x remains the stable release for production.

---

## See Also

- **[Breaking Changes Reference](Breaking-Changes)** - Complete breaking changes list
- **[Migration Guide](Migration-Guide)** - Main migration entry page
- **[Installation Guide](Installation-Guide)** - Installing 6.0.0
- **[API Overview](API-Overview)** - API changes and new features
- **[ExaBGP CLI](ExaBGP-CLI)** - Enhanced CLI documentation

---

