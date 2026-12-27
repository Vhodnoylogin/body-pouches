#pragma once

#include "core/PouchSet.h"
#include "core/AssignmentCodec.h"

namespace BodyPouches::Core
{
	class AssignmentRecords
	{
	public:
		virtual ~AssignmentRecords() = default;
		virtual bool Next(std::uint32_t& a_type, std::uint32_t& a_version, std::uint32_t& a_length) = 0;
		virtual std::uint32_t Read(std::span<std::uint8_t> a_bytes) = 0;
	};
	[[nodiscard]] std::optional<Assignments> ReadAssignmentRecords(AssignmentRecords& a_reader);
	[[nodiscard]] Assignments CaptureAssignments(const PouchSet& a_pouches);
	// Restoring a save replaces ALL assignments, including when the save has none.
	// Current configured slots/modes win; inventory and in-flight hands are not saved.
	void RestoreAssignments(PouchSet& a_pouches, const Assignments& a_saved);
}
