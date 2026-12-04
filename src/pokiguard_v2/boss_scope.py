"""Where the room's boss sits on the conquest map (user 04/12/2026).

The lobby already knows the boss and its island. Bosses from Đảo Cổ Đại on carry
Diệt Thế Ấn; earlier islands use the default Chưởng. Read-only: ManagerRoom.roomData
names the boss, the conquest data gives its group; scope is None whenever a step is unproven.
"""
from .boss_knowledge import ISLAND_TIER
from .boss_lobby_runtime import read_chinh_phuc_room
from .chinh_phuc_map import read_chinh_phuc_island_metadata, read_chinh_phuc_target_metadata

ANCIENT_ISLAND_MARK = "Cổ Đại"
SCOPES = ("ANCIENT_OR_LATER", "BEFORE_ANCIENT")


def read_current_boss_scope(resolver):
    room, _candidates = read_chinh_phuc_room(resolver, allow_guest_room=True)
    pet_id = getattr(room, "enemy_pet_id", None)
    if type(pet_id) is not int or pet_id <= 0:
        return dict(scope=None, reason="ROOM_ENEMY_PET_UNKNOWN")
    target = read_chinh_phuc_target_metadata(resolver, pet_id)
    if target is None:
        return dict(pet_id=pet_id, scope=None, reason="TARGET_METADATA_UNAVAILABLE")
    island = target.island_name or target.group_name
    declared = ISLAND_TIER.get(island, (None,))[0]
    ancient = None
    for index in range(64):
        group = read_chinh_phuc_island_metadata(resolver, index)
        if group is None:
            break
        if ANCIENT_ISLAND_MARK in f"{group.island_name or ''} {group.group_name or ''}":
            ancient = group.group_index
            break
    if declared == "SELF_PUMP_AND_SKILL":
        scope = "ANCIENT_OR_LATER"
    elif declared == "BEFORE_ANCIENT_ISLAND":
        scope = "BEFORE_ANCIENT"
    elif ancient is not None:
        scope = "ANCIENT_OR_LATER" if target.group_index >= ancient else "BEFORE_ANCIENT"
    else:
        scope = None
    return dict(pet_id=pet_id, boss_name=target.pet_name, island=island, group_index=target.group_index,
                ancient_group_index=ancient, scope=scope, reason="OK" if scope else "ANCIENT_ISLAND_NOT_FOUND")
