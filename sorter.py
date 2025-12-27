from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict


def generate_sorter_code(transformation,mapping_root):

    connector_transformations_sorter =  []

    transformation_type = transformation.attrib.get("TYPE")

    if transformation_type == "Sorter":
        sorter_component_name = transformation.attrib.get("NAME")

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_sorter, sorter_instance_to_df, sorter_instance_to_cols, sorter_con_df_name = user_defined_func_connector(
            sorter_component_name, mapping_root_var)

        connector_transformations_sorter.append(user_defined_func_connector_output_sorter)

        ds_joiner_generation_sorter_component, ds_joiner_comp_name = generate_dsjoiner_code(
            sorter_component_name,
            transformation_type,
            sorter_instance_to_df,
            sorter_instance_to_cols)

        connector_transformations_sorter.append([ds_joiner_generation_sorter_component])

        sort_keys = [
            field.attrib["NAME"]
            for field in transformation.findall("TRANSFORMFIELD")
            if field.attrib.get("ISSORTKEY") == "YES" and field.attrib.get("SORTDIRECTION") == "ASCENDING"
        ]

        # print("sort_keys********************************",sort_keys)

        if len(sorter_instance_to_df) > 1:

            sorter_content = f"""{sorter_component_name} = {ds_joiner_comp_name}.orderBy({sort_keys}, ascending={[True] * len(sort_keys)})"""

            connector_transformations_sorter.append([sorter_content])

        else:
            sorter_content = f"""{sorter_component_name} = {sorter_con_df_name}.orderBy({sort_keys}, ascending={[True] * len(sort_keys)})"""

            connector_transformations_sorter.append([sorter_content])

    return connector_transformations_sorter