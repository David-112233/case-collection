"""Explicit finite acquisition recipes, independent of predicates and scoring.

No semantic check/sentence parser. Unknown properties are rejected, not assigned
to a conveniently measurable subset. Raw styles are hints, never painted proof.
"""
from __future__ import annotations

PROFILES = {
    "identity": {
        "facts": ["resolution_certificate", "candidate_universe", "semantic_scope", "observed_members", "absence_or_ambiguity_log"],
        "images": ["viewport_context", "all_member_contexts"],
        "limits": "not-found is not certified absence; full scope and resolver provenance required"},
    "control": {
        "facts": ["tag_attributes", "control_state", "semantic_scope", "driver_action_log", "options_inventory_if_dropdown"],
        "images": ["control_context", "expanded_popup_if_dropdown"],
        "limits": "native select adapter verified separately; custom controls need an executable adapter; no assumed backend behavior"},
    "text": {
        "facts": ["visible_text_or_projection", "raw_text", "attributes", "visibility", "member_ownership"],
        "images": ["all_member_contexts", "owner_context"],
        "limits": "preserve case/punctuation; semantic text projection cannot delete wrong text by expected-string matching"},
    "options": {
        "facts": ["complete_actual_options_inventory", "actual_dom_sequence", "selected_disabled_hidden_flags", "popup_action_log", "popup_coverage_log"],
        "images": ["expanded_popup_viewport", "popup_each_actual_option_state_if_needed"],
        "limits": "retain extra/duplicate options; DOM inventory alone does not certify presented sequence, visibility or contrast"},
    "initial_selection": {
        "facts": ["initial_control_state_before_any_action", "selected_text", "control_rect", "initial_action_counter"],
        "images": ["initial_viewport", "control_context"],
        "limits": "capture before selecting/resetting; non-All initial state is not silently set to All for initial-width evidence"},
    "style_geometry": {
        "facts": ["member_rects_document_and_viewport", "computed_style", "root_font_px", "selected_control_state", "visibility", "semantic_member_scope"],
        "images": ["all_member_contexts"],
        "limits": "measure actual root font/container; computed styles are insufficient for layered paint or alternate visual implementations"},
    "relations": {
        "facts": ["all_target_and_role_rects", "semantic_scope", "observed_dom_order", "observed_geometry", "parent_member_ownership", "computed_padding_border_gaps"],
        "images": ["relationship_context", "all_member_contexts"],
        "limits": "keep full peer groups and actual geometric order; preserve source roles; never demand Grid/Flex or GT hierarchy"},
    "paint": {
        "facts": ["computed_style_as_hint", "pseudo_style_as_hint", "opacity_ancestry", "paint_layers", "visibility", "target_and_owner_rects"],
        "images": ["all_member_contexts", "owner_context", "viewport_context"],
        "limits": "no pixel/CSS-value shortcut to reliable painted facts; overlays, pseudo elements, outlines and shadows may express the same requirement"},
    "visual": {
        "facts": ["target_and_owner_rects", "actual_member_text", "computed_style_as_hint", "pseudo_style_as_hint", "semantic_scope", "member_ownership", "visibility"],
        "images": ["all_member_contexts", "relationship_context", "viewport_context"],
        "limits": "Judge only the frozen source condition; context and every applicable member/state must be present"},
    "closed_selection": {
        "facts": ["initial_selection", "closed_selected_text", "actual_selected_option_identity", "all_search_control_rects", "computed_style", "action_and_restore_log"],
        "images": ["closed_control_context_each_source_choice", "search_context_each_source_choice"],
        "limits": "capture actual initial first; select all source choices via real actions and close popup; do not invent widths or choose only a short/long favorable pair"},
    "hover": {
        "facts": ["same_member_before_enter_leave", "rects", "computed_border_outline_shadow", "pseudo_style", "pointer_focus_scroll", "actual_actions_and_settling_times"],
        "images": ["same_member_context_before_enter_leave", "viewport_context_each_phase"],
        "limits": "all resolved actual members; before/entered/left share the same cycle/member; missing phase is acquisition gap, not model FAIL"}
}

# Exact property declarations from the current supported vocabulary; no keyword
# or punctuation splitting. A new property needs its own reviewed recipe.
PROPERTY_GROUPS = {
    "identity": ["certified_semantic_presence"],
    "control": ["dropdown_role_open_action_and_scoped_options", "text_entry_role", "button_role", "All_entry_role", "link_role"],
    "text": ["visible_text_segment_excluding_separate_icon", "visible_placeholder", "visible_link_texts", "visible_title_by_applicable_semantic_card_identity", "visible_text"],
    "options": ["complete_option_text_multiset", "actual_presented_option_sequence"],
    "initial_selection": ["initial_selected_text", "closed_control.rect.width_px"],
    "style_geometry": ["rect.height_px", "rect.width_px", "computed_font_family_stack", "computed_font_size_px"],
    "relations": ["rects.center_y", "member_center_y_vs_container", "actual_horizontal_positions", "input_width_vs_search_content_remaining", "complete_scoped_semantic_link_count", "actual_left_to_right_semantic_sequence", "business_part_center_y", "business_part_center_y_vs_container", "message_width_vs_Hero_width", "complete_scoped_semantic_card_count", "rendered_row_column_shape", "measured_column_widths", "horizontal_and_vertical_neighbor_gaps_px", "actual_row_major_semantic_sequence", "image_width_vs_own_card_content_width", "same_card_title_vs_image", "same_card_image_vs_link"],
    "paint": ["paint.background_color", "paint.text_color", "paint.overall_corner_radius_px", "paint.orange_tinted_translucent_shell", "own_border_widths_px", "paint.translucent_black_background", "paint.continuous_outer_edge", "paint.outer_edge_thickness_px", "paint.continuous_1px_outer_edge", "paint.outer_edge_color", "paint.placeholder_background_color"],
    "visual": ["text_background_contrast", "perceived_region_membership", "perceived_even_distribution", "perceptible_location_icon", "two_visual_lines", "perceptible_magnifier_icon", "perceived_search_membership", "perceptible_cart_icon", "perceptible_three_line_menu_icon", "perceived_moderate_inter_link_gaps", "link_group_between_business_parts", "perceptible_Hero_placeholder_image", "image_presented_as_Hero_background", "content_group_centered", "bold_link_text", "message_overlays_Hero_bottom_region", "moderate_bottom_inset", "moderate_four_side_inner_padding", "moderate_inner_padding", "perceptible_placeholder_image", "per_card_perceived_membership"],
    "closed_selection": ["closed_control_widths_by_source_option", "closed_selected_text_complete_visibility"],
    "hover": ["hover_triggers_border_change", "hover_feedback_white", "hover_feedback_thin_surrounding_ring", "hover_leave_restores_before_border"]
}
PROPERTY_PROFILE = {p: group for group, properties in PROPERTY_GROUPS.items() for p in properties}
if len(PROPERTY_PROFILE) != sum(map(len, PROPERTY_GROUPS.values())):
    raise RuntimeError("duplicate capture property mapping")


def recipe(property_name: str) -> dict:
    if property_name not in PROPERTY_PROFILE:
        raise ValueError("EVAL-CAPTURE-PROFILE-GAP: " + property_name)
    key = PROPERTY_PROFILE[property_name]
    return {"profile": key, "property": property_name, **PROFILES[key]}
