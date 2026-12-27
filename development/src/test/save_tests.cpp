// SPDX-License-Identifier: MIT
#include "assignment_store.h"
#include "core/AssignmentCodec.h"
#include "game/Forms.h"
#include <SKSE/SKSE.h>
#include <cstdio>
#include <stdexcept>

using namespace BodyPouches::Core;
using namespace BodyPouches::Prototype;
namespace {
using Result = AssignmentLoadResult;
using Apply = AssignmentApplyResult;
constexpr std::uint32_t BP2A=0x42503241, ASGN=0x4153474E;
int checks{};
#define CHECK(expr) do { ++checks; if (!(expr)) throw std::runtime_error("line " + std::to_string(__LINE__) + " " #expr); } while(false)

void run() {
    RE::TESDataHandler data;
    RE::TESDataHandler::instance=&data;
    RE::TESFile skyrim{"Skyrim.esm"};
    RE::EffectSetting effect;
    effect.id=0x3EB15;
    effect.file=&skyrim;
    data.forms[{effect.id,skyrim.name}]=&effect;
    Item bottle{{skyrim.name,0x3EADD},{{skyrim.name,effect.id}},false,1,25};
    AssignmentStore store;
    const auto filter=MakeAssignment(bottle);
    CHECK(filter);
    auto poisoned=bottle;
    poisoned.harmful=true;
    CHECK(!MakeAssignment(poisoned));
    auto snapshot=store.Snapshot();
    snapshot.filter=*filter;
    CHECK(store.ApplyCaptured(snapshot)==Apply::Applied);
    CHECK(store.ApplyCaptured(snapshot)==Apply::AlreadySet);

    SKSE::SerializationInterface saved;
    CHECK(store.Save(&saved) && saved.records.size()==1);
    auto full=saved.records.front();
    CHECK(full.type==BP2A && full.version==1);
    store.Clear();
    CHECK(store.ApplyCaptured(snapshot)==Apply::StaleGeneration);
    CHECK(!store.Copy().IsSet());
    SKSE::SerializationInterface cleared;
    CHECK(store.Save(&cleared));
    auto empty=cleared.records.front();
    CHECK(empty.type==BP2A && DecodeAssignments(empty.bytes)->empty());
    CHECK(store.Load(&saved)==Result::Loaded && store.Copy().Matches(bottle));
    CHECK(!store.Save(nullptr));
    saved.allowWrite=false;
    CHECK(!store.Save(&saved));

    SKSE::Record legacy{ASGN,1,EncodeAssignments({{13,*filter}}).value()};
    auto load=[&](std::vector<SKSE::Record> records,int slot=13) {
        SKSE::SerializationInterface skse;
        skse.records=std::move(records);
        return store.Load(&skse,slot);
    };
    CHECK(load({legacy})==Result::Imported && store.Copy().Matches(bottle));
    CHECK(load({legacy},0)==Result::Empty && !store.Copy().IsSet());
    CHECK(load({legacy},12)==Result::Empty);
    CHECK(load({legacy,empty})==Result::Empty);
    CHECK(load({empty,legacy})==Result::Empty);
    CHECK(load({legacy,full},0)==Result::Loaded);
    CHECK(load({legacy,full,full})==Result::Invalid && !store.Copy().IsSet());
    CHECK(load({legacy,legacy})==Result::Invalid);
    CHECK(load({full,legacy,legacy})==Result::Loaded);
    CHECK(load({{BP2A,2,full.bytes},legacy})==Result::Invalid);
    CHECK(load({{BP2A,1,legacy.bytes}})==Result::Invalid);
    CHECK(load({{BP2A,1,{1,2}},legacy})==Result::Invalid && !store.Copy().IsSet());
    CHECK(load({{0x11112222,1,{}},full})==Result::Loaded);
    CHECK(load({})==Result::Empty && !store.Copy().IsSet());
    SKSE::SerializationInterface shortRead;
    shortRead.records={full};
    shortRead.shortRead=true;
    CHECK(store.Load(&shortRead)==Result::Invalid);

    // A crafted exact potion can survive a load under a new dynamic form ID.
    RE::AlchemyItem crafted;
    crafted.id=0xFF000009;
    RE::TESForm::runtime[crafted.id]=&crafted;
    Filter exact;
    exact.exact={"",0xFF000001};
    SKSE::SerializationInterface dynamic;
    dynamic.records={{BP2A,1,EncodeAssignments({{1,exact}}).value()}};
    CHECK(store.Load(&dynamic)==Result::Invalid);
    dynamic.mapping.emplace(exact.exact.localId,crafted.id);
    dynamic.cursor=0;
    CHECK(store.Load(&dynamic)==Result::Loaded && store.Copy().exact.localId==crafted.id);
    crafted.poison=true;
    dynamic.cursor=0;
    CHECK(store.Load(&dynamic)==Result::Invalid && !store.Copy().IsSet());
    // Missing effects must never partially restore a broader assignment.
    auto mixed=*filter;
    mixed.effects.push_back({"Another.esp",0x800});
    CHECK(load({{BP2A,1,EncodeAssignments({{1,mixed}}).value()}})==Result::Invalid);
    CHECK(!store.Copy().IsSet());
    RE::TESForm::runtime.clear();
    RE::TESDataHandler::instance=nullptr;
}
}
int main() {
    try {
        run();
        std::printf("PASS %d checks for BP2A, ASGN conversion and stale assignments\n",checks);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}
