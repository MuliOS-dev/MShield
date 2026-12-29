# Testing MShield

## Automated checks

```bash
./build.sh --test
python3 tools/mshield_policy.py check policies/default.conf
bash -n build.sh
```

The test suite covers policy parsing, backward-compatible read-scope defaults, configuration validation, and source integration against a synthetic kernel tree. It does not prove that the C implementation compiles or enforces policy correctly.

## Full build

Use a dedicated Linux 7.2.x source tree with the same patchset and configuration intended for MuliOS. Run as a regular user, not root. Before booting, verify `CONFIG_SECURITY=y`, `CONFIG_SECURITY_MSHIELD=y`, `CONFIG_LSM` contains `mshield`, and that the image exists.

## Runtime test matrix

Test in a disposable VM. Results depend on Yama, capabilities, namespaces, standard ptrace checks and which interfaces call the relevant ptrace access mode.

The compiled policy is a minimum scope. Boot parameters can raise it but cannot lower it. Build the requested scope into the test kernel's policy to exercise lower values; in particular, use `development.conf` to test scope 0 rather than trying to lower a stricter kernel at boot.

| Setting | Test | Expected MShield decision |
| --- | --- | --- |
| `ptrace_scope=0` | Otherwise-permitted unrelated attach | No additional MShield denial |
| `ptrace_scope=1` | Process attaches to its child | Allow |
| `ptrace_scope=1` | Unprivileged process attaches to unrelated process | Deny |
| `ptrace_scope=1` | Tracer with target-namespace `CAP_SYS_PTRACE` attaches across ancestry | Allow by MShield |
| `ptrace_scope=2` | Unprivileged attach, even to child | Deny |
| `ptrace_scope=2` | Tracer with target-namespace `CAP_SYS_PTRACE` | Allow by MShield |
| `ptrace_scope=3` | Any ptrace attach or `PTRACE_TRACEME` | Deny |
| `ptrace_read_scope=0` | Otherwise-permitted `PTRACE_MODE_READ` | No additional MShield denial |
| `ptrace_read_scope=1` | Unprivileged read check against unrelated process | Deny |
| `ptrace_read_scope=1` | Read check against descendant | Allow |
| `ptrace_read_scope=2` | Read check without target-namespace `CAP_SYS_PTRACE` | Deny |
| `ptrace_read_scope=3` | Any `PTRACE_MODE_READ` check | Deny |

A MShield allow decision does not guarantee success; DAC or another LSM may still deny it. A MShield read-scope setting only governs calls reaching this LSM hook with `PTRACE_MODE_READ`; it does not replace the full access-control system.

## Verify activation

```bash
cat /sys/kernel/security/lsm
journalctl -k -b | grep -i MShield
tools/mshieldctl status
```

Confirm `mshield` appears in the active list and the log shows both effective scopes. Test debuggers, profilers, crash handlers, browser isolation, development tools and process monitoring. Keep a known-good kernel until the new kernel is validated. A clean build is not a security audit.
