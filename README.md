

MShield is an experimental Linux Security Module for MuliOS. It adds kernel-enforced controls for ptrace attach, `PTRACE_TRACEME`, and optionally the process-data access checks that use `PTRACE_MODE_READ`.

> **Experimental / not production-ready.** The code and integration are not independently audited. Compile and run the exact target kernel in a disposable VM, test each scope, and keep a known-good kernel.

## Integration model

Traditional Linux Security Modules are built into the kernel; they are not ordinary loadable `.ko` files. `build.sh` integrates MShield into a Linux 7.2.x source tree and builds a kernel image plus configured modules. It does not produce `mshield.ko`.

The policy is compiled into the kernel as two defaults: `ptrace_scope` and `ptrace_read_scope`. The first controls ptrace attach and `PTRACE_TRACEME`; the second controls LSM access checks with `PTRACE_MODE_READ`. Existing policy files that omit `ptrace_read_scope` remain valid and default it to `0`.

MShield is not a SELinux replacement. It does not provide file labels, general file access policy, syscall filtering, network policy, or verified file integrity.

The optional `mshield-av` command is a read-only front end for ClamAV on-demand scans. Malware scanning runs in userspace and is not performed by the LSM. It does not block execution or provide real-time protection. See [Antivirus integration](docs/ANTIVIRUS.md).

## Policy profiles

| File | Attach scope | Read scope | Effect |
| --- | ---: | ---: | --- |
| `policies/default.conf` | 1 | 0 | Restrict attach to descendants or a caller with target-namespace `CAP_SYS_PTRACE`; preserve existing read behavior |
| `policies/restricted.conf` | 2 | 2 | Require target-namespace `CAP_SYS_PTRACE` for attach and `PTRACE_MODE_READ` checks |
| `policies/locked-down.conf` | 3 | 3 | Deny attach, `PTRACE_TRACEME`, and MShield-governed read checks |
| `policies/development.conf` | 0 | 0 | No additional MShield restriction |
| `policies/hardened.conf` | 1 | 1 | Apply descendant-or-capability restrictions to attach and read checks |

Read scopes 1–3 can break process monitors, tools that inspect unrelated processes, procfs consumers, profilers and debugging workflows. Standard Linux access checks and other LSMs still apply.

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

```bash
cat /sys/kernel/security/lsm
tools/mshieldctl status
journalctl -k -b | grep -i MShield
```

The active LSM list must contain `mshield`; compiling it alone is insufficient. For both MShield and SELinux to enforce policy, the active list must contain both names, SELinux must have a policy loaded, and `mshieldctl status` should report SELinux as enforcing. If the bootloader supplies an explicit `lsm=` parameter, preserve existing entries and add both names. Boot parameters `mshield.ptrace_scope=0..3` and `mshield.read_scope=0..3` may tighten the compiled policy; requests below a compiled scope are ignored and logged.

For MShield with SELinux, both names must appear in `/sys/kernel/security/lsm`, and SELinux must load a valid enforcing policy. MShield contributes its process-access restrictions; SELinux supplies the broader mandatory access-control policy. Neither being compiled into the kernel proves runtime enforcement.

## Documentation

- [Threat model](docs/THREAT_MODEL.md)
- [Policy reference](docs/POLICY.md)
- [Kernel integration](docs/KERNEL_INTEGRATION.md)
- [Antivirus integration](docs/ANTIVIRUS.md)
- [Testing guide](docs/TESTING.md)
- [Security reporting](SECURITY.md)

## License

GPL-2.0-only. See [LICENSE](LICENSE).
