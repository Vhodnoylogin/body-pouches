#pragma once

#include "core/Filter.h"
#include <optional>
#include <functional>
#include <span>

namespace BodyPouches::Core
{
	struct Assignment
	{
		int slot{};
		Filter filter;
	};
	using Assignments = std::vector<Assignment>;
	inline constexpr std::size_t kAssignmentBytes = 256 * 1024;
	inline constexpr std::uint32_t kAssignmentRecord = 0x4153474E;
	inline constexpr std::uint32_t kAssignmentVersion = 1;

	[[nodiscard]] std::optional<std::vector<std::uint8_t>> EncodeAssignments(const Assignments& a_saved);
	[[nodiscard]] std::optional<Assignments> DecodeAssignments(std::span<const std::uint8_t> a_bytes);
	// Missing any form rejects the complete filter, never broadens a multi-effect one.
	[[nodiscard]] Assignments ResolveAssignments(const Assignments& a_saved,
		const std::function<std::optional<FormKey>(const FormKey&, bool)>& a_resolve);
}
