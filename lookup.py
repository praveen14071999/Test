from udf_functions import user_defined_func_connector,lookup_matching_policy_first_and_last,map_datatype
from collections import defaultdict

def generate_lookup_code(transformation,mapping_root):
    connector_transformations_lookup_procedure = []

    if transformation.attrib.get("TYPE") == "Lookup Procedure":
        lookup_component_name = transformation.attrib.get("NAME")

        # Build schema fields as strings
        schema_fields = []
        for field in transformation.findall(".//TRANSFORMFIELD"):
            name = field.attrib.get("NAME")
            datatype = map_datatype(field.attrib.get("DATATYPE", "string"))
            schema_fields.append(f"StructField('{name}', {datatype}, True)")

        # Combine into a final DataFrame creation string
        schema_string = "StructType([\n    " + ",\n    ".join(schema_fields) + "\n])"
        empty_df_string = f"""
{lookup_component_name}_lkp_source = spark.createDataFrame([], {schema_string})"""

        # print("lookup_component_name", lookup_component_name)

        Lookup_Sql_Override_list = []
        Lookup_table_name_list = []
        Lookup_Source_Filter_list = []
        Lookup_condition_list = []
        lookup_policy_on_multiple_match_list = []

        for table_attribute in transformation.findall("TABLEATTRIBUTE"):
            if table_attribute.attrib.get("NAME") == "Lookup Sql Override":
                Lookup_Sql_Override = table_attribute.attrib.get("VALUE")
                Lookup_Sql_Override_list.append(Lookup_Sql_Override)
                # print("Lookup Sql Override", Lookup_Sql_Override)

            elif table_attribute.attrib.get("NAME") == "Lookup table name":
                Lookup_table_name = table_attribute.attrib.get("VALUE")
                Lookup_table_name_list.append(Lookup_table_name)
                # print("Lookup_table_name", Lookup_table_name)

            elif table_attribute.attrib.get("NAME") == "Lookup Source Filter":
                Lookup_Source_Filter = table_attribute.attrib.get("VALUE")
                Lookup_Source_Filter_list.append(Lookup_Source_Filter)
                # print("Lookup_Source_Filter", Lookup_Source_Filter)

            elif table_attribute.attrib.get("NAME") == "Lookup condition":
                Lookup_condition = table_attribute.attrib.get("VALUE")
                Lookup_condition_list.append(Lookup_condition)
                # print("Lookup_condition", Lookup_condition)

            elif table_attribute.attrib.get("NAME") == "Lookup policy on multiple match":
                lookup_policy_on_multiple_match = table_attribute.attrib.get("VALUE")
                lookup_policy_on_multiple_match_list.append(lookup_policy_on_multiple_match)
                # print("Lookup_condition", Lookup_condition)

        # print("Lookup_Sql_Override_list", Lookup_Sql_Override_list)
        # print("Lookup_table_name_list", Lookup_table_name_list)
        # print("Lookup_Source_Filter_list", Lookup_Source_Filter_list)
        # print("Lookup_condition_list", Lookup_condition_list)
        # print("lookup_policy_on_multiple_match_list",lookup_policy_on_multiple_match_list)

        # Collect column names with PORTTYPE="LOOKUP/OUTPUT"
        lookup_output_columns = [
            field.attrib["NAME"]
            for field in transformation.findall("TRANSFORMFIELD")
            if field.attrib.get("PORTTYPE") == "LOOKUP/OUTPUT"
        ]

        # print("Lookup/Output Columns:", lookup_output_columns)

        lookup_output_columns1 = ",".join(lookup_output_columns)

        # print("Lookup/Output Columns1:", lookup_output_columns1)

        # If no SQL override is given, build default query
        if not Lookup_Sql_Override_list or Lookup_Sql_Override_list[0] == "":
            table_name = Lookup_table_name_list[0] if Lookup_table_name_list else ""
            source_filter = Lookup_Source_Filter_list[0] if Lookup_Source_Filter_list else "1=1"
            lookup_sql_query = f"f\"\"\"SELECT {lookup_output_columns1} FROM {table_name} WHERE {source_filter}\"\"\""
            # print("lookup_sql_query", lookup_sql_query)

            connector_transformations_lookup_procedure.append(
               #f"# Transformation  - {lookup_component_name} \n {lookup_component_name}_lkp_source = {lookup_sql_query} \n {empty_df_string}")
               f"# Transformation  - {lookup_component_name} \n {empty_df_string}")

            lookup_policy_on_multiple_match_list_1 = ",".join(lookup_policy_on_multiple_match_list)

            if lookup_policy_on_multiple_match_list_1 == "Report Error" or "Use First Value":
                lookup_matching_policy = "first"  # can be changed to max/min/etc.

                lookup_matching_policy_final_output = lookup_matching_policy_first_and_last(lookup_matching_policy,Lookup_condition_list,lookup_output_columns1,lookup_output_columns,lookup_component_name)

                # print("lookup_matching_policy_final_output",lookup_matching_policy_final_output)

                connector_transformations_lookup_procedure.append(lookup_matching_policy_final_output)

            elif lookup_policy_on_multiple_match_list_1 == "Use Last Value":
                lookup_matching_policy = "last"  # can be changed to max/min/etc.

                lookup_matching_policy_final_output = lookup_matching_policy_first_and_last(lookup_matching_policy,Lookup_condition_list,lookup_output_columns1,lookup_output_columns,lookup_component_name)

                # print("lookup_matching_policy_final_output",lookup_matching_policy_final_output)

                connector_transformations_lookup_procedure.append(lookup_matching_policy_final_output)

        else:
            connector_transformations_lookup_procedure.append(
                # f"# Transformation  - {lookup_component_name} \n {lookup_component_name}_lkp_source = {Lookup_Sql_Override_list[0]} \n {empty_df_string} ")
                f"# Transformation  - {lookup_component_name} \n  {empty_df_string} ")

            # print("lookup_sql_query", Lookup_Sql_Override_list[0])

        # lookup procedure connecter information - user defined function

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_lookup_procedure, lookup_instance_to_df, lookup_instance_to_cols, con_df_name = user_defined_func_connector(
            lookup_component_name, mapping_root_var)

        lookup_instance_to_cols_1 = list(lookup_instance_to_cols.values())[0]
        # print("lookup_instance_to_cols_1",lookup_instance_to_cols_1)

        lookup_instance_to_df_1 = list(lookup_instance_to_df.values())[0]
        # print("lookup_instance_to_df_11", lookup_instance_to_df_1)

        for i in user_defined_func_connector_output_lookup_procedure:
            connector_transformations_lookup_procedure.append(i)

        # ds_joiner_generation_lookup_component = generate_dsjoiner_code(lookup_component_name,
        #                                                                transformation_type, lookup_instance_to_df,
        #                                                                lookup_instance_to_cols)
        # connector_transformations_joiner.append(ds_joiner_generation_lookup_component)

        # Actual Lookup script
        pieces = []
        for cond in Lookup_condition_list:
            if "==" in cond:
                left, right = cond.split("==", 1)
            else:
                left, right = cond.split("=", 1)
            left = left.strip().strip("()`[]\"'")
            right = right.strip().strip("()`[]\"'")

            # print("left",left)
            # print("right",right)

            # Decide which side is input1 and which is input2 by membership
            if left in lookup_output_columns and right in lookup_instance_to_cols_1:
                pieces.append(
                    f"({lookup_component_name}_lkp_source_input['{left}'] == {lookup_instance_to_df_1}['{right}'])")
            elif left in lookup_instance_to_cols_1 and right in lookup_output_columns:
                # swap sides
                pieces.append(
                    f"({lookup_instance_to_df_1}['{right}'] == {lookup_component_name}_lkp_source_input['{left}'])")
            else:
                raise ValueError(f"Cannot map condition '{cond}' using provided column lists.")

            condition_str = " & ".join(pieces)
            select_cols = ", ".join(
                [f"{lookup_component_name}_lkp_source_input['{c}']" for c in lookup_output_columns] + [
                    f"{lookup_instance_to_df_1}['{c}']" for c in lookup_instance_to_cols_1])

            lookup_script = (
                f"{lookup_component_name}_lkp_source_input.join({lookup_instance_to_df_1}, ({condition_str}), how='left').select({select_cols},{lookup_instance_to_df_1}['jkey'],lit(None).alias('NewLookupRow'))"
            )

            # print("lookup_script",lookup_script)

            connector_transformations_lookup_procedure.append(f"""{lookup_component_name} =  {lookup_script}  """)

        # print("pieces",pieces)

    return connector_transformations_lookup_procedure

