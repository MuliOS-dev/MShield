# MShield

MShield is an experimental Linux Security Module for MuliOS. The first version adds kernel-enforced controls for process tracing (ptrace). It is intentionally narrow; future policy areas should be added only with a clear threat model and tests.

> **Experimental / not production-ready.** This initial implementation has not yet been compiled against the complete MuliOS kernel source or validated on hardware. Test in a disposable VM and keep a known-good kernel.

## Important integration detail

Traditional Linux Security Modules are built into the kernel; they are not ordinary loadable `.ko` files. `build.sh` integrates MShield into a Linux 7.2.x source tree and builds a kernel image plus configured modules. It does not produce `mshield.ko`.

## Initial scope

- LSM hooks for `ptrace_access_check` and `ptrace_traceme`.
- Build-time default policy selected by `POLICY_FILE`.
- Boot-time override: `mshield.ptrace_scope=0|1|2|3`.
- Policy validation, status utility, tests and integration documentation.

MShield is not a SELinux replacement. This version does not provide file labels, general file access policy, syscall filtering, network policy, or verified file integrity.

## Policy profiles

| File | Scope | Effect |
| --- | ---: | --- |
| `policies/default.conf` | 1 | Allow tracing descendants or a tracer with `CAP_SYS_PTRACE` in the target user namespace |
| `policies/restricted.conf` | 2 | Require `CAP_SYS_PTRACE` for ptrace attach and `PTRACE_TRACEME` |
| `policies/locked-down.conf` | 3 | Deny ptrace attach and `PTRACE_TRACEME` |
| `policies/development.conf` | 0 | No additional MShield ptrace restriction |

Scopes 2 and 3 may break debuggers, profilers, crash handlers, monitoring tools, and some desktop applications.

## Requirements

- Linux kernel source in the 7.2.x series; initial MuliOS target: Linux `7.2.3.arch1`.
- `CONFIG_SECURITY=y`.
- Python 3, Bash, GNU make, a C compiler, binutils, and standard Linux kernel build dependencies.

## Build

```bash
git clone https://github.com/MuliOS-dev/MShield.git
cd MShield
KERNEL_CONFIG=/path/to/MuliOS-kernel/config.x86_64 \
  ./build.sh /path/to/linux-7.2.3 policies/default.conf
```

If the source tree already has a suitable `.config`, `KERNEL_CONFIG` can be omitted. Output is staged in `build/kernel-build/out/`. The script modifies `security/Kconfig`, `security/Makefile`, and `security/mshield/` in the kernel source tree. Use a dedicated checkout and preserve local changes. It does not install the kernel or edit your bootloader.

Run tests only with `./build.sh --test`. Validate a policy with `python3 tools/mshield_policy.py check policies/default.conf`.

## Runtime verification

The generated config includes `mshield` in `CONFIG_LSM`. If your bootloader supplies an explicit `lsm=` parameter, preserve existing entries and add `mshield`. After boot:

```bash
cat /sys/kernel/security/lsm
tools/mshieldctl status
journalctl -k -b | grep -i MShield
```

The active LSM list must contain `mshield`; otherwise do not assume the policy is enforced. To override the compiled default for one boot, add `mshield.ptrace_scope=0`, `=1`, `=2`, or `=3` to the kernel command line.

## Documentation

- [Threat model](docs/THREAT_MODEL.md)
- [Policy reference](docs/POLICY.md)
- [Kernel integration](docs/KERNEL_INTEGRATION.md)
- [Testing guide](docs/TESTING.md)
- [Security reporting](SECURITY.md)

## License

GPL-2.0-only. See [LICENSE](LICENSE).
