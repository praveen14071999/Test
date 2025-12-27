from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict


def generate_update_strategy_code(transformation,mapping_root):
    connector_transformations_update_strategy = []

    update_strategy_expression = []

    transformation_type = transformation.attrib.get("TYPE")

    if transformation_type == "Update Strategy":
        update_strategy_component_name = transformation.attrib.get("NAME")

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_update_strategy, update_strategy_instance_to_df, update_strategy_instance_to_cols, update_strategy_con_df_name = user_defined_func_connector(
            update_strategy_component_name, mapping_root_var)

        connector_transformations_update_strategy.append(user_defined_func_connector_output_update_strategy)

        ds_joiner_generation_update_strategy_component, ds_joiner_comp_name = generate_dsjoiner_code(
            update_strategy_component_name,
            transformation_type,
            update_strategy_instance_to_df,
            update_strategy_instance_to_cols)

        connector_transformations_update_strategy.append([ds_joiner_generation_update_strategy_component])

        for table_attribute in transformation.findall("TABLEATTRIBUTE"):
            if table_attribute.attrib.get("NAME") == "Update Strategy Expression":
                update_strategy_expression_value = table_attribute.attrib.get("VALUE")
                update_strategy_expression.append(update_strategy_expression_value)

    return connector_transformations_update_strategy, update_strategy_expression