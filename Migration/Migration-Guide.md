# Migration Guide

**Comprehensive guide for upgrading between ExaBGP versions**

ExaBGP has evolved through several major versions, each introducing important changes. This guide helps you navigate upgrades safely.

---

## Table of Contents

- [Current Version Recommendations](#current-version-recommendations)
- [Migration Guides](#migration-guides)
- [Breaking Changes Reference](#breaking-changes-reference)
- [Quick Version Comparison](#quick-version-comparison)
- [Getting Help](#getting-help)

---

## Current Version Recommendations

| Version | Status | Recommendation |
|---------|--------|----------------|
| **6.0.0 (main)** | Development | Latest features: event loop on asyncio, shell completion, enhanced CLI. Requires Python 3.12+. |
| **5.x** | **Stable (Recommended)** | Production-ready. Requires Python 3.8+. |
| **4.x** | Maintenance | Critical fixes only. Upgrade to 5.x recommended. |
| **3.x** | Deprecated | No longer maintained. Upgrade immediately. |

**New users**: Start with ExaBGP 5.x for production use.

**Adventurous users**: Try 6.0.0 (main) for latest features, but test thoroughly.

---

## Migration Guides

### ExaBGP 5.x → 6.0.0 (main branch)

**[Migration from 5.x to 6.x](From-5.x-to-6.x)** - Complete migration guide

**Breaking Changes**:
- ❌ **Python 3.12+ required** (3.7-3.11 dropped)
- ⚠️ **BGP-LS JSON changes** (`ip-reachability-tlv` gives the prefix length, `sr-adj`→`sr-adjs`, `remote-te-router-id`→`remote-router-ids`)
- ⚠️ **OPEN capabilities in the JSON API** keyed by name, with `code` inside; the `data` of a received NOTIFICATION is hex
- ⚠️ **EBGP routes checked**: the AS_PATH must start with the neighbour's AS (`enforce-first-as false;` for a route server)
- ⚠️ **Label stacks** sent whole only with the Multiple Labels Capability
- ⚠️ **Configuration**: `role { otc disable; }` and `otc none` removed, the configuration will not load
- ⚠️ **API processes**: the routes of one using the 6.0 commands are withdrawn when it exits (`on-exit keep;` to keep them); one using the 5.x commands keeps them

**New Features**:
- ✅ **Shell completion** for Bash, Zsh, Fish
- ✅ **Enhanced CLI** with tab completion and JSON pretty-printing
- ✅ **Health monitoring API** (`session ping`, `daemon status` commands)
- ✅ **Migration tool** (`exabgp migrate conf`, `exabgp migrate api`)
- ✅ **Bridge mode** - Run legacy v4/v5 scripts unchanged with `--exec`

**Bridge Mode** (run legacy scripts unchanged):
```bash
# Legacy scripts work with 6.0.0 via bidirectional transformation
exabgp migrate api -f 4 -t main --exec /path/to/legacy-script.py

# Or wrap scripts automatically during config migration
exabgp migrate conf -f 4 -t main --wrap-api old-config.conf | exabgp server -
```

**Resources**:
- **[5.x → 6.0.0 Migration Guide](From-5.x-to-6.x)** - Step-by-step upgrade guide
- **[Bridge Mode Documentation](From-5.x-to-6.x#bridge-mode---exec)** - Run legacy scripts unchanged

---

### ExaBGP 4.x → 5.x

**[Migration from 4.x to 5.x](From-4.x-to-5.x)** - Complete migration guide

**Breaking Changes**:
- ❌ **Python 3.8+ required** (Python 2 removed)
- ⚠️ **AS-PATH JSON format changed** (array → object of segments)
- ⚠️ **BGP-LS JSON field names changed**
- ⚠️ **Configuration syntax** changes, listed in the guide below
- ⚠️ **Prefix-SID Type-2/4 removed**

**New Features**:
- ✅ **SRv6** support
- ✅ **BGP-MUP** support
- ✅ **ACK runtime control** commands

**Resources**:
- **[4.x → 5.x Migration Guide](From-4.x-to-5.x)** - Step-by-step upgrade guide

---

### ExaBGP 3.x → 4.x

**[Migration from 3.x to 4.x](From-3.4-to-4.x)** - Complete migration guide with breaking changes

**Major Breaking Changes**:
- ⚠️ Configuration syntax changes (manual updates required)
- ⚠️ JSON output format changes (parser updates needed)
- ⚠️ ACK feature introduced (programs may need updates)
- ⚠️ Command-line argument changes

**This is the primary breaking change in ExaBGP's history.** 3.x is deprecated and no longer maintained.

**Resources**:
- **[3.x → 4.x Migration Guide](From-3.4-to-4.x)** - Step-by-step upgrade guide
- **[Version Differences](First-BGP-Session#exabgp-version-differences)** - Detailed comparison

---

## Breaking Changes Reference

**[All Breaking Changes](Breaking-Changes)** - Complete historical reference

Quick reference document listing ALL breaking changes across ExaBGP versions:
- API protocol changes
- Configuration syntax changes
- Command-line interface changes
- Behavioral changes
- Deprecations and removals

This document is useful for:
- Understanding version compatibility
- Planning upgrades
- Troubleshooting legacy configurations
- Reviewing ExaBGP's evolution

---

## Quick Version Comparison

### Feature Comparison

| Feature | 3.x | 4.x | 5.x | 6.0.0 |
|---------|-----|-----|-----|-------|
| Python version | 2.7 | 2.7/3.6+ | 3.8+ | **3.12+** |
| ACK responses | ❌ No | ✅ Yes | ✅ Yes | ✅ Yes |
| ACK runtime control | ❌ No | ❌ No | ✅ Yes | ✅ Yes |
| JSON encoder | Basic | Full | Full | Full |
| FlowSpec | Limited | Full | Full + RFC 8955 | Full + RFC 8955 |
| SRv6 | ❌ No | ❌ No | ✅ Yes | ✅ Yes |
| BGP-MUP | ❌ No | ❌ No | ✅ Yes | ✅ Yes |
| Event loop | Own (select) | Own (select/poll) | Own (select/poll) | **Python asyncio** |
| Shell completion | ❌ No | ❌ No | ❌ No | **✅ Yes** |
| Enhanced CLI | ❌ No | ❌ No | Basic | **✅ Full** |
| Migration tool | - | - | - | **✅ Yes** |
| Bridge mode (--exec) | - | - | - | **✅ Yes** |

### API Command Format

**ExaBGP 5.x and earlier**:
```python
# Action-first format
announce route 100.64.1.0/24 next-hop 192.0.2.1
neighbor 192.0.2.1 announce route 10.0.0.0/24 next-hop self
```

**ExaBGP 6.0.0**:
```python
# Target-first format (recommended)
peer * announce route 100.64.1.0/24 next-hop 192.0.2.1
peer 192.0.2.1 announce route 10.0.0.0/24 next-hop self

# New health monitoring
session ping
daemon status
```

[How a program talks to ExaBGP](Writing-API-Programs#how-a-program-talks-to-exabgp) shows which form each version expects.

---

## Getting Help

### Before Migrating

1. **Read the migration guide** for your version upgrade path
2. **Review breaking changes** that might affect your deployment
3. **Test in non-production** environment first
4. **Backup configurations** before upgrading

### Migration Resources

- **[Quick Start Guide](Quick-Start)** - Get started with ExaBGP 6.0
- **[First BGP Session](First-BGP-Session)** - Version differences explained
- **[API Overview](API-Overview)** - API architecture and ACK feature
- **[Common Pitfalls](Common-Pitfalls)** - 24 common mistakes and solutions

### Community Support

- **GitHub Issues**: [https://github.com/Exa-Networks/exabgp/issues](https://github.com/Exa-Networks/exabgp/issues)
- **Slack**: [https://exabgp.slack.com/](https://exabgp.slack.com/)
- **Mailing List**: See [GitHub repo](https://github.com/Exa-Networks/exabgp)

---

## See Also

- **[Installation Guide](Installation-Guide)** - Install/upgrade ExaBGP
- **[Configuration Syntax](Configuration-Syntax)** - Complete configuration reference
- **[API Overview](API-Overview)** - API architecture and features
- **[Debugging Guide](Debugging)** - Troubleshooting migrations

---

