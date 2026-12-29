# MShield threat model

**Status:** experimental ptrace-control LSM; not independently audited.

## Objective and assets

MShield aims to reduce unauthorized inspection or manipulation of one process by another on a multi-user MuliOS system. Protected assets include process memory, application secrets, credentials, tokens, and confidentiality boundaries between unrelated processes and users.

## Adversaries

- An unprivileged local process attaching to an unrelated process.
- Malware running as an ordinary user and attempting to inspect another user's processes.
- A compromised ordinary account attempting to cross process boundaries.

## Trust assumptions

- The running kernel and MShield are not already compromised.
- The booted image is the reviewed image.
- `mshield` appears in the active LSM list; compiling it alone is insufficient.
- Linux DAC, capabilities, namespaces and other active LSMs continue to apply.
- Bootloader access is controlled. MShield ignores boot-time scope requests below the compiled policy floor, but someone able to change `lsm=` can omit MShield, or boot another kernel, unless boot integrity is enforced.

## Enforced policy

- `ptrace_scope=0`: MShield adds no ptrace attach or `PTRACE_TRACEME` restriction.
- `ptrace_scope=1`: ptrace attach is allowed for descendants of the tracer or a tracer with `CAP_SYS_PTRACE` in the target's user namespace. `PTRACE_TRACEME` gets no additional restriction.
- `ptrace_scope=2`: ptrace attach and `PTRACE_TRACEME` require the relevant `CAP_SYS_PTRACE` check.
- `ptrace_scope=3`: MShield denies ptrace attach and `PTRACE_TRACEME`.
- `ptrace_read_scope=0`: no additional restriction for accesses using `PTRACE_MODE_READ`.
- `ptrace_read_scope=1`: such accesses are allowed for descendants of the caller or a caller with target-namespace `CAP_SYS_PTRACE`.
- `ptrace_read_scope=2`: such accesses require target-namespace `CAP_SYS_PTRACE`.
- `ptrace_read_scope=3`: MShield denies these read-mode checks.

The read setting only covers interfaces that reach the `ptrace_access_check` LSM hook with `PTRACE_MODE_READ`. It is not a blanket restriction on every procfs file or every way a process may inspect another process.

## Out of scope

This version does not prevent kernel exploitation, malicious kernel modules, physical or DMA attacks, access through interfaces outside the hooks, privileged control of the running kernel, booting another kernel, general file/network/syscall abuse, or tampering with unprotected boot configuration. It adds no policy to file opens, executable loading, sockets, mounts, BPF, or module loading.

The optional `mshield-av` helper delegates on-demand scanning to ClamAV. It is not an LSM hook, does not block execution or file access, and cannot guarantee detection. A clean result only means the selected scanner and database reported no detection for the inspected paths.

## Limitations

- A MShield allow result does not override a denial by normal Linux checks or another LSM.
- LSM hooks are not a stable out-of-tree ABI; kernel upgrades require review and retesting.
- MShield has no assigned upstream LSM ID and exposes no LSM context attributes.
- Restrictive read scopes can disrupt monitoring, procfs consumers, profilers and debugging workflows.
- The code has not been independently audited and should not be described as fully secure.

## Validation goals

1. Build against the exact MuliOS kernel source and final configuration.
2. Confirm `mshield` appears in `/sys/kernel/security/lsm`.
3. Test allowed and denied attach, traceme and read cases for every relevant scope.
4. Test stacking with Yama and other active LSMs.
5. Check logs, desktop workflows and recovery.
6. Review namespace/capability behavior and concurrency assumptions.
7. Keep a known-good kernel installed until the new kernel is validated.
