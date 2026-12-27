#pragma once
// Only the SKSE record operations exercised by AssignmentStore. No game hooks.
#include <algorithm>
#include <cstdint>
#include <map>
#include <vector>

namespace SKSE {
struct Record {
    std::uint32_t type{}, version{};
    std::vector<std::uint8_t> bytes;
};

class SerializationInterface {
public:
    std::vector<Record> records;
    std::map<std::uint32_t, std::uint32_t> mapping;
    bool allowWrite{true}, shortRead{};
    std::size_t cursor{};

    bool GetNextRecordInfo(std::uint32_t& type, std::uint32_t& version, std::uint32_t& length) {
        if (cursor >= records.size()) return false;
        const auto& record = records[cursor++];
        type = record.type;
        version = record.version;
        length = static_cast<std::uint32_t>(record.bytes.size());
        return true;
    }
    std::uint32_t ReadRecordData(void* data, std::uint32_t length) {
        const auto& record = records.at(cursor - 1);
        if (length > record.bytes.size()) return 0;
        if (shortRead && length) --length;
        std::copy_n(record.bytes.data(),length,static_cast<std::uint8_t*>(data));
        return length;
    }
    bool WriteRecord(std::uint32_t type, std::uint32_t version, const void* data, std::uint32_t length) {
        if (!allowWrite) return false;
        auto* first = static_cast<const std::uint8_t*>(data);
        records.push_back({type,version,{first,first+length}});
        return true;
    }
    bool ResolveFormID(std::uint32_t previous, std::uint32_t& current) {
        const auto pos = mapping.find(previous);
        if (pos == mapping.end()) return false;
        current = pos->second;
        return true;
    }
};
}
