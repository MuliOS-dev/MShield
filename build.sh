#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_POLICY="$ROOT_DIR/policies/default.conf"

usage() {
  cat <<'USAGE'
MShield kernel build

Usage:
  ./build.sh --test
  ./build.sh KERNEL_SRC [POLICY_FILE]

Environment:
  KERNEL_SRC      Linux 7.2.x source tree (alternative to first argument)
  KERNEL_CONFIG   Optional kernel .config, e.g. MuliOS kernel/config.x86_64
  POLICY_FILE     Policy file (alternative to second argument)
  BUILD_DIR       Build/output directory (default: ./build/kernel-build)
  JOBS            Parallel make jobs (default: detected CPU count)

MShield is built into the kernel; this does not produce a standalone .ko.
USAGE
}
if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then usage; exit 0; fi
if [[ "${1:-}" == "--test" ]]; then
  python3 -m unittest discover -s "$ROOT_DIR/tests" -v
  bash -n "$ROOT_DIR/build.sh"
  for policy in "$ROOT_DIR"/policies/*.conf; do
    python3 "$ROOT_DIR/tools/mshield_policy.py" check "$policy"
  done
  exit 0
fi

KERNEL_SRC="${KERNEL_SRC:-${1:-}}"
POLICY_FILE="${POLICY_FILE:-${2:-$DEFAULT_POLICY}}"
BUILD_DIR="${BUILD_DIR:-$ROOT_DIR/build/kernel-build}"
JOBS="${JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf '2')}"
if [[ "${EUID}" -eq 0 ]]; then
  echo "error: do not run a kernel build as root; use a regular build user" >&2
  exit 2
fi
if [[ -z "$KERNEL_SRC" || ! -f "$KERNEL_SRC/Makefile" ]]; then
  echo "error: provide a Linux 7.2.x source directory as the first argument" >&2; usage >&2; exit 2
fi
if [[ ! "$JOBS" =~ ^[1-9][0-9]*$ ]]; then echo "error: JOBS must be a positive integer" >&2; exit 2; fi
if [[ ! -f "$POLICY_FILE" ]]; then echo "error: policy not found: $POLICY_FILE" >&2; exit 2; fi
KERNEL_SRC="$(cd -- "$KERNEL_SRC" && pwd)"
POLICY_FILE="$(cd -- "$(dirname -- "$POLICY_FILE")" && pwd)/$(basename -- "$POLICY_FILE")"
BUILD_DIR="$(mkdir -p -- "$BUILD_DIR" && cd -- "$BUILD_DIR" && pwd)"
SCOPE="$(python3 "$ROOT_DIR/tools/mshield_policy.py" scope "$POLICY_FILE")"
READ_SCOPE="$(python3 "$ROOT_DIR/tools/mshield_policy.py" read-scope "$POLICY_FILE")"

echo "== MShield preflight =="
python3 -m unittest discover -s "$ROOT_DIR/tests" -v
python3 "$ROOT_DIR/tools/mshield_policy.py" check "$POLICY_FILE"
echo "Kernel source: $KERNEL_SRC"
echo "Build directory: $BUILD_DIR"
echo "Policy scope: $SCOPE"
echo "Read scope: $READ_SCOPE"

echo "== Integrating MShield =="
python3 "$ROOT_DIR/tools/integrate_kernel.py" install --kernel-src "$KERNEL_SRC" --repo-root "$ROOT_DIR" --scope "$SCOPE" --read-scope "$READ_SCOPE"

if [[ -n "${KERNEL_CONFIG:-}" ]]; then
  [[ -f "$KERNEL_CONFIG" ]] || { echo "error: KERNEL_CONFIG not found: $KERNEL_CONFIG" >&2; exit 2; }
  cp -- "$KERNEL_CONFIG" "$BUILD_DIR/.config"
elif [[ -f "$BUILD_DIR/.config" ]]; then
  echo "Reusing $BUILD_DIR/.config"
elif [[ -f "$KERNEL_SRC/.config" ]]; then
  cp -- "$KERNEL_SRC/.config" "$BUILD_DIR/.config"
else
  echo "No config supplied; generating x86 defconfig."
  make -C "$KERNEL_SRC" O="$BUILD_DIR" ARCH=x86 defconfig
fi

echo "== Configuring =="
python3 "$ROOT_DIR/tools/integrate_kernel.py" configure --config "$BUILD_DIR/.config"
make -C "$KERNEL_SRC" O="$BUILD_DIR" ARCH=x86 olddefconfig
# olddefconfig can normalize config values; reapply MShield symbols, then verify.
python3 "$ROOT_DIR/tools/integrate_kernel.py" configure --config "$BUILD_DIR/.config"
if ! grep -q '^CONFIG_SECURITY=y$' "$BUILD_DIR/.config"; then echo "error: CONFIG_SECURITY is not enabled" >&2; exit 2; fi
if ! grep -q '^CONFIG_SECURITY_MSHIELD=y$' "$BUILD_DIR/.config"; then echo "error: CONFIG_SECURITY_MSHIELD is not enabled" >&2; exit 2; fi
if ! grep -q '^CONFIG_LSM=".*mshield' "$BUILD_DIR/.config"; then echo "error: mshield is missing from CONFIG_LSM" >&2; exit 2; fi

echo "== Building kernel image and configured modules =="
make -C "$KERNEL_SRC" O="$BUILD_DIR" ARCH=x86 -j"$JOBS" bzImage modules
OUT_DIR="$BUILD_DIR/out"
ROOTFS_DIR="$OUT_DIR/rootfs"
mkdir -p -- "$ROOTFS_DIR"
IMAGE="$BUILD_DIR/arch/x86/boot/bzImage"
[[ -s "$IMAGE" ]] || { echo "error: kernel image missing: $IMAGE" >&2; exit 1; }
install -m 0644 "$IMAGE" "$OUT_DIR/vmlinuz-mshield"
install -m 0644 "$BUILD_DIR/.config" "$OUT_DIR/mshield.config"
make -C "$KERNEL_SRC" O="$BUILD_DIR" ARCH=x86 INSTALL_MOD_PATH="$ROOTFS_DIR" modules_install
KERNEL_RELEASE="$(make -s -C "$KERNEL_SRC" O="$BUILD_DIR" ARCH=x86 kernelrelease)"
{
  printf 'MShield build\nKernel source: %s\nKernel release: %s\n' "$KERNEL_SRC" "$KERNEL_RELEASE"
  printf 'Policy file: %s\nCompiled ptrace_scope default: %s\n' "$POLICY_FILE" "$SCOPE"
  printf 'Image: %s\nConfig: %s\nModules root: %s\n' "$OUT_DIR/vmlinuz-mshield" "$OUT_DIR/mshield.config" "$ROOTFS_DIR"
} > "$OUT_DIR/manifest.txt"
echo "Build complete: $OUT_DIR/vmlinuz-mshield"
echo "Modules staged under: $ROOTFS_DIR/lib/modules/$KERNEL_RELEASE"
echo "MShield is built in; do not run modprobe mshield."
echo "Review the image and keep a known-good kernel before booting it."
