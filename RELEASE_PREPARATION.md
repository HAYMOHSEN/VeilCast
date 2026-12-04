# Release preparation

**PREPARATION COMPLETE — SUBMISSION BLOCKED**

VeilCast is a full-trust Windows x64 desktop application packaged as MSIX. The owner confirmed Jotech.VeilCast, CN=73B709AB-BF94-4318-AE43-BAAA136F59D9 and publisher display name Jotech. Version 1.0.0.0 targets Windows.Desktop from build 17763. The owner retains the tested unsigned MSIX and the portable ZIP locally. Their SHA-256 hashes are recorded in Verification/artifacts.json.

## Manual submission

1. Review the current verification evidence and acceptance steps in Verification/RESULTS.md. Complete clean-host installation, receiver-side screen sharing, multi-monitor, screen-reader, startup and applicable upgrade checks. Review the WACK result and the dependency redistribution arrangements.
2. Review Store/web/privacy.html in both languages. When ready, provide a direct, public privacy-policy URL and confirm it from a signed-out browser. The repository is the owner-confirmed support destination. The app opens its packaged privacy policy offline. GitHub Pages is disabled.
3. In the existing VeilCast product use the verified x64 MSIX in Packages. The Windows SDK candidate is unsigned for Store distribution. Local loose registration requires Developer Mode. For signed installer testing, sign only a separate copy and trust its test certificate on a disposable VM.
4. In Properties select the appropriate Productivity category, disclose on-device window title and optional screen pixel access, provide the verified privacy and support URLs, and answer the age questionnaire based on the app.
5. Use Store/English.md and Store/Arabic.md for the localized fields. Add the icon and the six matching screenshots in numeric order. Keep the reserved name and existing commercial settings. Leave What’s new blank for a first submission. Supply the capability justification and reviewer test path from Store.
6. The owner chooses when to submit and publish. The development branch and draft pull request are for review.

[Microsoft MSIX package uploads](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/upload-app-packages) · [Store listing fields](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-and-edit-store-listing-info) · [Screenshots](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images)

## Licensing

See Store/Third-party notices and the runtime font notices. Confirm the corresponding-source delivery or written offer and replacement-library instructions for the LGPL components. Verify the applicable Microsoft runtime redistribution rights and Qt third-party notices before distribution. [Qt licensing obligations](https://www.qt.io/development/open-source-lgpl-obligations) · [Microsoft runtime redistribution](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
