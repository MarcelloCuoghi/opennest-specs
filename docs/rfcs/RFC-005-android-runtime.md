# OpenNest RFC-005: Android Monitoring Runtime

**Status:** Draft 0.1  
**Project:** Nido / OpenNest  
**Date:** 2026-12-19  
**Depends on:** RFC-001 Safety Model; RFC-002 Device Capability Model; RFC-003 Observation Lifecycle; RFC-004 Alarm Policy & Escalation  
**Target:** Android app Kotlin, API 26+ as provisional minimum; compile/target SDK to be chosen according to current release and distribution requirements.

> **Safety boundary:** This RFC is an engineering proposal, not proof of continuous monitoring or regulatory conformity. Android can stop processes, block foreground-service starts, restrict background execution and suppress notifications. Nido must not claim guaranteed delivery or replace a validated manufacturer system before device-specific and end-to-end validation.

## 1. Goal

Provide an Android-specific runtime that translates platform capabilities and limitations into explicit OpenNest events. The core remains Android-independent. The runtime must work without cloud for local assessment and alarm requests, while **never equating a service running with protection guaranteed**.

```text
Android UI / Setup Wizard
          |
MonitoringCoordinator (Android lifecycle owner)
   |-- PermissionAndCapabilityMonitor
   |-- DeviceAssociationManager (CompanionDeviceManager when suitable)
   |-- BleTransportManager (scan, GATT, subscriptions, reconnect)
   |-- MonitoringService (FGS connectedDevice when eligible)
   |-- RecoveryCoordinator (presence callbacks, boot, package update)
   |-- PlatformAlarmDelivery (notification/audio/vibration)
   |-- Diagnostics / DeviceHealth
          |
AdapterEvent -> OpenNest Core -> AlarmPolicyEngine
          |
Durable State + AlarmOutbox -> DeliveryReceipt
```

## 2. Design decisions

- **AND-001**: One `MonitoringCoordinator` owns monitoring sessions and serializes runtime state changes.
- **AND-002**: Use `CompanionDeviceManager` (CDM) association/presence for compatible BLE devices; use filtered `BluetoothLeScanner` + `PendingIntent` when appropriate. Neither is universally supported.
- **AND-003**: A `connectedDevice` foreground service (FGS) is an option for user-visible, ongoing device interaction, not a guarantee of process immortality.
- **AND-004**: No periodic `WorkManager` polling as a safety heartbeat. It is not a real-time scheduler and Android 16 imposes quotas even for long-running workers.
- **AND-005**: Monitor permissions, radio state, notification channels, FGS eligibility, device link, sensor freshness and runtime liveness separately.
- **AND-006**: On recovery, revalidate the hardware before asserting monitoring. Never restore `SAFE` from persistence.
- **AND-007**: If notification delivery is blocked, report protection compromised and record a failed/blocked delivery attempt; do not report human acknowledgement.
- **AND-008**: Keep all device protocols inside adapters. No manufacturer-specific branches in Android runtime.
- **AND-009**: Expose an honest `ProtectionReadiness` state in the UI, including limitations and corrective actions.
- **AND-010**: Test actual devices, firmware, Android versions and OEM power policies before changing any adapter from experimental status.

## 3. Android platform matrix

| Version | Relevant constraint | Runtime response |
|---|---|---|
| Android 8+ / API 26+ | Companion-device pairing APIs and background execution limits | Prefer CDM for supported association; fallback BLE discovery |
| Android 12+ / API 31+ | `BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT` runtime permissions; FGS background-start restrictions | Request permissions in context; handle `ForegroundServiceStartNotAllowedException` |
| Android 13+ / API 33+ | `POST_NOTIFICATIONS` runtime permission; user can stop active FGS from Task Manager | Detect blocked notification state and recover only when permitted |
| Android 14+ / API 34+ | FGS service type and type-specific permission required; restrictions on full-screen intents | Declare `connectedDevice` appropriately; validate FSI eligibility separately |
| Android 15+ / API 35+ | Additional FGS restrictions, including certain boot-start types and `dataSync` duration limits | Do not misuse `dataSync`; check boot eligibility by service type |
| Android 16+ / API 36+ | Jobs started from FGS still subject to JobScheduler/WorkManager quotas | Do not use scheduled jobs for safety-critical timing |

Rules depend on **device OS version, target SDK, permission grants, association and current execution state**. Avoid a single boolean `backgroundAllowed`.

Official references: [BLE background](https://developer.android.com/develop/connectivity/bluetooth/ble/background), [Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions), [FGS types](https://developer.android.com/develop/background-work/services/fgs/service-types), [FGS changes](https://developer.android.com/develop/background-work/services/fgs/changes), [FGS start restrictions](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start), [notifications](https://developer.android.com/develop/ui/compose/notifications/notification-permission).

## 4. Device association strategy

### 4.1 Preferred: CompanionDeviceManager

- Pair with user-visible `CompanionDeviceManager` association flow.
- Store the system association identifier and an app-specific stable device identity; do not rely only on MAC addresses.
- Where supported, use device-presence observation and `CompanionDeviceService` to react to proximity changes.
- Check documented companion permissions and background-start exemptions for the actual API level.
- **CDM does not create a GATT connection, does not scan continuously for the app and does not prove seat occupancy.**
- BLE devices with rotating resolvable private addresses may require bonding for reliable presence observation. Some proprietary devices are not compatible with CDM filters or association behavior.

### 4.2 Fallback: BLE scan with PendingIntent

- For known devices with stable, filterable advertising, use `BluetoothLeScanner.startScan(filters, settings, pendingIntent)` to allow a scan match to wake the process where supported.
- Do not run unbounded scans or periodic scans on a fixed timer; handle scan throttling and device power cost.
- If advertising is non-filterable, address rotation is unresolvable, or the device only advertises while occupied, mark discovery/recovery as **limited**.
- A scan match indicates radio presence only, not a valid sensor reading.

### 4.3 No universal solution

An adapter profile must declare:

```kotlin
enum class DiscoveryStrategy {
    COMPANION_ASSOCIATION, FILTERED_PENDING_INTENT_SCAN,
    ACTIVE_SCAN_ONLY, MANUAL_ONLY
}

data class AndroidTransportRequirements(
    val strategy: DiscoveryStrategy,
    val requiresBonding: Boolean,
    val supportsStableFilter: Boolean,
    val requiresContinuousGatt: Boolean,
    val requiresFreshReadAfterReconnect: Boolean = true
)
```

These values are **tested adapter metadata**, not guessed from a brand name.

## 5. Foreground service architecture

Use a single `MonitoringService` with `foregroundServiceType="connectedDevice"` only when actual interaction with external hardware is ongoing and prerequisites are met. Android 14+ requires `FOREGROUND_SERVICE_CONNECTED_DEVICE` in addition to `FOREGROUND_SERVICE`; Bluetooth runtime permissions can satisfy connected-device prerequisites. Start from a visible user action where possible; background starts require a documented exemption.

**Illustrative manifest** (adjust by min/target SDK and permissions actually used):

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-feature android:name="android.hardware.bluetooth_le"
                  android:required="false" />

    <uses-permission android:name="android.permission.BLUETOOTH"
                     android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN"
                     android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_SCAN" />
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_CONNECTED_DEVICE" />

    <application>
        <service
            android:name=".runtime.MonitoringService"
            android:exported="false"
            android:foregroundServiceType="connectedDevice" />
    </application>
</manifest>
```

**Important:** for Android 11 and earlier, location permission may be needed for BLE scanning; `neverForLocation` on Android 12+ must only be asserted when truly appropriate and can filter certain BLE beacons. CDM may avoid a location *permission* during pairing but may still require location services enabled. Add companion permissions/service declarations only after choosing and verifying that path. The snippet is not a complete production manifest.

### Service lifecycle

1. UI requests monitoring, after readiness checks and user consent.
2. `MonitoringCoordinator` persists desired monitoring state.
3. Start service from an allowed execution context; promptly call `startForeground()` with valid notification and service type.
4. Connect/subscribe via `BleTransportManager`; forward normalized events to OpenNest Core.
5. Maintain visible monitoring status, with device count and degradation reasons.
6. On service teardown, persist unknown monitoring interval and mark state degraded on next execution.
7. Stop service only when monitoring is intentionally ended and no unresolved risk remains; do not assume service stop means child removed.

Handle `SecurityException`, `ForegroundServiceStartNotAllowedException`, GATT errors and process death explicitly. `START_STICKY` is not a recovery guarantee.

## 6. Permission and readiness model

```kotlin
enum class ProtectionReadiness {
    NOT_CONFIGURED,
    SETUP_REQUIRED,
    MONITORING_READY,
    MONITORING_ACTIVE,
    DEGRADED,
    UNAVAILABLE
}

enum class RuntimeBlocker {
    BLUETOOTH_OFF,
    BLUETOOTH_PERMISSION_MISSING,
    NOTIFICATION_PERMISSION_MISSING,
    NOTIFICATION_CHANNEL_BLOCKED,
    DEVICE_NOT_ASSOCIATED,
    DEVICE_NOT_CONNECTED,
    SENSOR_STATE_STALE,
    BACKGROUND_START_DENIED,
    POWER_RESTRICTION,
    FIRMWARE_UNSUPPORTED,
    APP_PROCESS_NOT_RUNNING_UNOBSERVABLE
}

data class RuntimeHealthSnapshot(
    val readiness: ProtectionReadiness,
    val blockers: Set<RuntimeBlocker>,
    val monitoredDeviceIds: Set<DeviceId>,
    val lastSensorObservationElapsedMs: Long?,
    val lastRuntimeRecoveryElapsedMs: Long?
)
```

`APP_PROCESS_NOT_RUNNING_UNOBSERVABLE` is a diagnostic category inferred **after restart**, not a state the terminated app can emit live. Readiness does not override `SafetyAssessment`: an unresolved risk must still be shown prominently.

### Setup wizard

- Explain why nearby-device access is required; request `BLUETOOTH_SCAN` and `BLUETOOTH_CONNECT` where applicable.
- Ask `POST_NOTIFICATIONS` in context; verify channels remain enabled.
- Pair/associate device, confirm supported firmware, perform a fresh sensor read.
- Run a **user-initiated test alert** with clear “test only” labeling and user confirmation of perception.
- Explain DND, battery saver, force-stop and device reboot limitations without promising exemptions.
- Do not mark the system ready if the sensor cannot be observed or the notification path is blocked.

## 7. BLE connection state machine

```text
UNASSOCIATED -> DISCOVERING -> CONNECTING -> DISCOVERING_SERVICES
                                      -> SUBSCRIBING -> SYNCHRONIZING
                                      -> ACTIVE
ACTIVE -> LINK_LOST -> RECOVERY_PENDING -> CONNECTING
ANY -> BLOCKED / UNSUPPORTED / FAULT
```

Rules:

- Serialize GATT operations per device; use timeouts, cancellation and clean `BluetoothGatt.close()` when appropriate.
- Check service/characteristic UUIDs and security requirements against adapter profile.
- Do not assume `onConnectionStateChange(CONNECTED)` implies subscriptions or current occupancy.
- After reconnect, invalidate prior current readings until handshake/synchronization succeeds (RFC-003).
- Apply bounded retry with jitter and diagnostics; never suppress a safety assessment while retrying.
- Multi-device sessions must isolate identifiers, operation queues, observations and incidents.
- BLE scan, GATT and device-presence callbacks are not substitutes for actual seat state.

## 8. Background recovery

| Trigger | Mechanism | Limitation |
|---|---|---|
| Device returns in range | CDM presence callback / companion service | Only for compatible association |
| Filtered BLE advertisement | `PendingIntent` scan result | Requires filterable advertising and OS delivery |
| User opens Nido | Full reconciliation | Only when app becomes active |
| `BOOT_COMPLETED` | Receiver restores desired state and schedules eligible recovery | Subject to OS/FGS restrictions; no guaranteed immediate start |
| `MY_PACKAGE_REPLACED` | Reconcile after update | Not a guarantee of uninterrupted monitoring |
| Bluetooth enabled / permissions restored | Re-evaluate readiness and reconnect when allowed | Broadcast/permission delivery may vary |
| Process killed / user force-stop | No guaranteed autonomous recovery | Must record gap when app next runs |

**Never** use an exact alarm, background service, hidden overlay, accessibility service or unrestricted battery permission as an undocumented bypass. Any power-optimization exemption request must be narrowly justified, user-controlled and compliant with platform/store policy.

## 9. Notifications and critical alarm delivery

Implement separate channels:

- `nido.monitoring`: ongoing status, low interruption.
- `nido.warning`: degraded monitoring, battery, permissions.
- `nido.critical`: urgent safety incidents with high importance, configured sound/vibration where allowed.

Channel importance and sound behavior are user-controlled after creation; changing code does not forcibly override the user's channel settings. Do not silently create a new channel to bypass user choices. For Android 13+, permission denial blocks most app notifications, including foreground-service notices in the drawer (the FGS may still appear in Task Manager). Full-screen intents are restricted and must not be assumed available for this use case.

`PlatformAlarmDelivery` reports:

```kotlin
enum class PlatformDeliveryResult {
    REQUEST_ACCEPTED,
    PERMISSION_BLOCKED,
    CHANNEL_BLOCKED,
    PLATFORM_REJECTED,
    UNKNOWN
}
```

`REQUEST_ACCEPTED` is **not** proof of display, audible playback or human perception. An in-app acknowledgement is a separate event. If critical alert delivery is blocked, record `DeliveryReceipt(BLOCKED)` and surface protection compromised when UI is available. Audio and vibration are also subject to platform/audio-focus/DND/user settings; never claim guaranteed bypass.

## 10. Persistent storage and recovery consistency

Use Room or equivalent local durable storage for:

- Desired monitoring configuration, associations and adapter version.
- Last validated observation **as historical data**, with boot/process identity.
- Open incidents, assessment revisions and `AlarmOutbox` entries.
- Delivery attempts, receipts, fault diagnostics and recovery gaps.

The outbox and incident state must commit atomically. On process recovery, do not replay remote escalations without fresh assessment (RFC-004). Protect sensitive fields and minimize retention; never log child names or GPS coordinates by default. Consider encrypted storage for contact details and any optional location data.

## 11. Kotlin interfaces for Android layer

```kotlin
interface AndroidMonitoringRuntime {
    val health: kotlinx.coroutines.flow.StateFlow<RuntimeHealthSnapshot>
    suspend fun startMonitoring(deviceIds: Set<DeviceId>): StartMonitoringResult
    suspend fun stopMonitoring(deviceId: DeviceId): StopMonitoringResult
    suspend fun reconcile(reason: RecoveryReason)
}

enum class RecoveryReason {
    USER_OPENED_APP, DEVICE_PRESENCE, BLE_SCAN_MATCH,
    BOOT_COMPLETED, PACKAGE_REPLACED, BLUETOOTH_CHANGED,
    PERMISSIONS_CHANGED, PROCESS_RESTARTED
}

sealed interface StartMonitoringResult {
    data object Started : StartMonitoringResult
    data class Degraded(val blockers: Set<RuntimeBlocker>) : StartMonitoringResult
    data class Rejected(val blockers: Set<RuntimeBlocker>) : StartMonitoringResult
}

sealed interface StopMonitoringResult {
    data object Stopped : StopMonitoringResult
    data class RequiresRiskReview(val incidentIds: Set<String>) : StopMonitoringResult
}
```

A stop request while an incident is active must require an explicit risk review; do not automatically erase the incident. The runtime must emit normalized availability/fault events to RFC-003, not call the alarm engine directly with fabricated occupancy values.

## 12. User experience and diagnostics

The home screen should communicate three independent concepts:

1. **Sensor state:** e.g. “Seduta occupata secondo il sensore”, “Clip chiusa”, “Stato non disponibile”.
2. **Monitoring health:** connected, last update, permissions, battery, recovery mode.
3. **Safety incident:** active risk, reason, alarm delivery attempts, what to check now.

Examples:

- Green only when **all required checks** for that device profile pass; copy must not promise safety.
- Amber: “Connessione persa. Ultima rilevazione: seduta occupata. Verifica subito il seggiolino.”
- Red: “Possibile situazione pericolosa: verifica immediatamente il bambino.”
- Gray: “Monitoraggio non operativo: autorizzazione Bluetooth mancante.”

A diagnostic screen should show Android version, app/adapter version, firmware, association mode, current blockers, last valid observation and alert-test status. Export logs only by explicit user action with redaction.

## 13. OEM and OS validation matrix

Test at least representative devices from **Google Pixel, Samsung Galaxy, Xiaomi/Redmi, OPPO/OnePlus and Motorola**, with Android 12, 13, 14, 15 and 16 where available. Do not infer success across all models from a single phone.

| Test | Conditions | Expected behavior |
|---|---|---|
| AND-T01 | Screen off, app background | BLE observations continue if supported; otherwise explicit degradation on recovery |
| AND-T02 | App swiped away | No false claim of continuous protection; verify actual service behavior |
| AND-T03 | User force-stop | Record gap after next launch; no guaranteed automatic restart |
| AND-T04 | Bluetooth off during occupied state | `MONITORING_LOST` / attention with positive history |
| AND-T05 | Revoke `BLUETOOTH_CONNECT` | Blocker + no false `EMPTY` |
| AND-T06 | Deny `POST_NOTIFICATIONS` | `BLOCKED` delivery, readiness degraded |
| AND-T07 | Disable critical channel | Delivery blocked; no silent workaround |
| AND-T08 | DND / silent mode | Measure real audible/vibration behavior, don't assume bypass |
| AND-T09 | Battery saver / restricted standby | Record gaps and latency; test OEM differences |
| AND-T10 | Reboot while last state occupied | Old observation historical; no `SAFE` restore |
| AND-T11 | App update | Reconcile associations and open incidents |
| AND-T12 | BLE disconnect/reconnect | Fresh read required; no auto-resolve |
| AND-T13 | Rotating BLE MAC | Verify association and identity handling |
| AND-T14 | Two sensors | No cross-device events or incidents |
| AND-T15 | Background FGS start denied | Catch exception, report blocker, no crash loop |
| AND-T16 | CDM presence callback | Verify wake/reconnect only on supported device |
| AND-T17 | PendingIntent scan match | Verify filtered wake path and battery use |
| AND-T18 | Process killed during alarm | Durable incident/outbox recovery; no fake receipt |
| AND-T19 | Device firmware changes | Mark unsupported/degraded until validated |
| AND-T20 | Phone battery depleted | Document impossibility of local alert; independent hardware needed for resilience |
| AND-T21 | Notification test | Record user-confirmed perception separately from API acceptance |
| AND-T22 | WorkManager delayed by quota | No safety-critical timer depends on worker execution |
| AND-T23 | Start monitoring without association | Setup required, not ready |
| AND-T24 | Unsupported BLE advertising | Research-only or manual mode, no false ready state |

For each run capture device model, build fingerprint, OS/target SDK, adapter/firmware version, battery policy, expected vs actual observations, time-to-detection, time-to-request, notification acceptance, user perception and recovery latency. **No invented reliability percentage:** publish measured results with test conditions and sample sizes.

## 14. Architecture modules

```text
app/
  ui/
  onboarding/
android-runtime/
  monitoring-coordinator/
  companion-association/
  ble-transport/
  foreground-service/
  recovery/
  notification-delivery/
  diagnostics/
opennest/
  core-api/
  core-safety/
  core-alarm/
  adapters/
    simulator/
    chicco-bebecare/  # research only
    qshino/           # research only
```

The simulator should support Android runtime tests with a **fake transport** before any real BLE adapter is considered supported.

## 15. Milestones

1. **M1: Runtime shell**: permissions/readiness model, service lifecycle, Room persistence, fake transport.
2. **M2: Background discovery**: CDM proof of concept and filtered PendingIntent scan; measure compatibility.
3. **M3: BLE session manager**: GATT queue, reconnect, subscriptions, health and fresh-read semantics.
4. **M4: Alarm delivery**: three channels, blocked-state detection, durable outbox, test alert UI.
5. **M5: Recovery testing**: reboot, update, force-stop, battery saver and multi-device.
6. **M6: Device-specific validation**: Chicco Easy-Tech and Qshino research adapters, then lab evidence.

No milestone is a claim of certified protection.

## 16. Open decisions and follow-up

- **RFC-006 Validation & Compliance:** hazard analysis, pass/fail criteria, D.M. 122/2019 Annex A, hardware-software system testing.
- Decide `minSdk` after testing actual devices; API 26 is a **provisional engineering baseline**, not a compatibility guarantee.
- Verify FGS/companion permission declarations against the final `targetSdk` and chosen distribution channel.
- Determine how to represent multiple caregiver phones without duplicate ownership or conflicting BLE connections.
- Define release gates for experimental vs validated adapters and a visible warning for unsupported firmware.
- Evaluate whether an independent hardware alarm is necessary to cover phone-off, force-stop and notification suppression failure modes.

## 17. References (official Android documentation)

1. [Communicate in the background with BLE](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
2. [Companion device pairing](https://developer.android.com/develop/connectivity/bluetooth/companion-device-pairing)
3. [Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
4. [Foreground service types](https://developer.android.com/develop/background-work/services/fgs/service-types)
5. [Restrictions on starting a foreground service from background](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
6. [Changes to foreground services](https://developer.android.com/develop/background-work/services/fgs/changes)
7. [Notification runtime permission](https://developer.android.com/develop/ui/compose/notifications/notification-permission)
8. [WorkManager long-running workers](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/long-running)
9. [D.M. 2 ottobre 2019, n. 122](https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2019-10-23&atto.codiceRedazionale=19G00130&tipoDettaglio=singolavigenza&classica=true&dataVigenza=01/07/2025&generaTabId=true&bloccoAggiornamentoBreadCrumb=true&title=lbl.dettaglioAtto)
