# SPDX-License-Identifier: GPL-2.0-only
PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin

.PHONY: test policies shellcheck install-tools

test:
	python3 -m unittest discover -s tests -v
	bash -n build.sh

policies:
	@for policy in policies/*.conf; do python3 tools/mshield_policy.py check "$$policy"; done

shellcheck:
	command -v shellcheck
	shellcheck build.sh

install-tools:
	install -Dm755 tools/mshieldctl "$(DESTDIR)$(BINDIR)/mshieldctl"
	install -Dm755 tools/mshield-av "$(DESTDIR)$(BINDIR)/mshield-av"
	install -Dm644 tools/mshield_policy.py "$(DESTDIR)$(BINDIR)/mshield_policy.py"
