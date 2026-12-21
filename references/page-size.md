# 16 KB page sizes

Android 15+ supports devices with 16 KB memory pages. Apps with native code (NDK, or `.so` files from third-party SDKs) must be built for 16 KB pages on 64-bit ABIs (`arm64-v8a`, `x86_64`). On a 16 KB device, a 4 KB-aligned library can fail to load, or the app runs only in compatibility mode. 32-bit ABIs (`armeabi-v7a`, `x86`) are not affected.

## Play requirement
- Apps targeting API 35+ must support 16 KB page sizes on 64-bit devices. From 1 Feb 2027, Play blocks updates that do not (as of 2026-12-21).
- Verify the current date and policy before release: https://developer.android.com/guide/practices/page-sizes. The dated facts are in the policy table in references/quality-release.md.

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
- RELRO: `GNU_RELRO` is not checked by the repo script. A library is safe in any of three cases:
  - it has no `GNU_RELRO` segment;
  - the RELRO end (`VirtAddr + MemSiz`) is a multiple of `0x4000`;
  - RELRO covers the rest of its `LOAD` segment.

  Otherwise the loader can make neighbouring writable data read-only on 16 KB devices. Rebuilding with NDK r28+, or with the r27 flags above, lays this out correctly. Inspect it with `readelf -Wl`.
- APK zip alignment: `zipalign -v -c -P 16 4 app.apk` (build-tools 35+) must report that verification succeeded. Android Studio's APK Analyzer also shows alignment per library.
- Repo helper: `bash "${CLAUDE_SKILL_DIR}/scripts/check_elf_alignment.sh" app-release.apk` (or an `.aab` or a directory of `.so` files). Run the skill's script, never a project file with the same name. It reports:
  - each 64-bit `.so`'s `LOAD` alignment, including AAB feature modules;
  - 32-bit libraries as SKIP;
  - unreadable libraries as errors;
  - zip alignment, for APKs, when zipalign from build-tools 35+ is available.

  Exit codes: 0 pass, 1 failure, 2 tooling or usage error.
- Before release, test on a 16 KB emulator image (Android 15+) or a 16 KB device.

## Common causes
- Updating your own NDK build but leaving an old prebuilt SDK `.so` in `jniLibs/`.
- Using NDK r27 or lower without the linker flags.
- Prebuilt AARs that bundle old `.so` files; check each dependency's changelog for 16 KB support.
