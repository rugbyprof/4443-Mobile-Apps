<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L16
name: L16
title: Device APIs and Hardware Integration
description: Device capabilities, permissions, simulated sensors and platform services.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 16 — Device APIs and Hardware Integration

<!-- progress:start -->
<p align="center"><img src="./images/progress-16.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## 1. Setup and objectives

Allow 120–150 minutes. Use Python 3.12 and work from this lesson directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`.

By the end, you should be able to distinguish hardware capabilities from permissions, interpret location and acceleration data, inject a device provider, handle failure, and test without a phone.

## 2. Where does the code execute?

```bash
flet run examples/01_platform.py
```

Flet's client renders controls; Python may run on a development computer or server rather than the phone. `page.platform` describes the client platform, not proof of a particular sensor. A Python library reading the host's hardware is not automatically reading the phone's hardware. Native Flet extensions bridge this boundary.

| Capability | Integration approach | Fallback |
|---|---|---|
| Location | Geolocator extension | Manual location or omit |
| Acceleration | Sensors extension or native integration | Simulated samples |
| Camera | Compatible camera extension/native integration | Select existing image |
| File selection | Flet FilePicker service | Manual note |
| Clipboard | Flet Clipboard service | Selectable text |
| Haptics | Compatible platform service | Visual feedback |

Extension APIs, supported platforms, permissions and packaging requirements vary by release. Consult the installed-version documentation before implementing native adapters. This lesson does not claim that every listed feature works on every platform.

## 3. Device abstraction

![Device provider architecture](images/provider.svg)

A protocol defines the operations the application needs. A simulator and a native adapter can implement the same contract. This extends Lesson 15's dependency injection pattern without coupling the ViewModel to hardware.

```python
class DeviceProvider(Protocol):
    async def location(self) -> Position: ...
    async def acceleration(self) -> Acceleration: ...
```

Read `examples/device_api.py`. The simulator deliberately returns fictional, deterministic data. It never requests real permissions or reads actual sensors.

```bash
python examples/02_simulated.py
```

## 4. Permissions

![Permission lifecycle](images/permission.svg)

Availability and permission are separate. A device can contain GPS hardware while the user denies access. Explain why access is needed, request only the minimum necessary, and offer an alternative. Do not repeatedly prompt after denial. Some platforms require users to change settings after permanent denial; permissions may be revoked at any time.

Our simulator has UNKNOWN, GRANTED and DENIED states. These are teaching states, not a complete mapping of native permission enums. The switch in the dashboard changes simulated permission only.

Native integrations may require Android manifest entries, iOS usage descriptions, browser secure contexts, and runtime requests. Build-time declarations alone do not grant runtime permission. Background location is outside this lesson.

## 5. Location

![Location data](images/location.svg)

Latitude ranges from -90 to 90 degrees; longitude from -180 to 180. Accuracy is an estimate in meters, not a guarantee. Record a timestamp and source when storing a reading. Never label simulated coordinates as actual user location.

A location provider may use GNSS, Wi-Fi or cellular positioning. Indoor readings may be poor. Avoid collecting precise location when a room number is sufficient.

Exercise: explain why two readings with identical coordinates but different accuracy values should not necessarily be treated equally.

## 6. Motion and orientation

![Acceleration data](images/motion.svg)

Acceleration has three components in device coordinates. The magnitude is `sqrt(x*x + y*y + z*z)`. A stationary accelerometer that includes gravity may report a magnitude near 9.81 m/s². A linear-acceleration sensor may remove gravity instead. Axis conventions depend on the platform and sensor.

Accelerometer data alone cannot reliably determine heading or full orientation. Gyroscopes measure angular velocity; magnetometers measure magnetic fields. Sensor fusion combines measurements. Screen orientation is a UI property, not a complete physical pose estimate.

Try the three deterministic samples and calculate their magnitudes by hand.

## 7. Device dashboard

```bash
flet run examples/03_device_dashboard.py
```

The dashboard uses the simulated provider and asynchronous callbacks. Try requesting location before granting permission, granting permission, revoking it, sampling motion, and disabling hardware. Notice that a failure is displayed as a failure rather than as a fake zero reading.

![Fallback flow](images/fallback.svg)

The simulation has no real OS permission prompts. It is intentionally usable on a desktop. A real adapter must translate platform errors into application-level errors and handle timeouts and cancellation (Lesson 13).

## 8. Clipboard and other platform services

```bash
flet run examples/04_clipboard.py
```

This optional example uses the modern Flet Clipboard service. If the installed release lacks this service, use selectable text and consult the release documentation. Clipboard operations can be restricted by the browser or OS. Never copy passwords or sensitive location data automatically.

For image selection, investigate FilePicker. Selecting an existing image is not equivalent to capturing one with a camera. A browser-selected file may not expose a usable local filesystem path to server-side Python. Validate size and content on upload; do not trust filename extensions. Ask before storing or transmitting photos. Remove unnecessary EXIF metadata, which may include location.

Haptic feedback is supplementary: always provide a visible indication of success or failure. Not every device supports vibration.

## 9. Native adapter investigation (optional hardware lab)

1. Record `flet --version` and your target platform.
2. Consult the official Flet Geolocator or Sensors extension documentation for that release.
3. Install the documented extension and configure the required permissions.
4. Implement an adapter conforming to DeviceProvider; do not modify the ViewModel to call platform APIs directly.
5. Test granted, denied, unavailable and timeout cases on a compatible physical device.
6. Label real versus simulated readings and document the execution environment.

Do not assume a desktop preview validates a packaged mobile application's permissions. The core lab is simulator-based; native adapters are intentionally not supplied because their APIs and platform requirements must be verified against the target release.

## 10. Privacy and lifecycle

Collect only necessary information. Keep sensor subscriptions scoped to the active screen; cancel them when leaving. Avoid logging precise location. Explain whether information stays on the device or is sent to a server. For this lesson, do not transmit real sensor data to the backend. A location permission is not consent to publish location.

## 11. Tests

```bash
python -m unittest discover -s tests -v
```

The tests require no Flet installation or hardware. They verify permission handling, revocation, unavailable sensors, sample variation, magnitude and invalid coordinates. They do not verify OS permission dialogs or native sensor accuracy.

| Manual scenario | Expected result |
|---|---|
| Unknown permission | Location refused |
| Grant simulated permission | Fictional position and accuracy shown |
| Revoke permission | Previous location cleared |
| Disable hardware | Explicit unavailable state |
| Re-enable hardware | Sampling works again |
| Clipboard unavailable | Manual copy alternative |

## 12. Mini-lab — Equipment inspection

Extend the equipment checkout application with an inspection screen. Start with `exercises/starter.py`.

- Associate each inspection with a stable equipment ID and a note.
- Inject a simulated device provider; do not require physical hardware.
- Make location optional and label source, timestamp and accuracy.
- Handle denied permission and unavailable hardware without preventing inspection.
- Show an acceleration sample and magnitude with units.
- Provide a copyable inspection summary; do not automatically copy sensitive data.
- Preserve the previous checkout application's server-side constraints.
- Add at least five tests and demonstrate granted, denied and unavailable states.
- Submit source, setup instructions and three screenshots. Native integration is optional.

Suggested rubric: provider abstraction 25, correctness and failure handling 30, privacy and usability 20, tests and documentation 25.

## 13. Review

1. Why does client platform not establish hardware availability?
2. How do permission and capability differ?
3. Why is accuracy not a guarantee?
4. What does acceleration magnitude tell us, and what does it not tell us?
5. Why inject a provider rather than importing a sensor library in the view?
6. Why should a photo picker not be assumed to provide a server-local path?
7. When should a sensor subscription be cancelled?

## 14. References

- [Flet documentation](https://flet.dev/docs/)
- [Flet source and releases](https://github.com/flet-dev/flet)
- [Python typing protocols](https://docs.python.org/3/library/typing.html#typing.Protocol)

Next: Lesson 17 — Real-time Communication. Replace periodic polling with event-driven updates using WebSockets and introduce MQTT for IoT applications.
