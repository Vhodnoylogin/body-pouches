// SPDX-License-Identifier: MIT
#include "settings.h"
#include "Paths.h"
#include "body_slots_player_api.h"
#include <nlohmann/json.hpp>
#include <spdlog/spdlog.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <stdexcept>
#include <string_view>

namespace BodyPouches::Prototype {
namespace {
using Json = nlohmann::json;
Json Read(const std::filesystem::path& path) {
    if (std::filesystem::file_size(path) > 65536) throw std::runtime_error("configuration exceeds 64 KiB");
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error("configuration cannot be opened");
    auto result = Json::parse(input);
    if (!result.is_object()) throw std::runtime_error("configuration must be an object");
    return result;
}
bool ValidLogLevel(std::string_view level) {
    return level == "trace" || level == "debug" || level == "info" || level == "warn" ||
        level == "error" || level == "critical" || level == "off";
}
PouchSettings LegacyDefaults(const Json& settings) {
    PouchSettings defaults;
    if (settings.contains("enabled") && settings.contains("logLevel")) return defaults;
    // Authored files can omit either preference. Resolve it on read so the
    // installed preset and the released mod's settings both stay intact.
    try {
        const auto path = Paths::ConfigFile();
        if (!std::filesystem::exists(path)) return defaults;
        const auto old = Read(path);
        const auto pouches = old.find("pouches");
        if (!settings.contains("enabled") && pouches != old.end() && pouches->is_array() && pouches->empty())
            defaults.enabled = false;
        const auto logLevel = old.find("logLevel");
        if (!settings.contains("logLevel") && logLevel != old.end()) {
            auto level = logLevel->get<std::string>();
            if (level == "warning") level = "warn";
            if (level == "err") level = "error";
            if (!ValidLogLevel(level)) throw std::runtime_error("invalid legacy log level");
            defaults.logLevel = level;
        }
    } catch (const std::exception& error) {
        spdlog::warn("legacy settings could not be fully imported: {}", error.what());
    }
    return defaults;
}
std::string NormalizeHolderModel(std::string model) {
    std::replace(model.begin(), model.end(), '/', '\\');
    if (model.empty() || model.size() >= 192 || model.front() == '\\' || model.find("..") != std::string::npos)
        throw std::runtime_error("invalid holder model path");
    for (unsigned char ch : model)
        if (ch < 32 || ch > 126 || std::string_view(":*?\"<>|").find(static_cast<char>(ch)) != std::string_view::npos)
            throw std::runtime_error("invalid holder model path");
    const auto dot = model.find_last_of('.');
    if (dot == std::string::npos || _stricmp(model.c_str() + dot, ".nif") != 0)
        throw std::runtime_error("holder model must reference a NIF");
    return model;
}
PouchSettings Decode(const Json& json, PouchSettings result) {
    for (const char* key : {"position", "rotationDegrees", "regionCenter"})
        if (json.contains(key) && (!json.at(key).is_array() || json.at(key).size() != 3))
            throw std::runtime_error("position, rotation and region centre must each have three numbers");
    result.enabled = json.value("enabled", result.enabled);
    result.entryHaptics = json.value("entryHaptics", result.entryHaptics);
    if (json.contains("importLegacySlot")) {
        const auto& slot = json.at("importLegacySlot");
        if (!slot.is_number_integer() || slot < 0 || slot > 14)
            throw std::runtime_error("invalid legacy slot index");
        result.importLegacySlot = slot.get<int>();
    }
    result.logLevel = json.value("logLevel", result.logLevel);
    result.anchor = json.value("anchor", result.anchor);
    result.holderModel = NormalizeHolderModel(json.value("holderModel", result.holderModel));
    // Preserve the original implicit offsets for partial, already authored
    // placements, especially custom NIFs with a different origin.
    if (json.contains("position") || json.contains("regionCenter") || json.contains("rotationDegrees") ||
        json.contains("holderModel")) {
        result.position = {18,0,-4};
        result.regionCenter = {};
    }
    result.position = json.value("position", result.position);
    result.regionCenter = json.value("regionCenter", result.regionCenter);
    const auto radius = json.value("radius", static_cast<double>(result.radius));
    if (!std::isfinite(radius) || radius < 1 || radius > 50)
        throw std::runtime_error("invalid access radius");
    result.radius = static_cast<float>(radius);
    const auto degrees = json.value("rotationDegrees", std::array<float, 3>{});
    if (result.anchor.empty() || result.anchor.size() >= 96 || result.anchor.find('\0') != std::string::npos)
        throw std::runtime_error("invalid anchor");
    for (unsigned char ch : result.anchor)
        if (ch < 32 || ch > 126) throw std::runtime_error("anchor must use printable ASCII");
    for (float p : result.position)
        if (!std::isfinite(p) || std::abs(p) > 500) throw std::runtime_error("invalid local position");
    for (float p : result.regionCenter)
        if (!std::isfinite(p) || std::abs(p) > 500) throw std::runtime_error("invalid local region centre");
    for (float angle : degrees)
        if (!std::isfinite(angle) || std::abs(angle) > 360) throw std::runtime_error("invalid rotation");
    if (!ValidLogLevel(result.logLevel))
        throw std::runtime_error("invalid log level");
    result.rotation = body_slots::PlayerRotationXYZ(degrees[0],degrees[1],degrees[2]);
    return result;
}
PouchSettings ReadAuthored(const std::filesystem::path& path) {
    const auto settings = Read(path);
    return Decode(settings, LegacyDefaults(settings));
}
Json Encode(const PouchSettings& settings) {
    return {{"enabled", settings.enabled}, {"entryHaptics", settings.entryHaptics},
        {"importLegacySlot", settings.importLegacySlot}, {"logLevel", settings.logLevel},
        {"anchor", settings.anchor}, {"holderModel", settings.holderModel}, {"position", settings.position},
        {"rotationDegrees", std::array<float, 3>{}}, {"regionCenter", settings.regionCenter}, {"radius", settings.radius}};
}
}
PouchSettings LoadPouchSettings() {
    const auto path = Paths::Root() / "bodypouches2.json";
    try {
        if (std::filesystem::exists(path)) return ReadAuthored(path);
        const auto defaults = LegacyDefaults(Json::object());
        std::filesystem::create_directories(path.parent_path());
        std::ofstream output(path, std::ios::binary | std::ios::noreplace);
        if (!output) {
            if (std::filesystem::exists(path)) return ReadAuthored(path);
            throw std::runtime_error("configuration cannot be created");
        }
        output << Encode(defaults).dump(2) << '\n';
        output.close();
        if (!output) throw std::runtime_error("configuration write failed");
        return defaults;
    } catch (const std::exception& error) {
        spdlog::error("Body Pouches 2 configuration unavailable ({}); bag disabled, file retained", error.what());
        PouchSettings disabled;
        disabled.enabled = false;
        return disabled;
    }
}
}
