#!/usr/bin/env bash
# Verify 16 KB page-size support for native libraries (Android 15+). Google Play
# blocks non-compliant app updates; see references/quality-release.md (policy
# table) for the current deadline.
#
# Usage:
#   bash <skill-dir>/scripts/check_elf_alignment.sh [options] [--] <apk | aab | directory>
#
# Options:
#   --require-zipalign  exit 3 when the zip-alignment check could not be run
#                       (APK without a usable zipalign, AAB without bundletool
#                       or with no page alignment recorded in its BundleConfig)
#   -h, --help          print usage and exit 0
#   --                  end of options (for a target whose name starts with -)
#
# Checks:
#   1. Every LOAD segment of every 64-bit .so has p_align >= 0x4000 (16 KB).
#   2. Every GNU_RELRO segment of every 64-bit .so either ends on a 16 KB
#      boundary or reaches the end of the LOAD segment that contains it
#      (otherwise the RELRO page protection can cover later writable data on a
#      16 KB device: runtime SIGSEGV).
#      32-bit libs are reported as SKIP: the 16 KB requirement applies to the
#      64-bit ABIs (arm64-v8a, x86_64) only.
#      APK: lib/** is checked. AAB: <module>/lib/** for every module (base and
#      feature modules). Directory: every *.so below it (symlinks followed).
#   3. Zip alignment.
#      APK: zipalign -c -P 16 4 passes (uncompressed .so 16 KB zip-aligned).
#      Needs zipalign with -P (build-tools 35+).
#      AAB: bundletool dump config reports PAGE_ALIGNMENT_16K (or 64K);
#      PAGE_ALIGNMENT_4K fails. Needs bundletool on PATH.
#      When the check cannot run, the last line is
#      "INCOMPLETE: zip alignment not verified (<reason>)".
#
# Tools: llvm-readelf/readelf from PATH, $ANDROID_NDK_HOME, $ANDROID_NDK_ROOT or
# an NDK under the Android SDK (newest first); otherwise a built-in python3 ELF
# parser. unzip, or python3 (zipfile) when unzip is missing.
#
# Exit codes:
#   0  every checked library passes (or there is nothing to check)
#   1  at least one library fails, or a library cannot be parsed as ELF,
#      or zip alignment verification fails (APK zipalign, AAB PAGE_ALIGNMENT_4K)
#   2  usage or tooling error (bad arguments, no readelf and no python3, no
#      unzip and no python3, corrupt or unreadable archive, zipalign crashed)
#   3  only with --require-zipalign: libraries pass but zip alignment was not
#      verified
#
# Works with macOS /bin/bash 3.2.

set -euo pipefail

usage() {
  cat <<EOF
usage: $0 [--require-zipalign] [--] <apk | aab | directory>

Checks 64-bit native libraries for 16 KB page-size support (LOAD p_align,
GNU_RELRO end) and, for APK/AAB, 16 KB zip alignment.

Options:
  --require-zipalign  exit 3 if zip alignment could not be verified
  -h, --help          show this help
  --                  end of options

Exit codes: 0 pass, 1 fail, 2 usage/tool error, 3 zip alignment not verified
(--require-zipalign only).
EOF
}

short_usage() {
  echo "usage: $0 [--require-zipalign] [--] <apk | aab | directory>  (see --help)"
}

# Remove control characters (newline, escape, ...) from untrusted names.
sanitize() {
  printf '%s' "$1" | LC_ALL=C tr -d '\000-\037\177'
}

# --- arguments ---------------------------------------------------------------

require_zipalign=0
target=""
have_target=0
end_opts=0
for arg in "$@"; do
  if [[ $end_opts -eq 0 ]]; then
    case "$arg" in
      -h|--help) usage; exit 0 ;;
      --require-zipalign) require_zipalign=1; continue ;;
      --) end_opts=1; continue ;;
      -*)
        echo "error: unknown option: $(sanitize "$arg")" >&2
        short_usage >&2
        exit 2
        ;;
    esac
  fi
  if [[ $have_target -eq 1 ]]; then
    echo "error: unexpected extra argument: $(sanitize "$arg")" >&2
    short_usage >&2
    exit 2
  fi
  target="$arg"
  have_target=1
done

if [[ -z "$target" ]]; then
  short_usage >&2
  exit 2
fi
shown_target="$(sanitize "$target")"
if [[ ! -e "$target" ]]; then
  echo "error: not found: $shown_target" >&2
  exit 2
fi
# Path safe to pass to tools that parse options (unzip, find, zipalign).
case "$target" in
  -*) target_arg="./$target" ;;
  *) target_arg="$target" ;;
esac

tmpdir=""
# shellcheck disable=SC2329  # invoked via trap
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
      echo "error: not an .apk, .aab or directory: $shown_target" >&2
      short_usage >&2
      exit 2
      ;;
  esac
fi

# --- tool discovery ----------------------------------------------------------

# Print "major<TAB>minor<TAB>patch" for a build-tools / NDK version dir name.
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

sdk_roots() {
  printf '%s\n' "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" \
    "$HOME/Library/Android/sdk" "$HOME/Android/Sdk"
}

# Candidates: PATH, then $ANDROID_NDK_HOME / $ANDROID_NDK_ROOT, then SDK
# ndk/<version> newest first.
readelf_candidates() {
  local p root d name
  for name in llvm-readelf readelf; do
    p="$(command -v "$name" || true)"
    if [[ -n "$p" ]]; then
      printf '%s\n' "$p"
    fi
  done
  for root in "${ANDROID_NDK_HOME:-}" "${ANDROID_NDK_ROOT:-}"; do
    root="${root%/}"
    [[ -n "$root" && -d "$root/toolchains" ]] || continue
    for p in "$root"/toolchains/llvm/prebuilt/*/bin/llvm-readelf; do
      if [[ -x "$p" ]]; then
        printf '%s\n' "$p"
      fi
    done
  done
  while IFS= read -r root; do
    root="${root%/}"
    [[ -n "$root" && -d "$root/ndk" ]] || continue
    for d in "$root"/ndk/*/; do
      name="${d%/}"; name="${name##*/}"
      for p in "${d}"toolchains/llvm/prebuilt/*/bin/llvm-readelf; do
        if [[ -x "$p" ]]; then
          printf '%s\t%s\n' "$(version_key "$name")" "$p"
        fi
      done
    done
  done < <(sdk_roots) | sort -t "$(printf '\t')" -k1,1nr -k2,2nr -k3,3nr | awk -F '\t' '{print $NF}'
}

have_python=0
if command -v python3 >/dev/null 2>&1 && python3 -I -c 'import struct, zipfile' >/dev/null 2>&1; then
  have_python=1
fi

readelf_bin=""
while IFS= read -r cand; do
  [[ -n "$cand" ]] || continue
  if "$cand" --version >/dev/null 2>&1; then
    readelf_bin="$cand"
    break
  fi
done < <(readelf_candidates)

if [[ -z "$readelf_bin" && $have_python -eq 0 ]]; then
  cat >&2 <<'EOF'
error: no ELF reader found. Provide one of:
  - llvm-readelf or readelf on PATH (binutils or the NDK)
  - an NDK via $ANDROID_NDK_HOME / $ANDROID_NDK_ROOT, or under
    $ANDROID_HOME/ndk, $ANDROID_SDK_ROOT/ndk, ~/Library/Android/sdk/ndk,
    ~/Android/Sdk/ndk (toolchains/llvm/prebuilt/*/bin/llvm-readelf)
  - python3 (used as a built-in ELF parser)
EOF
  exit 2
fi

# Built-in ELF program-header parser. Prints the normalized format:
#   CLASS ELF32|ELF64
#   LOAD  <vaddr> <memsz> <flags> <align>
#   RELRO <vaddr> <memsz>
# (hex values with 0x, flags as R/W/E letters or -). On error prints a reason
# on stderr and exits 1.
py_elf=""
read -r -d '' py_elf <<'PYEOF' || true
import struct, sys

def fail(msg):
    sys.stdout.flush()
    sys.stderr.write(msg + "\n")
    sys.exit(1)

try:
    f = open(sys.argv[1], "rb")
except OSError as e:
    fail("cannot open: %s" % e.strerror)
with f:
    ident = f.read(16)
    if len(ident) < 16 or ident[:4] != b"\x7fELF":
        fail("not an ELF file")
    cls, data = ident[4], ident[5]
    if cls not in (1, 2):
        fail("unknown ELF class %d" % cls)
    if data == 1:
        end = "<"
    elif data == 2:
        end = ">"
    else:
        fail("unknown ELF data encoding %d" % data)
    is64 = cls == 2
    rest = f.read(48 if is64 else 36)
    if len(rest) < (48 if is64 else 36):
        fail("truncated ELF header")
    hdr = ident + rest
    if is64:
        phoff, = struct.unpack_from(end + "Q", hdr, 32)
        phentsize, phnum = struct.unpack_from(end + "HH", hdr, 54)
        minent = 56
    else:
        phoff, = struct.unpack_from(end + "I", hdr, 28)
        phentsize, phnum = struct.unpack_from(end + "HH", hdr, 42)
        minent = 32
    print("CLASS " + ("ELF64" if is64 else "ELF32"))
    if phnum == 0xFFFF:
        fail("extended program header count (PN_XNUM) not supported")
    if phnum == 0:
        sys.exit(0)
    if phentsize < minent:
        fail("bad e_phentsize %d" % phentsize)
    f.seek(phoff)
    table = f.read(phentsize * phnum)
    if len(table) < phentsize * phnum:
        fail("truncated program header table")

for i in range(phnum):
    o = i * phentsize
    if is64:
        p_type, p_flags, _off, p_vaddr, _pa, _fsz, p_memsz, p_align = \
            struct.unpack_from(end + "IIQQQQQQ", table, o)
    else:
        p_type, _off, p_vaddr, _pa, _fsz, p_memsz, p_flags, p_align = \
            struct.unpack_from(end + "IIIIIIII", table, o)
    if p_type == 1:
        fl = ("R" if p_flags & 4 else "") + ("W" if p_flags & 2 else "") + \
             ("E" if p_flags & 1 else "")
        print("LOAD 0x%x 0x%x %s 0x%x" % (p_vaddr, p_memsz, fl or "-", p_align))
    elif p_type == 0x6474E552:
        print("RELRO 0x%x 0x%x" % (p_vaddr, p_memsz))
PYEOF

# Normalize readelf -W -h -l output to the same format as py_elf.
readelf_normalize() {
  awk '
    $1 == "Class:" { print "CLASS " $2; next }
    $1 == "LOAD" {
      fl = ""
      for (i = 7; i < NF; i++) fl = fl $i
      if (fl == "") fl = "-"
      print "LOAD " $3 " " $6 " " fl " " $NF
      next
    }
    $1 == "GNU_RELRO" { print "RELRO " $3 " " $6 }
  '
}

# Print normalized program headers for $1; on failure print a reason, return 1.
elf_info() {
  local out
  if [[ -n "$readelf_bin" ]]; then
    if ! out="$("$readelf_bin" -W -h -l "$1" 2>/dev/null)"; then
      echo "readelf failed: not a readable ELF file"
      return 1
    fi
    printf '%s\n' "$out" | readelf_normalize
  else
    if ! out="$(python3 -I -c "$py_elf" "$1" 2>&1)"; then
      echo "python ELF parser: $(sanitize "$(printf '%s\n' "$out" | tail -n 1)")"
      return 1
    fi
    printf '%s\n' "$out"
  fi
}

# Built-in zip validation + extraction of native-library members.
# argv: archive dest mode(apk|aab). Exit 0 ok (even if nothing matched),
# 1 corrupt/unreadable archive. Unsafe members are skipped with a WARN line.
py_zip=""
read -r -d '' py_zip <<'PYEOF' || true
import os, re, shutil, stat, sys, unicodedata, zipfile

src, dest, mode = sys.argv[1], sys.argv[2], sys.argv[3]
pat = re.compile(r"^lib/" if mode == "apk" else r"^[^/]+/lib/")

def clean(s):
    return "".join(c for c in s if unicodedata.category(c) != "Cc")

try:
    zf = zipfile.ZipFile(src)
    bad = zf.testzip()
except Exception as e:
    sys.stderr.write("cannot read archive: %s\n" % clean(str(e)))
    sys.exit(1)
if bad is not None:
    sys.stderr.write("corrupt member: %s\n" % clean(bad))
    sys.exit(1)

root = os.path.realpath(dest)
try:
    for info in zf.infolist():
        name = info.filename
        if not pat.match(name) or name.endswith("/"):
            continue
        parts = name.split("/")
        if (name.startswith("/") or re.match(r"^[A-Za-z]:", name)
                or ".." in parts or "\\" in name or "\x00" in name):
            print("WARN skipped unsafe archive member: %s" % clean(name))
            continue
        if stat.S_ISLNK(info.external_attr >> 16):
            print("WARN skipped symlink archive member: %s" % clean(name))
            continue
        out = os.path.join(root, *[p for p in parts if p not in ("", ".")])
        if not os.path.realpath(out).startswith(root + os.sep):
            print("WARN skipped unsafe archive member: %s" % clean(name))
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with zf.open(info) as r, open(out, "wb") as w:
            shutil.copyfileobj(r, w)
except Exception as e:
    sys.stderr.write("extraction failed: %s\n" % clean(str(e)))
    sys.exit(1)
PYEOF

# --- collect libraries -------------------------------------------------------

if [[ "$mode" == "dir" ]]; then
  dir="$target_arg"
else
  tmpdir="$(mktemp -d)"
  mkdir "$tmpdir/x"
  if command -v unzip >/dev/null 2>&1; then
    if ! unzip -tqq "$target_arg" >/dev/null 2>&1; then
      echo "error: cannot read archive (corrupt or not a zip): $shown_target" >&2
      exit 2
    fi
    if [[ "$mode" == "aab" ]]; then
      pattern='*/lib/*'
    else
      pattern='lib/*'
    fi
    rc=0
    unzip -qq -o "$target_arg" "$pattern" -d "$tmpdir/x" >/dev/null 2>&1 || rc=$?
    case "$rc" in
      0) ;;
      11) ;; # no entries matched: the archive has no native libraries
      *)
        echo "error: unzip failed (rc $rc) extracting '$pattern' from: $shown_target" >&2
        exit 2
        ;;
    esac
  elif [[ $have_python -eq 1 ]]; then
    echo "Using python3 zipfile for extraction (unzip not found)"
    rc=0
    python3 -I -c "$py_zip" "$target_arg" "$tmpdir/x" "$mode" 2>"$tmpdir/zip.err" || rc=$?
    if [[ $rc -ne 0 ]]; then
      echo "error: cannot read archive (corrupt or not a zip): $shown_target" >&2
      sanitize "$(tail -n 1 "$tmpdir/zip.err")" >&2
      echo >&2
      exit 2
    fi
  else
    echo "error: unzip or python3 required to read $mode files" >&2
    exit 2
  fi
  dir="$tmpdir/x"
fi

if [[ -n "$readelf_bin" ]]; then
  echo "Using readelf backend: $readelf_bin"
else
  echo "Using python3 ELF parser backend (no llvm-readelf/readelf found)"
fi

# Only <module>/lib/... counts for an AAB (unzip's * also matches '/').
aab_lib_re='^[^/]+/lib/'

found=0 n_ok=0 n_fail=0 n_err=0 n_skip=0
fail=0
tool_err=0
incomplete=""

# Validate a 0x hex string and store its value in hv (bounded to avoid
# arithmetic overflow; never evaluates untrusted text as arithmetic).
hv=0
hexval() {
  local d
  [[ "$1" =~ ^0x[0-9a-fA-F]+$ ]] || return 1
  d="${1#0x}"
  while [[ "$d" == 0?* ]]; do d="${d#0}"; done
  (( ${#d} <= 15 )) || return 1
  hv=$((16#$d))
}

# Check one library. $1 = path, $2 = display name (sanitized).
check_lib() {
  local lib="$1" shown="$2" info kind f1 f2 f4
  local class="" n_load=0 malformed="" bad="" loads="" relros=""
  local v m rv rm rend lv lm lend ok relro_bad=""

  if ! info="$(elf_info "$lib")"; then
    echo "ERROR $shown ($info)"
    n_err=$((n_err + 1)); fail=1
    return 0
  fi

  # Fields: kind vaddr memsz [flags align]; flags are not needed.
  while read -r kind f1 f2 _ f4 _; do
    case "$kind" in
      CLASS) class="$f1" ;;
      LOAD)
        n_load=$((n_load + 1))
        if hexval "$f1"; then v=$hv; else malformed=1; continue; fi
        if hexval "$f2"; then m=$hv; else malformed=1; continue; fi
        if ! hexval "$f4"; then malformed=1; continue; fi
        if (( hv < 16384 )); then
          bad="$bad $f4"
        fi
        loads="$loads$v $m
"
        ;;
      RELRO)
        if hexval "$f1"; then v=$hv; else malformed=1; continue; fi
        if hexval "$f2"; then m=$hv; else malformed=1; continue; fi
        relros="$relros$v $m
"
        ;;
    esac
  done <<< "$info"

  case "$class" in
    ELF64) ;;
    ELF32)
      echo "SKIP $shown (32-bit ELF; 16 KB requirement applies to 64-bit ABIs only)"
      n_skip=$((n_skip + 1))
      return 0
      ;;
    *)
      echo "ERROR $shown (unknown ELF class: '$(sanitize "${class:-none}")')"
      n_err=$((n_err + 1)); fail=1
      return 0
      ;;
  esac
  if [[ -n "$malformed" ]]; then
    echo "ERROR $shown (unparseable program header values)"
    n_err=$((n_err + 1)); fail=1
    return 0
  fi
  if [[ $n_load -eq 0 ]]; then
    echo "ERROR $shown (no LOAD segments found)"
    n_err=$((n_err + 1)); fail=1
    return 0
  fi

  if [[ -n "$relros" ]]; then
    while read -r rv rm; do
      [[ -n "$rv" ]] || continue
      (( rm > 0 )) || continue
      rend=$((rv + rm))
      (( rend % 16384 == 0 )) && continue
      ok=""
      while read -r lv lm; do
        [[ -n "$lv" ]] || continue
        lend=$((lv + lm))
        if (( lv <= rv && rv < lend )); then
          if (( rend >= lend )); then ok=1; fi
          break
        fi
      done <<< "$loads"
      if [[ -z "$ok" ]]; then
        relro_bad="$relro_bad $(printf '0x%x' "$rend")"
      fi
    done <<< "$relros"
  fi

  if [[ -n "$bad" || -n "$relro_bad" ]]; then
    if [[ -n "$bad" ]]; then
      echo "FAIL $shown (LOAD p_align:$bad; need >= 0x4000)"
    fi
    if [[ -n "$relro_bad" ]]; then
      echo "FAIL $shown (GNU_RELRO end${relro_bad} not 16 KB aligned; risk of runtime SIGSEGV)"
    fi
    n_fail=$((n_fail + 1)); fail=1
  else
    echo "OK   $shown"
    n_ok=$((n_ok + 1))
  fi
}

if [[ "$mode" == "dir" ]]; then
  find_cmd=(find -L "$dir" -type f -name '*.so' -print0)
else
  # Archive contents are untrusted: never follow extracted symlinks.
  find_cmd=(find "$dir" -type f -name '*.so' -print0)
fi

while IFS= read -r -d '' lib; do
  if [[ -n "$tmpdir" ]]; then
    rel="${lib#"$dir"/}"
    if [[ "$mode" == "aab" && ! "$rel" =~ $aab_lib_re ]]; then
      continue
    fi
  else
    rel="$lib"
  fi
  found=$((found + 1))
  check_lib "$lib" "$(sanitize "$rel")"
done < <("${find_cmd[@]}" | sort -z)

if [[ $found -eq 0 ]]; then
  if [[ "$mode" == "dir" ]]; then
    echo "No .so files found under: $shown_target (nothing to check)"
  else
    echo "No native libraries in archive: $shown_target (nothing to check)"
  fi
  exit 0
fi

echo "Libraries: $found found, $n_ok ok, $n_fail fail, $n_err error, $n_skip skipped (32-bit)"

# --- zip alignment -----------------------------------------------------------

# Candidates: PATH first, then SDK build-tools newest first.
zipalign_candidates() {
  local p root d name
  p="$(command -v zipalign || true)"
  if [[ -n "$p" ]]; then
    printf '%s\n' "$p"
  fi
  while IFS= read -r root; do
    root="${root%/}"
    [[ -n "$root" && -d "$root/build-tools" ]] || continue
    for d in "$root"/build-tools/*/; do
      [[ -x "${d}zipalign" ]] || continue
      name="${d%/}"; name="${name##*/}"
      printf '%s\t%s\n' "$(version_key "$name")" "${d}zipalign"
    done
  done < <(sdk_roots) | sort -t "$(printf '\t')" -k1,1nr -k2,2nr -k3,3nr | awk -F '\t' '{print $NF}'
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
    "$zipalign_bin" -c -P 16 4 "$target_arg" >/dev/null 2>&1 || zrc=$?
    case "$zrc" in
      0) echo "OK   APK zip alignment (16 KB, uncompressed .so; $zipalign_bin)" ;;
      1)
        echo "FAIL APK zip alignment; details: \"$zipalign_bin\" -c -v -P 16 4 \"$(sanitize "$target_arg")\""
        fail=1
        ;;
      *)
        echo "ERROR APK zip alignment (zipalign at $zipalign_bin exited rc $zrc)"
        tool_err=1
        ;;
    esac
  elif [[ -n "$first_found" ]]; then
    echo "SKIP APK zip alignment (zipalign at $first_found lacks -P; need build-tools 35+)"
    incomplete="zipalign at $first_found lacks -P; need build-tools 35+"
  else
    echo "SKIP APK zip alignment (zipalign not found; need build-tools 35+)"
    incomplete="zipalign not found; need build-tools 35+"
  fi
elif [[ "$mode" == "aab" ]]; then
  if command -v bundletool >/dev/null 2>&1; then
    brc=0
    bt_out="$(bundletool dump config --bundle="$target_arg" 2>"$tmpdir/bt.err")" || brc=$?
    if [[ $brc -ne 0 ]]; then
      bt_err="$(grep -m 1 'Error' "$tmpdir/bt.err" || tail -n 1 "$tmpdir/bt.err" || true)"
      bt_err="$(sanitize "$bt_err" | cut -c 1-200)"
      echo "UNKNOWN AAB zip alignment (bundletool dump config failed, rc $brc: ${bt_err:-no output})"
      incomplete="bundletool dump config failed"
    else
      bt_align="$(printf '%s\n' "$bt_out" | grep -o -E '"alignment": *"PAGE_ALIGNMENT_[0-9A-Z_]+"' | head -n 1 | grep -o -E 'PAGE_ALIGNMENT_[0-9A-Z_]+' || true)"
      case "$bt_align" in
        PAGE_ALIGNMENT_16K|PAGE_ALIGNMENT_64K)
          echo "OK   AAB zip alignment (BundleConfig $bt_align)"
          ;;
        PAGE_ALIGNMENT_4K)
          echo "FAIL AAB zip alignment (BundleConfig PAGE_ALIGNMENT_4K: APKs built from this bundle get 4 KB-aligned .so files)"
          fail=1
          ;;
        *)
          echo "UNKNOWN AAB zip alignment (BundleConfig page alignment not set / unknown${bt_align:+: $bt_align}; AGP 8.5.1+ sets PAGE_ALIGNMENT_16K for uncompressed native libraries)"
          incomplete="AAB BundleConfig page alignment not set / unknown"
          ;;
      esac
    fi
  else
    echo "SKIP AAB zip alignment (bundletool not found; or build APKs with bundletool build-apks and check them)"
    incomplete="bundletool not found"
  fi
fi

if [[ $fail -ne 0 ]]; then
  cat <<'EOF'

Fix hints:
- NDK r28+ builds 16 KB-aligned libraries by default; rebuild with it.
- NDK r27 and lower: add linker flags
    -Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384
- A GNU_RELRO FAIL needs the same relink (NDK r28+ or the flags above).
- Update prebuilt third-party .so files / AARs to 16 KB-compatible versions.
- Use AGP 8.5.1+ so uncompressed native libraries are 16 KB zip-aligned.
- android:pageSizeCompat only enables a compatibility mode; it is not a fix.
- Play deadline: references/quality-release.md (policy table). Details:
  https://developer.android.com/guide/practices/page-sizes
EOF
fi

if [[ -n "$incomplete" ]]; then
  echo "INCOMPLETE: zip alignment not verified ($incomplete)"
fi

if [[ $fail -ne 0 ]]; then
  exit 1
fi
if [[ $tool_err -ne 0 ]]; then
  exit 2
fi
if [[ -n "$incomplete" && $require_zipalign -eq 1 ]]; then
  exit 3
fi
exit 0
