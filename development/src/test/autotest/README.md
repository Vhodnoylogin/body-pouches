# Classic Body Pouches adapter for Skyrim Autotest

This adapter targets **classic Body Pouches**. It is excluded from the two
installable mods and the VRIF SDK. The game-side contract is in
[the classic source tree](../../../classic/src/diagnostics/Contract.h).

The classic mod's optional `body_pouches_state` provider exposes
`mayEnableSlots`, `pouches[{slot,mode}]` and counts in `assigned_pouches`
(Body Pouches `699196120d3c72e5eb463bf98a9c025e8d98c1f3`,
`src/diagnostics/Contract.h`). The adapter checks this snapshot and settings
across restarts. VRIK supplies the 14 holsters, pose and suspension data.
`potion_fixture.py` prepares a runtime ALCH item for this scenario. Its checks
cover creation and failure handling, without proving an inventory transfer.

These tests do not qualify Body Pouches 2 or Framework RC4. Body Pouches 2
uses `bodypouches2.json`, an equipment-bound Framework slot and the BP2A save
record. See the [Body Pouches 2 in-game checks](https://github.com/Vhodnoylogin/vr-interaction-framework/blob/dev/player-slots/development/src/test/vrif-observer/README.md).
For the distinct Framework scenario see the
[game fixture contract](https://github.com/Vhodnoylogin/vr-interaction-framework/blob/dev/player-slots/development/src/test/game_fixture/observation-contract.md).

## Prepare a private runner

Use 64-bit Python 3.12+ on Windows and trusted source checkouts. Set $repos to the folder containing the three repositories. Select a new local output outside the game, MO2, mods and profiles. The preparation command copies the executor and the explicitly named Python test adapter, records hashes and runs offline tests. It never launches the game.

```powershell
$repos = (Resolve-Path '..').Path   # Start in the Body Pouches checkout.
$runner = Join-Path (Split-Path -Parent $repos) ("autotest-body-" + [guid]::NewGuid())
python -I -B "$repos/skyrim-autotest/development/tools/prepare_adapter.py" --plugin "$repos/vrik/tests/autotest" --plugin "$repos/body-pouches/development/src/test/autotest" --output $runner --check
if ($LASTEXITCODE) { throw 'Check failed' }
python -I -B "$runner/run.py" guide --json
```

The command uses the 0.6 plugin descriptors. For the 0.5.1 source tree substitute `--vrik` and `--body` for the first and second `--plugin` respectively.

Use `$runner` as the package root for source-based tests. Invoke `python -I -B "$runner/run.py" --config <config.json> config-check --scenario <scenario.json>` before a run. Keep this developer-only code outside the MO2 virtual filesystem. Install any required game-side DLL and manifest as a separate mod. Use a managed Autotest run with the shared Launch Queue for all game and MO2 access. Never request a second ticket for that run.

## Source

Adapted from Skyrim Autotest at `d0bdb4f0210ca54bff7ce8a16d033f6e70bc9fea`.
The transferred sources and tests retain the MIT license, copyright 2026 Vhodnoylogin.
