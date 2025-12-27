import os
import xml.etree.ElementTree as ET
import re

from udf_functions import mapping_xml_content
from source_qualifier import generate_source_qualifier_code
from joiner import generate_joiner_code
from lookup import generate_lookup_code
from filter import generate_filter_code
from transaction_control import generate_transaction_control_code
from sorter import generate_sorter_code
from router import generate_router_code
from union import generate_union_code
from update_strategy import generate_update_strategy_code
from expression import generate_expression_code
from target_definition import generate_target_definition_code

# ---------------- CONFIG ----------------
#file_path = r'C:\Users\SSLTP11515\Documents\CT-DS-ALL-MAPPINGS\CT-DS-ALL-MAPPINGS\1stPriority_mappings\wf_scd_TRiO_soa_alm_contract\wf_scd_TRiO_soa_alm_contract.xml'

file_path = r'C:\Users\SSLTP11392\Downloads\wf_rim_soa_benchmark_job_control 1.XML'
output_dir = r"C:\Users\SSLTP11392\Downloads\xml_output"
os.makedirs(output_dir, exist_ok=True)

try:
    tree = ET.parse(file_path)
    root = tree.getroot()
    mapping_elements = root.findall(".//MAPPING")

    if not mapping_elements:
        print("No MAPPING elements found!")
        exit()

    all_mapping_params = []

    for mapping in mapping_elements:
        mapping_name = mapping.get("NAME")
        mapping_root = mapping_xml_content(mapping)

        """ Parameter $$ find start """
        # Convert mapping content to string for regex search
        mapping_str = ET.tostring(mapping, encoding="unicode")
        # Find all $$parameter patterns inside mapping content
        params = re.findall(r"\$\$\w+", mapping_str)
        """ Parameter $$ find end """

        if params:
            print(f"🔹 Mapping: {mapping_name}")
            print(f"   Parameters found: {params}")
            all_mapping_params.extend(params)

        # Lists for each transformation type
        source_queries = []
        source_empty_df = []
        joiner_code_list = []
        lookup_code_list = []
        filter_code_list = []
        transaction_control_code_list = []
        sorter_code_list = []
        router_code_list = []
        union_code_list = []
        update_strategy_code_list = []
        expression_code_list = []
        target_definition_code_list = []



        update_strategy_expression_list = []

        router_group_dictionary_list = {}

        transformations = mapping_root.findall(".//TRANSFORMATION")

        # ---------------- SOURCE QUALIFIER ----------------
        for transformation in transformations:
            sq_code = generate_source_qualifier_code(transformation,mapping_root)
            # source_empty_df.append(empty_df)
            if sq_code:
                if isinstance(sq_code, list):
                    source_queries.extend(sq_code)
                else:
                    source_queries.append(sq_code)

        # ---------------- JOINER ----------------
        for transformation in transformations:
            joiner_code = generate_joiner_code(transformation, mapping_root)
            if joiner_code:
                if isinstance(joiner_code, list):
                    joiner_code_list.extend(joiner_code)
                else:
                    joiner_code_list.append(joiner_code)

        # ---------------- LOOKUP ----------------
        for transformation in transformations:
            lookup_code = generate_lookup_code(transformation, mapping_root)
            if lookup_code:
                if isinstance(lookup_code, list):
                    lookup_code_list.extend(lookup_code)
                else:
                    lookup_code_list.append(lookup_code)

        # ---------------- FILTER ----------------
        for transformation in transformations:
            filter_code = generate_filter_code(transformation, mapping_root)
            if filter_code:
                if isinstance(filter_code, list):
                    filter_code_list.extend(filter_code)
                else:
                    filter_code_list.append(filter_code)

        # ---------------- Transaction Control ----------------
        for transformation in transformations:
            transaction_control_code = generate_transaction_control_code(transformation, mapping_root)
            if transaction_control_code:
                if isinstance(transaction_control_code, list):
                    transaction_control_code_list.extend(transaction_control_code)
                else:
                    transaction_control_code_list.append(transaction_control_code)

        # ---------------- sorter ----------------
        for transformation in transformations:
            sorter_code = generate_sorter_code(transformation, mapping_root)
            if sorter_code:
                if isinstance(sorter_code, list):
                    sorter_code_list.extend(sorter_code)
                else:
                    sorter_code_list.append(sorter_code)

        # ---------------- router ----------------

        router_group_dictionary_list = []
        for transformation in transformations:
            router_code,router_group_dictionary_content = generate_router_code(transformation, mapping_root)
            # router_group_dictionary_list.append(router_group_dictionary_content)
            print("router_group_dictionary_content",router_group_dictionary_content)
            router_group_dictionary_list.append(router_group_dictionary_content)
            print("router_group_dictionary_list", router_group_dictionary_list)

            if router_code:
                if isinstance(router_code, list):
                    router_code_list.extend(router_code)
                else:
                    router_code_list.append(router_code)

        # ---------------- union ----------------
        merged_router_dict = {}
        for d in router_group_dictionary_list:
            merged_router_dict.update(d)

        print("merged_router_dict",merged_router_dict)
        for transformation in transformations:
            union_code = generate_union_code(transformation, mapping_root,merged_router_dict)
            if union_code:
                if isinstance(union_code, list):
                    union_code_list.extend(union_code)
                else:
                    union_code_list.append(union_code)

        print("union_code_list",union_code_list)

        # ---------------- update_strategy ----------------
        for transformation in transformations:
            update_strategy_code,update_strategy_expression = generate_update_strategy_code(transformation, mapping_root)
            update_strategy_expression_list.append(update_strategy_expression)
            if update_strategy_code:
                if isinstance(update_strategy_code, list):
                    update_strategy_code_list.extend(update_strategy_code)
                else:
                    update_strategy_code_list.append(update_strategy_code)

        # ---------------- expression ----------------
        for transformation in transformations:
            expression_code = generate_expression_code(transformation, mapping_root)
            if expression_code:
                if isinstance(expression_code, list):
                    expression_code_list.extend(expression_code)
                else:
                    expression_code_list.append(expression_code)

        # ---------------- target definition ----------------
        flat_list = [item for sublist in update_strategy_expression_list for item in sublist]
        print("fffffffffffffffffffffffffffffflat_list",flat_list)
        connectors_target_definition = generate_target_definition_code(mapping_root,root,flat_list)
        target_definition_code_list.append(connectors_target_definition)

        print("target_definition_code_list",target_definition_code_list)

        # ---- Remove duplicates if needed ----
        all_mapping_params = list(set(all_mapping_params))
        print("all_mapping_params",all_mapping_params)





        # ---------------- WRITE TO FILE ----------------
        output_file = os.path.join(output_dir, f"{mapping_name}.py")
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("""# Auto-generated PySpark script by VEERAMANI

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
            if source_queries:
                f.write("\n".join(str(q) for q in source_queries) + "\n\n")

            for param in all_mapping_params:
                clean_name = param.replace("$$", "")  # remove $$
                f.write(f"{clean_name} = ''\n")




            # if source_empty_df:
            #     f.write("\n".join(str(q) for q in source_empty_df) + "\n\n")

            if joiner_code_list:
                for item in joiner_code_list:
                    # Case 1: If item is a tuple like (list_of_inputs, join_code)
                    if isinstance(item, tuple):
                        input_blocks, join_block = item

                        # Write all input transformation blocks
                        if isinstance(input_blocks, list):
                            for inp in input_blocks:
                                f.write(inp + "\n")

                        # Write the join transformation block
                        f.write(join_block + "\n\n")

                    # Case 2: If item is already a string (direct code)
                    elif isinstance(item, str):
                        f.write(item + "\n\n")

                    # Case 3: If item is a list of strings
                    elif isinstance(item, list):
                        for sub in item:
                            f.write(sub + "\n")
                        f.write("\n")

            if lookup_code_list:
                f.write("\n".join(str(l) for l in lookup_code_list) + "\n\n")
            if filter_code_list:
                for item in filter_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if transaction_control_code_list:
                for item in transaction_control_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if sorter_code_list:
                for item in sorter_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if router_code_list:
                for item in router_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if union_code_list:
                for item in union_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if update_strategy_code_list:
                for item in update_strategy_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if expression_code_list:
                for item in expression_code_list:
                    # Case 1: item is a list of strings (normal)
                    if isinstance(item, list):
                        for line in item:
                            if line.strip():  # skip empty strings
                                f.write(line + "\n")
                        f.write("\n")

                    # Case 2: item is a string
                    elif isinstance(item, str):
                        if item.strip():
                            f.write(item + "\n\n")

                    # Case 3: item is a tuple like (inputs, join/filter block)
                    elif isinstance(item, tuple):
                        for block in item:
                            if isinstance(block, list):
                                for line in block:
                                    if line.strip():
                                        f.write(line + "\n")
                            elif isinstance(block, str) and block.strip():
                                f.write(block + "\n")
                        f.write("\n")

            if target_definition_code_list:
                for item in target_definition_code_list:

                    stack = [item]  # use a stack to flatten dynamically
                    while stack:
                        block = stack.pop(0)  # take first element

                        if isinstance(block, str):
                            if block.strip():
                                f.write(block + "\n")

                        elif isinstance(block, (list, tuple)):
                            stack = list(block) + stack  # expand nested lists/tuples at front

                    f.write("\n")  # separate each big block

        print(f"Processed mapping '{mapping_name}' and saved to '{output_file}'")

    print(f"All mappings processed. Output directory: {output_dir}")

except ET.ParseError as e:
    print(f"Error parsing XML file: {e}")
except FileNotFoundError:
    print(f"File not found: {file_path}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
