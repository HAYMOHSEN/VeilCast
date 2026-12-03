# VeilCast release verification

3 December 2026. Windows 11 x64 build 26200, standard user, 1920 × 1080 at 125%. Windows SDK 10.0.28000.0, CPython 3.12.10, PyInstaller 6.16.0, Qt 6.8.3. Source and release tests used separate profiles.

| Check | Result |
| --- | --- |
| Supplied baseline | SDK unpack succeeded. Native executable self-test produced two veils and one curtain. Both global shortcuts registered. |
| Final Windows source tests | 85 passed in the main run and one additional import-denial regression passed separately (86 distinct cases, zero skipped or failed). Includes recovery, import/export, malformed inputs, non-Latin paths, detectors, overlap planning, real Qt pages on a simulated desktop, and Windows OCR on a generated email image. See windows-native.xml and import-denied.xml. |
| Final package | SHA-256 370efacf1f0abff9678a51f241f7783b692adbd191ac3d93cc566c4d3d85e1ff. MakeAppx packed 141 staged files and unpacked the resulting MSIX. The confirmed publisher, name and display name were used. |
| Local registration and removal | Registered the unpacked MSIX with Developer Mode, launched the actual release executable with its package identity in the standard account, then removed and verified removal of that registration. |
| Packaged self-test | Two veil windows, one curtain, zero residual veils after shield-off. Both shortcuts registered. Windows reported capture exclusion active, OCR ready, and startup disabled. See package-selftest.json. |
| Portable release | Extracted the final portable ZIP, verified executable equality with the staged release and ran its own temporary-profile self-test. See portable-selftest.json. |
| Screenshots | Six pages captured in English/light and Arabic/dark on Windows from the final source UI. PNG size and dimensions recorded in screenshots.json. |
| Scale checks | All four effective Qt scales exercised with the minimum window size. Native synthetic shortcut delivery varied with foreground focus. After waiting for foreground activation, all 48 language/page/scale checks passed. See layout.jsonl and layout-focused.jsonl. A physical multi-monitor and Narrator pass remains open. |

The packaged self-test exercised the Windows desktop and the built-in private window. The real Windows OCR test used generated text. The controller's automated text-overlay integration test uses a simulated OCR engine. A remote viewer's recording, OCR overlays on third-party windows, and capture compatibility still require end-to-end verification. Developer registration omits signed-installer and upgrade coverage.

## Final acceptance on a disposable clean Windows VM

1. Snapshot a clean supported Windows x64 VM. Use a test-signed copy with a test-only certificate trusted in that VM for installed-MSIX testing. Retain the unsigned original and its checksum. For a development-registration smoke check, use the local install script from the source archive.
2. Run the reviewer steps from a standard account. Check each sharing app on a second device, exercise a moving window, a window in front, reveal, curtain, and OCR with the OS language components installed. Test partial screen overlap across two displays with different DPI.
3. Disable and re-enable each shortcut. Try a shortcut already in use. Tab through each main page, use Narrator, run the welcome tour and repeat in Arabic. Verify the selected language and settings after quitting from the tray and relaunching.
4. Export a profile to a path with spaces and Arabic characters, change a rule, import and reopen. Try a malformed file and a read-only destination. Enable and disable launch at sign-in, and verify Windows honors the setting after signing out and in.
5. Test update from a previous distributed build if one exists. Uninstall, inspect app-data handling, and verify separately exported settings remain under the user's control.
6. In an elevated interactive Windows session run the Windows App Certification Kit for the installed package. Save its XML, investigate failures and repeat affected checks on the final package. Record OS, package hash and results with this report.



## Windows App Certification Kit

The elevated local kit 10.0.28000.2957 tested the final MSIX by package path. The full Centennial run reported overall PASS. All required tests passed, including DPI awareness. Twenty-three checks passed and one optional check failed. WACK-final.json preserves each result and message with the package and original report hashes. Machine and installed-software inventory were excluded from the handover.

The optional Blocked executables check identified process-launch API imports and command-like strings in PyInstaller, CPython, Qt and runtime libraries. A source review found no subprocess, os.system or QProcess calls in the shipped VeilCast modules. The application opens a browser or folder through Qt when the user selects an explicit link. Static references alone do not establish runtime command execution. Keep this finding with reviewer notes. The earlier candidate had a DPI warning, resolved by the embedded PerMonitorV2 declaration verified in executable-manifest.xml.

To repeat from an elevated interactive Windows session:

    appcert.exe test -appxpackagepath "C:\path\to\VeilCast_1.0.0.0_x64.msix" -reportoutputpath "C:\path\to\WACK.xml"

Use the Windows Kits/10/App Certification Kit installation directory if the tool is outside PATH. The local result is independent of Partner Center certification.

[Windows App Certification Kit instructions](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-app-certification-kit)
