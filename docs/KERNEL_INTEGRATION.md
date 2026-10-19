# Kernel integration and build

## Target

Initial target: MuliOS Linux `7.2.3.arch1`. The integration helper accepts Linux 7.2.x trees. Version detection alone does not prove API compatibility; the C code must compile and be tested against the exact patched source. The MuliOS kernel profile configs select SELinux as the major MAC LSM and list supporting LSMs explicitly. MShield adds ptrace restrictions; it does not replace SELinux policy.

## Why there is no `.ko`

Traditional LSMs register during kernel initialization and are built into the kernel. Output is a kernel image plus configured kernel modules, not a standalone `mshield.ko`.

## Inputs

- `KERNEL_SRC`: prepared Linux 7.2.x source tree.
- `KERNEL_CONFIG`: optional config file; use MuliOS kernel's `config.x86_64`.
- `POLICY_FILE`: policy file, defaults to `policies/default.conf`.
- `BUILD_DIR`: build/output directory, defaults to `build/kernel-build`.
- `JOBS`: parallel build jobs.

## Build

```bash
KERNEL_CONFIG=/path/to/MuliOS-kernel/config.x86_64 \
  ./build.sh /path/to/linux-7.2.3 policies/default.conf
```

The script runs tests, validates the policy, checks version and integration anchors, copies sources to `security/mshield/`, updates `security/Kconfig` and `security/Makefile`, configures `CONFIG_SECURITY_MSHIELD=y` and inserts `mshield` into the existing `CONFIG_LSM` list without dropping other entries, then builds the image and modules. It fails rather than inventing a fallback LSM list when `CONFIG_LSM` is absent, and rejects a list that selects SELinux when `CONFIG_SECURITY_SELINUX=y` is missing. Run `make olddefconfig` against the intended config before integration.

## Outputs

```text
build/kernel-build/
├── .config
└── out/
    ├── vmlinuz-mshield
    ├── mshield.config
    ├── manifest.txt
    └── rootfs/lib/modules/<kernel-release>/
```

## Source changes and recovery

The integration edits kernel source files. Use a clean, dedicated checkout and commit or back up local work first. The build does not install the kernel or edit the bootloader. If the bootloader uses an explicit `lsm=` parameter, preserve other active LSMs and add `mshield`; this command-line list can override `CONFIG_LSM`.

Keep the current kernel entry until the new image boots and passes tests. If the booted command line contains `lsm=`, that list can override `CONFIG_LSM`; preserve all required entries and add `mshield` and `selinux` explicitly. Verify `/sys/kernel/security/lsm`, `getenforce`, the MShield initialization log, and the effective scope before relying on enforcement. Do not enable multiple major MAC LSMs together without validating the target kernel's supported behavior.
