# Security policy

MShield is experimental kernel security code. Do not use it as the only security boundary for sensitive or production systems.

## Reporting a vulnerability

Do not publish exploit details in a public issue before maintainers have had a reasonable opportunity to investigate. Use GitHub's private vulnerability reporting for this repository if enabled, or contact a MuliOS maintainer through a trusted private channel.

Include affected commit, kernel release/configuration, policy scope, boot parameters, reproducible steps and relevant kernel logs. Remove passwords, tokens, personal data and unrelated private logs.

Reports may cover policy bypasses, incorrect allow/deny decisions, kernel crashes, races, namespace/capability mistakes, and integration that silently leaves MShield inactive. MShield has not been independently audited; keep a known-good kernel available.
