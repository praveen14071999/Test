from udf_functions import user_defined_func_connector_1,generate_dsjoiner_code
from collections import defaultdict
# from router import router_group_dictionary_content


def generate_union_code(transformation,mapping_root,router_group_dictionary_content):
    transformation_type = transformation.attrib.get("TEMPLATENAME")
    union_cols = []
    if transformation_type == "Union Transformation":

        union_component_name_1 = transformation.attrib.get("NAME")

        union_component_name = transformation.attrib.get("NAME")

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_union, union_instance_to_df, union_instance_to_cols, union_con_df_name, from_instance_type, from_fields, from_instance_name = user_defined_func_connector_1(
            union_component_name, mapping_root_var)

        print("Union---user_defined_func_connector_output_union:", user_defined_func_connector_output_union)

        print("00000000000 from_instance_name 000000", from_instance_name)
        print("11111111111 from_instance_type 11111111111", from_instance_type)
        print("22222222222 union_instance_to_cols 22222222222", union_instance_to_cols)
        print("33333333333 from_fields  33333333333", from_fields)

        # ✅ Generate transformation code
        final_code_blocks = []
        if from_instance_type == "Router":
            for union_component_name, union_cols in union_instance_to_cols.items():
                # Create mapping from from_fields → union_cols (positional mapping)
                mapping_alias = dict(zip(from_fields, union_cols))

                # router_connector_transformation_with_content, router_group_dictionary_content = generate_router_code()
                #
                # print("router_group_dictionary_content",router_group_dictionary_content)

                group_dataframe_names = []
                # Check each router group
                for group_name, cols in router_group_dictionary_content.items():
                    select_exprs = []
                    for f in from_fields:
                        if f in cols:  # if the from_field exists in this group
                            alias_col = mapping_alias.get(f)
                            if alias_col:
                                select_exprs.append(f'col("{f}").alias("{alias_col}")')

                    print("select_exprs", select_exprs)

                    if select_exprs:
                        select_code = ",\n    ".join(select_exprs)
                        union_content = f"""{union_component_name} =    """
                        final_code = f"""# Transformation - {union_component_name_1}\n\n{group_name} = {group_name}.select(\n{select_code}\n)\n"""
                        final_code_blocks.append(final_code)
                        group_dataframe_names.append(group_name)

                # Generate dynamic UNION only if more than 1 DataFrame
                if len(group_dataframe_names) > 1:
                    union_code = f"{union_component_name} = " + ".union(".join(group_dataframe_names) + ")" * (
                            len(group_dataframe_names) - 1)
                    final_code_blocks.append(union_code + "\n")
                elif len(group_dataframe_names) == 1:
                    # Only one DF → assign as-is
                    union_code = f"{union_component_name} = {group_dataframe_names[0]}"
                    final_code_blocks.append(union_code + "\n")

                print("group_dataframe_names", group_dataframe_names)

        # ------------------- Output -------------------
        #     for block in final_code_blocks:
        #         print("blockkkkk", block)
        #         return block

        return  final_code_blocks