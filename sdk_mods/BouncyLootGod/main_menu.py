from typing import Any

import unrealsdk
from BouncyLootGod.state import get_globals
from unrealsdk.hooks import Block, Type, prevent_hooking_direct_calls

from mods_base import hook, get_pc
from unrealsdk.unreal import BoundFunction, UObject, WrappedStruct


PLAY_AP_EVENT_ID: int = 1418
PLAY_AP_MENU_NAME: str = "PLAY ARCHIPELAGO"

# This hook is called any time any item is added to the scrolling list menus
# We only turn it on for a limited time while generating the main/pause menus, and use it to inject
# our mods menu instead.
@hook("WillowGame.WillowScrollingList:AddListItem")  # not auto enabled
def add_list_item(
        obj: UObject,
        args: WrappedStruct,
        _3: Any,
        _4: BoundFunction,
) -> type[Block] | None:
    if not get_globals().settings.get("character_selected", None):
        return True
    if args.Caption == "$WillowMenu.WillowScrollingListDataProviderFrontEnd.Play_NewGame" :
            # Add the mod entry right before the New Game option in the menu
        with prevent_hooking_direct_calls():
            obj.AddListItem(PLAY_AP_EVENT_ID, PLAY_AP_MENU_NAME, False, False)
    return None


# These hooks are called to generate the relevant menu entries, we use them to enable and disable
# the per-item hook
@hook("WillowGame.WillowScrollingListDataProviderFrontEnd:Populate", immediately_enable=True)
def frontend_populate_pre(*_: Any) -> None:
    add_list_item.enable()


@hook(
    "WillowGame.WillowScrollingListDataProviderFrontEnd:Populate",
    Type.POST_UNCONDITIONAL,
    immediately_enable=True,
)
def frontend_populate_post(*_: Any) -> None:
    add_list_item.disable()


templates = {
    "FR4G-TP": "GD_DefaultProfiles.Prototype.Profile_Prototype",
    "Lawbringer": "GD_DefaultProfiles.Lawbringer.Profile_Lawbringer",
    "Gladiator": "GD_DefaultProfiles.Gladiator.Profile_Gladiator",
    "Enforcer": "GD_DefaultProfiles.Enforcer.Profile_Enforcer",
    "Baroness": "GD_CrocusPackageDef.Profiles.Profile_Baroness",
    "Doppelganger": "GD_QuincePackageDef.Profiles.Profile_Doppelganger",
}
char_selection_movies = {
    "FR4G-TP": "/package/UI_CharacterPortraits/Fragtrap",
    "Lawbringer": "/package/UI_CharacterPortraits/Nisha",
    "Gladiator": "/package/UI_CharacterPortraits/Athena",
    "Enforcer": "/package/UI_CharacterPortraits/Wilhelm",
    "Baroness": "/package/CRO_UI_CharacterPortraits/Aurelia",
    "Doppelganger": "/package/UI_QU_CharacterPortraits/Jack",
}
def setup_ap_save(template_name) -> None:
    template_save_game = unrealsdk.find_object('PlayerSaveGame', template_name)
    new_save_game = unrealsdk.construct_object('PlayerSaveGame', template_save_game, template_obj=template_save_game)

    get_pc().GetWillowGlobals().GetWillowSaveGameManager().SetCachedPlayerSaveGame(0, new_save_game)
    get_pc().LoadCachedSaveGame()


# Called whenever any entry in the menus is clicked. Since we use a custom event, we need a custom
# implementation to actually open it.
@hook("WillowGame.WillowScrollingListDataProviderFrontEnd:HandleClick", immediately_enable=True)
def frontend_handle_click(
        _1: UObject,
        args: WrappedStruct,
        _3: Any,
        _4: BoundFunction,
) -> tuple[type[Block], bool] | None:
    if args.EventID == PLAY_AP_EVENT_ID:
        movie = args.TheList.MyOwnerMovie
        if not movie.IsOverlayMenuOpen():
            char_option = get_globals().settings.get("character_selected", None)
            if char_option != "NOT_FOUND":
                setup_ap_save(templates[char_option])
                return _1.HandleClick(int(_1.EVENT_ID_CONTINUE), args.TheList)
            return Block, True

    return None


@hook("WillowGame.CharacterSelectionGFxObject:AddSelectableCharacter", immediately_enable=True)
def add_select_character(
        _1: UObject,
        args: WrappedStruct,
        _3: Any,
        _4: BoundFunction):
    print(args.IconMoviePath)
    char_selection = get_globals().settings.get("character_selected", None)
    if not char_selection:
        return True
    char_icon_movie = char_selection_movies.get(char_selection, None)
    if args.IconMoviePath != char_icon_movie:
        return Block
    return None
main_menu_hooks = [
    frontend_populate_pre,
    frontend_handle_click,
    frontend_populate_post
]
