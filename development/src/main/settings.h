// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <string>

namespace BodyPouches::Prototype {
struct PouchSettings {
    bool enabled = true;
    bool entryHaptics = true;
    int importLegacySlot = 13;
    std::string logLevel = "info";
    std::string anchor = "NPC Pelvis [Pelv]";
    std::string holderModel = "Plants\\CoinBagLarge.nif";
    // CoinBagLarge has its origin at the base and its neck 16 units up.
    // Keep the grip at [18,0,-4] in the pelvis frame.
    std::array<float, 3> position{18, 0, -20};
    std::array<float, 9> rotation{1, 0, 0, 0, 1, 0, 0, 0, 1};
    std::array<float, 3> regionCenter{0, 0, 16};
    float radius = 9;
};
// Startup filesystem boundary; never writes the released mod's configuration.
[[nodiscard]] PouchSettings LoadPouchSettings();
}
