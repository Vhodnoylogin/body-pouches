// SPDX-License-Identifier: MIT
#include <RE/Skyrim.h>
#include <SKSE/SKSE.h>
#include <spdlog/sinks/basic_file_sink.h>
#include "body_slots_client.h"
#include "assignment_store.h"
#include "game/Forms.h"
#include "selection.h"
#include "settings.h"
#include <algorithm>
#include <cstring>

namespace BodyPouches::Prototype {
namespace bs = body_slots;
namespace {
PouchSettings settings;
AssignmentStore assignments;
bool registered{};
std::optional<Core::Item> potion(std::uint32_t id) {
    auto* form = RE::TESForm::LookupByID<RE::AlchemyItem>(id);
    if (!form || !form->GetPlayable() || form->IsPoison() || form->IsFood()) return std::nullopt;
    return Game::Describe(form);
}
bool BS_CALL accept(void*, std::uint32_t id) noexcept {
    try {
        auto item = potion(id);
        if (!item) return false;
        const auto filter = assignments.Copy();
        return filter.IsSet() ? filter.Matches(*item) : MakeAssignment(*item).has_value();
    } catch (...) { return false; }
}
void BS_CALL stored(void*, std::uint32_t id) noexcept {
    try {
        const auto state = assignments.Snapshot();
        if (state.filter.IsSet()) return;
        const auto item = potion(id);
        if (!item) return;
        const auto filter = MakeAssignment(*item);
        if (filter && assignments.ApplyCaptured({*filter, state.generation}) == AssignmentApplyResult::Applied)
            spdlog::info("Confirmed potion storage, assigned by {:08X}", id);
    } catch (...) { spdlog::error("Assignment failed after pickup"); }
}
std::uint32_t BS_CALL choose(void*, const bs::PlayerStock* stock, std::uint32_t length) noexcept {
    try {
        const auto filter = assignments.Copy();
        if (!stock || !filter.IsSet()) return 0;
        Choice best{};
        for (std::uint32_t i = 0; i < length; ++i) {
            const auto& row = stock[i];
            if (row.category != bs::Potion || !row.count) continue;
            auto item = potion(row.base);
            if (!item) continue;
            item->count = row.count;
            best.consider(filter, std::move(*item), row.base);
        }
        return best.form;
    } catch (...) { return 0; }
}
void BS_CALL clear(void*) noexcept { assignments.Clear(); }
void install() {
    settings = LoadPouchSettings();
    spdlog::set_level(spdlog::level::from_str(settings.logLevel));
    if (!settings.enabled) { spdlog::info("Pouch disabled"); return; }
    const auto* api = bs::FindPlayerService();
    auto* data = RE::TESDataHandler::GetSingleton();
    const auto* bag = data ? data->LookupForm<RE::TESObjectARMO>(0x803, "BodyPouches.esp") : nullptr;
    if (!api || !bag || settings.holderModel.size() >= sizeof(bs::PlayerSlot::holder)) {
        spdlog::error("Missing player service, bag or invalid model path");
        return;
    }
    bs::PlayerSlot s{};
    s.structSize = sizeof(s);
    s.requiredArmor = bag->GetFormID();
    s.priority = 10;
    s.flags = settings.entryHaptics ? 0 : 1;
    std::strcpy(s.label, "Сумка зелий");
    std::strcpy(s.holder, settings.holderModel.c_str());
    auto& d = s.definition;
    d.structSize = sizeof(d);
    d.flags = bs::kEnabled;
    std::strcpy(d.provider, "bodypouches2");
    std::strcpy(d.key, "potion-bag");
    std::strcpy(d.kind, "pouch");
    std::strcpy(d.referenceRig, "skyrimvr-humanoid-v1");
    std::strcpy(d.anchor, settings.anchor.c_str());
    std::copy_n(settings.position.begin(), 3, d.position);
    std::copy_n(settings.rotation.begin(), 9, d.rotation);
    std::copy_n(settings.regionCenter.begin(), 3, d.regionCenter);
    d.radius = settings.radius;
    d.handMask = bs::Both;
    d.contentMask = bs::Potion;
    s.Accept = accept;
    s.Choose = choose;
    s.DidStore = stored;
    s.Clear = clear;
    const auto status = api->RegisterSlot(&s);
    registered = status == bs::Status::Ok;
    spdlog::info("Body Pouches 2 bag {:08X}, player slot registration status {}", s.requiredArmor, static_cast<unsigned>(status));
}
void message(SKSE::MessagingInterface::Message* m) noexcept {
    if (!m) return;
    try {
        if (m->type == SKSE::MessagingInterface::kDataLoaded) install();
        if (m->type == SKSE::MessagingInterface::kNewGame) assignments.Clear();
    } catch (...) { spdlog::error("Pouch unavailable at DataLoaded"); }
}
void save(SKSE::SerializationInterface* api) noexcept {
    try { if (!assignments.Save(api)) spdlog::warn("BP2A write failed"); }
    catch (...) { spdlog::error("Assignment save exception"); }
}
void load(SKSE::SerializationInterface* api) noexcept {
    try { spdlog::info("Assignment load result {}", static_cast<unsigned>(assignments.Load(api, settings.importLegacySlot))); }
    catch (...) { assignments.Clear(); }
}
void revert(SKSE::SerializationInterface*) noexcept { assignments.Clear(); }
} // namespace
} // namespace BodyPouches::Prototype

// Read-only logical state for consumers and the optional test extension.
// No inventory reads, no side effects. Bits 0 = registered, 1 = assigned.
extern "C" __declspec(dllexport) std::uint32_t BS_CALL BodyPouches2_GetFlags() noexcept {
    using namespace BodyPouches::Prototype;
    try { return (registered ? 1u : 0u) | (assignments.Copy().IsSet() ? 2u : 0u); }
    catch (...) { return 0; }
}
extern "C" __declspec(dllexport) bool SKSEAPI SKSEPlugin_Query(const SKSE::QueryInterface* skse, SKSE::PluginInfo* info) {
    if (!info) return false;
    info->infoVersion = SKSE::PluginInfo::kVersion;
    info->name = "BodyPouches";
    info->version = 200;
    // SKSEVR packs MAKE_EXE_VR_VERSION with sub=1, even on 1.4.15.0.
    return skse && !skse->IsEditor() && skse->RuntimeVersion() == REL::Version{1, 4, 15, 1};
}
extern "C" __declspec(dllexport) bool SKSEAPI SKSEPlugin_Load(const SKSE::LoadInterface* skse) {
    using namespace BodyPouches::Prototype;
    if (!skse) return false;
    SKSE::Init(skse);
    if (auto path = SKSE::log::log_directory()) {
        *path /= "BodyPouches.log";
        auto sink = std::make_shared<spdlog::sinks::basic_file_sink_mt>(path->string(), true);
        auto logger = std::make_shared<spdlog::logger>("BodyPouches2", std::move(sink));
        logger->flush_on(spdlog::level::info);
        spdlog::set_default_logger(std::move(logger));
    }
    auto* serialization = SKSE::GetSerializationInterface();
    const auto* messages = SKSE::GetMessagingInterface();
    if (!serialization || !messages) return false;
    serialization->SetUniqueID(0x42504348);
    serialization->SetSaveCallback(save);
    serialization->SetLoadCallback(load);
    serialization->SetRevertCallback(revert);
    return messages->RegisterListener("SKSE", message);
}
