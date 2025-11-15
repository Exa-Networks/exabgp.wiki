# ExaBGP 4.x vs 5.x/main

**Understanding the differences between ExaBGP stable (4.x) and development (main/5.x) branches**

> ✅ **Good News**: ExaBGP 4.x and main/5.x are **fully compatible**. No migration required.

---

## Table of Contents

- [Overview](#overview)
- [Version Terminology](#version-terminology)
- [Are There Breaking Changes?](#are-there-breaking-changes)
- [Should You Upgrade to main/5.x?](#should-you-upgrade-to-main5x)
- [Key Differences](#key-differences)
- [Configuration Compatibility](#configuration-compatibility)
- [API Compatibility](#api-compatibility)
- [ACK Feature (Available in Both)](#ack-feature-available-in-both)
- [Feature Parity](#feature-parity)
- [Testing main/5.x](#testing-main5x)
- [Common Misconceptions](#common-misconceptions)

---

## Overview

**TL;DR**: ExaBGP 4.x and main/5.x are **fully compatible**. There are **no breaking changes** for configuration or API.

| Aspect | 4.x (Stable) | main/5.x (Development) |
|--------|--------------|------------------------|
| **Configuration files** | ✅ Compatible | ✅ Same format |
| **API commands** | ✅ Compatible | ✅ Same commands |
| **ACK feature** | ✅ Available (default=true) | ✅ Available (default=true) |
| **Stability** | ⭐ Production-ready | ⚠️ Development branch |
| **Recommended for** | All production use | Testing new features |

---

## Version Terminology

### ExaBGP 4.x (Stable Branch)

- **Status**: Mature, production-ready
- **Latest**: 4.2.x series
- **Maintenance**: Bug fixes, backports
- **Recommendation**: ✅ **Use this for production**

### ExaBGP main/5.x (Development Branch)

- **Status**: Active development
- **Purpose**: New features, improvements, refactoring
- **Stability**: Generally stable but may have regressions
- **Recommendation**: Use for testing or if you need bleeding-edge features

**Note**: "5.x" and "main" refer to the same development branch. There is no official 5.0 release yet.

---

## Are There Breaking Changes?

**Short answer**: No.

### What Changed

**Code quality improvements**:
- Better logging and debugging
- Python 3.8+ focus (dropped Python 2.7)
- Code cleanup and refactoring
- Performance improvements

### What Did NOT Change

- ✅ Configuration syntax (100% compatible)
- ✅ API commands (100% compatible)
- ✅ ACK behavior (same in both versions)
- ✅ No migration required

---

## Should You Upgrade to main/5.x?

### Stay on ExaBGP 4.x If:

✅ You need production stability
✅ You don't need unreleased features
✅ You want tested, mature code
✅ You prefer official releases

**Verdict**: **Stick with 4.x for production.**

### Consider main/5.x If:

⚠️ You need a specific feature only in main
⚠️ You want to test upcoming changes
⚠️ You're contributing to development
⚠️ You can tolerate potential bugs

**Verdict**: Only use main/5.x if you have a specific need.

---

## Key Differences

### Python Version Support

**ExaBGP 4.x**:
- Supports Python 2.7 (deprecated)
- Supports Python 3.6+

**ExaBGP main/5.x**:
- Python 3.8+ only
- Removed Python 2 legacy code

### Logging Improvements

**ExaBGP main/5.x** has better logging:
- Improved debug messages
- Lambda-based lazy evaluation
- Better structured logging

### Code Quality

**ExaBGP main/5.x**:
- More type hints
- Better code organization
- Modern Python patterns

---

## Configuration Compatibility

**100% compatible**. Configuration files work identically.

```ini
# This configuration works in BOTH 4.x and main/5.x
neighbor 192.168.1.1 {
    router-id 192.168.1.2;
    local-as 65001;
    peer-as 65000;

    family {
        ipv4 unicast;
    }

    process announce-routes {
        run /usr/local/bin/announce.py;
        encoder text;
    }
}
```

No changes needed.

---

## API Compatibility

**100% compatible**. API programs work identically.

```python
#!/usr/bin/env python3
import sys

# This works identically in BOTH 4.x and main/5.x
sys.stdout.write("announce route 100.10.0.0/24 next-hop self\n")
sys.stdout.flush()
```

No changes needed.

---

## ACK Feature (Available in Both)

**Important**: The ACK feature is **available in BOTH 4.x and main/5.x** with the same behavior.

### ACK in ExaBGP 4.x

- ✅ ACK feature available (since 4.0 or 4.1)
- ✅ Default: `exabgp.api.ack = true`
- ✅ Sends `done\n` or `error\n` responses
- ℹ️ Control: Environment variable only (`exabgp.api.ack=false`)

### ACK in ExaBGP main/5.x

- ✅ ACK feature available
- ✅ Default: `exabgp.api.ack = true`
- ✅ Sends `done\n` or `error\n` responses
- ✨ **NEW**: Runtime control commands (`enable-ack`, `disable-ack`, `silence-ack`)
- ℹ️ Control: Environment variable (`exabgp.api.ack=false`) OR runtime commands

### Same Behavior

```python
#!/usr/bin/env python3
# This code works identically in BOTH 4.x and main/5.x
import sys
import select
import time

def wait_for_ack(expected_count=1, timeout=30):
    """Wait for ACK with polling loop. Handles text and JSON formats."""
    import json
    received = 0
    start_time = time.time()

    while received < expected_count:
        if time.time() - start_time >= timeout:
            return False

        ready, _, _ = select.select([sys.stdin], [], [], 0.1)
        if ready:
            line = sys.stdin.readline().strip()

            # Parse response (could be text or JSON)
            answer = None
            if line.startswith('{'):
                try:
                    data = json.loads(line)
                    answer = data.get('answer')
                except:
                    pass
            else:
                answer = line

            if answer == "done":
                received += 1
            elif answer == "error":
                return False
            elif answer == "shutdown":
                raise SystemExit(0)
        else:
            time.sleep(0.1)

    return True

# Send command
sys.stdout.write("announce route 100.10.0.0/24 next-hop self\n")
sys.stdout.flush()

# Read ACK (works same way in both versions)
if not wait_for_ack():
    sys.exit(1)  # Command failed
```

**See also**: [API Overview - ACK Feature](API-Overview#command-acknowledgment-ack-feature)

---

## Feature Parity

All major features are available in both versions:

| Feature | 4.x | main/5.x |
|---------|-----|----------|
| BGP unicast | ✅ | ✅ |
| FlowSpec | ✅ | ✅ |
| EVPN | ✅ | ✅ |
| BGP-LS | ✅ | ✅ |
| L3VPN | ✅ | ✅ |
| VPLS | ✅ | ✅ |
| ACK feature | ✅ (default=true) | ✅ (default=true) |
| Graceful restart | ✅ | ✅ |
| ADD-PATH | ✅ | ✅ |
| Communities | ✅ | ✅ |

---

## Testing main/5.x

If you want to test main/5.x:

### 1. Install from Source

```bash
git clone https://github.com/Exa-Networks/exabgp.git
cd exabgp
git checkout main
pip3 install .
```

### 2. Test with Your Configuration

```bash
# Test configuration
exabgp --test /etc/exabgp/exabgp.conf

# Run ExaBGP
exabgp /etc/exabgp/exabgp.conf
```

Your 4.x configuration and API programs should work without changes.

### 3. Report Issues

If you find bugs, report them:
- GitHub: https://github.com/Exa-Networks/exabgp/issues

---

## Common Misconceptions

### ❌ Misconception #1: "ACK is only in main/5.x"

**False**: ACK has been in 4.x since version 4.0/4.1, with default=true.

**Truth**: ACK is available in both 4.x and main/5.x with identical behavior.

### ❌ Misconception #2: "I must update my code for main/5.x"

**False**: API programs written for 4.x work identically in main/5.x.

**Truth**: No code changes needed.

### ❌ Misconception #3: "There's a breaking change"

**False**: Configuration and API are 100% compatible.

**Truth**: No migration required.

### ❌ Misconception #4: "I need to migrate to 5.x"

**False**: 4.x is the recommended production version.

**Truth**: Only upgrade if you need specific features from main/5.x.

---

## Recommendation

✅ **For production**: Use ExaBGP 4.x (stable)

⚠️ **For testing**: Try main/5.x if you want to help test

🆕 **For new users**: Start with ExaBGP 4.x

---

## See Also

- **[Migration Guide](Migration-Guide)** - Main migration entry page
- **[API Overview - ACK Feature](API-Overview#command-acknowledgment-ack-feature)** - Using ACK
- **[Version Differences](First-BGP-Session#exabgp-version-differences)** - Complete version comparison
- **[Installation Guide](Installation-Guide)** - Installing ExaBGP

---

**👻 Ghost written by Claude (Anthropic AI)**
