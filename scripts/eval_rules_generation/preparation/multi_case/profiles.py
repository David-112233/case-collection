"""Finite, explicitly named acquisition properties; no natural-language parsing."""
from ..capture_profiles import PROFILES, recipe as original_recipe

ALIASES = {
    "source_condition_visual": "visual",
    "layout.untransformed_border_box.width_px": "style_geometry",
    "layout.untransformed_border_box.height_px": "style_geometry",
    "complete_semantic_member_count": "relations",
    "observed_semantic_text_sequence": "text",
    "computed_font_size_px": "style_geometry",
    "computed_color": "paint",
    "computed_background_color": "paint",
    "font_size_px": "style_geometry",
    "visible_text": "text",
    "raw_owned_text": "text",
    "complete_scoped_semantic_cell_count": "relations",
    "complete_scoped_semantic_disk_count": "relations",
    "complete_scoped_semantic_peg_count": "relations",
    "computed_padding_top_px": "style_geometry",
    "computed_padding_right_px": "style_geometry",
    "computed_padding_bottom_px": "style_geometry",
    "computed_padding_left_px": "style_geometry",
    "card_width_vs_viewport_width": "relations",
    "card_height_vs_viewport_width": "relations",
}


def recipe(name):
    if name in ALIASES:
        return {"profile": ALIASES[name], "property": name, **PROFILES[ALIASES[name]],
                "extra_facts": ["offset_width_height", "pseudo_content", "actual_action_hit_test", "actual_elapsed_time"],
                "condition_preservation": "the complete original Evidence is retained; no sentence splitting"}
    return original_recipe(name)
