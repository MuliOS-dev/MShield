// SPDX-License-Identifier: GPL-2.0-only
/*
 * MShield: experimental Linux Security Module for MuliOS.
 * Initial scope: kernel-enforced ptrace restrictions.
 */
#include <linux/capability.h>
#include <linux/cred.h>
#include <linux/errno.h>
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/lsm_hooks.h>
#include <linux/ptrace.h>
#include <linux/ratelimit.h>
#include <linux/sched.h>
#include <linux/user_namespace.h>
#include <uapi/linux/lsm.h>
#include "mshield_policy.h"

#define MSHIELD_SCOPE_OFF          0
#define MSHIELD_SCOPE_DESCENDANTS  1
#define MSHIELD_SCOPE_CAPABILITY   2
#define MSHIELD_SCOPE_DENY_ALL     3

static int mshield_ptrace_scope = MSHIELD_DEFAULT_PTRACE_SCOPE;

static int __init mshield_parse_ptrace_scope(char *value)
{
	int scope;

	if (kstrtoint(value, 0, &scope) || scope < MSHIELD_SCOPE_OFF ||
	    scope > MSHIELD_SCOPE_DENY_ALL) {
		pr_err("MShield: invalid ptrace_scope; expected 0 to 3\n");
		return 1;
	}
	WRITE_ONCE(mshield_ptrace_scope, scope);
	return 1;
}
early_param("mshield.ptrace_scope", mshield_parse_ptrace_scope);

/* Walk the real-parent chain under RCU, at process rather than thread level. */
static bool mshield_is_descendant(struct task_struct *parent,
				  struct task_struct *child)
{
	bool found = false;

	rcu_read_lock();
	if (!thread_group_leader(parent))
		parent = rcu_dereference(parent->group_leader);

	while (child && child->pid > 0) {
		if (!thread_group_leader(child))
			child = rcu_dereference(child->group_leader);
		if (child == parent) {
			found = true;
			break;
		}
		child = rcu_dereference(child->real_parent);
	}
	rcu_read_unlock();
	return found;
}

static bool mshield_has_ptrace_capability(struct task_struct *target)
{
	bool allowed;

	rcu_read_lock();
	allowed = ns_capable(__task_cred(target)->user_ns, CAP_SYS_PTRACE);
	rcu_read_unlock();
	return allowed;
}

static int mshield_deny_ptrace(struct task_struct *target,
			       const char *operation, int scope)
{
	pr_warn_ratelimited("MShield: denied %s tracer=%d target=%d scope=%d\n",
			    operation, task_pid_nr(current),
			    task_pid_nr(target), scope);
	return -EPERM;
}

static int mshield_ptrace_access_check(struct task_struct *child,
				       unsigned int mode)
{
	int scope = READ_ONCE(mshield_ptrace_scope);

	if (!(mode & PTRACE_MODE_ATTACH) || scope == MSHIELD_SCOPE_OFF)
		return 0;

	switch (scope) {
	case MSHIELD_SCOPE_DESCENDANTS:
		if (mshield_is_descendant(current, child) ||
		    mshield_has_ptrace_capability(child))
			return 0;
		break;
	case MSHIELD_SCOPE_CAPABILITY:
		if (mshield_has_ptrace_capability(child))
			return 0;
		break;
	case MSHIELD_SCOPE_DENY_ALL:
	default:
		break;
	}
	return mshield_deny_ptrace(child, "ptrace attach", scope);
}

static int mshield_ptrace_traceme(struct task_struct *parent)
{
	int scope = READ_ONCE(mshield_ptrace_scope);

	switch (scope) {
	case MSHIELD_SCOPE_OFF:
	case MSHIELD_SCOPE_DESCENDANTS:
		return 0;
	case MSHIELD_SCOPE_CAPABILITY:
		if (has_ns_capability(parent, current_user_ns(), CAP_SYS_PTRACE))
			return 0;
		break;
	case MSHIELD_SCOPE_DENY_ALL:
	default:
		break;
	}
	return mshield_deny_ptrace(current, "PTRACE_TRACEME", scope);
}

static const struct lsm_id mshield_lsmid = {
	.name = "mshield",
	/* Private LSM: no upstream identifier is assigned yet. */
	.id = LSM_ID_UNDEF,
};

static struct security_hook_list mshield_hooks[] __ro_after_init = {
	LSM_HOOK_INIT(ptrace_access_check, mshield_ptrace_access_check),
	LSM_HOOK_INIT(ptrace_traceme, mshield_ptrace_traceme),
};

static int __init mshield_init(void)
{
	security_add_hooks(mshield_hooks, ARRAY_SIZE(mshield_hooks),
			   &mshield_lsmid);
	pr_info("MShield: initialized; ptrace_scope=%d\n",
		READ_ONCE(mshield_ptrace_scope));
	return 0;
}

DEFINE_LSM(mshield) = {
	.id = &mshield_lsmid,
	.init = mshield_init,
};
