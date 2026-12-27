#pragma once
#include "core/Filter.h"
#include <cmath>
#include <tuple>
#include <string_view>

namespace BodyPouches::Prototype {
struct Choice {
    Core::Item item;
    std::uint32_t form{};
    static auto rank(const Core::Item& row) {
        return std::tuple(row.effects.size(), row.strength, std::string_view(row.key.plugin), row.key.localId);
    }
    void consider(const Core::Filter& filter, Core::Item candidate, std::uint32_t id) {
        if (!id || candidate.count <= 0 || !std::isfinite(candidate.strength) ||
            !filter.Matches(candidate) || (form && rank(item) <= rank(candidate))) return;
        item = std::move(candidate);
        form = id;
    }
};
}
