from collections import defaultdict
import xml.etree.ElementTree as ET

def mapping_xml_content(mapping):
    mapping_xml = ET.tostring(mapping, encoding="unicode")
    mapping_root = ET.fromstring(mapping_xml)

    return mapping_root


def user_defined_func_connector(component_name,mapping_root_var):
    # --- Step 2: Get connector info for this joiner only ---
    frominstance_group = defaultdict(list)
    for connector in mapping_root_var:
        if connector.get("TOINSTANCE") == component_name:
            from_instance = connector.get("FROMINSTANCE")
            # from_intance_type = connector.get("FROMINSTANCETYPE")
            frominstance_group[from_instance].append({
                "from_field": connector.get("FROMFIELD"),
                "to_field": connector.get("TOFIELD")
            })

    # Print connector info + build select code
    connector_list = []
    instance_to_df = {}
    instance_to_cols = {}
    for from_instance, fields in frominstance_group.items():
        formatted_output = ", ".join(
            f"col('{f['from_field']}').alias('{f['to_field']}')" if f['from_field'] != f['to_field']
            else f"col('{f['from_field']}')" for f in fields
        )
        # print(f"Connector from {from_instance} -> {component_name}")
        # print("Select expression:", formatted_output)

        # Store mapping for join step
        df_name = f"{from_instance}_input"
        instance_to_df[from_instance] = df_name
        instance_to_cols[from_instance] = [f['to_field'] for f in fields]

        final_connector_output = f"""# Transformation - {component_name}\n""" \
                                 f"""{df_name} = {from_instance}.select({formatted_output},col("jkey"))\n"""

        connector_list.append(final_connector_output)



    return connector_list,instance_to_df,instance_to_cols,df_name


def user_defined_func_connector_1(component_name,mapping_root_var):
    # --- Step 2: Get connector info for this joiner only ---
    all_from_fields = []

    frominstance_group = defaultdict(list)
    for connector in mapping_root_var:
        if connector.get("TOINSTANCE") == component_name:
            from_instance = connector.get("FROMINSTANCE")
            from_intance_type = connector.get("FROMINSTANCETYPE")
            from_fields = connector.get("FROMFIELD")
            frominstance_group[from_instance].append({
                "from_field": connector.get("FROMFIELD"),
                "to_field": connector.get("TOFIELD")
            })

            # ✅ Collect all FROMFIELD values
            if from_fields:
                all_from_fields.append(from_fields)

    # Print connector info + build select code
    connector_list = []
    instance_to_df = {}
    instance_to_cols = {}
    for from_instance, fields in frominstance_group.items():
        formatted_output = ", ".join(
            f"col('{f['from_field']}').alias('{f['to_field']}')" if f['from_field'] != f['to_field']
            else f"col('{f['from_field']}')" for f in fields
        )
        # print(f"Connector from {from_instance} -> {component_name}")
        # print("Select expression:", formatted_output)

        # Store mapping for join step
        df_name = f"{from_instance}_input"
        instance_to_df[from_instance] = df_name
        instance_to_cols[from_instance] = [f['to_field'] for f in fields]

        final_connector_output = f"""# Transformation - {component_name}\n""" \
                                 f"""{df_name} = {from_instance}.select({formatted_output},col("jkey"))\n"""

        connector_list.append(final_connector_output)



    return connector_list,instance_to_df,instance_to_cols,df_name,from_intance_type,all_from_fields,from_instance

def generate_dsjoiner_code(component_name, transformation_type, instance_to_df, instance_to_cols):
    # Skip unwanted transformation types
    # if transformation_type in ["Lookup Procedure", "Joiner"]:
    #     return f"# Skipping {transformation_type} transformation"

    # Only generate join code if more than one dataframe is connected
    if len(instance_to_df) <= 1:
        return f"",f""

    # Take the first dataframe as the base
    keys = list(instance_to_df.keys())
    base_key = keys[0]
    base_df = instance_to_df[base_key]

    ds_joiner_comp_name = f"ds_joiner_{component_name}"

    # Start join code
    code = f"{ds_joiner_comp_name} = {base_df}"

    # Add joins for remaining dataframes
    for key in keys[1:]:
        df_name = instance_to_df[key]
        code += f""".join(
    {df_name},
    ({base_df}["jkey"] == {df_name}["jkey"]),
    how="inner"
)"""

    # Build select clause
    select_cols = []
    for key in keys:
        df_name = instance_to_df[key]
        for col in instance_to_cols[key]:
            select_cols.append(f"{df_name}[\"{col}\"]")

#     ds_joiner_code =code +  f""".select(
#     {',\n    '.join(select_cols)}
# )"""

    cols_str = ',\n    '.join(select_cols)

    ds_joiner_code = code + f""".select(
        {cols_str}
    )"""

    return ds_joiner_code,ds_joiner_comp_name


def lookup_matching_policy_first_and_last(lookup_matching_policy,Lookup_condition_list,lookup_output_columns1,lookup_output_columns,lookup_component_name):
    groupby_cols = []
    agg_parts = []

    # Step 1: Find groupBy columns
    for condition in Lookup_condition_list:
        left, right = condition.split("=")
        left_col = left.strip()
        if left_col in lookup_output_columns1:
            groupby_cols.append(f'"{left_col}"')

    # print("groupby_cols", groupby_cols)

    # Step 2: Build agg expressions
    for col_name in lookup_output_columns:
        if col_name not in [c.strip('"') for c in groupby_cols]:
            agg_parts.append(
                f'{lookup_matching_policy}("{col_name}").alias("{col_name}")'
            )

    # Step 3: Build final PySpark code string
    lookup_matching_policy_generated_code = (
        f"""{lookup_component_name}_lkp_source_input = {lookup_component_name}_lkp_source"""
        f""".groupBy({", ".join(groupby_cols)})"""
        f""".agg({", ".join(agg_parts)})"""
    )

    # print(lookup_matching_policy_generated_code)

    return lookup_matching_policy_generated_code

# Datatype mapping: XML datatype -> PySpark datatype
def map_datatype(xml_type, precision="", scale=""):
    xml_type = xml_type.lower()
    if xml_type in ("char", "varchar", "nvarchar", "string","nstring"):
        return "StringType()"
    elif xml_type in ("int", "integer","bigint"):
        return "IntegerType()"
    elif xml_type == "date":
        return "DateType()"
    elif xml_type in ("datetime", "timestamp"):
        return "TimestampType()"
    elif xml_type == "decimal":
        return f"DecimalType({precision},{scale})"
    elif xml_type in ("Bit", "bit"):
        return "BooleanType()"
    # else:
    #     return "StringType()"  # default fallback