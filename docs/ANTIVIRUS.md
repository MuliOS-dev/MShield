# Antivirus integration

MShield's optional `mshield-av` command provides on-demand scanning through ClamAV's maintained `clamscan` engine. Scanning stays in userspace; MShield's LSM hooks do not read file contents, block executions, quarantine files, or perform real-time scanning.

## Install

On Arch Linux, install ClamAV and the MShield helper:

```bash
sudo pacman -S clamav
sudo make install-tools PREFIX=/usr
```

To stage the helper into a package or image instead of installing it directly:

```bash
make install-tools DESTDIR=/path/to/stage PREFIX=/usr
```

Refresh ClamAV's signature database and configure automatic updates using the ClamAV service or timer that suits the system. On Arch, the available update units are `clamav-freshclam.service` and `clamav-freshclam-once.timer` ([ArchWiki ClamAV guide](https://wiki.archlinux.org/title/ClamAV)). A scanner can run with an old database, so keep updates healthy and monitor their service status.

## Use

```bash
mshield-av status
mshield-av scan ~/Downloads
mshield-av scan /path/to/file /path/to/another-directory
```

`status` checks whether ClamAV starts and reports its version; it does not verify that signatures are current. `scan` recursively scans the requested paths, does not cross filesystem mount points, does not follow file or directory symlinks, fails if the ClamAV database is more than seven days old, and asks ClamAV to alert when scan limits are exceeded. It never deletes, moves, or modifies detected files. Exit status is `0` when there are no detections or scan-limit alerts, `1` when ClamAV reports malware or a scan-limit alert, and `2` when scanning fails, the database is stale, or scanning is incomplete. An interrupted scan returns `130`.

Run scans as an ordinary user when possible. Running as root exposes more files but also gives a compromised scanner more authority while it parses untrusted files.

Review ClamAV output for skipped files and access errors. A no-detection result is not proof that a file is safe; scanners have false negatives and may not inspect every format or oversized file. Do not use this helper as a substitute for patching, least-privilege policy, backups, or an independently configured real-time scanner. ClamAV's own `clamonacc` and `clamd` components are separate services and require their own configuration and validation. See the [ClamAV scanning manual](https://docs.clamav.net/manual/Usage/Scanning.html) for scanner behavior and options.

The helper passes arguments directly to `clamscan` without a shell and converts scan paths to absolute lexical paths without resolving symlinks first. It intentionally has no automatic quarantine or deletion mode.
