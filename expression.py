from udf_functions import user_defined_func_connector,generate_dsjoiner_code
from collections import defaultdict
from expression_derived_conditions import resolve_expression


def generate_expression_code(transformation,mapping_root):

    connector_transformations_expression = []

    transformation_type = transformation.attrib.get("TYPE")

    if transformation_type == "Expression":
        expression_component_name = transformation.attrib.get("NAME")

        frominstance_group = defaultdict(list)
        mapping_root_var = mapping_root.findall(".//CONNECTOR")

        user_defined_func_connector_output_expression, expression_instance_to_df, expression_instance_to_cols, expression_con_df_name = user_defined_func_connector(
            expression_component_name, mapping_root_var)

        connector_transformations_expression.append(user_defined_func_connector_output_expression)

        ds_joiner_generation_expression_component, ds_joiner_comp_name = generate_dsjoiner_code(
            expression_component_name,
            transformation_type,
            expression_instance_to_df,
            expression_instance_to_cols)

        connector_transformations_expression.append([ds_joiner_generation_expression_component])

        # Separate lists
        output_ports = []
        other_ports = []

        other_ports_column_list = []
        output_port_expressions = []

        for field in transformation.findall("TRANSFORMFIELD"):
            col_name = field.attrib.get("NAME")
            datatype = field.attrib.get("DATATYPE")
            expression = field.attrib.get("EXPRESSION")
            porttype = field.attrib.get("PORTTYPE")

            record = {
                "Column": col_name,
                "Datatype": datatype,
                "Expression": expression,
                "PortType": porttype
            }

            if porttype == "OUTPUT":
                output_ports.append(record)
                output_port_expressions.append(record['Expression'])
            else:
                other_ports.append(record)
                other_ports_column_list.append(record['Column'])

        print("wwwwwwwwwwwwwwww output_port_expressions", output_port_expressions)
        print("wwwwwwwwwwwwwwww other_ports_column_list", other_ports_column_list)

        # Convert list of expressions into string with newlines
        # output_port_expressions = " ".join(output_port_expressions)

        response_1 = []

        for expr_1 in output_port_expressions:
            print("expr_1",expr_1)
            # Convert Informatica expression to PySpark expression
            response = resolve_expression(expr_1, other_ports_column_list)
            response_1.append(response)

        # response = [response_1]
        #
        # print("ggggggggggggg response",response)
        #
        # response = [response_1]
        # Flag to track first iteration
        if response_1 == []:
            connector_transformations_expression.append([f"""{expression_component_name} = {expression_con_df_name}"""])

        first_iteration = True

        if len(expression_instance_to_df) > 1:
            expression_lines = []
            for output_port, res in zip(output_ports, response_1):
                if first_iteration:
                    # First iteration → use expression_con_df_name
                    expression_lines.append(
                        f"""{expression_component_name} = {expression_con_df_name}.withColumn("{output_port['Column']}", {res})"""
                    )
                    first_iteration = False
                else:
                    # Next iterations → use expression_component_name
                    expression_lines.append(
                        f"""{expression_component_name} = {ds_joiner_comp_name}.withColumn("{output_port['Column']}", {res})"""
                    )

            expression_content = "\n".join(expression_lines)
            connector_transformations_expression.append([expression_content])


        else:
            expression_lines = []
            for output_port, res in zip(output_ports, response_1):
                # if res == '':
                #     expression_lines.append(f"""{expression_component_name} = {expression_con_df_name}""")

                if first_iteration:
                    # First iteration → use expression_con_df_name
                    expression_lines.append(
                        f"""{expression_component_name} = {expression_con_df_name}.withColumn("{output_port['Column']}", {res})"""
                    )
                    first_iteration = False
                else:
                    # Next iterations → use expression_component_name
                    expression_lines.append(
                        f"""{expression_component_name} = {expression_component_name}.withColumn("{output_port['Column']}", {res})"""
                    )

            expression_content = "\n".join(expression_lines)
            connector_transformations_expression.append([expression_content])

        # final = "\n".join([ f"""{expression_component_name} = {expression_component_name}.withColumn("{output_port['Column']}", {res})"""
        #                      for output_port,res in zip(output_ports,response_1) ])
        #
        # connector_transformations_expression.append([final])
    return connector_transformations_expression
