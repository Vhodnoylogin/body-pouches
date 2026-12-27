# Build Body Pouches 2

Run from the repository root. The game module is x64 MSVC with C++23. Use CMake 3.24 or later and Python 3.10 or later. The build reads local source trees only.

## Offline tests without the game SDK

```text
cmake -S . -B build-core -DBODYPOUCHES_BUILD_PLUGIN=OFF
cmake --build build-core --config Release
ctest --test-dir build-core -C Release --output-on-failure
```

These checks cover potion selection, effect matching, the assignment codec, legacy import, save restoration, item identity and the generated ESP. The save tests use small game and SKSE fixtures in [src/test/fixtures](../src/test/fixtures). They cannot verify live physics.

## Build and package the plugin

Unpack the VRIF Player SDK 0.3.0 alpha archive into `SDK`. It must contain `include/body_slots_client.h`, `include/body_slots_api.h` and `include/body_slots_player_api.h`. The SDK's README lists the five dependency revisions under [Source and verification](https://github.com/Vhodnoylogin/vr-interaction-framework/blob/dev/player-slots/development/docs/player-api.md#source-and-verification). Put those upstream sources in `DEPS` as `commonlibsse-src`, `fmt-src`, `spdlog-src`, `rapidcsv-src` and `nlohmann_json-src`. Replace the directory placeholders in these commands. Use a new directory for each package.

```text
cmake -S . -B build -A x64 -DVRIF_SDK:PATH=SDK -DPOUCHES_DEPS:PATH=DEPS
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
python -I -B development/tools/package_pouches.py --bin build/Release --deps DEPS --output NEW_DIRECTORY
```

The additional tests query the compiled DLL and inspect its installation tree. The packager creates a ZIP with `BodyPouches.dll`, the generated `BodyPouches.esp`, settings, guide and notices, plus an external checksum list. It does not install anything. The plugin uses the public VRIF interface and does not build the framework, VRIK, PLANCK or HIGGS. Only the VR runtime is enabled. Game tests use the separate [VRIF observer](https://github.com/Vhodnoylogin/vr-interaction-framework/tree/dev/player-slots/development/src/test/vrif-observer).

The BP2 selection, settings and migration logic descend from the MIT Body Pouches prototype at `f99aed20f86df49a88558ebeeddd0b46cf5faaea`. Save data stays under BPCH. With no BP2A record, a configured legacy slot may be imported once. A saved empty assignment takes precedence over legacy ASGN data.

## MorphBench model overlay

The [Model Zones editor](https://github.com/Vhodnoylogin/vr-interaction-framework/tree/dev/player-slots/development/src/main/morphbench-plugin) can export a version 1 vrif-potion-pouch project. The player-slot editor uses a separate format. Compile the pouch project from the repository root into a new folder outside the checkout.

    python -I -B development/tools/build_authored_pouch.py PROJECT.json --output NEW_DIRECTORY

Install the resulting two files after the base mod. The overlay keeps the bag at local form 0x803 and its tanning recipe at 0x804. It does not include the model, the DLL or a copy of VRIF. The browser export and compiler round geometry to 32-bit floats. The original standalone compiler and authored-project tests came from the wearable-bags prototype working tree. The inputs had SHA-256 values 8627865b66fcee598e4be2a90344b8eb8d7105f5bdf86cac6d1b8d9639974c56 and a848ea048e6cbba89f3726aade86d979d55baa0198ec235bf16dc9cb7a66ed25. Both now use the same ESP writer as the base bag.

## Classic Body Pouches

The original 0.2.0 source now lives in [classic](../classic). Start its commands in that directory. The scripts resolve paths relative to it and use the adjacent `../shared` tree. Configure it separately with `cmake -S . -B build -DBODYPOUCHES_BUILD_PLUGIN=OFF` for its offline tests. Speech Broker integrations, if needed, consume an installed SDK. Neither generation depends on a Speech Broker checkout.

The classic staging script reads `config/build.json`. The optional MO2 bridge installer also reads the ignored `config/build.local.json`. Supply the absolute paths `downloadsRoot`, `sevenZip` and `bridgeToken` under a `deploy` object before using `tools/package.ps1 -Apply`. The token stays in the local file referenced by `bridgeToken`. Run a dry check without `-Apply` first. The classic installer is separate from the BP2 packaging command above.

The [classic Autotest extension](../src/test/autotest/README.md) checks `body_pouches_state`. Use the VRIF observer to test the BP2 item-transfer contract.
