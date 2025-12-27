# import xml.etree.ElementTree as ET
# import pandas as pd
#
# # Load XML
file_path = r'C:\Users\SSLTP11515\Documents\xml_output\m_rim_soa_benchmark_job_control_data.py'
#
# import re
#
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
#

# import re
#
# def split_blocks_by_hash_tag(lines):
#     """Split file content into transformation blocks based on # lines."""
#     blocks = []
#     current_block = []
#
#     for line in lines:
#         if line.strip().startswith("#"):
#             if current_block:
#                 blocks.append(current_block)
#                 current_block = []
#         current_block.append(line.rstrip("\n"))
#
#     if current_block:
#         blocks.append(current_block)
#     return blocks
#
#
# def extract_df_relation(block):
#     """Extract LHS and RHS dataframe names from a block."""
#     lhs_df = None
#     rhs_df = None
#
#     for line in block:
#         if "=" in line and not line.strip().startswith("#"):
#             parts = line.split("=", 1)
#             lhs = parts[0].strip()
#             rhs = parts[1].strip()
#
#             lhs_match = re.findall(r"\b\w+\b", lhs)
#             rhs_match = re.findall(r"\b\w+\b", rhs)
#
#             if lhs_match:
#                 lhs_df = lhs_match[0]
#             for name in rhs_match:
#                 if name.endswith("_df"):
#                     rhs_df = name
#                     break
#             break
#     return lhs_df, rhs_df
#
#
# def rearrange_blocks(blocks):
#     """Rearrange blocks based on dataframe dependencies."""
#     before_src = []
#     after_src = []
#     start_rearrange = False
#
#     for block in blocks:
#         block_text = "\n".join(block).lower()
#         if "source qualifier" in block_text:
#             start_rearrange = True
#             before_src.append(block)
#             continue
#         if not start_rearrange:
#             before_src.append(block)
#         else:
#             after_src.append(block)
#
#     # Build dependency map
#     dep_map = {}
#     for block in after_src:
#         lhs, rhs = extract_df_relation(block)
#         if lhs:
#             dep_map[lhs] = {"rhs": rhs, "block": block}
#
#     # Determine order based on dependencies
#     ordered_blocks = []
#     used = set()
#
#     def add_block(df_name):
#         if df_name in used or df_name not in dep_map:
#             return
#         rhs = dep_map[df_name]["rhs"]
#         if rhs and rhs in dep_map:
#             add_block(rhs)
#         ordered_blocks.append(dep_map[df_name]["block"])
#         used.add(df_name)
#
#     for df in dep_map:
#         add_block(df)
#
#     return before_src + ordered_blocks
#
#
# def rearrange_code(input_file, output_file):
#     with open(input_file, "r", encoding="utf-8") as f:
#         lines = f.readlines()
#
#     blocks = split_blocks_by_hash_tag(lines)
#     arranged_blocks = rearrange_blocks(blocks)
#
#     with open(output_file, "w", encoding="utf-8") as f:
#         for block in arranged_blocks:
#             f.write("\n".join(block) + "\n\n")
#
#     print(f"✅ Rearranged code saved to {output_file}")
#
#
# if __name__ == "__main__":
#     rearrange_code(file_path, "rearranged_pyspark_script.py")


import xml.etree.ElementTree as ET

# Path to your Informatica XML
xml_file = r"C:\Users\SSLTP11515\Documents\CT-DS-ALL-MAPPINGS\CT-DS-ALL-MAPPINGS\1stPriority_mappings\wf_rim_soa_benchmark_job_control\wf_rim_soa_benchmark_job_control.xml"

tree = ET.parse(xml_file)
root = tree.getroot()

# Loop through all mappings
for mapping in root.findall(".//MAPPING"):
    mapping_name = mapping.attrib.get("NAME", "UnknownMapping")
    print(f"\nMapping: {mapping_name}")

    # Find all connectors in this mapping
    connectors = mapping.findall(".//CONNECTOR")
    flow = []
    for conn in connectors:
        from_instance = conn.attrib.get("FROMINSTANCE")
        to_instance = conn.attrib.get("TOINSTANCE")
        if from_instance and to_instance:
            flow.append(f"{from_instance} -> {to_instance}")
    edges = sorted(set(flow))
    print("flow_1",edges)

    # Remove duplicates and print
    # for edges in sorted(set(flow)):
    #     print("edges",edges)
    from collections import defaultdict, deque


    # edges = [
    #     "EXP_Get_ExternalKey -> LKP_BenchmarkJobControlId",
    #     "EXP_Set_Value -> Tgt_Ins_FIBenchmarkJobControlIdentity",
    #     "FIL_Only_New_record -> EXP_Set_Value",
    #     "LKP_BenchmarkJobControlId -> FIL_Only_New_record",
    #     "RIM_Benchmark_List -> SQ_RIM_Benchmark_Benchmark_list",
    #     "SQ_RIM_Benchmark_Benchmark_list -> SRT_Job",
    #     "SRT_Job -> EXP_Get_ExternalKey"
    # ]

    # Parse edges into adjacency list
    graph = defaultdict(list)
    indegree = defaultdict(int)
    nodes = set()

    for edge in edges:
        frm, to = [x.strip() for x in edge.split("->")]
        graph[frm].append(to)
        indegree[to] += 1
        nodes.add(frm)
        nodes.add(to)

    # Initialize queue with nodes having indegree 0
    queue = deque([n for n in nodes if indegree[n] == 0])
    sorted_edges = []

    while queue:
        node = queue.popleft()
        for neighbor in graph[node]:
            sorted_edges.append(f"{node} -> {neighbor}")
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)

    print("sorted_edges",sorted_edges)

    # Extract only the right-hand side of each edge
    rhs_list = [edge.split('->')[1].strip() for edge in sorted_edges]

    print("rhs_list",rhs_list)






