
import os
import xml.etree.ElementTree as ET
from collections import defaultdict

from udf_functions import mapping_xml_content
from source_qualifier import generate_source_qualifier_code
from joiner import generate_joiner_code
from lookup import generate_lookup_code
from filter import generate_filter_code



# Parse the input XML file
#file_path = r'C:\Users\SSLTP11515\Documents\CT-DS-ALL-MAPPINGS\CT-DS-ALL-MAPPINGS\2ndPriority_mappings\IT_TRIO\wf_scd_soa_cashflow_recon\wf_scd_soa_cashflow_recon.xml'
file_path = r'C:\Users\SSLTP11515\Documents\CT-DS-ALL-MAPPINGS\CT-DS-ALL-MAPPINGS\1stPriority_mappings\wf_rim_soa_benchmark_job_control\wf_rim_soa_benchmark_job_control.xml'
# file_path = r'C:\Users\SSLTP11515\Downloads\example.xml'


# Define the output directory to store the extracted queries
output_dir = r"C:\Users\SSLTP11515\Documents\xml_output"
os.makedirs(output_dir, exist_ok=True)



try:
    # Load and parse the XML file
    tree = ET.parse(file_path)
    root = tree.getroot()

    # Find all MAPPING elements in the XML
    mapping_elements = root.findall(".//MAPPING")

    if not mapping_elements:
        print("No MAPPING elements found!")
    else:
        exact_mapping_names = []
        source_queries_per_mapping = []
        joiner_with_connector_per_mapping = []
        lookup_procedure_with_connector_per_mapping = []
        filter_with_connector_per_mapping = []
        transaction_control_with_connector_per_mapping = []
        sorter_with_connector_per_mapping = []
        router_with_connector_per_mapping = []
        update_strategy_with_connector_per_mapping = []
        target_definition_with_connector_per_mapping = []
        expression_with_connector_per_mapping = []
        union_with_connector_per_mapping = []

        # Loop through each MAPPING element
        for mapping in mapping_elements:
            mapping_name = mapping.get("NAME")
            exact_mapping_names.append(mapping_name)

            # mapping_xml = ET.tostring(mapping, encoding="unicode")
            # mapping_root = ET.fromstring(mapping_xml)

            mapping_root = mapping_xml_content(mapping)

            ##------------------------------------------------------------------------------------------------------------------##

            ##-------------------------------------------------------------------------------------------------------------------##

            # Step 1: Extract Source Qualifier Queries
            transformations = mapping_root.findall(".//TRANSFORMATION")
            source_queries = []
            connector_transformations_joiner = []
            connector_transformations_lookup_procedure = []
            connector_transformations_filter = []
            connector_transformations_transaction_control = []
            connector_transformations_sorter = []
            connector_transformations_router = []
            connector_transformations_update_strategy = []
            connector_transformations_expression = []
            connector_transformations_union = []

            update_strategy_expression = []

            router_group_dictionary_content = {}

            transformations = mapping_root.findall(".//TRANSFORMATION")
            from itertools import chain

            for transformation in transformations:
                sql_query = generate_source_qualifier_code(transformation)

                # sql_query = list(chain.from_iterable(x for x in (sql_query or []) if x))


                source_queries.append(sql_query)

            print(source_queries)

            for transformation in transformations:
                joiner_codee = generate_joiner_code(transformation,mapping_root)
                # joiner_codee = [x for x in joiner_codee if x is not None]
                connector_transformations_joiner.append(joiner_codee)

            print("connector_transformations_joiner",connector_transformations_joiner)


            # for transformation in transformations:
            #     lookup_codee = generate_joiner_code(transformation,mapping_root)
            #     # joiner_codee = [x for x in joiner_codee if x is not None]
            #     connector_transformations_joiner.append(lookup_codee)
            #
            # print("connector_transformations_joiner",connector_transformations_joiner)

            # for transformation in transformations:
            #     lookup_codee = generate_lookup_code(transformation,mapping_root)
            #     # joiner_codee = [x for x in joiner_codee if x is not None]
            #     connector_transformations_lookup_procedure.append(lookup_codee)
            #
            # print("connector_transformations_lookup_procedure",connector_transformations_lookup_procedure)



            for transformation in transformations:
                filter_codee = generate_filter_code(transformation,mapping_root)
                # joiner_codee = [x for x in joiner_codee if x is not None]
                connector_transformations_filter.append(filter_codee)

            print("connector_transformations_filter", connector_transformations_filter)

            print("connector_transformations_lookup_procedure",connector_transformations_lookup_procedure)




            lookup_procedure_with_connector_per_mapping.append(connector_transformations_lookup_procedure)

            joiner_with_connector_per_mapping.append(connector_transformations_joiner)

            source_queries_per_mapping.append(source_queries)

            print("lookup_procedure_with_connector_per_mapping",lookup_procedure_with_connector_per_mapping)
            # # Step 3: Write to files
            for idx, mapping_name in enumerate(exact_mapping_names):
                file_name = f"{mapping_name}.py"
                file_path = os.path.join(output_dir, file_name)

                with open(file_path, "w", encoding="utf-8") as file:

                    file.write("""# Auto-generated PySpark script by VEERAMANI
    
    # Databricks notebook source
    import pyspark
    from pyspark import SparkConf,SQLContext,SparkContext,StorageLevel
    from pyspark.sql import SparkSession,DataFrame,Window,Row
    from pyspark.sql.functions import *
    from pyspark.sql.types import *
    from pyspark.sql.window import Window
    import pyspark.sql.functions as f
    import pyspark.sql.types as t
    import requests
    import datetime
    import time
    import os
    import sys
    import readProperties
    from functools import reduce
    from os.path import join, abspath
    import argparse, yaml, csv, string, json
    
    from pyspark.sql import SparkSession
    spark = SparkSession.builder.appName('veeramani').getOrCreate()
    
                    """)

                    # Write source queries
                    queries = [str(q) for q in source_queries_per_mapping[idx] if q is not None]
                    if queries:
                        file.write("\n".join(queries) + "\n\n")


                    # 🔹 Flatten the nested structure - lookup procedure
                    # 🔹 Flatten everything
                    # flat_content = []
                    # for outer in lookup_procedure_with_connector_per_mapping:
                    #     for middle in outer:
                    #         if isinstance(middle, (list, tuple)):
                    #             flat_content.extend(middle)
                    #         else:
                    #             flat_content.append(middle)
                    #
                    # # 🔹 Clean up and format as text
                    # final_text = "\n".join(s.strip() for s in flat_content if s)
                    # file.write(final_text)

                    if connector_transformations_lookup_procedure:
                        file.write("\n".join(connector_transformations_lookup_procedure) + "\n\n")



                    # joiner_content = [str(q) for q in joiner_with_connector_per_mapping[idx] if q is not None]
                    #
                    # print("joiner_content",joiner_content)
                    #
                    # flat_list = []
                    #
                    # for item in joiner_content:
                    #     if not item:
                    #         continue
                    #
                    #     # If the string looks like a list/tuple, try to parse it
                    #     if (item.strip().startswith("[") or item.strip().startswith("(")):
                    #         try:
                    #             parsed = ast.literal_eval(item)
                    #             # Flatten parsed inner list/tuple
                    #             if isinstance(parsed, (list, tuple)):
                    #                 flat_list.extend(parsed)
                    #             else:
                    #                 flat_list.append(str(parsed))
                    #         except Exception:
                    #             flat_list.append(item)
                    #     else:
                    #         flat_list.append(item)
                    #
                    # # Now flat_list contains all the PySpark strings properly
                    # # for line in flat_list:
                    # #     print("****************",line)
                    #
                    # flat_content = []
                    # for block in flat_list:
                    #     if isinstance(block, (list, tuple)):
                    #         flat_content.extend(block)
                    #     else:
                    #         flat_content.append(block)
                    #
                    # # Join into one clean text
                    # final_text = "\n".join(s.strip() for s in flat_content if s)
                    #
                    # print("final_text",final_text)










                print(f"Processed mapping '{mapping_name}' and saved content to '{file_name}'.")

            print(f"All mappings have been processed and saved in: {output_dir}")










except ET.ParseError as e:
    print(f"Error parsing XML file: {e}")
except FileNotFoundError:
    print(f"File not found: {file_path}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")





