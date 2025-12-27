from udf_functions import user_defined_func_connector,generate_dsjoiner_code,map_datatype
from collections import defaultdict

def generate_target_definition_code(mapping_root,root,update_strategy_expression):
    connectors_target_definition = []

    # update_strategy_merge_into_content = []

    # fetch only connectors having TOINSTANCETYPE = Target Definition
    target_connectors = [
        conn.attrib for conn in mapping_root.findall("CONNECTOR")
        if conn.attrib.get("TOINSTANCETYPE") == "Target Definition"
    ]

    # print("target_connectors", target_connectors)

    # Group connectors by TOINSTANCE
    to_instances = defaultdict(list)
    for conn in target_connectors:
        to_instances[conn['TOINSTANCE']].append(conn)

    # Build results
    result = {}
    tgt_transformation_name = []

    for to_inst, conns in to_instances.items():
        # Find transformation name (target table name) from INSTANCE
        transformation_name = None
        for inst in root.findall(".//INSTANCE"):
            if inst.attrib.get("NAME") == to_inst:
                transformation_name = inst.attrib.get("TRANSFORMATION_NAME")
                break

        if not transformation_name:
            continue

        expressions = []
        primary_keys = []
        from_instance = None
        non_primary_keys = []

        # Match with TARGET definition
        for tgt in root.findall(".//TARGET"):
            if tgt.attrib.get("NAME") == transformation_name:
                for field in tgt.findall("TARGETFIELD"):
                    field_name = field.attrib.get("NAME")

                    # Find connector that maps to this target field
                    for conn in conns:
                        if conn["TOFIELD"] == field_name:
                            datatype = field.attrib.get("DATATYPE")
                            precision = field.attrib.get("PRECISION", "")
                            scale = field.attrib.get("SCALE", "")

                            # Map to PySpark datatype
                            spark_dtype = map_datatype(datatype, precision, scale)

                            expr = f'col("{conn["FROMFIELD"]}").cast({spark_dtype}).alias("{field_name}")'
                            expressions.append(expr)

                            from_instance = conn["FROMINSTANCE"]  # pick source DF name

                            # Collect PKs
                            if field.attrib.get("KEYTYPE", "").upper() == "PRIMARY KEY":
                                primary_keys.append(field_name)
                            else:
                                non_primary_keys.append(field_name)

        # print("mmmmmmmmmmm non_primary_keys",non_primary_keys)

        result[to_inst] = {
            "target_table": transformation_name,
            "from_instance": from_instance,
            "expressions": expressions,
            "primary_keys": primary_keys,
            "non_primary_keys": non_primary_keys
        }

    # Final Output
    for tgt, info in result.items():
        # print(f"\nTarget Instance: {tgt}")
        # print(f"Target Table: {info['target_table']}")

        # print(f"mmmmmmmmmmmmmmmmmmmmmmmmm non_primary_keys,{info['non_primary_keys']}")
        # print("PySpark Select Statement:\n")

        # print(f"{info['from_instance']}.select(")
        for i, expr in enumerate(info["expressions"]):
            comma = "," if i < len(info["expressions"]) - 1 else ""
            # print(f"   {expr}{comma}")

        # Build full df assignment (multi-line with commas)
        assign_code = f'# Target Column name change - {tgt}\n\n'
        assign_code += f'{tgt} = {info["from_instance"]}.select(\n'
        for i, expr in enumerate(info["expressions"]):
            comma = "," if i < len(info["expressions"]) - 1 else ""
            assign_code += f'    {expr}{comma}\n'
        assign_code += ")\n"

        connectors_target_definition.append([assign_code])
        tgt_transformation_name.append(tgt)

        # print("connectors_target_definition", connectors_target_definition)

        # print("Primary Keys:", info["primary_keys"])

        primary_keys = ",".join([f"""tgt.{col} = src.{col}""" for col in info["primary_keys"]])

        non_primary_keys_1 = ",".join([f"""tgt.{col} = src.{col}""" for col in info["non_primary_keys"]])

        # print("SSSSSSSSSSSSSSSSSSSSSStgt_transformation_name",tgt_transformation_name)

        # tgt_transformation_name.clear()

        for idx1 in update_strategy_expression:
            for tgt_transformation_name_1 in tgt_transformation_name:

                if idx1 == "DD_UPDATE":
                    tgt_content = f"""{tgt_transformation_name_1}_input.createOrReplaceTempView('UPD_{tgt_transformation_name_1}')\n
                                                query = f\"\"\"MERGE INTO {info['target_table']} tgt using UPD_{tgt_transformation_name_1} src on {primary_keys}
                                                WHEN MATCHED THEN UPDATE SET {non_primary_keys_1}\"\"\"\n spark.sql(query)                                               """
                    # print(" tgt_content",tgt_content)

                    connectors_target_definition.append([tgt_content])

                    tgt_transformation_name.clear()

    return connectors_target_definition
