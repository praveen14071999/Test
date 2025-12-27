from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict
from expression_derived_conditions import resolve_expression


def generate_filter_code(transformation,mapping_root):
    connector_transformations_filter = []
    transformation_type = transformation.attrib.get("TYPE")
    if transformation_type == "Filter":
        filter_component_name = transformation.attrib.get("NAME")

        # print("filter_component_name", filter_component_name)

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_filter, filter_instance_to_df, filter_instance_to_cols, fil_con_df_name = user_defined_func_connector(
            filter_component_name, mapping_root_var)

        # fil_col_list = list(filter_instance_to_cols.values())[0]
        #
        # response = resolve_expression(expr_1, fil_col_list)

        # print("filter_instance_to_df",filter_instance_to_df)
        print("filter_instance_to_cols", filter_instance_to_cols)
        # print("con_df_name",fil_con_df_name)

        connector_transformations_filter.append(user_defined_func_connector_output_filter)

        ds_joiner_generation_filter_component, ds_joiner_comp_name = generate_dsjoiner_code(filter_component_name,
                                                                                            transformation_type,
                                                                                            filter_instance_to_df,
                                                                                            filter_instance_to_cols)

        # print("ds_joiner_generation_filter_component",ds_joiner_generation_filter_component)
        #
        # print("ds_joiner_comp_name",ds_joiner_comp_name)

        connector_transformations_filter.append([ds_joiner_generation_filter_component])

        for table_attribute in transformation.findall("TABLEATTRIBUTE"):
            if table_attribute.attrib.get("NAME") == "Filter Condition":
                filter_condition = table_attribute.attrib.get("VALUE")

                print("*******************filter_condition",filter_condition)

                fil_col_list = [item for sublist in filter_instance_to_cols.values() for item in sublist]

                response = resolve_expression(filter_condition, fil_col_list)

                if len(filter_instance_to_df) > 1:

                    filter_content = f"""{filter_component_name} = {ds_joiner_comp_name}.filter({response})"""

                    connector_transformations_filter.append([filter_content])

                else:
                    filter_content = f"""{filter_component_name} = {fil_con_df_name}.filter({response})"""

                    connector_transformations_filter.append([filter_content])

    return connector_transformations_filter