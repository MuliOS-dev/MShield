# SPDX-License-Identifier: GPL-2.0-only
.PHONY: test policies shellcheck

test:
	python3 -m unittest discover -s tests -v
	bash -n build.sh

policies:
	@for policy in policies/*.conf; do python3 tools/mshield_policy.py check "$$policy"; done

shellcheck:
	command -v shellcheck
	shellcheck build.sh
