# MShield security platform: implementation plan

**Status: partial implementation; not production-ready.** MShield currently provides ptrace controls and an optional on-demand ClamAV front end. This document is not a claim that MShield provides the remaining controls listed here.

## Objective

Build a defense-in-depth security platform for MuliOS that complements Linux security mechanisms. MShield must not be described as “better than SELinux” until independently reviewed, tested against a defined threat model, and shown to meet measurable criteria. SELinux is a mature mandatory access-control system; replacing it requires a complete policy model, labeling, userspace integration, administration tools, auditability, and long-term maintenance.

## Security principles

1. **Enforcement, not UI claims.** A control is enabled only when runtime evidence confirms it is active. Missing configuration, unavailable services, parse errors, and policy-load failures must be visible and must not silently become “protected.”
2. **Least privilege.** Default-deny only where a supported policy and recovery path exist. Avoid a global deny mode that makes normal boot or repair impossible.
3. **Separation of concerns.** Kernel reference-monitor decisions belong in kernel code; malware scanning, signature updates, quarantine workflows, and user notifications belong in userspace services with minimal privileges.
4. **Defense in depth.** Integrate existing Linux controls rather than reimplementing them incompletely. Evaluate SELinux or AppArmor, Landlock, seccomp, namespaces, capabilities, IMA/EVM, dm-verity, Secure Boot, and kernel lockdown for their distinct purposes.
5. **Fail safely and recoverably.** Never silently bypass policy. Preserve a known-good boot entry, signed recovery path, and administrator-controlled rollback procedure.
6. **Auditable behavior.** Record denials and policy transitions with enough context to investigate, without logging secrets.
7. **Compatibility and performance.** Measure boot time, syscall overhead, memory use, desktop compatibility, and false positives on representative workloads.
8. **No absolute guarantees.** No product can guarantee that all malware, exploits, or system failures will be prevented.

## Threat model

### In scope
- Unprivileged processes attempting to inspect or interfere with unrelated processes.
- Compromised applications attempting to access files, devices, credentials, or network resources outside their authorization.
- Malicious or tampered executable files detectable by configured signatures, hashes, or supported behavioral indicators.
- Unauthorized changes to protected system files and boot artifacts where integrity measurement and verified boot are configured.
- Misconfiguration, policy drift, failed security services, and attempts to disable protections by non-administrators.

### Trust boundaries and limitations
- A compromised kernel, malicious firmware, unrestricted physical attacker, or administrator with full control of the boot chain may defeat many in-OS protections.
- A scanner cannot identify every novel or obfuscated malicious file. Signature, heuristic, and reputation-based detection have false positives and false negatives.
- A kernel LSM is not a virus scanner. Scanning every file in a security hook is unsafe and can create deadlocks, latency, and denial-of-service vulnerabilities.
- Process access restrictions do not implement file MAC, network policy, syscall filtering, or verified boot.
- A feature is not enforced solely because it compiled or a config file exists.

## Target architecture

### Layer 1 — Kernel reference monitor
Keep current ptrace restrictions narrow and explicitly documented. Add kernel-level tests for each scope, namespace/capability cases, thread-group behavior, PTRACE_TRACEME, LSM stacking, and concurrency before expanding hooks. Review every hook against the exact supported kernel version.

For broad mandatory access control, prefer integrating and shipping a mature MAC implementation (initially SELinux or AppArmor) with maintained policy and userspace. Do not invent a replacement policy language until it can enforce file, process, IPC, mount, and network boundaries with equivalent audit and administration support.

### Layer 2 — Application confinement
Evaluate and integrate Landlock for supported per-application filesystem restrictions; seccomp profiles for high-risk application classes; user, mount, PID, network, and IPC namespaces; systemd sandboxing for services; capability reduction; and device access restrictions. Test each profile for compatibility and provide a documented recovery path.

### Layer 3 — Integrity and trusted boot
Support Secure Boot and a documented signed-kernel/module trust chain. Evaluate IMA measurement/appraisal and EVM, including key provisioning and rotation. Consider dm-verity for immutable system images. Protect policy and security-service configuration with ownership/mode checks and integrity measurement. Verify at boot which controls are active and clearly report missing trust anchors or unenforced modes. A kernel option alone is not enough; these features require distribution-level key and boot integration.

### Layer 4 — Malware detection and response
The current `mshield-av` helper delegates on-demand scanning to ClamAV `clamscan`, reports detections and failed/incomplete scans distinctly, requires ClamAV to accept a database no older than seven days, and never modifies scanned files. It does not schedule scans or enforce scan-before-execute. Next steps are signed definition-update monitoring, carefully scoped scheduled scans, and separately configured real-time monitoring after race, resource, and compatibility testing. Quarantine must use a root-owned, non-executable directory with restrictive permissions, safe naming, and an auditable restore flow. Do not automatically delete files by default. Never execute suspect files for analysis.

A kernel hook must not perform slow scanning or call arbitrary userspace synchronously. If scanning-before-execution is required, use a supported architecture with a defined timeout, race-free file identity checks, and a tested recovery path; do not improvise blocking logic inside arbitrary LSM hooks.

### Layer 5 — Audit and response
Produce structured records for policy load, enforcement status, denials, scanner results, definition updates, and quarantine actions. Rate-limit repeated events without hiding aggregate counts. Protect logs from ordinary-user tampering, integrate with the system journal and optional remote collection, and keep secrets out of logs. Provide actionable alerts and incident-response guidance.

### Layer 6 — Updates and supply chain
Pin upstream sources and verify checksums/signatures. Generate an SBOM for shipped binaries and packages. Scan dependencies and build artifacts; use reproducible builds where feasible. Require CI tests, review, and signed release artifacts. Maintain an explicit supported-kernel matrix; every kernel update must rebuild and rerun integration and runtime tests.

## Delivery gates

### Gate A — Existing LSM correctness
- [ ] Build against the exact supported MuliOS kernel source and config.
- [ ] Add automated runtime tests for allowed and denied attach, PTRACE_TRACEME, and read-mode checks.
- [ ] Test root/user-namespace capability boundaries and thread-group/parent traversal.
- [ ] Test stacking with configured LSMs and SELinux/AppArmor where supported.
- [ ] Confirm active LSM list and effective scope values after boot.
- [ ] Run kernel sanitizers/debug options where feasible and inspect denial/audit behavior.
- [ ] Boot and test in a disposable VM; retain a known-good kernel.

### Gate B — MAC and confinement
- [ ] Select SELinux or AppArmor based on maintenance and integration cost.
- [ ] Ship maintained policies for the base OS and supported applications.
- [ ] Prove enforcing mode at runtime; test expected denials and allowed workflows.
- [ ] Add policy lint, regression, and upgrade tests.
- [ ] Document policy administration and recovery from a bad policy.

### Gate C — Malware scanning
- [x] Provide an on-demand wrapper around a maintained scanning engine.
- [ ] Package the engine and define its trust/update model for MuliOS installations.
- [ ] Test clean files, known test signatures such as EICAR in isolated tests, corrupt definitions, false positives, and scanner outages.
- [ ] Test quarantine permissions, symlinks, hardlinks, rename races, disk exhaustion, and restore authorization.
- [ ] Measure scan latency and CPU/memory impact.
- [ ] Clearly distinguish scanned/no detection, scan failed, and not scanned.

### Gate D — Integrity and release assurance
- [ ] Document Secure Boot and signing-key lifecycle.
- [ ] Evaluate IMA/EVM and/or dm-verity for supported deployment models.
- [ ] Produce SBOMs, signed artifacts, vulnerability reports, and reproducible-build evidence where feasible.
- [ ] Obtain independent review of kernel and userspace security-sensitive code.
- [ ] Publish limitations and a vulnerability-reporting process.

## Release claims

Until the gates above pass, describe MShield as an **experimental ptrace-control LSM with a security-platform roadmap**. Do not claim it replaces SELinux, guarantees malware prevention, or makes the OS immune to attacks. Every advertised protection must map to a testable control and runtime evidence.
