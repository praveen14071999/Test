from udf_functions import map_datatype
def generate_source_qualifier_code(transformation,mapping_root):
    """
     Generate PySpark code snippet for Informatica Source Qualifier transformation.
    """
    source_query_content = []
    if transformation.attrib.get("TYPE") == "Source Qualifier":
        source_component_name = transformation.attrib.get("NAME")

        # Extract transformation name
        source_component_name = transformation.attrib.get("NAME")

        # Build schema fields as strings
        schema_fields = []
        for field in transformation.findall(".//TRANSFORMFIELD"):
            name = field.attrib.get("NAME")
            datatype = map_datatype(field.attrib.get("DATATYPE", "string"))
            schema_fields.append(f"StructField('{name}', {datatype}, True)")

        schema_fields.append("StructField('jkey', IntegerType(), True)")

        # Combine into a final DataFrame creation string
        schema_string = "StructType([\n    " + ",\n    ".join(schema_fields) + "\n])"
        empty_df_string = f"""{source_component_name} = spark.createDataFrame([], {schema_string})"""

        # print("empty_df_string",empty_df_string)
        # source_query_content.append(empty_df_string)


        for table_attribute in transformation.findall("TABLEATTRIBUTE"):
            if table_attribute.attrib.get("NAME") == "Sql Query":
                sql_query = table_attribute.attrib.get("VALUE", "").replace("&#13;", "").replace("&#10;",
                                                                                                 "\n").replace(
                    "&#09;", "\t").replace("&gt;", ">").strip()
                sql_query = " ".join(sql_query.split())
                if sql_query:
                    # source_query = f"""
                    #     # Source Qualifier - {source_component_name}
                    #     query = \"\"\"{sql_query}\"\"\"
                    #     {source_component_name} = spark.sql(query)
                    #     {source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()"""
                    source_query = f"""
# Source Qualifier - {source_component_name}
query = \"\"\"{sql_query}\"\"\" """
                                            #{source_component_name} = spark.sql(query)
                                            #{source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()\"\"\"\"\"\""""
                    source_query_content.append(source_query)

                    # return source_query,empty_df_string

        #             source_queries.append(f"""
        # # Source Qualifier - {source_component_name}
        # query = \"\"\"{sql_query}\"\"\"
        # {source_component_name} = spark.sql(query)
        # {source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()
        #                                 """)

                else:
                    # source_query = f"""
                    #    \n\n # Source Qualifier - {source_component_name} \n\n
                    #    # query = \"\"\"SELECT * FROM {source_component_name}\"\"\"\n\n
                    #     # {source_component_name} = spark.sql(query)\n\n"""
                    # f"""# {source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()
                    #    """
                    source_query = f"""
\n\n # Source Qualifier - {source_component_name} \n\n 
# query = \"\"\"SELECT * FROM {source_component_name}\"\"\"\n\n """
                                            # {source_component_name} = spark.sql(query)\n\n"""
                     #f"""# {source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()
                                           #"""
                    source_query_content.append(source_query)
                    # return source_query,empty_df_string
        #             source_queries.append(f"""
        # \n\n # Source Qualifier - {source_component_name} \n\n query = \"\"\"SELECT * FROM {source_component_name}\"\"\"\n\n{source_component_name} = spark.sql(query)\n\n"""
        #                                   f"""
        # {source_component_name} = {source_component_name}.withColumn("jkey", monotonically_increasing_id()+1).cache()
        # """)

        source_query_content.append(empty_df_string)

    return source_query_content
