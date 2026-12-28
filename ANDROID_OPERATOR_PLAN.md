# Android Operator — implementation boundary

The Android Operator is a native companion app, not a web page. This first scaffold stores a backend URL, device ID, and device token locally. It does **not** yet poll tasks or control other apps.

## Phased implementation

1. Device enrollment and authenticated HTTPS polling.
2. A user-started foreground service with a persistent notification and bounded task polling.
3. Explicit allowlisted app launch using Android package launch intents.
4. Optional AccessibilityService only after a clear in-app explanation and the user manually enables it in Android Settings.
5. Optional MediaProjection screen sharing only after the system consent dialog for each capture session.
6. Browser/site workflows through official APIs where available; UI automation as a fallback.

## Permission and safety model

- No hidden screen capture, keylogging, credential extraction, or stealth operation.
- No arbitrary shell command endpoint.
- No installing apps, purchases, sending messages, deleting user data, or changing security settings without a separate explicit approval flow.
- Device token is a prototype credential. Before production, replace manual token entry with one-time device enrollment and Android Keystore-backed storage.
- The foreground service must show a persistent notification and provide a stop action.
- Android may stop background work; the app must report interrupted tasks and never silently replay uncertain actions.

## Build

Open this directory in Android Studio with JDK 17 and Android SDK 35. The current Android project is a connection-settings scaffold only; it is not yet a functioning remote-control client.
