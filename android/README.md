# CoC ID LIO — Android APK

This is the native Android WebView shell for the CoC ID LIO community PWA.

## Data-source contract

- The app shell is packaged from docs/community/ at build time.
- The game catalog and game assets are read directly by the bundled static client from
  https://raw.githubusercontent.com/HUY-HOA/KHO-ID-COC/main/.
- The APK does not bundle the game APK or the catalog's extracted binary assets.
- No Cloudflare Worker/KV/D1/R2 or third-party game-data API is used.
- The WebView allows data requests only to the canonical KHO-ID-COC Raw path and
  blocks arbitrary external navigation.
- When the repository is offline, the PWA can show its cached shell/data; it does
  not switch to a different data source.

## Build

The repository workflow "Build CoC ID LIO Android APK" builds a debug APK with
Android SDK 35, Java 17 and Gradle 8.9. It copies the current PWA shell and the
app documentation into Android assets before invoking assembleDebug.

The output is app-debug.apk, signed with the standard debug key. It is intended
for owner testing and sideload installation, not for Play Store publication.

## Install

Download the CoC-ID-LIO-debug-APK artifact from the successful GitHub Actions
run, extract the ZIP, and install app-debug.apk on Android. The first launch
requires an internet connection to read the catalog from KHO-ID-COC.

## Notes

The app includes the PWA interface and its local shell files, not the Clash of
Clans game APK. Binary game-asset distribution remains subject to the repository's
rights review and allowlist. This debug APK does not represent a public release.
