from udf_functions import user_defined_func_connector
from collections import defaultdict

def generate_joiner_code(transformation,mapping_root):
    if transformation.attrib.get("TYPE") == "Joiner":

        joiner_component_name = transformation.attrib.get("NAME")
        # print(f"\n--- Processing Joiner Component: {joiner_component_name} ---")

        # user defined function for connectors

        # mapping_root =

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        # result = user_defined_func_connector(joiner_component_name, mapping_root_var)
        # print("DEBUG: connector return =", result)
        #
        # result = user_defined_func_connector(joiner_component_name, mapping_root_var)
        #
        # if result is None:
        #     # Safe defaults so rest of the code won’t break
        #     user_defined_func_connector_output, instance_to_df, instance_to_cols, con_df_name = [], {}, {}, None
        # else:
        #     user_defined_func_connector_output, instance_to_df, instance_to_cols, con_df_name = result
        #
        # user_defined_func_connector_output = [i.strip() for i in (user_defined_func_connector_output or []) if i]

        user_defined_func_connector_output, instance_to_df, instance_to_cols, con_df_name = user_defined_func_connector(
            joiner_component_name, mapping_root_var)

        # user_defined_func_connector_output = [str(i) for i in user_defined_func_connector_output if i is not None]


        # print("instance_to_df",instance_to_df)
        # print("instance_to_cols",instance_to_cols)

        # print("user_defined_func_connector_output",user_defined_func_connector_output)

        # for i in user_defined_func_connector_output:
        #     print(i)
            # connector_transformations_joiner.append(i)

        # ds_joiner_generation_joiner_component = generate_dsjoiner_code(joiner_component_name, transformation_type, instance_to_df, instance_to_cols)
        # connector_transformations_joiner.append(ds_joiner_generation_joiner_component)

        # --- Step 1: Get Join Condition for this joiner ---
        join_condition = None
        for table_attribute in transformation.findall("TABLEATTRIBUTE"):
            if table_attribute.attrib.get("NAME") == "Join Condition":
                join_condition = table_attribute.attrib.get("VALUE")
                # print("Join Condition:", join_condition)

        # --- Step 3: Handle join step for this joiner ---
        if join_condition and "=" in join_condition:
            left_col, right_col = [x.strip() for x in join_condition.split("=")]

            left_df, right_df = None, None
            for inst, cols in instance_to_cols.items():
                if left_col in cols:
                    left_df = instance_to_df[inst]
                if right_col in cols:
                    right_df = instance_to_df[inst]

            joined_df_name = joiner_component_name
            if left_df and right_df:
                select_cols = []
                for inst, df in instance_to_df.items():
                    for colname in instance_to_cols[inst]:
                        if (df == right_df and colname == right_col) or (
                                df == left_df and colname == left_col):
                            select_cols.append(f"{df}['{colname}']")
                        elif colname not in [left_col, right_col]:
                            select_cols.append(f"{df}['{colname}']")
                col_str1={',\n   '.join(select_cols)}
                join_code = f"""# Join Transformation - {joined_df_name}\n\n{joined_df_name} = {left_df}.join({right_df},
                        {left_df}['{left_col}'] == {right_df}['{right_col}'],how="left").select({col_str1},{left_df}['jkey'])"""
                # print(join_code)
                # connector_transformations_joiner.append(join_code)
                return user_defined_func_connector_output, join_code
            else:
                return f"Unable to resolve join condition columns: {left_col}, {right_col}"
        else:
             return f"Invalid or missing join condition for {joiner_component_name}"

