// SPDX-License-Identifier: MIT
#include "core/AssignmentCodec.h"
#include "selection.h"
#include "settings.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>

using namespace BodyPouches::Core;
using namespace BodyPouches::Prototype;
namespace {
int checks{};
#define CHECK(expr) do { ++checks; if (!(expr)) throw std::runtime_error("line " + std::to_string(__LINE__) + " " #expr); } while(false)
const FormKey health{"Skyrim.esm", 0x3EB15};
const FormKey magic{"Skyrim.esm", 0x3EB17};
const Item healing{{"Skyrim.esm",0x3EADD},{health},false,1,25};
const Item strong{{"Skyrim.esm",0x3EADE},{health},false,1,50};
const Item magicka{{"Skyrim.esm",0x3EAE0},{magic},false,1,25};

void geometry() {
    const PouchSettings settings;
    CHECK(settings.anchor=="NPC Pelvis [Pelv]");
    CHECK(settings.importLegacySlot==13 && settings.enabled && settings.entryHaptics);
    CHECK(settings.radius==9 && settings.holderModel=="Plants\\CoinBagLarge.nif");
    CHECK(settings.position[2]==-20 && settings.regionCenter[2]==16);
    const float target[3]{18,0,-4};
    for (int i=0;i<3;++i) {
        float center=settings.position[i];
        for (int j=0;j<3;++j) center+=settings.rotation[3*i+j]*settings.regionCenter[j];
        CHECK(center==target[i]);
    }
}
void selection() {
    const auto filter=Filter::FromItem(healing);
    Choice choice;
    auto bad=healing;
    bad.count=0;
    choice.consider(filter,bad,1);
    bad.count=-1;
    choice.consider(filter,bad,2);
    bad.count=1;
    bad.harmful=true;
    choice.consider(filter,bad,3);
    bad=healing;
    bad.strength=std::numeric_limits<float>::infinity();
    choice.consider(filter,bad,4);
    choice.consider(filter,magicka,5);
    choice.consider(filter,healing,0);
    CHECK(!choice.form);
    choice.consider(filter,strong,6);
    CHECK(choice.form==6);
    choice.consider(filter,healing,7);
    CHECK(choice.form==7);
    auto both=healing;
    both.effects.push_back(magic);
    both.strength=5;
    choice.consider(filter,both,8);
    CHECK(choice.form==7);
    CHECK(Filter::FromItem(both).Matches(magicka));
    CHECK(!filter.Matches(magicka));
    auto unknown=healing;
    unknown.effects.clear();
    CHECK(Filter::FromItem(unknown).Matches(healing));
    CHECK(!Filter::FromItem(unknown).Matches(strong));
    // Stable ties use the source plugin and local ID, independent of inventory order.
    auto tie=healing;
    tie.key={"Example.esp",4};
    for (bool reverse : {false,true}) {
        Choice winner;
        if (!reverse) winner.consider(filter,healing,1);
        winner.consider(filter,tie,2);
        if (reverse) winner.consider(filter,healing,1);
        CHECK(winner.form==2);
    }
}
void serialization() {
    auto filter=Filter::FromItem(healing);
    auto bytes=EncodeAssignments({{1,filter}});
    CHECK(bytes);
    auto saved=DecodeAssignments(*bytes);
    CHECK(saved && saved->size()==1 && saved->at(0).filter.Matches(strong));
    CHECK(!saved->at(0).filter.Matches(magicka));
    CHECK(ResolveAssignments(*saved,[](const FormKey&,bool) {return std::optional<FormKey>{};}).empty());
    auto trailing=*bytes;
    trailing.push_back(0);
    CHECK(!DecodeAssignments(trailing));
    while (!bytes->empty()) {
        bytes->pop_back();
        CHECK(!DecodeAssignments(*bytes));
    }
    CHECK(!EncodeAssignments({{1,filter},{1,filter}}));
    CHECK(!EncodeAssignments({{0,filter}}));
    filter.effects.push_back(magic);
    auto partial=ResolveAssignments({{13,filter}},[](const FormKey& key,bool effect) {
        return effect && key==health ? std::optional{key} : std::nullopt;
    });
    CHECK(partial.empty());
    auto legacy=EncodeAssignments({{13,filter}});
    CHECK(legacy && DecodeAssignments(*legacy)->at(0).slot==13);
    auto cleared=EncodeAssignments({});
    CHECK(cleared && DecodeAssignments(*cleared)->empty());
}
}
int main() {
    try {
        geometry(); selection(); serialization();
        std::printf("PASS %d bag geometry, selection and save checks\n",checks);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}
