# App Store Connect submission kit

## Apple App Review Notes (paste)

Budget Animal is a personal spending log. No login is required. The app works offline. All data stays on the device.

Optional counts (for example drinks logged) stay off until the reviewer opens Settings, taps Logged counts, reads the 18+ responsible-use notice, and consents. Counts are for budget awareness only and never encourage drinking or smoking.

Share cards show category percentages only. They never include euro amounts. Counts appear on a card only if the reviewer opts in and ticks Include counters.

To delete all data: Settings → Delete all data → type DELETE or ΔΙΑΓΡΑΦΗ.

An optional PIN can be enabled in Settings. A forgotten PIN cannot be recovered. The lock screen offers Forgot PIN, which erases local data after the same typed confirmation, so the reviewer is never permanently locked out.

The app does not provide financial advice.

## App Store Connect answers

| Question | Answer |
| --- | --- |
| Category | Finance |
| Age Rating | 18+ (optional alcohol/tobacco tracking) |
| App Privacy | Data Not Collected |
| Export Compliance | ITSAppUsesNonExemptEncryption = false |
| Tracking | No |
| Account required | No |

## macOS / Xcode / TestFlight checklist

1. Use a Mac with Xcode and an Apple Developer team.
2. From `budget-animal/`, install requirements and run `flet build ipa`.
3. Confirm `assets/icon.png` is 1024×1024 RGB with no alpha.
4. Confirm `ios/PrivacyInfo.xcprivacy` is included in the archive.
5. In Xcode, set the team, distribution certificate, and App Store provisioning profile (`export_method = app-store`).
6. Upload the IPA with Transporter or Xcode Organizer.
7. In TestFlight, install on a device and check: first-launch onboarding, Home Safe Area, PIN lock + Forgot PIN wipe, Settings legal screens, share card with no amounts, counters off until consent.
8. Paste the review notes above before submitting for review.
