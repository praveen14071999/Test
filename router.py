from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict
from expression_derived_conditions import resolve_expression


def generate_router_code(transformation,mapping_root):
    router_group_dictionary_content = {}

    router_connector_transformation_with_content = []

    transformation_type = transformation.attrib.get("TYPE")

    if transformation_type == "Router":
        router_component_name = transformation.attrib.get("NAME")
        # router_group_dictionary_content = {}

        # frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_router, router_instance_to_df, router_instance_to_cols, router_con_df_name= user_defined_func_connector(
            router_component_name, mapping_root_var)

        # connector_list, instance_to_df, instance_to_cols, df_name,

        router_connector_transformation_with_content.append(user_defined_func_connector_output_router)

        print("router_instance_to_cols------------", router_instance_to_cols)

        print("user_defined_func_connector_output_router -----------", user_defined_func_connector_output_router)

        # Separate dictionaries
        input_dict = defaultdict(list)
        other_dict = defaultdict(list)

        # Iterate over TRANSFORMFIELD elements
        for field in transformation.findall("TRANSFORMFIELD"):
            group = field.attrib.get("GROUP")
            col_name = field.attrib.get("NAME")

            if group == "INPUT":
                input_dict[group].append(col_name)
            else:
                other_dict[group].append(col_name)

        # ✅ Output results
        print("INPUT Dictionary:", dict(input_dict))
        print("OTHER Dictionary:", dict(other_dict))

        for g, cols in other_dict.items():
            print("GGGGGGGGGGGGGGGGGGG", g)

            router_group_dictionary_content[g] = cols

        groups = transformation.findall("GROUP")
        if groups:
            for group in groups:
                group_name = group.attrib.get("NAME")
                expression = group.attrib.get("EXPRESSION", "")  # default empty string if missing
                print("******************* group_name ********************", group_name)
                print("******************* expression ********************", expression)

                router_col_list = [item for sublist in router_instance_to_cols.values() for item in sublist]

                response = resolve_expression(expression, router_col_list)

                if expression == "":
                    final_code_1 = f"""{group_name} = {router_con_df_name}_input"""
                    # connector_transformations_router.append([final_code_1])
                    router_connector_transformation_with_content.append(final_code_1)

                else:
                    final_code_1 = f"""{group_name} = {router_con_df_name}.filter({response})"""
                    # connector_transformations_router.append([final_code_1])
                    router_connector_transformation_with_content.append(final_code_1)

                    print("@@@@@ - final_code", final_code_1)

                # 🔹 Step 2: Generate column renames (select_code_1) for this group
                if group_name in other_dict:
                    select_exprs = []
                    for c in other_dict[group_name]:
                        base_col = c[:-1]  # remove the last digit
                        select_exprs.append(f'col("{base_col}").alias("{c}")')

                    select_code = ",\n    ".join(select_exprs)
                    select_code_1 = f"""{group_name} = {group_name}.select(\n{select_code})\n"""

                    router_connector_transformation_with_content.append(select_code_1)

                    print("select_code_1", select_code_1)
                    # connector_transformations_router.append([select_code_1])

        print("KKKKKKKKKKK", router_group_dictionary_content)

        print("router_connector_transformation_with_content", router_connector_transformation_with_content)

    return router_connector_transformation_with_content,router_group_dictionary_content

# router_connector_transformation_with_content,router_group_dictionary_content = generate_router_code(transformation,mapping_root)


