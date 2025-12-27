import xml.etree.ElementTree as ET
import pandas as pd
#
# # Load XML
file_path = r'C:\Users\SSLTP11515\Documents\xml_output\m_rim_soa_benchmark_job_control_identity.py'

import re

# def split_by_hash_tag(input_file):
#     with open(input_file, "r", encoding="utf-8") as f:
#         lines = f.readlines()
#
#     blocks = []
#     current_block = []
#
#     for line in lines:
#         if line.strip().startswith("#"):
#             # Start a new block when we see a new "#"
#             if current_block:
#                 blocks.append(current_block)
#                 current_block = []
#         current_block.append(line.rstrip("\n"))
#
#     # Add the last block
#     if current_block:
#         blocks.append(current_block)
#
#     return blocks
#
#
# if __name__ == "__main__":
#     input_file = file_path
#     result = split_by_hash_tag(input_file)
#
#     # Print to verify
#     for i, block in enumerate(result, start=1):
#         print(f"\n===== Block {i} =====")
#         for line in block:
#             print(line)


import re

# List of transformations in the desired order
order_list = ['SQ_RIM_Benchmark_Benchmark_list', 'SRT_Job', 'EXP_Get_ExternalKey',
              'LKP_BenchmarkJobControlId', 'FIL_Only_New_record', 'EXP_Set_Value',
              'Tgt_Ins_FIBenchmarkJobControlIdentity']

# Read the Python file
# file_path = "your_file.py"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Split content into blocks based on any comment that starts a block
# Assumption: Each block starts with a line like "# Something - BlockName"
pattern = r"(#.*?-\s*.*?)(?=(#.*?-\s*.*?|$))"
blocks = re.findall(pattern, content, flags=re.S)

# Store all blocks in a list with their names
all_blocks = []
for block in blocks:
    block_content = block[0].strip()
    # Extract the block name after the last "-"
    name_match = re.search(r"#.*-\s*(.*)", block_content)
    if name_match:
        block_name = name_match.group(1).strip()
        all_blocks.append((block_name, block_content))

# Reorder blocks according to order_list, keeping duplicates
reordered_blocks = []
for name in order_list:
    for blk_name, blk_content in all_blocks:
        if blk_name == name:
            reordered_blocks.append(blk_content)

# Join all blocks with two newlines
reordered_content = "\n\n".join(reordered_blocks)

print("reordered_content",reordered_content)

# Save to a new file
with open("reordered_file.py", "w", encoding="utf-8") as f:
    f.write("""
# Auto-generated PySpark script by VEERAMANI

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
#import readProperties
from functools import reduce
from os.path import join, abspath
import argparse, yaml, csv, string, json

from pyspark.sql import SparkSession
spark = SparkSession.builder.appName('veeramani').getOrCreate()

    """)
    f.write(reordered_content)

print("All blocks rearranged successfully! Duplicates preserved.")



