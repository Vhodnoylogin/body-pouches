#include "core/Assignments.h"

namespace BodyPouches::Core
{
	Assignments CaptureAssignments(const PouchSet& a_pouches)
	{
		Assignments result;
		for (const auto& state : a_pouches.Snapshot()) {
			if (const auto* pouch = a_pouches.Find(state.slot); pouch && pouch->IsAssigned()) {
				result.push_back({ state.slot, pouch->PouchFilter() });
			}
		}
		return result;
	}

	void RestoreAssignments(PouchSet& a_pouches, const Assignments& a_saved)
	{
		for (const auto& state : a_pouches.Snapshot()) { a_pouches.Find(state.slot)->Forget(); }
		a_pouches.NoteSettled(true);
		a_pouches.NoteSettled(false);
		for (const auto& saved : a_saved) {
			if (auto* pouch = a_pouches.Find(saved.slot)) { pouch->Assign(saved.filter); }
		}
	}

	std::optional<Assignments> ReadAssignmentRecords(AssignmentRecords& a_reader)
	{
		std::uint32_t type{}, version{}, length{};
		bool seen = false;
		bool invalid = false;
		Assignments saved;
		while (a_reader.Next(type, version, length)) {
			if (type != kAssignmentRecord) { continue; }
			if (seen || version != kAssignmentVersion || length > kAssignmentBytes) {
				invalid = true;
				seen = true;
				continue;
			}
			seen = true;
			std::vector<std::uint8_t> bytes(length);
			if (a_reader.Read(bytes) != length) { invalid = true; continue; }
			auto decoded = DecodeAssignments(bytes);
			if (!decoded) { invalid = true; continue; }
			saved = std::move(*decoded);
		}
		return invalid ? std::nullopt : std::optional<Assignments>(std::move(saved));
	}
}
