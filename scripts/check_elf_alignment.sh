#!/usr/bin/env bash
# Verify 16 KB page-size support for native libraries (Android 15+; Play blocks
# non-compliant updates from 1 Feb 2027).
#
# Usage:
#   scripts/check_elf_alignment.sh path/to/app-release.apk
#   scripts/check_elf_alignment.sh path/to/libs-dir
#
# Checks:
#   1. Every ELF LOAD segment in every .so has p_align >= 0x4000 (16 KB).
#   2. For APKs: zipalign -c -P 16 4 passes (uncompressed .so 16 KB zip-aligned).
#
# Exit code 0 = all checked files pass, 1 = at least one failure, 2 = usage/tooling error.

set -euo pipefail

target="${1:-}"
if [[ -z "$target" ]]; then
  echo "usage: $0 <apk | directory>" >&2
  exit 2
fi
if [[ ! -e "$target" ]]; then
  echo "not found: $target" >&2
  exit 2
fi

tmpdir=""
cleanup() { [[ -n "$tmpdir" ]] && rm -rf "$tmpdir"; }
trap cleanup EXIT

if [[ "$target" == *.apk || "$target" == *.aab ]]; then
  tmpdir="$(mktemp -d)"
  if [[ "$target" == *.aab ]]; then
    unzip -q -o "$target" 'base/lib/*' -d "$tmpdir" 2>/dev/null || true
  else
    unzip -q -o "$target" 'lib/*' -d "$tmpdir" 2>/dev/null || true
  fi
  dir="$tmpdir"
else
  dir="$target"
fi

readelf_bin="$(command -v llvm-readelf || command -v readelf || true)"
if [[ -z "$readelf_bin" ]]; then
  echo "error: neither llvm-readelf nor readelf found (install NDK or binutils)" >&2
  exit 2
fi
echo "Using $readelf_bin"

mapfile -t libs < <(find "$dir" -type f -name '*.so' | sort)
if [[ ${#libs[@]} -eq 0 ]]; then
  echo "No .so files found under: $dir (nothing to check)"
  exit 0
fi

fail=0
for lib in "${libs[@]}"; do
  bad=""
  while read -r _type align; do
    [[ "$_type" == "LOAD" ]] || continue
    if [[ ! "$align" =~ ^0x[0-9a-fA-F]+$ ]] || (( align < 16384 )); then
      bad+=" $align"
    fi
  done < <("$readelf_bin" -Wl "$lib" 2>/dev/null | awk '$1=="LOAD"{print $1, $NF}')

  if [[ -n "$bad" ]]; then
    echo "FAIL $lib (LOAD p_align:$bad; need >= 0x4000)"
    fail=1
  else
    echo "OK   $lib"
  fi
done

if [[ "$target" == *.apk ]]; then
  zipalign_bin="$(command -v zipalign || true)"
  if [[ -z "$zipalign_bin" ]]; then
    for candidate in "${ANDROID_HOME:-$HOME/Android/Sdk}"/build-tools/*/zipalign; do
      [[ -x "$candidate" ]] && zipalign_bin="$candidate"
    done
  fi
  if [[ -n "$zipalign_bin" ]]; then
    if "$zipalign_bin" -c -P 16 4 "$target" >/dev/null 2>&1; then
      echo "OK   APK zip alignment (16 KB, uncompressed .so)"
    else
      echo "FAIL APK zip alignment; run: $zipalign_bin -c -P 16 4 $target"
      fail=1
    fi
  else
    echo "SKIP APK zip alignment check (zipalign not found; build-tools 35+ needed)"
  fi
fi

if [[ $fail -ne 0 ]]; then
  cat <<'EOF'

Fix hints:
- Rebuild native code with NDK r28+ (16 KB aligned by default).
- On NDK r27 or lower add linker flags:
    -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384
- Update prebuilt third-party .so files / AARs to 16 KB-compatible versions.
- Use AGP 8.5.1+ so uncompressed libraries are 16 KB zip-aligned.
- Also check RELRO: see developer.android.com/guide/practices/page-sizes
EOF
fi

exit $fail
