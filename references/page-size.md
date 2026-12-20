# 16 KB page sizes

Android 15+ supports devices with 16 KB memory pages. Apps with native code (NDK, `.so` from third-party SDKs) must be rebuilt for 16 KB or they crash or fail to install on those devices.

## Play requirement
- All apps targeting API 35+ must support 16 KB page sizes on 64-bit devices.
- From 1 Feb 2027, Play blocks updates that do not. Verify the current deadline and policy before release.

## Build
- NDK r28+ compiles 16 KB-aligned by default.
- NDK r27 and lower: add linker flags `-Wl,-z,max-page-size=16384 -Wl,-z,common-page-size=16384` (CMake `target_link_options`, or `LOCAL_LDFLAGS` for ndk-build).
- AGP 8.5.1+ needed for 16 KB-aligned uncompressed `.so` packaging. On older AGP, set `packagingOptions.jniLibs.useLegacyPackaging = true` (compressed libs) as a fallback.
- Audit every prebuilt/third-party SDK `.so`; a single misaligned library fails the app.

## Check
- Per-library: `readelf -Wl libfoo.so | grep LOAD` → every `LOAD` segment must have `Align >= 0x4000`. `p_align < 0x4000` (e.g. `0x1000`) means not aligned.
- RELRO crash risk: if a `GNU_RELRO` segment shares a writable `LOAD` segment with later data, `(VirtAddr + MemSiz) % 0x4000 == 0` must hold. Libraries built with NDK r27 or lower often hit this.
- APK zip alignment: `zipalign -v -c -P 16 4 app.apk` (build-tools 35+) must report verification successful.
- Repo helper: `scripts/check_elf_alignment.sh app-release.apk` checks both ELF `LOAD` alignment and uncompressed zip alignment.
- Test on a 16 KB Android 15 emulator image, or on a 16 KB device, before releasing.

## Common causes
- Updating your own NDK build but leaving an old prebuilt SDK `.so` in `jniLibs/`.
- Using NDK r27 or lower without the linker flags.
- Downloading prebuilt AARs with old `.so` files; check each dependency's changelog for 16 KB support.
