# 16 KB page sizes

Android 15+ supports devices with 16 KB memory pages. Apps with native code (NDK, or `.so` files from third-party SDKs) must be built for 16 KB pages on 64-bit ABIs (`arm64-v8a`, `x86_64`). On a 16 KB device, a 4 KB-aligned library can fail to load, or the app runs only in compatibility mode. 32-bit ABIs (`armeabi-v7a`, `x86`) are not affected.

## Play requirement
- Apps targeting API 35+ must support 16 KB page sizes on 64-bit devices, and Play will block non-compliant updates. The enforcement date and its source are in the policy table in references/quality-release.md; verify it before release.

## Build
- NDK r28+ compiles 16 KB-aligned by default.
- NDK r27 and lower: add the linker flags `-Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384` (CMake `target_link_options`, or `LOCAL_LDFLAGS` for ndk-build).
- Use AGP 8.5.1+ for 16 KB zip alignment of uncompressed `.so` files. On older AGP, a fallback is to ship compressed libraries:
  ```kotlin
  android {
      packaging {
          jniLibs { useLegacyPackaging = true }
      }
  }
  ```
  The `packagingOptions` block is deprecated; use `packaging`.
- Audit every prebuilt or third-party `.so`. A single misaligned 64-bit library makes the app non-compliant.
- Compatibility mode: on 16 KB devices, Android can run apps with 4 KB-aligned libraries in a page-size compatibility mode (`android:pageSizeCompat` in the manifest controls it) and shows the user a warning. It is a stopgap, not compliance: Play still requires 16 KB support.

## Check
- Per library: in `readelf -Wl libfoo.so`, every `LOAD` segment must have `Align` (`p_align`) of at least `0x4000`. A `p_align` below `0x4000` (for example `0x1000`) means the library is not aligned.
- RELRO: a 64-bit library is safe in any of three cases (the repo script checks this):
  - it has no `GNU_RELRO` segment;
  - the RELRO end (`VirtAddr + MemSiz`) is a multiple of `0x4000`;
  - RELRO covers the rest of its `LOAD` segment.

  Otherwise the loader can make neighbouring writable data read-only on 16 KB devices. Rebuilding with NDK r28+, or with the r27 flags above, lays this out correctly. Inspect it with `readelf -Wl`.
- APK zip alignment: `zipalign -v -c -P 16 4 app.apk` (build-tools 35+) must report that verification succeeded. Android Studio's APK Analyzer also shows alignment per library.
- Repo helper: `bash <skill-dir>/scripts/check_elf_alignment.sh app-release.apk` (or an `.aab` or a directory of `.so` files). Run the skill's script, never a project file with the same name. It reports:
  - each 64-bit `.so`'s `LOAD` alignment and `GNU_RELRO` end, including AAB feature modules;
  - 32-bit libraries as SKIP;
  - unreadable libraries as errors;
  - zip alignment: for APKs via zipalign from build-tools 35+, and for AABs via `bundletool dump config` (`PAGE_ALIGNMENT_16K` vs `PAGE_ALIGNMENT_4K`) when bundletool is installed. If neither is available it prints `INCOMPLETE`.

  It finds `llvm-readelf` on `PATH` or in an installed NDK, and otherwise falls back to a built-in Python ELF parser. Without `unzip` it falls back to Python's `zipfile`.

  Exit codes:
  - 0 pass;
  - 1 failure;
  - 2 tooling or usage error;
  - 3 with `--require-zipalign`, when zip alignment could not be verified. Use the flag in CI so a skipped check cannot pass.
- Before release, test on a 16 KB emulator image (Android 15+) or a 16 KB device.

## Common causes
- Updating your own NDK build but leaving an old prebuilt SDK `.so` in `jniLibs/`.
- Using NDK r27 or lower without the linker flags.
- Prebuilt AARs that bundle old `.so` files; check each dependency's changelog for 16 KB support.
