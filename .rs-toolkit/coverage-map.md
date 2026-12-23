# Coverage map: original tests -> specs

Original test suite at commit `d02388a`: 312 unique test functions in 13 files.
Each row gives the functionality that covers the test (`module:func-id`), or says that the behaviour is left out and why.

Reasons for "left out":

- **wording**: the test checks the exact text of a message. The specs give the error kind and a few facts only.
- **order**: the test checks which of two errors is reported first.
- **internal**: the test checks a helper that is not part of the interface.
- **edge**: an unusual case that a tool that uses the parser does not depend on.

## test_cli.py (77)

| Original tests | Covered by |
|---|---|
| check_valid_module_exits_zero, check_valid_module_prints_ok_line_with_file_as_given, check_valid_module_in_subdirectory_from_parent, check_probe_module_without_config_prints_ok, console_script_is_installed_and_exits_zero | plain_parser:check-command |
| check_missing_plain_file, check_wrong_extension, check_undefined_concept, check_rejects_inline_image_syntax, check_missing_linked_resource, check_link_to_a_directory_is_not_a_file | plain_parser:check-command, with the rule in its own module |
| check_binary_linked_resource, check_base64_blob_linked_resource, check_fails_on_linked_svg, check_passes_on_linked_png_and_jpeg_images, check_invalid_linked_resource_in_base_module, check_link_in_scenario_is_read | plain_parser:check-command |
| check_project_with_test_plain_files_prints_ok, check_tests_folder_option_can_be_repeated, check_config_tests_folder_is_the_only_directory_scanned, without_tests_folder_no_test_plain_files_are_read, check_test_plain_file_error_is_reported_with_its_file | plain_parser:set-template-dir-and-tests-folders |
| check_reads_template_dir_from_config_next_to_spec, check_reads_config_from_working_directory, check_accepts_template_dir_key_with_underscore, check_reads_tests_folder_from_config, check_explicit_template_dir_overrides_config, check_tests_folder_option_overrides_the_config, check_config_name_selects_config_file, check_ignores_other_config_keys, check_without_config_does_not_search_template_dir, parse_with_template_dir_from_config_prints_only_json | plain_parser:read-config-file |
| check_config_in_both_locations_is_usage_error, check_config_in_both_locations_is_usage_error_even_with_explicit_template_dir, parse_config_in_both_locations_is_usage_error, check_unreadable_config_is_usage_error | plain_parser:read-config-file |
| check_minimal_test_plain_file_satisfies_the_completeness_check, check_missing_test_plain_file_names_the_functionality_and_the_skill, check_without_conformance_tests_script_needs_no_test_plain_files, conformance_tests_script_without_tests_folder_is_usage_error, parse_missing_test_plain_file_is_a_parser_error | plain_parser:require-test-plain-files-for-conformance-tests (the skill name in the message is left out: wording) |
| version_prints_the_installed_version, without_subcommand_is_usage_error, check_without_file_argument_is_usage_error, parse_without_file_argument_is_usage_error | plain_parser:report-usage-and-version |
| check_interrupted_exits_130_without_traceback, parse_interrupted_exits_130_with_empty_stdout | plain_parser:report-usage-and-version (rule only, no scenario: a conformance test cannot interrupt the run in a stable way) |
| parse_valid_module_prints_success_json, parse_invalid_module_prints_error_json, parse_missing_or_non_plain_entry_is_parser_error, parse_diverging_base_is_parser_error, parse_prints_every_module_of_the_chain_deepest_ancestor_first, parse_accepts_binary_resource_that_check_rejects, parse_writes_utf8_json_whatever_the_stdout_encoding, parse_lists_a_target_linked_from_two_modules_once, parse_resources_include_the_links_of_the_scenarios | plain_parser:parse-command |
| parse_lists_the_test_plain_files_and_merges_their_scenarios, parse_resolves_link_from_template_dir, parse_resource_path_is_the_template_dir_relative_to_the_entry_dir_joined_with_the_target, parse_spec_resource_path_joined_onto_the_entry_dir_names_the_resolved_file, parse_skips_a_directory_with_the_name_of_the_linked_file | plain_parser:set-template-dir-and-tests-folders, templates_and_resources:record-linked-resources |
| check_code_variable_with_two_values, parse_reports_an_error_only_the_frid_walk_finds | spec_tree_queries:get-specifications-for-functionality gives the rule. That `check` and `parse` report it is left out: edge |
| check_empty_template_dir_is_ignored, check_nonexistent_template_dir_is_ignored | left out: edge |
| check_link_marks_every_folder_where_something_is_in_the_way, check_link_marks_only_the_folder_where_something_is_in_the_way, check_missing_linked_resource_lists_relative_template_dir_as_absolute | left out: wording |
| check_reports_ancestor_resource_before_frid_walk_error | left out: order |
| parse_dir_name_that_is_not_utf8_stays_out_of_a_valid_result, parse_error_naming_a_path_that_is_not_utf8_keeps_its_type, parse_module_name_that_is_not_utf8_is_quoted_without_trailing_comma, parse_result_that_is_not_json_is_reported_as_json_error, parse_to_a_closed_pipe_keeps_the_exit_code_and_prints_no_error, parse_writes_to_a_stdout_without_byte_buffer, parse_resource_path_falls_back_to_absolute_when_no_relative_path_exists, parse_resource_path_keeps_a_symlink_unresolved | left out: edge |

## test_plainfileparser.py (58)

| Original tests | Covered by |
|---|---|
| regular_plain_source, functionality_is_its_heading_id_and_its_body, invalid_plain_file_extension | module_structure:parse-module |
| invalid_top_level_element, block_in_a_list_section_is_still_rejected, unknown_section, duplicate_section, duplicate_specification_heading, invalid_specification_order | module_structure:read-list-sections |
| any_block_after_a_heading_is_body, flush_left_list_after_a_heading_is_body, functionality_body_may_start_with_a_list, func_id_syntax_is_checked, func_id_with_other_characters_is_rejected, duplicate_func_id_is_rejected, functionality_without_body_is_rejected, content_before_the_first_heading_is_rejected, bullets_without_a_heading_are_the_previous_syntax, heading_of_another_level_is_rejected, heading_outside_functional_specs_is_rejected | module_structure:read-functionality-body |
| no_functional_specs_section, empty_functional_specs_section, missing_non_functional_requirements, without_non_functional_requirement | module_structure:require-functionalities-and-implementation-reqs |
| missing_impl_reqs_with_base_adds_hint, missing_impl_reqs_without_base_has_no_hint | module_composition:parse-base-chain (the hint text is left out: wording) |
| test_section_in_spec_plain_file_is_rejected, nested_acceptance_tests_section_is_rejected | module_structure:reject-test-sections |
| plain_file_parser_with_comments, plain_file_parser_with_comments_indented | module_structure:ignore-comments |
| syntax_error_line_number_accounts_for_frontmatter, syntax_error_line_number_with_windows_line_endings, normalize_line_endings_does_not_duplicate_newlines | module_structure:report-error-location |
| concept_validation_definitions, concept_validation_redefinition, concept_validation_several_concepts | concepts:define-concepts |
| concept_validation_usage | concepts:reject-undefined-concepts |
| concept_validation_non_concept_usage | left out: edge (text with colons that is not a concept) |
| topological_sort, topological_sort_across_import | concepts:order-definitions, module_composition:import-modules |
| concept_validation_cyclic_definitions, concept_validation_cyclic_definitions_through_sub_bullet, concept_validation_cyclic_definitions_across_import, concept_validation_cyclic_definitions_reports_every_definition_on_the_cycle | concepts:reject-definition-cycles (the list of the definitions in the message is left out: wording) |
| liquid_syntax_error_names_module | templates_and_resources:render-liquid-templates |
| indented_include_tags, block_include_with_trailing_newline_keeps_structure_and_ignores_quote | templates_and_resources:include-templates |
| code_variables | templates_and_resources:keep-code-variables |
| reference_link_parsing, reference_link_parsing_independent_of_working_directory | templates_and_resources:record-linked-resources |
| invalid_url_link, invalid_absolute_link, link_to_a_plain_file_points_to_imports, missing_link_error_lists_searched_directories | templates_and_resources:reject-invalid-links |
| required_concepts | module_composition:require-concepts-from-importer |
| exported_concepts_valid, exported_concepts_invalid | module_composition:share-exported-concepts |
| base_without_definitions | module_composition:parse-base-chain |

## test_base.py (28)

| Original tests | Covered by |
|---|---|
| normal_bases, base_chain_is_accepted, scalar_base_is_a_list_of_one, non_existent_base, circular_bases, independent_bases, base_independent_branches_are_rejected, diamond_bases, base_diamond_is_rejected, base_module_without_functional_specs_is_rejected, plain_file_parser_validates_base_modules | module_composition:parse-base-chain |
| parse_module_chain_single_module, parse_module_chain_orders_base_modules_first, parse_module_chain_deduplicates_shared_ancestor, parse_module_chain_propagates_base_module_errors, chain_has_a_tree_for_every_module_reached_by_the_walk | module_composition:return-module-chain |
| base_module_may_export_nothing, middle_module_sees_exports_of_base_module, middle_module_sees_exports_of_base_module_when_parsing_above_module, middle_module_redefining_an_export_of_base_module_is_rejected | module_composition:share-exported-concepts |
| base_modules_are_validated_top_down, each_base_module_is_validated_once_top_down, parse_errors_of_base_modules_come_before_top_module_concept_errors, top_module_concept_errors_come_before_base_module_concept_errors, top_module_concept_errors_come_before_base_module_structure_errors, top_module_shape_is_checked_before_base_modules_are_validated, top_module_shape_is_checked_before_its_base_is_read | left out: order |
| module_listed_twice_around_its_dependent_is_rejected | left out: edge |

## test_imports.py (6), test_directives.py (7), test_frontmatter.py (4)

| Original tests | Covered by |
|---|---|
| circular_imports, non_existent_import, imported_module_with_functionalities | module_composition:reject-invalid-imports |
| diamond_imports, scalar_import_is_a_list_of_one | module_composition:import-modules |
| scalar_required_concept_must_be_defined_by_importer | module_composition:require-concepts-from-importer |
| base_and_imports_are_read, outdated_key_is_rejected_with_the_rename, similar_keys_are_not_outdated | module_structure:read-frontmatter, module_composition:import-modules, module_composition:parse-base-chain |
| mixed_keys_report_how_to_preserve_both_lists, mixed_keys_take_priority_over_a_standalone_outdated_key, outdated_key_below_the_top_names_that_module, outdated_key_without_a_module_name | left out: wording |
| explicit_empty_list_means_no_entries, invalid_list_key_value_is_a_syntax_error | module_structure:read-frontmatter |
| unquoted_concept_in_block_list | module_composition:require-concepts-from-importer, module_composition:share-exported-concepts |
| frontmatter_error_without_a_module_name | left out: wording |

## test_test_plain_file.py (16)

| Original tests | Covered by |
|---|---|
| valid_file_binds_to_its_functionality_and_keeps_the_scenarios_verbatim, both_sections_may_be_empty | test_plain_files:parse-test-plain-file |
| invalid_file_is_rejected_with_its_place, scenario_id_syntax_is_checked | test_plain_files:reject-invalid-test-plain-file |
| lines_inside_a_code_fence_are_scenario_text, code_fence_that_is_not_closed_is_rejected, heading_after_a_closed_code_fence_starts_a_scenario | test_plain_files:keep-code-fences-in-scenarios |
| liquid_runs_with_the_template_directories, link_to_a_plain_file_is_rejected, missing_link_names_the_file_and_the_scenario | test_plain_files:read-scenario-links-and-templates (the scenario name in the message is left out: wording) |
| scenario_concepts_are_checked_against_the_visible_concepts, predefined_concepts_need_no_definition | test_plain_files:reject-unbound-test-plain-files |
| invalid_frontmatter_is_rejected, code_fence_before_the_first_scenario_is_content_before_a_heading | left out: edge |
| liquid_error_names_the_file | left out: wording |
| is_test_plain_file | left out: internal |

## test_project.py (20)

| Original tests | Covered by |
|---|---|
| scenarios_are_merged_into_the_bound_functionality, location_and_name_of_a_test_plain_file_are_convention_only, a_file_of_a_module_outside_the_chain_is_passed_over, a_file_outside_the_chain_is_not_read_at_all, files_bound_to_one_functionality_merge_in_path_order, tests_folders_are_read_in_the_given_order, missing_tests_folder_is_not_an_error, same_scenario_id_for_two_functionalities_is_allowed | test_plain_files:bind-test-plain-files |
| plain_file_under_tests_folder_without_binding_keys_is_rejected, unknown_func_id_is_rejected, duplicate_scenario_id_across_files_is_rejected, scenario_concepts_are_checked_against_the_bound_module, scenarios_see_imported_and_exported_concepts, base_module_scenarios_do_not_see_the_top_modules_concepts, test_plain_file_errors_name_their_file | test_plain_files:reject-unbound-test-plain-files |
| every_functionality_needs_a_test_plain_file_when_required, a_test_plain_file_with_empty_sections_satisfies_the_check, completeness_covers_the_base_modules_first, a_module_name_that_is_a_typo_leaves_the_functionality_without_a_test_plain_file | test_plain_files:require-test-plain-files |
| file_under_tests_folder_with_invalid_frontmatter_is_rejected | left out: edge |

## test_plainspec.py (26)

| Original tests | Covered by |
|---|---|
| get_frids_simple, get_frids_yields_ids_in_file_order, get_first_functional_requirement_simple, get_next_frid_simple, get_next_frid_not_exists, get_previous_frid_no_previous_frid, get_previous_frid_not_exists, get_frids_before | spec_tree_queries:navigate-func-ids |
| get_frids_range_start_and_end_inclusive, get_frids_range_without_end_runs_to_last_frid, get_frids_range_unknown_start_raises, get_frids_range_unknown_end_raises, get_frids_range_start_after_end_raises | spec_tree_queries:select-func-id-range |
| is_semantic_id_accepts_segments_joined_by_single_hyphens, is_semantic_id_rejects_other_shapes | spec_tree_queries:check-func-id-syntax |
| has_acceptance_tests_true, has_acceptance_tests_false_when_no_acceptance_tests, has_acceptance_tests_false_when_no_functional_requirements | spec_tree_queries:detect-acceptance-tests |
| get_specifications_simple, get_specifications_for_frid_takes_functional_specs_up_to_the_frid_and_its_scenarios, get_specifications_for_frid_replaces_code_variables_in_scenarios | spec_tree_queries:get-specifications-for-functionality |
| collect_linked_resources_without_frid_takes_every_functionality_and_scenario, collect_linked_resources_stops_at_the_frid_and_takes_only_its_scenarios, collect_linked_resources_can_leave_out_the_scenarios, collect_linked_resources_unknown_frid_raises | spec_tree_queries:collect-linked-resources |
| get_linked_resources_invalid_input | left out: edge (a tree that is not a map) |

## test_loaders.py (31)

| Original tests | Covered by |
|---|---|
| load_linked_resources_text_file, load_linked_resources_binary_file_raises_unsupported_resource_type, load_linked_resources_gif_is_a_binary_file_not_an_image, load_linked_resources_base64_blob_raises, load_linked_resources_real_base64_image_raises, load_linked_resources_small_base64_allowed, load_linked_resources_missing_file_raises_file_not_found | templates_and_resources:load-linked-text-files (the kind of the "missing file" failure is left out) |
| load_linked_resources_image_is_returned_as_linked_image, load_linked_resources_extension_decides_whether_a_file_is_an_image, load_linked_resources_image_at_the_size_limit_is_accepted, load_linked_resources_image_over_the_size_limit_raises, load_linked_resources_image_with_wrong_content_raises, load_linked_resources_svg_raises_unsupported_image, load_linked_resources_mixed_text_and_images_keep_their_order, load_linked_resources_image_with_base64_like_run_is_not_flagged | templates_and_resources:load-linked-images |
| resolve_linked_resource_first_dir_wins, resolve_linked_resource_falls_back_to_later_dir, resolve_linked_resource_parent_relative_path, resolve_linked_resource_returns_none_when_missing, resolve_linked_resource_skips_a_directory_with_the_name_of_the_file | templates_and_resources:record-linked-resources, templates_and_resources:reject-invalid-links |
| get_loaded_templates_malformed_tag_raises_plain_syntax_error, get_loaded_templates_unterminated_output_raises_plain_syntax_error | templates_and_resources:render-liquid-templates |
| get_loaded_templates_missing_include_names_template | templates_and_resources:include-templates |
| relative_resource_path_in_the_base_dir_is_the_target, relative_resource_path_prefixes_the_dir_lexically_and_keeps_the_target, find_resource_dir_returns_the_dir_not_the_joined_path | plain_parser:parse-command (the `resources` map) |
| relative_resource_path_falls_back_to_absolute_with_forward_slashes, load_linked_resources_missing_svg_raises_file_not_found, load_linked_resources_svg_markup_in_a_text_file_is_text, read_module_plain_source_skips_a_directory_with_the_module_name | left out: edge |
| liquid_error_message_without_position | left out: wording |

## test_concept_utils.py (20), test_graph.py (18), test_exceptions.py (1)

| Original tests | Covered by |
|---|---|
| sort_places_dependency_before_dependant, sort_follows_references_in_sub_bullets, sort_ignores_self_reference, sort_ignores_predefined_concepts, sort_resolves_diamond_dependencies, sort_single_definition_is_unchanged, sort_places_multi_concept_definition_before_its_dependants | concepts:order-definitions |
| sort_rejects_two_node_cycle_and_lists_both_definitions, sort_rejects_long_cycle_and_lists_every_definition_on_it, sort_rejects_cycle_through_multi_concept_definition, sort_rejects_cycle_that_also_references_undefined_concept, sort_rejects_graph_with_two_separate_cycles_and_reports_both | concepts:reject-definition-cycles |
| sort_definitions_without_concept_references_keeps_file_order | left out: edge (the order of definitions that do not use each other is free) |
| sort_caps_the_number_of_reported_cycles, sort_reports_exactly_the_maximum_without_truncating, sort_truncated_report_shows_the_earliest_defined_cycles, sort_truncation_follows_definition_order_not_first_mention, sort_reports_cycle_in_reference_order, sort_reports_every_elementary_cycle_of_a_tangle, sort_prints_a_shared_definition_once_per_cycle | left out: wording (the full cycle report and its limit of 10 cycles) |
| all 18 tests of test_graph.py | left out: internal (the cycle search). The visible result is in concepts:reject-definition-cycles |
| parser_exceptions_exist_and_are_exceptions | the error kinds in `resources/python_api.md` |
