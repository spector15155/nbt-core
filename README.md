# NBT Core

Core owns the installed agent, Bluetooth protocol, package registry and application worker.
The worker is linked into the same executable as the Bluetooth service. Local HMI requests
spawn a short-lived process so a stalled Bluetooth connection cannot block the iDrive UI.
Both paths use the same inventory and operation lock. Plugin actions check the live
target under that lock. Store replacement retains the trusted installer and baseline checks.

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

## Preview 0.2.58-dev

Use Android 0.4.0-beta.1 with the 0.2.13 preview kit. Connect ENET while parked,
select the kit, then apply setup with or without iDrive Store. Existing enrollment is
retained on supported upgrades. Core-only setup leaves Store untouched.
To recover, remove via ENET. This keeps third-party applications and operation history.
Verify cold boot, interrupted install, Bluetooth reconnect and unloading on a bench HU
before using this preview in a vehicle. No hardware validation is implied.
