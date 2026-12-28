# susfs-k60u → SukiSU Nova + SUSFS + NoMount Suite

Fork and workflow rewritten for **Redmi K60 Ultra (corot)** on **MIUI 14.0.14**,
kernel `5.15.78-android13-8-00003-g0382289e12ab-ab10346281`.

Builds a GKI `5.15.78` kernel `Image` (and AnyKernel3 zip) with:

| Component | Source | Mode |
|---|---|---|
| SukiSU Nova | `SukiSU-Nova/SukiSU-Nova` branch `builtin`, commit `4bec532d` | built into vmlinux (`CONFIG_KSU=y`) |
| SUSFS | `simonpunk/susfs4ksu` `gki-android13-5.15-dev` @ `4162d616` | kernel patch, ported to 5.15.78 |
| NoMount Suite | `Bouteillepleine/NoMount-Suite` `v1.4.1` (`hookless/`) | built into kernel (`CONFIG_NOMOUNT=y`) |

NoMount engine is **in-kernel**, so the NoMount Suite module never loads a
`.ko` — this avoids the `Unknown symbol static_key_enable` /
`disagrees about version of symbol module_layout` failures seen with the
stock MIUI kernel.

## Workflow

`.github/workflows/sukisu-nova-susfs-nomount.yml`

- `Actions → SukiSU Nova + SUSFS + NoMount (K60 Ultra / 5.15.78 / KMI8) → Run workflow`
- Inputs:
  - `ksu_version` (optional): force `KSU_VERSION`; set it to your SukiSU Nova
    manager's versionCode if the manager does not recognise the kernel.
  - `manager_version_code` (optional, default `35200`): versionCode for the
    bundled SukiSU Nova manager APK (kept above upstream release codes so it
    upgrades over an installed official APK).
  - `make_release`: also publish a GitHub Release with the zip + APK.
- Outputs: `AnyKernel3-corot-5.15.78-sukisu-nova-susfs-nomount.zip`,
  `Image-corot-5.15.78-sukisu-nova-susfs-nomount(.gz)`, `kernel.config`,
  `build.log`, and `SukiSU_Nova_v3.0.0_<code>-universal-release.apk`.
- The manager APK is built from upstream tag `v3.0.0` (UAPI v6, same as the
  `builtin` kernel driver commit) with the official `ksud` binaries from the
  same tag bundled as `libksud.so`, signed with the stable self-signed key in
  `.github/keys/sukisu-manager.p12` (alias `suki`, password
  `sukisu-nova-corot`).
- The workflow verifies the final `uname -r` string equals
  `5.15.78-android13-8-00003-g0382289e12ab-ab10346281` (vendor modules
  vermagic must match) and that `CONFIG_KSU`, `CONFIG_KSU_SUSFS`,
  `CONFIG_NOMOUNT` are `=y`.

## Flash & enable NoMount Suite

1. Backup stock `boot.img` first.
2. Flash the AnyKernel3 zip (Kernel Flasher / SukiSU Nova manager).
3. Reboot, open SukiSU Nova manager → Status should show root working.
4. Remove the old `meta-nomount` module, reboot, then install
   `00_NoMount-Module-v1.4.1.zip`
   ([latest release](https://github.com/Bouteillepleine/NoMount-Suite/releases/latest)).
5. Reboot and verify:
   ```bash
   su -c 'nomount check'   # expect: verdict: clean, 0 failed, 0 unmeasured
   ```

## Notes

- Only for MIUI `14.0.14` / kernel `5.15.78` on corot. For another OTA,
  update `KERNEL_SHA` / `EXPECTED_KVER` / `LOCALVER` in the workflow to that
  firmware's kernel commit and `uname -r`.
- The build disables SukiSU preinit runner (`KSU_NO_PREINIT`) because fs/exec.c
  is compiled without KSU ccflags and generated uapi headers may be missing.
- Custom kernel may break Play Integrity / hardware key attestation. Use at
  your own risk.
