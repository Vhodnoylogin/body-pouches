"""Inspect the generated TES4 record group structure without loading Skyrim."""
import struct


def read_record(blob, pos):
    name, size, flags, form, _, _, version, _ = struct.unpack_from("<4sIIIHHHH", blob, pos)
    if version != 44 or flags or len(blob) < pos+24+size:
        raise ValueError("invalid record")
    pos += 24
    fields, end = {}, pos+size
    while pos < end:
        key, n = struct.unpack_from("<4sH", blob, pos)
        pos += 6
        if pos+n > end:
            raise ValueError("invalid subrecord")
        fields.setdefault(key, []).append(blob[pos:pos+n])
        pos += n
    return end, name, form, fields


def parse(blob):
    pos, kind, ident, header = read_record(blob, 0)
    if (kind,ident,header[b"MAST"]) != (b"TES4",0,[b"Skyrim.esm\x00"]):
        raise ValueError("unexpected master")
    version, count, next_id = struct.unpack("<fII",header[b"HEDR"][0])
    groups = 0
    result = {}
    while pos < len(blob):
        name,size,tag,level,_,_,_ = struct.unpack_from("<4sI4siHHI",blob,pos)
        if name!=b"GRUP" or level or size<=24 or pos+size>len(blob):
            raise ValueError("invalid group")
        groups += 1
        end=pos+size
        pos+=24
        while pos<end:
            pos,k,form,fields=read_record(blob,pos)
            if pos>end or k!=tag or form>>24!=1 or form in result:
                raise ValueError("invalid ownership")
            result[form]=(k,fields)
    if count!=groups+len(result) or next_id!=(max(result)&0xFFFFFF)+1 or abs(version-1.7)>.0001:
        raise ValueError("invalid HEDR")
    return result


def u32(value):
    return struct.unpack("<I", value)[0]
