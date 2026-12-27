# Body Pouches 2

A wearable potion bag for Skyrim VR. Craft it at a tanning rack, equip it, then release a held potion near its opening. Reach in with either hand to draw a potion. The bag uses the player's inventory and remembers its effect filter in the save.

[Русская инструкция](development/docs/body-pouches-2.ru.md) · [Build and tests](development/docs/build.md) · [Classic 0.2.0](development/classic/README.md)

## Playable alpha

Use Skyrim VR 1.4.15 with SKSE VR 2.0.12, [VRIF Player Slots](https://github.com/Vhodnoylogin/vr-interaction-framework/tree/dev/player-slots) and its prerequisites. The integration tests used the public VRIK 0.8.9, HIGGS 1.10.10 and PLANCK 0.8.3 builds. Install the bag archive in the same mod manager profile and enable `BodyPouches.esp`. Leave classic Body Pouches and older prototypes disabled. They share the DLL, plugin name and save identifier. Use a separate save for testing.

1. Use one leather and one leather strip to craft **Potion Bag (Body Pouches 2)**. Equip it in armor slot 60.
2. With HIGGS, release a regular potion near the bag on the right hip. A successful transfer establishes the filter. Food and poisons are excluded.
3. Reach for the opening with a free hand, grip, and pull away. Hold until the bottle is in hand. If the transfer ends on the ground, retrieve it there.
4. To clear the filter and placement, hold the grip in the zone for three seconds and release without moving out. To reposition, move after the first long pulse.

Adjust [bodypouches2.json](development/src/main/resources/SKSE/Plugins/bodypouches/bodypouches2.json) for the bone, model, transform and grab region. The mod owns its bag definition. VRIF handles hand input, movement, transfers and regular player slots. The bag does not write VRIK holster settings. Either Hand and the MorphBench editor are optional.

This is a development branch. The [VR tests](development/src/test/validation.ru.md) covered repositioning a filled bag and drawing the weaker healing potion first (82 steps). A second test restored the filter together with a shield and a greatsword from one save (122 steps). The game crashed on shutdown after both scenarios. The same exit failure has also occurred with HIGGS 1.10.10 without the bag. See the [VRIF comparison runs](https://github.com/Vhodnoylogin/vr-interaction-framework/blob/dev/player-slots/development/src/test/vrif-observer/validation.ru.md).

## Source layout

- [Bag runtime](development/src/main) and [tests](development/src/test) use the public VRIF Player API v1.
- [Shared code](development/shared) preserves the item, form, path and save contracts used by both generations.
- [Classic implementation](development/classic) keeps the original VRIK-based plugin, tests, contracts and documentation. Its [Autotest adapter](development/src/test/autotest) reads the classic diagnostic provider.
- [Architectural snapshot](architecture/graph) and the [research history](development/docs/trinity-research/README.md) record earlier decisions and experiments. The playable build requires no experimental provider API.

[MIT license](LICENSE). The archive includes third-party notices. No Skyrim assets or dependency DLLs are distributed here.
