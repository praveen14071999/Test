from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict


def generate_transaction_control_code(transformation,mapping_root):

    connector_transformations_transaction_control = []

    transformation_type = transformation.attrib.get("TYPE")

    if transformation_type == "Transaction Control":
        transac_control_component_name = transformation.attrib.get("NAME")

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_tc, tc_instance_to_df, tc_instance_to_cols, tc_con_df_name = user_defined_func_connector(
            transac_control_component_name, mapping_root_var)

        connector_transformations_transaction_control.append(user_defined_func_connector_output_tc)

        ds_joiner_generation_transaction_control_component, ds_joiner_comp_name = generate_dsjoiner_code(
            transac_control_component_name,
            transformation_type,
            tc_instance_to_df,
            tc_instance_to_cols)

        connector_transformations_transaction_control.append([ds_joiner_generation_transaction_control_component])

        if len(tc_instance_to_df) > 1:

            transaction_control_content = f"""{transac_control_component_name} = {ds_joiner_comp_name})"""

            connector_transformations_transaction_control.append([transaction_control_content])

        else:
            transaction_control_content = f"""{transac_control_component_name} = {tc_con_df_name}"""

            connector_transformations_transaction_control.append([transaction_control_content])

    return connector_transformations_transaction_control