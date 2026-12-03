# VeilCast

VeilCast places opaque covers over selected windows on the Windows desktop. It supports app and window-title rules, optional on-device text recognition, a privacy curtain, and English and Arabic interfaces.

## Build and test

The Windows x64 source, tests, MSIX manifest, packaging assets and PowerShell build scripts are in [Source](Source/README.md). Use Python 3.12 x64 and the Windows SDK. From Source run:

    powershell -NoProfile -ExecutionPolicy Bypass -File .\build_store.ps1

## Store preparation

[Store](Store) contains the English and Arabic listing drafts, genuine Windows UI screenshots, icon, privacy and support drafts, third-party notices, capability explanation and reviewer test path. [Verification](Verification) contains sanitized evidence from the native Windows checks. The owner keeps the exact tested installable artifacts locally. See [release preparation](RELEASE_PREPARATION.md) for outstanding checks.
