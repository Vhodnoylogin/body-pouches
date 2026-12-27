"""Build the wearable bag and tanning rack recipe from original records and base-game form references.

The record writer and bag identity are derived from the MIT Body Pouches
prototype by Vhodnoylogin. No plugin, mesh or texture is copied from a game.
"""
from struct import pack

SELF = 0x01000000
BAG = SELF | 0x803
BAG_MODEL = r"Plants\CoinBagLarge.nif"


def sub(tag, data):
    return pack("<4sH", tag.encode("ascii"), len(data)) + data


def string(tag, value):
    return sub(tag, value.encode("ascii") + b"\x00")


def form(tag, value):
    return sub(tag, pack("<I", value))


def record(tag, form_id, *parts):
    data = b"".join(parts)
    return pack("<4sIIIHHHH", tag.encode("ascii"), len(data), 0, form_id, 0, 0, 44, 0) + data


def plugin(description, next_id, groups):
    count = sum(1 + len(items) for items in groups.values())
    result = record("TES4", 0, sub("HEDR", pack("<fII", 1.70, count, next_id)),
                    string("CNAM", "Vhodnoylogin"), string("SNAM", description),
                    string("MAST", "Skyrim.esm"), sub("DATA", bytes(8)))
    for name, items in groups.items():
        data = b"".join(items)
        result += pack("<4sI4siHHI", b"GRUP", 24+len(data), name.encode("ascii"), 0, 0, 0, 0) + data
    return result


def body_pouches(*, name="Potion Bag (Body Pouches 2)", model=BAG_MODEL, biped_slot=60):
    armor = record("ARMO", BAG,
                   string("EDID", "BodyPouches2PotionBag"), sub("OBND", bytes(12)),
                   string("FULL", name),
                   string("MOD2", model), string("MOD4", model),
                   sub("BOD2", pack("<II", 1 << (biped_slot - 30), 2)), form("RNAM", 0x19),
                   string("DESC", "Wear the bag and release a held potion near it to assign a potion effect."),
                   sub("DATA", pack("<If", 20, 0.5)), form("DNAM", 0))
    recipe = record("COBJ", SELF | 0x804, string("EDID", "BodyPouches2CraftPotionBag"),
                    form("COCT", 2), sub("CNTO", pack("<II", 0xDB5D2, 1)), sub("CNTO", pack("<II", 0x800E4, 1)),
                    form("CNAM", BAG), form("BNAM", 0x7866A), sub("NAM1", pack("<H", 1)))
    return plugin("Body Pouches 2 for VRIF Player Slots", 0x805, {"ARMO": [armor], "COBJ": [recipe]})
