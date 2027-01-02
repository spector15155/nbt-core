# NBT Core

Core owns the installed agent, Bluetooth protocol, package registry and application worker.
The worker is linked into the same executable as the Bluetooth service. Local HMI requests
spawn a short-lived process so a stalled Bluetooth connection cannot block the iDrive UI.
Both paths use the same inventory and operation lock. Plugin actions check the live
target under that lock. Store replacement retains the trusted installer and baseline checks.

## Core 0.2.66

The installed agent checks paired, connected phones for the Store service every eight seconds while waiting. When SDP omits the service, it can retry by name for the sole connected phone after an unanswered boot probe or a previous authenticated session. These probes are at least 15 seconds apart. Explicit wake signals can start a callback sooner. The phone must still complete mutual TLS. The agent releases its own accepted RFCOMM instance even when the device node vanishes. An idle channel expires after 90 seconds without a frame. Android 0.4.0 pings every 30 seconds in the foreground.

Vehicle Data 0.2.5 can start a separate `vehicle-obd` reader with a page number from 0 to 3 and an output pipe on fd 3. It reads a fixed set of DME Mode 01 PIDs over MOST and shares the loopback diagnostic lease with iDriveDeck. The gearbox still needs the diagnostic gateway. Closing the pipe stops the reader. Availability depends on firmware and ECU support.

Run `python3 -m unittest discover -s tests -p 'test_gap*.py'` to exercise the GAP lifecycle with a simulated DSI client. Compile and run `tests/vehicle_obd.cpp` and `tests/vehicle_speed.cpp` separately with g++ and `-std=c++98` to check the frame formats. On a parked HU, test a cold boot, repeated Android disconnects and reconnects with audio still linked, a phone app restart, and a Bluetooth radio restart without restarting Core. Check the vehicle readings against an independent instrument.

## Build and test

Clone with `git clone --recurse-submodules https://github.com/spector15155/nbt-core.git`.
The SDK and Store client are pinned in `sdk` and `hmi`. The original manager repository
continues to publish the Android compatibility kit during migration.

On Linux with g++, Python 3 and OpenSSL development headers build the TLS dependency with `python3 tools/build_companion_tls.py --host`, then run
`python3 -m unittest discover -s tests -p 'test_companion*.py'` and
`python3 tests/test_reader_spawn.py`. On Windows use QNX 6.5 ARMv7, Python with
cryptography and the existing release signing setup. To reproduce the first preview, place the three signed assets of manager v0.2.12 in
`../nbt-store-manager/dist/v0.2.12` and run
`python tools/build_preview.py ../nbt-store-manager/dist/v0.2.12 0.2.12 0.2.13`.
The output includes the compatibility kit and separate companion and store directories. The release key and QNX toolchain are external.

## Standalone packages

Android 0.4.0-beta.2 includes both signed components offline. Select **Core and Store versions**
to change either one. Use the main setup button for both components and the boot switch.
Older .nbtkit downloads remain selectable in Legacy releases.

From the build checkout run these commands with independent asset directories.

```sh
python tools/system_packages.py nbt-core PATH_TO_CORE_ASSETS dist/core
python tools/system_packages.py nbt-store-hmi PATH_TO_STORE_ASSETS dist/store
```

Core assets contain only companion/. Store assets contain the HMI archive and the matching
native installation and recovery helpers. The system .nbtpkg profile wraps a stored payload.zip,
a canonical manifest.json and a signature.rsa. RSA SHA-256 covers the NBT-SYSTEM-PACKAGE-1
domain followed by a newline and the manifest. The manifest binds role, version and payload hash.
The privileged installer is separate from the plugin placement parser. For Bluetooth Store
installation the running Core still checks the exact pinned Store archive. Use ENET for a
different signed Store build. Bench testing remains necessary.

## Earlier combined preview 0.2.58-dev

Use Android 0.4.0-beta.1 with the 0.2.13 preview kit. Connect ENET while parked,
select the kit, then apply setup with or without iDrive Store. Existing enrollment is
retained on supported upgrades. Core-only setup leaves Store untouched.
To recover, remove via ENET. This keeps third-party applications and operation history.
Verify cold boot, interrupted install, Bluetooth reconnect and unloading on a bench HU
before using this preview in a vehicle. No hardware validation is implied.
