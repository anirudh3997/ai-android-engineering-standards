#!/usr/bin/env bash
# Verify 16 KB page-size support for native libraries (Android 15+). Google Play
# blocks non-compliant app updates from 1 Feb 2027 (verify current policy).
#
# Usage:
#   bash <skill-dir>/scripts/check_elf_alignment.sh path/to/app-release.apk
#   bash <skill-dir>/scripts/check_elf_alignment.sh path/to/app-release.aab
#   bash <skill-dir>/scripts/check_elf_alignment.sh path/to/libs-dir
#
# Checks:
#   1. Every LOAD segment of every 64-bit .so has p_align >= 0x4000 (16 KB).
#      32-bit libs are reported as SKIP: the 16 KB requirement applies to the
#      64-bit ABIs (arm64-v8a, x86_64) only.
#      APK: lib/** is checked. AAB: <module>/lib/** for every module (base and
#      feature modules). Directory: every *.so below it (symlinks followed).
#   2. APK only: zipalign -c -P 16 4 passes (uncompressed .so 16 KB zip-aligned).
#      Needs zipalign with -P (build-tools 35+); otherwise reported as SKIP.
#      AAB: zip alignment is not checked (use bundletool to build APKs first).
#   This script does not check GNU_RELRO.
#
# Exit codes:
#   0  every checked library passes (or there is nothing to check)
#   1  at least one library fails, or a library cannot be parsed as ELF,
#      or APK zip alignment verification fails
#   2  usage or tooling error (bad arguments, missing unzip/readelf, corrupt
#      or unreadable archive, zipalign crashed)
#
# Works with macOS /bin/bash 3.2.

set -euo pipefail

usage() { echo "usage: $0 <apk | aab | directory>" >&2; }

target="${1:-}"
if [[ -z "$target" ]]; then
  usage
  exit 2
fi
if [[ ! -e "$target" ]]; then
  echo "error: not found: $target" >&2
  exit 2
fi

tmpdir=""
cleanup() {
  if [[ -n "$tmpdir" ]]; then
    rm -rf "$tmpdir"
  fi
}
trap cleanup EXIT

# Mode: dir | apk | aab (extension matched case-insensitively).
mode=""
if [[ -d "$target" ]]; then
  mode="dir"
else
  lower="$(printf '%s' "$target" | tr '[:upper:]' '[:lower:]')"
  case "$lower" in
    *.apk) mode="apk" ;;
    *.aab) mode="aab" ;;
    *)
      echo "error: not an .apk, .aab or directory: $target" >&2
      usage
      exit 2
      ;;
  esac
fi

readelf_bin="$(command -v llvm-readelf || command -v readelf || true)"
if [[ -z "$readelf_bin" ]]; then
  echo "error: neither llvm-readelf nor readelf found (install the NDK or binutils)" >&2
  exit 2
fi

if [[ "$mode" == "dir" ]]; then
  dir="$target"
else
  command -v unzip >/dev/null 2>&1 || { echo "error: unzip required" >&2; exit 2; }
  if ! unzip -tqq "$target" >/dev/null 2>&1; then
    echo "error: cannot read archive (corrupt or not a zip): $target" >&2
    exit 2
  fi
  tmpdir="$(mktemp -d)"
  if [[ "$mode" == "aab" ]]; then
    pattern='*/lib/*'
  else
    pattern='lib/*'
  fi
  rc=0
  unzip -qq -o "$target" "$pattern" -d "$tmpdir" >/dev/null 2>&1 || rc=$?
  case "$rc" in
    0) ;;
    11) ;; # no entries matched: the archive has no native libraries
    *)
      echo "error: unzip failed (rc $rc) extracting '$pattern' from: $target" >&2
      exit 2
      ;;
  esac
  dir="$tmpdir"
fi

echo "Using $readelf_bin"

# Only <module>/lib/... counts for an AAB (unzip's * also matches '/').
aab_lib_re='^[^/]+/lib/'

found=0 n_ok=0 n_fail=0 n_err=0 n_skip=0
fail=0
tool_err=0

while IFS= read -r -d '' lib; do
  if [[ -n "$tmpdir" ]]; then
    shown="${lib#"$tmpdir"/}"
    if [[ "$mode" == "aab" && ! "$shown" =~ $aab_lib_re ]]; then
      continue
    fi
  else
    shown="$lib"
  fi
  found=$((found + 1))

  if ! header="$("$readelf_bin" -h "$lib" 2>&1)"; then
    echo "ERROR $shown (readelf -h failed: not a readable ELF file)"
    n_err=$((n_err + 1)); fail=1
    continue
  fi
  class="$(printf '%s\n' "$header" | awk -F: '$1 ~ /^[[:space:]]*Class$/ {gsub(/[[:space:]]/, "", $2); print $2; exit}')"
  case "$class" in
    ELF64) ;;
    ELF32)
      echo "SKIP $shown (32-bit ELF; 16 KB requirement applies to 64-bit ABIs only)"
      n_skip=$((n_skip + 1))
      continue
      ;;
    *)
      echo "ERROR $shown (unknown ELF class: '${class:-none}')"
      n_err=$((n_err + 1)); fail=1
      continue
      ;;
  esac

  if ! phdrs="$("$readelf_bin" -Wl "$lib" 2>&1)"; then
    echo "ERROR $shown (readelf -Wl failed)"
    n_err=$((n_err + 1)); fail=1
    continue
  fi
  aligns="$(printf '%s\n' "$phdrs" | awk '$1=="LOAD" {print $NF}')"
  if [[ -z "$aligns" ]]; then
    echo "ERROR $shown (no LOAD segments found)"
    n_err=$((n_err + 1)); fail=1
    continue
  fi

  bad=""
  while IFS= read -r align; do
    if [[ ! "$align" =~ ^0x[0-9a-fA-F]+$ ]] || (( align < 16384 )); then
      bad="$bad $align"
    fi
  done <<< "$aligns"

  if [[ -n "$bad" ]]; then
    echo "FAIL $shown (LOAD p_align:$bad; need >= 0x4000)"
    n_fail=$((n_fail + 1)); fail=1
  else
    echo "OK   $shown"
    n_ok=$((n_ok + 1))
  fi
done < <(find -L "$dir" -type f -name '*.so' -print0 | sort -z)

if [[ $found -eq 0 ]]; then
  if [[ "$mode" == "dir" ]]; then
    echo "No .so files found under: $target (nothing to check)"
  else
    echo "No native libraries in archive: $target (nothing to check)"
  fi
  exit 0
fi

echo "Libraries: $found found, $n_ok ok, $n_fail fail, $n_err error, $n_skip skipped (32-bit)"

# --- zip alignment -----------------------------------------------------------

# Print "major<TAB>minor<TAB>patch" for a build-tools version dir name.
version_key() {
  local v="$1" maj min patch rest
  maj="${v%%.*}"
  rest="${v#*.}"
  if [[ "$rest" == "$v" ]]; then rest=""; fi
  min="${rest%%.*}"
  patch="${rest#*.}"
  if [[ "$patch" == "$rest" ]]; then patch=""; fi
  maj="${maj%%[!0-9]*}"; min="${min%%[!0-9]*}"; patch="${patch%%[!0-9]*}"
  printf '%s\t%s\t%s' "${maj:-0}" "${min:-0}" "${patch:-0}"
}

# Candidates: PATH first, then SDK build-tools newest first.
zipalign_candidates() {
  local p root d name
  p="$(command -v zipalign || true)"
  if [[ -n "$p" ]]; then
    printf '%s\n' "$p"
  fi
  for root in "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" \
              "$HOME/Library/Android/sdk" "$HOME/Android/Sdk"; do
    root="${root%/}"
    [[ -n "$root" && -d "$root/build-tools" ]] || continue
    for d in "$root"/build-tools/*/; do
      [[ -x "${d}zipalign" ]] || continue
      name="${d%/}"; name="${name##*/}"
      printf '%s\t%s\n' "$(version_key "$name")" "${d}zipalign"
    done
  done | sort -t "$(printf '\t')" -k1,1nr -k2,2nr -k3,3nr | awk -F '\t' '{print $NF}'
}

supports_P() {
  local help
  help="$("$1" 2>&1 || true)"
  case "$help" in
    *"-P <"*|*"[-P "*) return 0 ;;
    *) return 1 ;;
  esac
}

if [[ "$mode" == "apk" ]]; then
  zipalign_bin=""
  first_found=""
  while IFS= read -r cand; do
    [[ -n "$cand" ]] || continue
    [[ -n "$first_found" ]] || first_found="$cand"
    if supports_P "$cand"; then
      zipalign_bin="$cand"
      break
    fi
  done < <(zipalign_candidates)

  if [[ -n "$zipalign_bin" ]]; then
    zrc=0
    "$zipalign_bin" -c -P 16 4 "$target" >/dev/null 2>&1 || zrc=$?
    case "$zrc" in
      0) echo "OK   APK zip alignment (16 KB, uncompressed .so; $zipalign_bin)" ;;
      1)
        echo "FAIL APK zip alignment; details: \"$zipalign_bin\" -c -v -P 16 4 \"$target\""
        fail=1
        ;;
      *)
        echo "ERROR APK zip alignment (zipalign at $zipalign_bin exited rc $zrc)"
        tool_err=1
        ;;
    esac
  elif [[ -n "$first_found" ]]; then
    echo "SKIP APK zip alignment (zipalign at $first_found lacks -P; need build-tools 35+)"
  else
    echo "SKIP APK zip alignment (zipalign not found; need build-tools 35+)"
  fi
elif [[ "$mode" == "aab" ]]; then
  echo "SKIP zip alignment (AAB; build APKs with bundletool build-apks, then check them)"
fi

if [[ $fail -ne 0 ]]; then
  cat <<'EOF'

Fix hints:
- NDK r28+ builds 16 KB-aligned libraries by default; rebuild with it.
- NDK r27 and lower: add linker flags
    -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384
- Update prebuilt third-party .so files / AARs to 16 KB-compatible versions.
- Use AGP 8.5.1+ so uncompressed native libraries are 16 KB zip-aligned.
- android:pageSizeCompat only enables a compatibility mode; it is not a fix.
- This script does not check GNU_RELRO. See
  https://developer.android.com/guide/practices/page-sizes
EOF
  exit 1
fi

if [[ $tool_err -ne 0 ]]; then
  exit 2
fi
exit 0
