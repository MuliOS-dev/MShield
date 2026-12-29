# Kernel integration and build

## Target

Initial target: MuliOS Linux `7.2.3.arch1`. The integration helper accepts Linux 7.2.x trees. Version detection alone does not prove API compatibility; the C code must compile and be tested against the exact patched source. The normal MuliOS kernel profiles keep DAC as the default major security mode; SELinux is compiled in but not selected by the default LSM list. MShield adds ptrace and optional `PTRACE_MODE_READ` restrictions; it does not replace SELinux policy. Do not make SELinux the shipping default until MuliOS includes and loads a suitable SELinux userspace policy.

## Why there is no `.ko`

Traditional LSMs register during kernel initialization and are built into the kernel. Output is a kernel image plus configured kernel modules, not a standalone `mshield.ko`.

## Inputs

- `KERNEL_SRC`: prepared Linux 7.2.x source tree.
- `KERNEL_CONFIG`: optional config file; use the MuliOS kernel's `config.x86_64`.
- `POLICY_FILE`: policy file, defaults to `policies/default.conf`.
- `BUILD_DIR`: build/output directory, defaults to `build/kernel-build`.
- `JOBS`: parallel make jobs.

## Build

```bash
KERNEL_CONFIG=/path/to/MuliOS-kernel/config.x86_64 \
  ./build.sh /path/to/linux-7.2.3 policies/default.conf
```

The script runs tests, validates the policy, checks version and integration anchors, copies sources to `security/mshield/`, updates `security/Kconfig` and `security/Makefile`, configures `CONFIG_SECURITY_MSHIELD=y` and inserts `mshield` into the existing `CONFIG_LSM` list without dropping other entries, then builds the image and modules. It compiles both scope defaults into the kernel. It fails rather than inventing a fallback LSM list when `CONFIG_LSM` is absent, rejects duplicate core configuration symbols/LSM entries, and rejects a list that selects SELinux when `CONFIG_SECURITY_SELINUX=y` is missing. Run `make olddefconfig` against the intended config before integration.

## Optional SELinux + MShield test configuration

Use this only for an isolated VM test. It does not change the checked-in MuliOS profile configs. Start from a dedicated kernel source checkout and a copy of the MuliOS base config:

```bash
KERNEL_SRC=/path/to/linux-7.2.3
BASE_CONFIG=/path/to/MuliOS-kernel/config.x86_64
TEST_CONFIG=/tmp/mshield-selinux.config

cp "$BASE_CONFIG" "$TEST_CONFIG"
"$KERNEL_SRC/scripts/config" --file "$TEST_CONFIG" \
  -e SECURITY_SELINUX \
  -e DEFAULT_SECURITY_SELINUX \
  -d DEFAULT_SECURITY_DAC \
  --set-str LSM 'landlock,lockdown,yama,loadpin,safesetid,integrity,selinux,ipe,bpf'
```

Inspect the test config before building. Then run the MShield build as a regular user (not root), setting `KERNEL_CONFIG="$TEST_CONFIG"` and a separate `BUILD_DIR`, for example:

```bash
KERNEL_CONFIG="$TEST_CONFIG" BUILD_DIR=/tmp/mshield-selinux-build \
  ./build.sh "$KERNEL_SRC" policies/default.conf
```

The build's `olddefconfig` step normalizes the copied test config, and the integration helper inserts `mshield` into the existing LSM list. SELinux still needs a valid userspace policy and boot setup; merely selecting the LSM does not guarantee enforcing mode.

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

The integration edits kernel source files. Use a clean, dedicated checkout and commit or back up local work first. The build does not install the kernel or edit the bootloader. If the bootloader uses an explicit `lsm=` parameter, preserve other active LSMs and add `mshield`; a command-line list can override `CONFIG_LSM`.

Keep the current kernel entry until the new image boots and passes tests. If the booted command line contains `lsm=`, that list can override `CONFIG_LSM`; preserve all required entries and add `mshield`. For the optional SELinux test, ensure `selinux` is also in that boot-time list. Verify `/sys/kernel/security/lsm`, the SELinux status reported by `mshieldctl status`, `getenforce` when testing SELinux, the MShield initialization log, and both effective scopes. Do not enable multiple major MAC LSMs together without validating the target kernel's supported behavior.
