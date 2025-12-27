import json
from collections import defaultdict, deque
import networkx as nx
import ast

# Load JSON file
# with open(r"C:\Users\SSLTP11515\Downloads\m_t_agreement_frm_t_submission 1.json", "r") as f:
# with open(r"C:\Users\SSLTP11515\Downloads\m_t_pf_agreement_frm_t_contract 3.json", "r") as f:
# with open(r"C:\Users\SSLTP11515\Downloads\m_t_adhoc_policy 3.json", "r") as f:
with open(r"C:\Users\SSLTP11515\Downloads\m_BOE_RCL_ACCT_POSITIONS_LIVE_CRS.json", "r") as f:
    data = json.load(f)



# Prepare list for all nodeNames
all_node_names = []
all_etl_trans_type = []
all_columns_info = []

all_column_info_1 = []   # for column testing purpose
all_object_info = []     # for column testing purpose

node_with_transtype = []
node_with_object_info = []
node_with_column_info = []

# Loop through each job in jobsList
for job in data.get("jobsList", []):
    # Each job may contain a transformationsList
    for transformation in job.get("transformationsList", []):
        trans_type = transformation.get("transType", "")

        if trans_type != "Source" and trans_type != "Target":

            node_name = transformation.get("nodeName", "").strip()  # remove leading/trailing spaces
            etl_trans_type = transformation.get("ETLTransType")
            column_info = transformation.get("columnInfo")
            object_info = transformation.get("objectInfo")
            for col in column_info:
                if node_name.startswith("dsJoiner_"):
                    col["ToInstanceType"] = node_name[len("dsjoiner_"):]  # remove prefix
                else:
                    col["ToInstanceType"] = node_name

            all_node_names.append(node_name)
            all_etl_trans_type.append(etl_trans_type)
            all_columns_info.append(column_info)

            all_column_info_1.extend(column_info) # for column testing purpose
            all_object_info.append(object_info)   # for column testing purpose


            node_with_transtype.append(f"{node_name}--->{etl_trans_type}")
            node_with_object_info.append({
                "node_name": node_name,
                "object_info": object_info
            })
            node_with_column_info.append({
                "node_name": node_name,
                "column_info": column_info
            })



# Print the collected node names
print("All Node Names:")
print(all_node_names)
print("All transtypes:")
print(all_etl_trans_type)
print("All column info")
print(all_columns_info)

# print("Node names with transformation types")
# print(node_with_transtype)

# print("Node with object info")
# print(node_with_object_info)
#
# print("Node with column info")
# print(node_with_column_info)
#
# print("all_column_info_1",all_column_info_1)
# print("all_object_info",all_object_info)

# Use a set to store unique from ---> to pairs
unique_edges = set()

for column_group in all_columns_info:
    for col in column_group:
        from_instance = col.get("FromInstance", "")
        to_instance = col.get("ToInstanceType", "")
        unique_edges.add(f"{from_instance} ---> {to_instance}")  # add as string

print("\njson order\n",unique_edges)
# Sort and print
for edge in sorted(unique_edges):
    print(edge)

# #--------------------------------------old approach------------------------------------------
# # Rearranging the order based on connector flow
# # Build a directed graph
# G = nx.DiGraph()
# for edge in unique_edges:
#     from_node, to_node = edge.split(" ---> ")
#     G.add_edge(from_node.strip(), to_node.strip())
#
# # Perform topological sort
# sorted_nodes = list(nx.topological_sort(G))
#
# # Rearrange edges according to topological order
# sorted_edges = sorted(unique_edges, key=lambda e: sorted_nodes.index(e.split(" ---> ")[0]))
#
# print("sorted_edges",sorted_edges)

#---------------------------------New approach ------------------------------------------------------

# Build directed graph
G = nx.DiGraph()
for edge in unique_edges:
    from_node, to_node = edge.split(" ---> ")
    G.add_edge(from_node.strip(), to_node.strip())

# Topological sort of nodes
sorted_nodes = list(nx.topological_sort(G))

# Create a mapping of node -> index for fast lookup
node_index_map = {node: idx for idx, node in enumerate(sorted_nodes)}

# Sort edges consistently:
# 1. By topological order of from_node
# 2. Then alphabetically by to_node
sorted_edges = sorted(
    unique_edges,
    key=lambda e: (node_index_map[e.split(" ---> ")[0].strip()], e.split(" ---> ")[1].strip())
)

print("\nrearranging order\n")
# Print result
for edge in sorted_edges:

    print(edge)

# group all left nodes by same right node
grouped = defaultdict(list)
for e in sorted_edges:
    left, right = e.split(" ---> ")
    grouped[right.strip()].append(left.strip())

print("\nbased on right side nodes grouped one list \n")
based_on_right_side_grouped = dict(grouped)
print(based_on_right_side_grouped)

# here we wants to remove joiner,sequence generator,dsunlkp,dsexp (because these things are having join condition)
#start
# ---- Remove values starting with 'DSUnLkp' or 'DSExp' ----
cleaned_dict = {
    key: [v for v in values if not (v.startswith('DSUnLkp') or v.startswith('DSExp'))]
    for key, values in grouped.items()
}
print("cleaned dict",cleaned_dict)

# remove key if key transtype == joiner

joiner_name = []
sequence_generator_name = []

for idx2 in node_with_transtype:

    key,value = idx2.split('--->')
    # print("value",value)
    if 'Joiner Transformation' in value:
        joiner_name.append(key.strip())
    if 'Sequence Generator' in value:
        sequence_generator_name.append(key.strip())


print("joiner_name",joiner_name)

cleaned_dict_1 = { key: values for key,values in cleaned_dict.items() if key not in joiner_name}

# ------- removing sequence generator ----------------------------------
#sequence generator must combine one expressin ..first we fetch that expression name after check in dictionary content and to remove that expression from dictinaary's values

seq_gen_exp_name= [key for key,values in cleaned_dict_1.items() if any (v in sequence_generator_name for v in values) ]

print("seq_gen_exp_name",seq_gen_exp_name)

cleaned_dict_2 = {k: [v for v in vals if v not in seq_gen_exp_name] for k, vals in cleaned_dict_1.items()}

# cleaned_dict_1 = { key: values for key,values in cleaned_dict.items() if key not in seq_name for seq_name in seq_gen_exp_name }
#
print("cleaned_dict_2",cleaned_dict_2)

# Find keys having more than one value
multi_input_nodes = {k: v for k, v in cleaned_dict_2.items() if len(v) > 1}

print("\nfetch more than one from instances names \n")
print(multi_input_nodes)

# we wants to find multi input nodes - frominstances , if two input nodes having  same from_instance name, we want to remove
#one from_instance

from_instance_multi_node_inputs = []

for key, values_to_check in multi_input_nodes.items():
    for item in unique_edges:
        left, right = item.split(' ---> ')
        if right in values_to_check:
            from_instance_multi_node_inputs.append(item)

print("from_instance_multi_node_inputs",from_instance_multi_node_inputs)

print("@@@@@@@@@@@@@@@@@@@@")

# #  Count occurrences of left-hand sides
# count = {}
# for item in from_instance_multi_node_inputs:
#     left = item.split(' ---> ')[0]
#     count[left] = count.get(left, 0) + 1
#
# # Keep only the first occurrence of duplicates
# seen = set()
# duplicate_from_instance = []
# for item in from_instance_multi_node_inputs:
#     left = item.split(' ---> ')[0]
#     if count[left] > 1 and left not in seen:
#         duplicate_from_instance.append(item)
#         seen.add(left)
#
#
#
# print("\n**********duplicate_from_instance\n",duplicate_from_instance)


flows = []

for target, sources in multi_input_nodes.items():
    for i in range(len(sources)):
        for j in range(len(sources)):
            if i != j:
                flows.append(f"{sources[i]} ---> {sources[j]}")

print("\nthat more than one from instances names connecting one to one \n")
print(flows)

# Find common elements
common = list(set(sorted_edges) & set(flows))

print("\nfind common elements\n")
print(common)

# List to store sequential flow
final_result = []

for target, sources in multi_input_nodes.items():
    sources_left = sources.copy()
    print("sources_left",sources_left)

    current = sources_left.pop(0)  # start from the first source
    print("current", current)

    while sources_left:
        # Find the next source that is allowed from current
        found = False
        for next_source in sources_left:
            print("next_source",next_source)
            if f"{current} ---> {next_source}" in common:
                final_result.append(f"{current} ---> {next_source}")
                print("result",final_result)
                current = next_source
                sources_left.remove(next_source)
                found = True
                break
        if not found:
            # If no allowed edge, just take the next source
            next_source = sources_left.pop(0)
            final_result.append(f"{current} ---> {next_source}")
            current = next_source

    # Connect last source to the target
    final_result.append(f"{current} ---> {target}")


edge_list = []
print("final_result",final_result)
# Print sequential flow
for edge in final_result:
    valuess = edge.split("--->")
    edge_list.extend(valuess)

    print(edge)

print("******************\n")
print("edge_list",edge_list)

#-------start----------------------------------
a = []
for item in final_result:
    left, right = item.split(' ---> ')
    a.append(left.strip())
    a.append(right.strip())

print("Flattened a:", a)

groups = {}
for item in from_instance_multi_node_inputs:
    left, _ = item.split(' ---> ')
    groups.setdefault(left, []).append(item)

# Keep only those left-hand sides with more than one right-hand side
nested_lists = [items for items in groups.values() if len(items) > 1]
print("Nested lists:", nested_lists)

# if :

# Step 3: Pick the first occurrence in 'a' for each nested list
result_11 = []
for sublist in nested_lists:
    # Get right-hand sides
    rhs_list = [item.split(' ---> ')[1].strip() for item in sublist]
    for val in a:
        if val in rhs_list:
            # Append the full string from sublist
            for item in sublist:
                if item.split(' ---> ')[1].strip() == val:
                    result_11.append(item)
                    break
            break

print("Selected items:", result_11)
# ['SQ_SC_RCL_TRADES ---> EXP_PASS_THROUGH', 'EXP_PASS_THROUGH ---> SC_LKP_CALENDAR_DIM_BOE_1']

# Step 4: Get remaining items from nested lists that are not in result (flattened)
duplicate_from_instance = [item for sublist in nested_lists for item in sublist if item not in result_11]

print("Remaining items:", duplicate_from_instance)

#--------end --------------------------------------



# ----------------- finally merge the code -----------------------------
# step 1:
all_content = sorted_edges
#value like - ['sq_t_pf_agreement ---> EXPTRANS', 'EXPTRANS ---> exp_PF_load_date_process', 'EXPTRANS ---> lkp_t_pf_agreement',
# 'EXPTRANS ---> exp_t_pf_agreement', 'exp_PF_load_date_process ---> exp_t_pf_agreement', 'lkp_t_pf_agreement ---> exp_t_pf_agreement']

# step 2:
ds_joiner_content = multi_input_nodes
#values like - {'exp_t_pf_agreement': ['EXPTRANS', 'exp_PF_load_date_process', 'lkp_t_pf_agreement']}
#needs to convert like this
# ['EXPTRANS ---> exp_t_pf_agreement',
# 'exp_PF_load_date_process ---> exp_t_pf_agreement',
# 'lkp_t_pf_agreement ---> exp_t_pf_agreement']
convert_multi_input_nodes = []
for target, sources in ds_joiner_content.items():
    for src in sources:
        convert_multi_input_nodes.append(f"{src} ---> {target}")

# step: 3
# Existing possibilities connection
existing_connection = common
#value like - ['EXPTRANS ---> exp_PF_load_date_process', 'EXPTRANS ---> lkp_t_pf_agreement']

# step: 4
# final values
final_result_1 = final_result

# additionally we want to check and to remove duplicate from instance
duplicate_from_instance_1 = duplicate_from_instance

# step 5: step 2 and 3 datas we wants to remove from step 1 and step4 values append into step1.

# Combine 2 and 3 for removal

remove_items = set(convert_multi_input_nodes + existing_connection + duplicate_from_instance_1 )

#  remove any elements from a that are in b or c
final_value= [item for item in all_content if item not in remove_items]

# append all values from d
final_value.extend(final_result_1)

print("\nfinal_value\n",final_value)

for idx in final_value:
    print(idx)



#---------------------------- Rearranging the final output ---------------------

#------------------------------ Old Approach------------------------
# # Rearranging the order based on connector flow
# # Build a directed graph
# G = nx.DiGraph()
# for edge in final_value:
#     from_node, to_node = edge.split(" ---> ")
#     G.add_edge(from_node.strip(), to_node.strip())
#
# # Perform topological sort
# final_rearrange_order = list(nx.topological_sort(G))
#
# # Rearrange edges according to topological order
# final_rearrange_order_1 = sorted(final_value, key=lambda e: final_rearrange_order.index(e.split(" ---> ")[0]))

# ------------------------------New Approach ----------------------------------------------------

# Build directed graph
G = nx.DiGraph()
for edge in final_value:
    from_node, to_node = edge.split(" ---> ")
    G.add_edge(from_node.strip(), to_node.strip())

# Topological sort of nodes
final_rearrange_order = list(nx.topological_sort(G))

# Create a mapping of node -> index for fast lookup
node_index_map = {node: idx for idx, node in enumerate(final_rearrange_order)}

# Sort edges consistently:
# 1. By topological order of from_node
# 2. Then alphabetically by to_node
final_rearrange_order_1 = sorted(
    final_value,
    key=lambda e: (node_index_map[e.split(" ---> ")[0].strip()], e.split(" ---> ")[1].strip())
)


print("\nfinal_rearrange_order\n")

for idx1 in final_rearrange_order_1:
    print(idx1)

# --------------------------------------------- script for column details -----------------------------------------------

# --------------------------------------------- script for column details -----------------------------------------------

first_component_object_info = []

#Take first flow
first_flow = final_result[0]

print("first_flow",first_flow)

first_flow_left, first_flow_right = [x.strip() for x in first_flow.split('--->')]

print("first_flow_left",first_flow_left)

#Filter all_column_info_1 where FromInstance matches left side of first flow
first_flow_from_instance = [item for item in all_column_info_1 if item.get('FromInstance') == first_flow_left]

print("\nfirst_flow_from_instance\n",first_flow_from_instance)

# ✅ Remove duplicates while preserving order
# Extract only unique (FromField, ToField) pairs
unique_pairs = list({(item['FromField'], item['ToField']) for item in first_flow_from_instance})

print("\nfrom field, to field unique pairs\n",unique_pairs)

#combine all object info with nodes
combine_node_object = dict(zip(all_node_names, all_object_info))

print("combine_node_object",combine_node_object)

#fetch first node object info
first_flow_node_object_info = combine_node_object.get(first_flow_left, [])

print("first_flow_node_object_info",first_flow_node_object_info)


#copy first flow object info
final_object_info_first_flow= first_flow_node_object_info.copy()



#check all unique pairs from first_flow_node_object_info  if that ports already there na, skip that one ..or else append that one
for orgExp, colName in unique_pairs:
    match = next((item for item in first_flow_node_object_info if item.get('orgExp') == orgExp), None)
    if match:
        # skip only if EXACT same (case-sensitive)
        if match['colName'] == colName:
            continue
        # skip if already exists in result
        if any(i['colName'] == colName and i['orgExp'] == orgExp for i in final_object_info_first_flow):
            continue
        # add new one
        new_item = match.copy()
        new_item['colName'] = colName
        new_item['portType'] = 'OUT'  # mark newly added column as OUT
        final_object_info_first_flow.append(new_item)

print("final_object_info_first_flow",final_object_info_first_flow)


# Two component parent nodes if its same, needs to remove one component parent node ...and also column info object info append to the one component

# all_column_info_1 = [{'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_ID', 'ToField': 'BATCH_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SOURCE_FACT_KEY', 'ToField': 'SOURCE_FACT_KEY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESSDATE', 'ToField': 'BUSINESSDATE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESS_DATE_ID', 'ToField': 'BUSINESS_DATE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VERSION_ID', 'ToField': 'VERSION_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WATERFALL_NAME', 'ToField': 'WATERFALL_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_SCHMENM', 'ToField': 'PORTFOLIO_SCHMENM', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_AMT', 'ToField': 'IM_RQRMNT_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_CCY', 'ToField': 'IM_RQRMNT_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_AMT', 'ToField': 'VM_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_CCY', 'ToField': 'VM_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_SGNIND', 'ToField': 'VM_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_AMT', 'ToField': 'GRSS_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_CCY', 'ToField': 'GRSS_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_CCY', 'ToField': 'NET_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_SGNIND', 'ToField': 'NET_NTNL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_QTY', 'ToField': 'GRSS_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_QTY', 'ToField': 'NET_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_AMT', 'ToField': 'NET_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_CCY', 'ToField': 'NET_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SUBMIT_FLAG', 'ToField': 'SUBMIT_FLAG', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WORKFLOW_NAME', 'ToField': 'WORKFLOW_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'MAPPING_NAME', 'ToField': 'MAPPING_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'TARGET_NAME', 'ToField': 'TARGET_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'COLUMN_NAME', 'ToField': 'COLUMN_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SESS_START_TIME', 'ToField': 'SESS_START_TIME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_AMT', 'ToField': 'GRSS_MRKT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_CCY', 'ToField': 'GRSS_MRKT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'SC_EXP_EPOC_GENERATOR', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CAL_TYPE', 'ToField': 'i_CAL_TYPE', 'ToInstanceType': 'SC_LKP_CALENDAR_DIM_BOE'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'i_DATE', 'ToInstanceType': 'SC_LKP_CALENDAR_DIM_BOE'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'MEMBER_MNEMONIC', 'ToField': 'MEMBER_MNEMONIC', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ACCOUNT_TYPE', 'ToField': 'ACCOUNT_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'MIC_CODE', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'HAIR_CUT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'EXCHANGE', 'ToField': 'in_EXCHANGE_MNEMONIC', 'ToInstanceType': 'LKP_EXCHANGE_DIM_CRS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUSINESS_DATE', 'ToField': 'in_DATE', 'ToInstanceType': 'LKP_EXCHANGE_DIM_CRS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'FromField': 'i_STRING_VALUE', 'ToField': 'i_STRING_VALUE', 'ToInstanceType': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'MEMBER_MNEMONIC', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'ISIN', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'NOMINAL_CURR', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'ACCRUED_COUPON', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'unLkpRT_ID1', 'ToField': 'unLkpRT_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'FromField': 'unLkpRT_ACTIVE_Y_N1', 'ToField': 'unLkpRT_ACTIVE_Y_N1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Sequence', 'FromInstance': 'SC_SEQ_BOE_ACCT_POSITIONS_LIVETAB', 'FromField': 'NEXTVAL', 'ToField': 'GENERATED_SEQ', 'ToInstanceType': 'SC_EXP_EPOC_GENERATOR'}, {'FromInstanceType': 'Expression', 'FromInstance': 'SC_EXP_EPOC_GENERATOR', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_ID', 'ToField': 'BATCH_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SOURCE_FACT_KEY', 'ToField': 'SOURCE_FACT_KEY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESSDATE', 'ToField': 'BUSINESSDATE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESS_DATE_ID', 'ToField': 'BUSINESS_DATE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VERSION_ID', 'ToField': 'VERSION_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WATERFALL_NAME', 'ToField': 'WATERFALL_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_SCHMENM', 'ToField': 'PORTFOLIO_SCHMENM', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_AMT', 'ToField': 'IM_RQRMNT_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_CCY', 'ToField': 'IM_RQRMNT_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_AMT', 'ToField': 'VM_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_CCY', 'ToField': 'VM_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_SGNIND', 'ToField': 'VM_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_AMT', 'ToField': 'GRSS_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_CCY', 'ToField': 'GRSS_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_CCY', 'ToField': 'NET_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_SGNIND', 'ToField': 'NET_NTNL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_QTY', 'ToField': 'GRSS_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_QTY', 'ToField': 'NET_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_AMT', 'ToField': 'NET_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_CCY', 'ToField': 'NET_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SUBMIT_FLAG', 'ToField': 'SUBMIT_FLAG', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WORKFLOW_NAME', 'ToField': 'WORKFLOW_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'MAPPING_NAME', 'ToField': 'MAPPING_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'TARGET_NAME', 'ToField': 'TARGET_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'COLUMN_NAME', 'ToField': 'COLUMN_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SESS_START_TIME', 'ToField': 'SESS_START_TIME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_AMT', 'ToField': 'GRSS_MRKT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_CCY', 'ToField': 'GRSS_MRKT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ID1', 'ToField': 'ID1', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY1', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'GROSS_NTNL_AMT', 'ToField': 'GROSS_NTNL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'GROSS_MKT_VAL_AMT', 'ToField': 'GROSS_MKT_VAL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'SC_LKP_CALENDAR_DIM_BOE', 'FromField': 'ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ID', 'ToField': 'ID1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ENTITY', 'ToField': 'ENTITY1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ID1', 'ToField': 'ID1', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ENTITY1', 'ToField': 'ENTITY1', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'O_NET_NTNL_AMT', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'O_VARIATION_MARGIN', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ID', 'ToField': 'ID1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ENTITY', 'ToField': 'ENTITY1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'SC_LKP_CALENDAR_DIM_BOE', 'FromField': 'ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_BATCH_ID', 'ToField': 'in_BATCH_ID', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_TARGET_TABLE_NAME', 'ToField': 'in_TARGET_TABLE_NAME', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_SOURCE_NAME', 'ToField': 'in_SOURCE_NAME', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'unLkpRT_ID1', 'ToField': 'unLkpRT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}]
#
# node_with_object_info = [{'node_name': 'dsJoiner_RTR_ERROR_NORMAL', 'object_info': []}, {'node_name': 'SC_LKP_CALENDAR_DIM_BOE', 'object_info': [{'portType': 'LOOKUP/RETURN/OUTPUT', 'colName': 'ID', 'expTyp': None, 'defaultValue': '2', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '25', 'orgExp': 'NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DESCRIPTION', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '60', 'orgExp': 'DESCRIPTION', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'TYPE', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'CAL_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'CAL_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DAY_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'DAY_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'WEEK_NUMBER', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'WEEK_NUMBER', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'MONTH_NUMBER', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'MONTH_NUMBER', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'MONTH_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'MONTH_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'QUARTER', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'QUARTER', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'YEAR', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'YEAR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'YEAR_MONTH', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '6', 'orgExp': 'YEAR_MONTH', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'YEAR_QUARTER', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '6', 'orgExp': 'YEAR_QUARTER', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'WEEKEND_IND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'WEEKEND_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'LCH_WORKING_DAY_IND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'LCH_WORKING_DAY_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'LCH_HOLIDAY_IND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'LCH_HOLIDAY_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXTERNAL_WORKING_DAY_IND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'EXTERNAL_WORKING_DAY_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXTERNAL_HOLIDAY_IND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'EXTERNAL_HOLIDAY_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'i_CAL_TYPE', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'i_CAL_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'i_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'i_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'EXP_PASS_THROUGH', 'object_info': [{'portType': 'IN/OUT', 'colName': 'ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BATCH_DETAILS_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'EXCHANGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESS_DATE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESS_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'CAL_TYPE', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '10', 'orgExp': " 'LTD_STD' ", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'MEMBER_MNEMONIC', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'MEMBER_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ACCOUNT_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'ACCOUNT_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '35', 'orgExp': "MEMBER_MNEMONIC|| '_' || ACCOUNT_TYPE", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'REPO_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'REPO_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ISIN', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '12', 'orgExp': 'ISIN', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'TRADE_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TRADE_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PDCT_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '35', 'orgExp': "IIF(TRADE_TYPE = 'REPO' ,  ISIN||'_RE',ISIN||'_CB')", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'END_CASH_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'END_CASH_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'CASH_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUY_SELL_IND', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'BUY_SELL_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VARIATION_MARGIN_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'LKP_EXCHANGE_DIM_CRS', 'object_info': [{'portType': 'LOOKUP/RETURN/OUTPUT', 'colName': 'ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '50', 'orgExp': 'NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DESCRIPTION', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '60', 'orgExp': 'DESCRIPTION', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EFFECTIVE_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'EFFECTIVE_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXPIRATION_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'EXPIRATION_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DEFAULT_FUND', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'ENTITY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'in_EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'in_EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'in_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'in_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'object_info': [{'portType': 'OUT', 'colName': 'in_BATCH_ID', 'expTyp': None, 'defaultValue': None, 'dataType': None, 'precision': None, 'orgExp': 'MappingVariable.BATCH_ID', 'scale': None, 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'in_TARGET_TABLE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': None, 'precision': None, 'orgExp': 'MappingVariable.TARGET_NAME', 'scale': None, 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'in_SOURCE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': None, 'precision': None, 'orgExp': 'MappingVariable.SOURCE_NAME', 'scale': None, 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'object_info': [{'portType': 'LOOKUP/OUTPUT', 'colName': 'STRING_VALUE', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '255', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/RETURN/OUTPUT', 'colName': 'unLkpRT_ACTIVE_Y_N1', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '1', 'orgExp': 'ACTIVE_Y_N', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'i_STRING_VALUE', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '255', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'EXPTRANS', 'object_info': [{'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VARIATION_MARGIN', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'AGG_VM', 'object_info': [{'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VARIATION_MARGIN', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'O_VARIATION_MARGIN', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'SUM(VARIATION_MARGIN)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'EXP_ACCT_POSITIONS', 'object_info': [{'portType': 'IN/OUT', 'colName': 'ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BATCH_DETAILS_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BATCH_DETAILS_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'ENTITY_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESSDATE1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESSDATE1', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESS_DATE_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BUSINESS_DATE_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'EXCHANGE_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'EXCHANGE1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PORTFOLIO_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PDCT_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VM_AMT1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'VM_AMT1', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VM_CCY1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'VM_CCY1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'VM_SGNIND1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '15', 'orgExp': "DECODE(SIGN(VM_AMT1),-1,'FALSE','TRUE')", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'NET_NTNL_AMT1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'NET_NTNL_AMT1', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'NET_NTNL_SGNIND1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '15', 'orgExp': "DECODE(SIGN(NET_NTNL_AMT1),-1,'TRUE','FALSE')", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'O_Gross_Ntnl_Amt', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_Gross_Ntnl_Amt', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'DEFAULT_FUND', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'O_GROSS_MKT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_GROSS_MKT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'ENTITY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'MappingVariable.BATCH_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_DETAILS_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'unLkpRT_ID1    ', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SOURCE_FACT_KEY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESSDATE', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESSDATE1', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESS_DATE_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BUSINESS_DATE_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VERSION_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': '1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WATERFALL_NAME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '30', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'double', 'precision': '15', 'orgExp': 'EXCHANGE_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'RCL_H_FIX', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'unLkpRT_ACTIVE_Y_N1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '35', 'orgExp': "IIF(RCL_H_FIX = 'Y',PORTFOLIO_ID1,   IIF(SUBSTR(PORTFOLIO_ID1, 5, 1) = 'H',SUBSTR(PORTFOLIO_ID1, 1, 4) ||   SUBSTR(PORTFOLIO_ID1, 1, 3) || SUBSTR(PORTFOLIO_ID1, 5, 20),PORTFOLIO_ID1))", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_SCHMENM', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '4', 'orgExp': "'POSI'", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PDCT_ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PDCT_ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '18', 'orgExp': '0', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': "'GBP'", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '18', 'orgExp': 'IIF(ISNULL(VM_AMT1),0,ABS(VM_AMT1))', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'VM_CCY1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_SGNIND', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '20', 'orgExp': 'VM_SGNIND1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_Gross_Ntnl_Amt', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'IIF(ISNULL(NET_NTNL_AMT1),0,ABS(NET_NTNL_AMT1))', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_SGNIND', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '20', 'orgExp': 'NET_NTNL_SGNIND1          ', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_QTY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NULL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_QTY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NULL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NULL', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NULL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NULL', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NULL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_SGNIND', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '20', 'orgExp': 'NULL        ', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SUBMIT_FLAG', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'nstring', 'precision': '1', 'orgExp': "'Y'", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'IIF(ISNULL(O_GROSS_MKT_VAL_AMT),0,O_GROSS_MKT_VAL_AMT)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_CCY', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '3', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'v_COUNT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'integer', 'precision': '10', 'orgExp': 'v_COUNT+1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WORKFLOW_NAME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '100', 'orgExp': '$PMWorkflowName', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'MAPPING_NAME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '100', 'orgExp': '$PMMappingName', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'TARGET_NAME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '200', 'orgExp': "'BOE_ACCT_POSITIONS'", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'COLUMN_NAME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'string', 'precision': '20', 'orgExp': "'PDCT'", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SESS_START_TIME', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'date/time', 'precision': '29', 'orgExp': 'SESSSTARTTIME', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'TRADE_TYPE', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TRADE_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'SC_SEQ_BOE_ACCT_POSITIONS_LIVETAB', 'object_info': [{'portType': 'OUT', 'colName': 'NEXTVAL', 'expTyp': None, 'defaultValue': "ERROR('transformation error')", 'dataType': 'bigint', 'precision': '19', 'orgExp': 'NEXTVAL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'CURRVAL', 'expTyp': None, 'defaultValue': "ERROR('transformation error')", 'dataType': 'bigint', 'precision': '19', 'orgExp': 'CURRVAL', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'SC_EXP_EPOC_GENERATOR', 'object_info': [{'portType': 'IN', 'colName': 'GENERATED_SEQ', 'expTyp': None, 'defaultValue': '', 'dataType': 'integer', 'precision': '10', 'orgExp': 'GENERATED_SEQ', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'v_SEQ_LPAD_TO_9', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '9', 'orgExp': "LPAD(GENERATED_SEQ,9,'0')", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'v_EPOC_TIME', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'bigint', 'precision': '19', 'orgExp': "DATE_DIFF(SYSDATE,TO_DATE('01/01/1970 00:00:00', 'DD-MM-YYYY HH24:MI:SS'),'SS')", 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'VARIABLE', 'colName': 'v_CONCATE_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'bigint', 'precision': '19', 'orgExp': 'v_EPOC_TIME||v_SEQ_LPAD_TO_9', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'ID', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'bigint', 'precision': '19', 'orgExp': 'v_CONCATE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'RTR_ERROR_NORMAL', 'object_info': [{'portType': 'IN', 'colName': 'ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'bigint', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'BATCH_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'BATCH_DETAILS_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'SOURCE_FACT_KEY', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'BUSINESSDATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'INPUT.null', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'BUSINESS_DATE_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'VERSION_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'WATERFALL_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '30', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'EXCHANGE', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'EXCHANGE_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'PORTFOLIO_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'PORTFOLIO_SCHMENM', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '4', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'PDCT_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'IM_RQRMNT_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'INPUT.null', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'IM_RQRMNT_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'VM_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'INPUT.null', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'VM_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'VM_SGNIND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_NTNL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'INPUT.null', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_NTNL_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_NTNL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'INPUT.null', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_NTNL_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_NTNL_SGNIND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_DLTA_EQVT_QTY', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_DLTA_EQVT_QTY', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_DLTA_EQVT_VAL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'INPUT.null', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_DLTA_EQVT_VAL_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_DLTA_EQVT_VAL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'INPUT.null', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_DLTA_EQVT_VAL_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'NET_DLTA_EQVT_VAL_SGNIND', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'SUBMIT_FLAG', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'o_ERROR_SEVERITY', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'o_PDCT_VALIDATION', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'o_PDCT_ERROR_MESSAGE', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'o_ERROR_CODE_PDCT', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'WORKFLOW_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'MAPPING_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'TARGET_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'COLUMN_NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'SESS_START_TIME', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'INPUT.null', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_MRKT_VAL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'INPUT.null', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'GRSS_MRKT_VAL_CCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '3', 'orgExp': 'INPUT.null', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'bigint', 'precision': '19', 'orgExp': 'NORMAL.ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.BATCH_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_DETAILS_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SOURCE_FACT_KEY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.SOURCE_FACT_KEY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESSDATE1', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'NORMAL.BUSINESSDATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESS_DATE_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.BUSINESS_DATE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VERSION_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.VERSION_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WATERFALL_NAME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '30', 'orgExp': 'NORMAL.WATERFALL_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.EXCHANGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'NORMAL.EXCHANGE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'NORMAL.PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_SCHMENM1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '4', 'orgExp': 'NORMAL.PORTFOLIO_SCHMENM', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PDCT_ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'NORMAL.PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'NORMAL.IM_RQRMNT_AMT', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.IM_RQRMNT_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'NORMAL.VM_AMT', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.VM_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_SGNIND1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'NORMAL.VM_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NORMAL.GRSS_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.GRSS_NTNL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NORMAL.NET_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.NET_NTNL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_SGNIND1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'NORMAL.NET_NTNL_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_QTY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.GRSS_DLTA_EQVT_QTY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_QTY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'NORMAL.NET_DLTA_EQVT_QTY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NORMAL.GRSS_DLTA_EQVT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.GRSS_DLTA_EQVT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NORMAL.NET_DLTA_EQVT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'NORMAL.NET_DLTA_EQVT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_SGNIND1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'NORMAL.NET_DLTA_EQVT_VAL_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SUBMIT_FLAG1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'NORMAL.SUBMIT_FLAG', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_ERROR_SEVERITY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'NORMAL.o_ERROR_SEVERITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_PDCT_VALIDATION1', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'NORMAL.o_PDCT_VALIDATION', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_PDCT_ERROR_MESSAGE1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'NORMAL.o_PDCT_ERROR_MESSAGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_ERROR_CODE_PDCT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'NORMAL.o_ERROR_CODE_PDCT', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WORKFLOW_NAME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'NORMAL.WORKFLOW_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'MAPPING_NAME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'NORMAL.MAPPING_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'TARGET_NAME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'NORMAL.TARGET_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'COLUMN_NAME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'NORMAL.COLUMN_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SESS_START_TIME1', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'NORMAL.SESS_START_TIME', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_AMT1', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NORMAL.GRSS_MRKT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_CCY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '3', 'orgExp': 'NORMAL.GRSS_MRKT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'bigint', 'precision': '19', 'orgExp': 'DEFAULT1.ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.BATCH_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BATCH_DETAILS_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SOURCE_FACT_KEY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.SOURCE_FACT_KEY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESSDATE2', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'DEFAULT1.BUSINESSDATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'BUSINESS_DATE_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.BUSINESS_DATE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VERSION_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.VERSION_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WATERFALL_NAME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '30', 'orgExp': 'DEFAULT1.WATERFALL_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.EXCHANGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'DEFAULT1.EXCHANGE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'DEFAULT1.PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PORTFOLIO_SCHMENM2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '4', 'orgExp': 'DEFAULT1.PORTFOLIO_SCHMENM', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'PDCT_ID2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'DEFAULT1.PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'DEFAULT1.IM_RQRMNT_AMT', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'IM_RQRMNT_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.IM_RQRMNT_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '18', 'orgExp': 'DEFAULT1.VM_AMT', 'scale': '5', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.VM_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'VM_SGNIND2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'DEFAULT1.VM_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'DEFAULT1.GRSS_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_NTNL_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.GRSS_NTNL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'DEFAULT1.NET_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.NET_NTNL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_SGNIND2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'DEFAULT1.NET_NTNL_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_QTY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.GRSS_DLTA_EQVT_QTY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_QTY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'DEFAULT1.NET_DLTA_EQVT_QTY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'DEFAULT1.GRSS_DLTA_EQVT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_DLTA_EQVT_VAL_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.GRSS_DLTA_EQVT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'DEFAULT1.NET_DLTA_EQVT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '3', 'orgExp': 'DEFAULT1.NET_DLTA_EQVT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_DLTA_EQVT_VAL_SGNIND2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'DEFAULT1.NET_DLTA_EQVT_VAL_SGNIND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SUBMIT_FLAG2', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '1', 'orgExp': 'DEFAULT1.SUBMIT_FLAG', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_ERROR_SEVERITY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'DEFAULT1.o_ERROR_SEVERITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_PDCT_VALIDATION2', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'DEFAULT1.o_PDCT_VALIDATION', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_PDCT_ERROR_MESSAGE2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'DEFAULT1.o_PDCT_ERROR_MESSAGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'o_ERROR_CODE_PDCT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'DEFAULT1.o_ERROR_CODE_PDCT', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'WORKFLOW_NAME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'DEFAULT1.WORKFLOW_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'MAPPING_NAME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '100', 'orgExp': 'DEFAULT1.MAPPING_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'TARGET_NAME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '200', 'orgExp': 'DEFAULT1.TARGET_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'COLUMN_NAME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'DEFAULT1.COLUMN_NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'SESS_START_TIME2', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'DEFAULT1.SESS_START_TIME', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_AMT2', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'DEFAULT1.GRSS_MRKT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GRSS_MRKT_VAL_CCY2', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '3', 'orgExp': 'DEFAULT1.GRSS_MRKT_VAL_CCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'AGG_VARIATION_MARGIN', 'object_info': [{'portType': 'IN/OUT', 'colName': 'ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BATCH_DETAILS_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESS_DATE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESS_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'ENTITY1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'EXCHANGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CALENDER_DIM_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '10', 'orgExp': 'CALENDER_DIM_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'EXCHANGE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'DEFAULT_FUND', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ISIN', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '12', 'orgExp': 'ISIN', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'CASH_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUY_SELL_IND', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'BUY_SELL_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VARIATION_MARGIN_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'O_Variation_Margin_Amt', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'SUM(VARIATION_MARGIN_AMT)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'GROSS_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'GROSS_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'O_Gross_Ntnl_Amt', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'SUM(GROSS_NTNL_AMT)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GROUPBY', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'NET_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'NET_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'O_NET_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'SUM(NET_NTNL_AMT)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'GROSS_MKT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'GROSS_MKT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'O_GROSS_MKT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': 'SUM(GROSS_MKT_VAL_AMT)', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'TRADE_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TRADE_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'dsJoiner_EXP_TRANS', 'object_info': []}, {'node_name': 'JNRTRANS', 'object_info': [{'portType': 'IN/OUT', 'colName': 'ID1', 'expTyp': None, 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BATCH_DETAILS_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESS_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESS_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY1', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'ENTITY1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CALENDER_DIM_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '10', 'orgExp': 'CALENDER_DIM_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'EXCHANGE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'DEFAULT_FUND', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'O_Gross_Ntnl_Amt', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_Gross_Ntnl_Amt', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'O_NET_NTNL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_NET_NTNL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'O_GROSS_MKT_VAL_AMT', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'O_GROSS_MKT_VAL_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'TRADE_TYPE', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TRADE_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'INPUT/OUTPUT/MASTER', 'colName': 'PORTFOLIO_ID_vm', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PORTFOLIO_ID_vm', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'INPUT/OUTPUT/MASTER', 'colName': 'PDCT_ID_vm', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '100', 'orgExp': 'PDCT_ID_vm', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'INPUT/OUTPUT/MASTER', 'colName': 'RCL_MARGINS_CURRENCY_vm', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY_vm', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'INPUT/OUTPUT/MASTER', 'colName': 'CASH_CURR_vm', 'expTyp': None, 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR_vm', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'INPUT/OUTPUT/MASTER', 'colName': 'VARIATION_MARGIN', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'EXP_TRANS', 'object_info': [{'portType': 'IN/OUT', 'colName': 'ID1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'double', 'precision': '15', 'orgExp': 'ID1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BATCH_DETAILS_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '19', 'orgExp': 'BATCH_DETAILS_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY1', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'ENTITY1', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'TRADE_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'TRADE_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'EXCHANGE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CALENDER_DIM_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '10', 'orgExp': 'CALENDER_DIM_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'EXCHANGE_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'DEFAULT_FUND', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ENTITY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PORTFOLIO_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PORTFOLIO_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'PDCT_ID', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '35', 'orgExp': 'PDCT_ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'ISIN', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '12', 'orgExp': 'ISIN', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'CASH_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUY_SELL_IND', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'BUY_SELL_IND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'RCL_MARGINS_CURRENCY', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'RCL_MARGINS_CURRENCY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'VARIATION_MARGIN_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'VARIATION_MARGIN_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'BUSINESS_DATE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'BUSINESS_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'REPO_TYPE', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '20', 'orgExp': 'REPO_TYPE', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'END_CASH_AMT', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'decimal', 'precision': '28', 'orgExp': 'END_CASH_AMT', 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GROSS_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': "IIF(TRADE_TYPE = 'REPO' ,END_CASH_AMT,CASH_AMT)", 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'CASH_CURR', 'expTyp': 'GENERAL', 'defaultValue': '', 'dataType': 'nstring', 'precision': '10', 'orgExp': 'CASH_CURR', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'NET_NTNL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': "IIF(TRADE_TYPE = 'REPO',IIF(BUY_SELL_IND='B',1*END_CASH_AMT,-1*END_CASH_AMT),IIF(BUY_SELL_IND='B', 1*CASH_AMT, -1*CASH_AMT))", 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'GROSS_MKT_VAL_AMT', 'expTyp': 'GENERAL', 'defaultValue': "ERROR('transformation error')", 'dataType': 'decimal', 'precision': '28', 'orgExp': "IIF(TRADE_TYPE = 'REPO',END_CASH_AMT,CASH_AMT) ", 'scale': '10', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'object_info': [{'portType': 'LOOKUP/RETURN/OUTPUT', 'colName': 'unLkpRT_ID1', 'expTyp': None, 'defaultValue': None, 'dataType': 'decimal', 'precision': '19', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'BATCH_ID', 'expTyp': None, 'defaultValue': None, 'dataType': 'double', 'precision': '15', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'TARGET_TABLE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '100', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'FILE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '100', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'STATUS', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '1', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'in_BATCH_ID', 'expTyp': None, 'defaultValue': None, 'dataType': 'double', 'precision': '15', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'in_TARGET_TABLE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '100', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN', 'colName': 'in_SOURCE_NAME', 'expTyp': None, 'defaultValue': None, 'dataType': 'nstring', 'precision': '100', 'orgExp': None, 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]}, {'node_name': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'object_info': [{'portType': 'OUT', 'colName': 'i_STRING_VALUE', 'expTyp': None, 'defaultValue': None, 'dataType': None, 'precision': None, 'orgExp': "'RCL_H_FIX'", 'scale': None, 'ExpConv': None, 'key': None, 'group': None}]}]
#
# duplicate_from_instance = ['SQ_SC_RCL_TRADES ---> EXP_PASS_THROUGH']

rejected_one = duplicate_from_instance[0].split('--->')[1].strip()
# rejected_one = 'EXP_PASS_THROUGH'

rejected_one_object_info= [item for item in node_with_object_info if item.get('node_name') == rejected_one]

print("rejected_one_object_info",rejected_one_object_info)


#final_object_info_first_flow = [{'portType': 'LOOKUP/RETURN/OUTPUT', 'colName': 'ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'NAME', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '50', 'orgExp': 'NAME', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DESCRIPTION', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '60', 'orgExp': 'DESCRIPTION', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EFFECTIVE_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'EFFECTIVE_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'EXPIRATION_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'EXPIRATION_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'DEFAULT_FUND', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '40', 'orgExp': 'DEFAULT_FUND', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'LOOKUP/OUTPUT', 'colName': 'ENTITY', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '20', 'orgExp': 'ENTITY', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'in_EXCHANGE_MNEMONIC', 'expTyp': None, 'defaultValue': '', 'dataType': 'string', 'precision': '10', 'orgExp': 'in_EXCHANGE_MNEMONIC', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'IN/OUT', 'colName': 'in_DATE', 'expTyp': None, 'defaultValue': '', 'dataType': 'date/time', 'precision': '29', 'orgExp': 'in_DATE', 'scale': '9', 'ExpConv': None, 'key': None, 'group': None}, {'portType': 'OUT', 'colName': 'EXCHANGE_ID', 'expTyp': None, 'defaultValue': '', 'dataType': 'decimal', 'precision': '38', 'orgExp': 'ID', 'scale': '0', 'ExpConv': None, 'key': None, 'group': None}]

# Extract list from rejected_one_object_info
rejected_data = rejected_one_object_info[0]['object_info']

# Create a set of (colName, orgExp) pairs already in final_object_info_first_flow
existing_pairs = {(item['colName'], item['orgExp']) for item in final_object_info_first_flow}

# Append only non-duplicate records based on colName + orgExp
for obj in rejected_data:
    key = (obj['colName'], obj['orgExp'])
    if key not in existing_pairs:
        final_object_info_first_flow.append(obj)
        existing_pairs.add(key)  # update set to prevent future duplicates

print("✅ Final merged list length:", len(final_object_info_first_flow))

# --- object info added successfully
# --- column info needs to add here

rejected_one_object_info = [
    record
    for record in all_column_info_1
    if record.get("ToInstanceType") == rejected_one
]

# rejected_one_from_instance_1 = rejected_one_from_instance[0]

print("rejected_one_from_instance_1",rejected_one_object_info)

# node_with_column_info = [{'node_name': 'dsJoiner_RTR_ERROR_NORMAL', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_ID', 'ToField': 'BATCH_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SOURCE_FACT_KEY', 'ToField': 'SOURCE_FACT_KEY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESSDATE', 'ToField': 'BUSINESSDATE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESS_DATE_ID', 'ToField': 'BUSINESS_DATE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VERSION_ID', 'ToField': 'VERSION_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WATERFALL_NAME', 'ToField': 'WATERFALL_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_SCHMENM', 'ToField': 'PORTFOLIO_SCHMENM', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_AMT', 'ToField': 'IM_RQRMNT_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_CCY', 'ToField': 'IM_RQRMNT_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_AMT', 'ToField': 'VM_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_CCY', 'ToField': 'VM_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_SGNIND', 'ToField': 'VM_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_AMT', 'ToField': 'GRSS_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_CCY', 'ToField': 'GRSS_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_CCY', 'ToField': 'NET_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_SGNIND', 'ToField': 'NET_NTNL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_QTY', 'ToField': 'GRSS_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_QTY', 'ToField': 'NET_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_AMT', 'ToField': 'NET_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_CCY', 'ToField': 'NET_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SUBMIT_FLAG', 'ToField': 'SUBMIT_FLAG', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WORKFLOW_NAME', 'ToField': 'WORKFLOW_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'MAPPING_NAME', 'ToField': 'MAPPING_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'TARGET_NAME', 'ToField': 'TARGET_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'COLUMN_NAME', 'ToField': 'COLUMN_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SESS_START_TIME', 'ToField': 'SESS_START_TIME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_AMT', 'ToField': 'GRSS_MRKT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_CCY', 'ToField': 'GRSS_MRKT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'SC_EXP_EPOC_GENERATOR', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}]}, {'node_name': 'SC_LKP_CALENDAR_DIM_BOE', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CAL_TYPE', 'ToField': 'i_CAL_TYPE', 'ToInstanceType': 'SC_LKP_CALENDAR_DIM_BOE'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'i_DATE', 'ToInstanceType': 'SC_LKP_CALENDAR_DIM_BOE'}]}, {'node_name': 'EXP_PASS_THROUGH', 'column_info': [{'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'MEMBER_MNEMONIC', 'ToField': 'MEMBER_MNEMONIC', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ACCOUNT_TYPE', 'ToField': 'ACCOUNT_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'MIC_CODE', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_PASS_THROUGH'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'HAIR_CUT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_PASS_THROUGH'}]}, {'node_name': 'LKP_EXCHANGE_DIM_CRS', 'column_info': [{'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'EXCHANGE', 'ToField': 'in_EXCHANGE_MNEMONIC', 'ToInstanceType': 'LKP_EXCHANGE_DIM_CRS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES', 'FromField': 'BUSINESS_DATE', 'ToField': 'in_DATE', 'ToInstanceType': 'LKP_EXCHANGE_DIM_CRS'}]}, {'node_name': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'column_info': [{'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}]}, {'node_name': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'FromField': 'i_STRING_VALUE', 'ToField': 'i_STRING_VALUE', 'ToInstanceType': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}]}, {'node_name': 'EXPTRANS', 'column_info': [{'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'MEMBER_MNEMONIC', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'ISIN', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'NOMINAL_CURR', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXPTRANS'}, {'FromInstanceType': 'Source Qualifier', 'FromInstance': 'SQ_SC_RCL_TRADES_VM', 'FromField': 'ACCRUED_COUPON', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'EXPTRANS'}]}, {'node_name': 'AGG_VM', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'AGG_VM'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXPTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'AGG_VM'}]}, {'node_name': 'EXP_ACCT_POSITIONS', 'column_info': [{'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'unLkpRT_ID1', 'ToField': 'unLkpRT_ID1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'FromField': 'unLkpRT_ACTIVE_Y_N1', 'ToField': 'unLkpRT_ACTIVE_Y_N1', 'ToInstanceType': 'EXP_ACCT_POSITIONS'}]}, {'node_name': 'SC_SEQ_BOE_ACCT_POSITIONS_LIVETAB', 'column_info': []}, {'node_name': 'SC_EXP_EPOC_GENERATOR', 'column_info': [{'FromInstanceType': 'Sequence', 'FromInstance': 'SC_SEQ_BOE_ACCT_POSITIONS_LIVETAB', 'FromField': 'NEXTVAL', 'ToField': 'GENERATED_SEQ', 'ToInstanceType': 'SC_EXP_EPOC_GENERATOR'}]}, {'node_name': 'RTR_ERROR_NORMAL', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'SC_EXP_EPOC_GENERATOR', 'FromField': 'ID', 'ToField': 'ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_ID', 'ToField': 'BATCH_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SOURCE_FACT_KEY', 'ToField': 'SOURCE_FACT_KEY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESSDATE', 'ToField': 'BUSINESSDATE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'BUSINESS_DATE_ID', 'ToField': 'BUSINESS_DATE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VERSION_ID', 'ToField': 'VERSION_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WATERFALL_NAME', 'ToField': 'WATERFALL_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PORTFOLIO_SCHMENM', 'ToField': 'PORTFOLIO_SCHMENM', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_AMT', 'ToField': 'IM_RQRMNT_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'IM_RQRMNT_CCY', 'ToField': 'IM_RQRMNT_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_AMT', 'ToField': 'VM_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_CCY', 'ToField': 'VM_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'VM_SGNIND', 'ToField': 'VM_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_AMT', 'ToField': 'GRSS_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_NTNL_CCY', 'ToField': 'GRSS_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_CCY', 'ToField': 'NET_NTNL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_NTNL_SGNIND', 'ToField': 'NET_NTNL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_QTY', 'ToField': 'GRSS_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_QTY', 'ToField': 'NET_DLTA_EQVT_QTY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToField': 'GRSS_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToField': 'GRSS_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_AMT', 'ToField': 'NET_DLTA_EQVT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_CCY', 'ToField': 'NET_DLTA_EQVT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToField': 'NET_DLTA_EQVT_VAL_SGNIND', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SUBMIT_FLAG', 'ToField': 'SUBMIT_FLAG', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'WORKFLOW_NAME', 'ToField': 'WORKFLOW_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'MAPPING_NAME', 'ToField': 'MAPPING_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'TARGET_NAME', 'ToField': 'TARGET_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'COLUMN_NAME', 'ToField': 'COLUMN_NAME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'SESS_START_TIME', 'ToField': 'SESS_START_TIME', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_AMT', 'ToField': 'GRSS_MRKT_VAL_AMT', 'ToInstanceType': 'RTR_ERROR_NORMAL'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_ACCT_POSITIONS', 'FromField': 'GRSS_MRKT_VAL_CCY', 'ToField': 'GRSS_MRKT_VAL_CCY', 'ToInstanceType': 'RTR_ERROR_NORMAL'}]}, {'node_name': 'AGG_VARIATION_MARGIN', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ID1', 'ToField': 'ID1', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY1', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'GROSS_NTNL_AMT', 'ToField': 'GROSS_NTNL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'GROSS_MKT_VAL_AMT', 'ToField': 'GROSS_MKT_VAL_AMT', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_TRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'AGG_VARIATION_MARGIN'}]}, {'node_name': 'dsJoiner_EXP_TRANS', 'column_info': [{'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'SC_LKP_CALENDAR_DIM_BOE', 'FromField': 'ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ID', 'ToField': 'ID1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ENTITY', 'ToField': 'ENTITY1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_TRANS'}]}, {'node_name': 'JNRTRANS', 'column_info': [{'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ID1', 'ToField': 'ID1', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'ENTITY1', 'ToField': 'ENTITY1', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'O_NET_NTNL_AMT', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VARIATION_MARGIN', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR_vm', 'ToInstanceType': 'JNRTRANS'}, {'FromInstanceType': 'Aggregator', 'FromInstance': 'AGG_VM', 'FromField': 'O_VARIATION_MARGIN', 'ToField': 'VARIATION_MARGIN', 'ToInstanceType': 'JNRTRANS'}]}, {'node_name': 'EXP_TRANS', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ID', 'ToField': 'ID1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ENTITY', 'ToField': 'ENTITY1', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'EXCHANGE', 'ToField': 'EXCHANGE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'SC_LKP_CALENDAR_DIM_BOE', 'FromField': 'ID', 'ToField': 'CALENDER_DIM_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ID', 'ToField': 'EXCHANGE_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Lookup Procedure', 'FromInstance': 'LKP_EXCHANGE_DIM_CRS', 'FromField': 'ENTITY', 'ToField': 'ENTITY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'ISIN', 'ToField': 'ISIN', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_AMT', 'ToField': 'CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUY_SELL_IND', 'ToField': 'BUY_SELL_IND', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'RCL_MARGINS_CURRENCY', 'ToField': 'RCL_MARGINS_CURRENCY', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'VARIATION_MARGIN_AMT', 'ToField': 'VARIATION_MARGIN_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESS_DATE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'REPO_TYPE', 'ToField': 'REPO_TYPE', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'END_CASH_AMT', 'ToField': 'END_CASH_AMT', 'ToInstanceType': 'EXP_TRANS'}, {'FromInstanceType': 'Expression', 'FromInstance': 'EXP_PASS_THROUGH', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'EXP_TRANS'}]}, {'node_name': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'column_info': [{'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_BATCH_ID', 'ToField': 'in_BATCH_ID', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_TARGET_TABLE_NAME', 'ToField': 'in_TARGET_TABLE_NAME', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}, {'FromInstanceType': 'Expression', 'FromInstance': 'DSExp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'in_SOURCE_NAME', 'ToField': 'in_SOURCE_NAME', 'ToInstanceType': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0'}]}, {'node_name': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1', 'column_info': [{'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ID1', 'ToField': 'ID', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BATCH_DETAILS_ID', 'ToField': 'BATCH_DETAILS_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY', 'ToField': 'ENTITY_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'BUSINESS_DATE', 'ToField': 'BUSINESSDATE1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CALENDER_DIM_ID', 'ToField': 'BUSINESS_DATE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_ID', 'ToField': 'EXCHANGE_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PORTFOLIO_ID', 'ToField': 'PORTFOLIO_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'PDCT_ID', 'ToField': 'PDCT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'VARIATION_MARGIN', 'ToField': 'VM_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'RCL_MARGINS_CURRENCY_vm', 'ToField': 'VM_CCY1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_NET_NTNL_AMT', 'ToField': 'NET_NTNL_AMT1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_Gross_Ntnl_Amt', 'ToField': 'O_Gross_Ntnl_Amt', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'EXCHANGE_MNEMONIC', 'ToField': 'EXCHANGE_MNEMONIC', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'CASH_CURR', 'ToField': 'CASH_CURR', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'DEFAULT_FUND', 'ToField': 'DEFAULT_FUND', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'O_GROSS_MKT_VAL_AMT', 'ToField': 'O_GROSS_MKT_VAL_AMT', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'ENTITY1', 'ToField': 'ENTITY', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Joiner', 'FromInstance': 'JNRTRANS', 'FromField': 'TRADE_TYPE', 'ToField': 'TRADE_TYPE', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}, {'FromInstanceType': 'Lookup', 'FromInstance': 'DSUnLkp_SC_LKP_BATCH_DETAILS_ID_EXP_ACCT_POSITIONS_0', 'FromField': 'unLkpRT_ID1', 'ToField': 'unLkpRT_ID1', 'ToInstanceType': 'DSExp_SC_LKP_APPLICATION_VARIABLES_BOE_FX_HAIRCUT_EXP_ACCT_POSITIONS_1'}]}]
#
# first_flow_left = "LKP_EXCHANGE_DIM_CRS"

# Fetch column info only for matching node
first_flow_column_info = []

for node in node_with_column_info:
    if node['node_name'] == first_flow_left:
        first_flow_column_info.extend(node.get('column_info', []))

print("matching_columns",first_flow_column_info)

# Create a set of existing (FromField, ToField) pairs in first_flow_column_info
existing_pairs = {(col['FromField'], col['ToField']) for col in first_flow_column_info}

# Append only those items from rejected_one_object_info that don't have the same FromField and ToField
for item in rejected_one_object_info:
    if (item['FromField'], item['ToField']) not in existing_pairs:
        first_flow_column_info.append(item)
        # Update the set so we don't append duplicates in future iterations
        existing_pairs.add((item['FromField'], item['ToField']))

# Also remove 'ToInstanceType' from existing items
for col in first_flow_column_info:
    col.pop('ToInstanceType', None)

# Result
print("updated first_flow_column_info",first_flow_column_info)




#Get FromInstanceType for first_flow_left
first_flow_instance_type = None
for node in node_with_transtype:
    if node.startswith(first_flow_left + "--->"):
        first_flow_instance_type = node.split("--->")[1]
        break
print("first_flow_instance_type",first_flow_instance_type)

if first_flow_instance_type == 'Expression':
    #Build output list
    next_comp_column_info = [
        {
            "FromInstanceType": first_flow_instance_type,
            "FromInstance": first_flow_left,
            "FromField": obj['colName'],
            "ToField": obj['colName']
        }
        for obj in final_object_info_first_flow
    ]

    print("next_comp_column_info",next_comp_column_info)

    first_component_object_info.append({
        "flow": first_flow,
        "from_node": first_flow_left,
        "from_node_object_info": final_object_info_first_flow,
        "to_node": first_flow_right,
        "to_node_column_info": next_comp_column_info
    })

else:
    #Build output list
    next_comp_column_info = [
        {
            "FromInstanceType": first_flow_instance_type,
            "FromInstance": first_flow_left,
            "FromField": obj['orgExp'],
            "ToField": obj['colName']
        }
        for obj in final_object_info_first_flow
    ]

    first_component_object_info.append({
        "flow": first_flow,
        "from_node": first_flow_left,
        "from_node_object_info": final_object_info_first_flow,
        "to_node": first_flow_right,
        "to_node_column_info": next_comp_column_info
    })


#-------------------------------- iteration logic start -------------------------------------------

previous_object_info = final_object_info_first_flow.copy()
print("previous_object_info",previous_object_info)

final_object_info_all_flows = []

for idx,flow in enumerate(final_result):

    if idx ==0:
        continue

    from_node, to_node = [x.strip() for x in flow.split('--->')]

    print("\nprocessing flow",flow)

    #get next node object info
    current_node_object_info = combine_node_object.get(from_node, [])

    print("current_node_object_info",current_node_object_info)

    # Step 1: filter valid ports from previous_object_info
    prev_ports = [
        item for item in previous_object_info
        if item.get('portType') in ('IN/OUT', 'OUT', 'LOOKUP/OUTPUT')
    ]

    print("prev_ports",prev_ports)

    # Step 2: filter valid ports from current_node_object_info
    current_ports = [
        item for item in current_node_object_info
        if item.get('portType') in ('IN/OUT', 'OUT', 'LOOKUP/OUTPUT')
    ]

    print("current_ports", current_ports)

    current_colnames = {item['colName'] for item in current_ports}

    print("current_colnames",current_colnames)

    # Step 4: add missing ones from previous_object_info
    for item in prev_ports:
        if item['colName'] not in current_colnames:
            new_item = item.copy()
            # print("new_item",new_item)
            new_item['orgExp'] = new_item['colName']
            new_item['portType'] = 'IN/OUT'  # force to IN/OUT when appending
            current_node_object_info.append(new_item)

    print("updated current_node_object_info",current_node_object_info)

    # Filter all_column_info_1 where FromInstance matches left side of first flow
    current_flow_from_instance = [item for item in all_column_info_1 if item.get('FromInstance') == from_node]

    print("\nsecond_flow_from_instance\n", current_flow_from_instance)

    # ✅ Remove duplicates while preserving order
    # Extract only unique (FromField, ToField) pairs
    unique_pairs_2 = list({(item['FromField'], item['ToField']) for item in current_flow_from_instance})

    print("\nfrom field, to field unique pairs\n", unique_pairs_2)


    # OLD APPROACH

    # # check all unique pairs from first_flow_node_object_info  if that ports already there na, skip that one ..or else append that one
    # for orgExp, colName in unique_pairs_2:
    #     match = next((item for item in current_ports if item.get('orgExp') == orgExp), None)
    #     if match:
    #         # skip only if EXACT same (case-sensitive)
    #         if match['colName'] == colName:
    #             continue
    #         # skip if already exists in result
    #         if any(i['colName'] == colName and i['orgExp'] == orgExp for i in current_node_object_info):
    #             continue
    #         # add new one
    #         new_item = match.copy()
    #         new_item['colName'] = colName
    #         new_item['portType'] = 'OUT'  # mark newly added column as OUT
    #         # print("new_item",new_item['colName'],new_item['orgExp'])
    #         # current_node_object_info.append(new_item)

    #  New approach - whatever columns(orgExp) are there from unique_pairs_2 that columns - wants to remove from  current_node_object_info
    # and to add next node column info

    # collect all orgExp values from unique_pairs_2
    # orgexp_to_remove = {orgExp for orgExp, _ in unique_pairs_2}
    #
    # print("original expression to remove",orgexp_to_remove)
    #
    # # remove those from current_ports
    # current_node_object_info = [item for item in current_node_object_info if item.get('orgExp') not in orgexp_to_remove]

    print(" updated version 2 current_node_object_info", current_node_object_info)

    # filtered_list = [item for item in current_node_object_info if item['portType'] in ('OUT', 'IN/OUT')]

    filtered_list = [item for item in current_node_object_info if item['portType'] == 'IN/OUT']

    print("filtered_list",filtered_list)

    print("to_node_name",to_node)

    # inbetween one new update:

    instance_type = None
    for node in node_with_transtype:
        if node.startswith(from_node + "--->"):
            instance_type = node.split("--->")[1]
            break
    print("instance_type",instance_type)

    #OLD APPROACH : Unique pair values appennd into object info ..
    # if instance_type == "Expression":
    #     next_comp_column_info = [
    #         {
    #             "FromInstanceType": instance_type,
    #             "FromInstance": from_node,
    #             "FromField": obj['colName'],
    #             "ToField": obj['colName']
    #         }
    #         for obj in filtered_list
    #     ]
    #
    #
    #
    #     # ✅ STORE results for this iteration
    #     final_object_info_all_flows.append({
    #         "flow": flow,
    #         "from_node": from_node,
    #         "from_node_object_info": current_node_object_info,
    #         "to_node": to_node,
    #         "to_node_column_info": next_comp_column_info
    #     })
    #
    # else:
    #     # Build output list
    #     next_comp_column_info = [
    #         {
    #             "FromInstanceType": instance_type,
    #             "FromInstance": from_node,
    #             "FromField": obj['orgExp'],
    #             "ToField": obj['colName']
    #         }
    #         for obj in filtered_list
    #     ]
    #
    # print("next_comp_column_info",next_comp_column_info)
    #
    # # ✅ STORE results for this iteration
    # final_object_info_all_flows.append({
    #     "flow": flow,
    #     "from_node": from_node,
    #     "from_node_object_info": current_node_object_info,
    #     "to_node": to_node,
    #     "to_node_column_info": next_comp_column_info
    # })

    # new approach - Unique values remove from object info and append into te column info

    # Build output list
    next_comp_column_info = [
        {
            "FromInstanceType": instance_type,
            "FromInstance": from_node,
            "FromField": obj['orgExp'],
            "ToField": obj['colName']
        }
        for obj in filtered_list
    ]

    # append unique pair values in column info

    unique_pair_value_structure = [
        {
            "FromInstanceType": instance_type,
            "FromInstance": from_node,
            "FromField": from_field,
            "ToField": to_field
        }
        for from_field, to_field in unique_pairs_2
    ]

    next_comp_column_info.extend(unique_pair_value_structure)

    # For that last iteration column info content
    #------------------------------start------------------------------------------
    # ✅ NEW: If this is the last flow, filter next_comp_column_info using matching_node
    if idx == len(final_result) - 1:
        # Fetch matching node
        matching_node = next(
            (node for node in node_with_object_info if node["node_name"] == to_node),
            None
        )
        print("matching_node", matching_node)

        if matching_node:
            # Filter for portType 'IN' or 'IN/OUT'
            filtered_object_info = [
                obj for obj in matching_node['object_info']
                if obj['portType'] in ('IN', 'IN/OUT')
            ]
            print("filtered_object_info", filtered_object_info)

            # Create set of colNames
            colnames_set = {obj['colName'] for obj in filtered_object_info}

            # Filter next_comp_column_info based on ToField
            next_comp_column_info = [
                item for item in next_comp_column_info
                if item['ToField'] in colnames_set
            ]
    # ------------------------------end------------------------------------------

    # ✅ STORE results for this iteration
    final_object_info_all_flows.append({
        "flow": flow,
        "from_node": from_node,
        "from_node_object_info": current_node_object_info,
        "to_node": to_node,
        "to_node_column_info": next_comp_column_info
    })

    print("testing before object info added",current_node_object_info)

    current_node_object_info.extend([{'portType': 'IN/OUT',
                                     'colName': to_field,
                                     'expTyp': "GENERAL",
                                     'defaultValue': '',
                                     'dataType': 'integer',
                                     'precision': '10',
                                     'orgExp': to_field,
                                     'scale': '0',
                                     'ExpConv': None,
                                     'key': None,
                                     'group': None} for from_field, to_field in unique_pairs_2])

    print("testing object info added",current_node_object_info)

    previous_object_info = current_node_object_info

    print("next_comp_column_info",next_comp_column_info)

# ✅ Final collected list
print("\n\n==== FINAL RESULT ====\n")
for item in final_object_info_all_flows:
    print(item)

# ✅ Final collected list
print("\n\n==== FINAL RESULT ====\n")
for item in first_component_object_info:
    print(item)

first_component_object_info.extend(final_object_info_all_flows)

# first_component_object_info.append([final_column_info_first_flow])

# ✅ Final collected list
print("\n\n==== FINAL RESULTTT ====\n")
for item in first_component_object_info:
    print(item)

existing_node_object_column_info = []

for node_name, obj_info, col_info in zip(all_node_names, all_object_info, all_columns_info):
    existing_node_object_column_info.append({
        "from_node": node_name,
        "from_node_object_info": obj_info,
        "from_node_column_info": col_info
    })

print("\n==== existing_node_object_column_info ====\n")
# Filter out nodes that start with "dsJoiner"
filtered_node_object_column_info = [
    item for item in existing_node_object_column_info
    if not item["from_node"].startswith("dsJoiner")
]

# ✅ Print the filtered result
for item in filtered_node_object_column_info:
    print(item)
# rearranging our final merge result (first_component_object_info) like existing_node_object_column_info

final_rearrange_code = []

# Step 1: Collect ordered unique nodes
nodes = []
for item in first_component_object_info:
    nodes.append(item["from_node"])
    nodes.append(item["to_node"])

unique_nodes = []
for n in nodes:
    if n not in unique_nodes:
        unique_nodes.append(n)

# Step 2: Rearrange object info & column info
for idx, node in enumerate(unique_nodes):
    from_node_object_info = []
    from_node_column_info = []

    # Get current node's object info
    node_item_from = next((i for i in first_component_object_info if i["from_node"] == node), None)
    # Get previous node's column info
    prev_node_item_to = next((i for i in first_component_object_info if i["to_node"] == node), None)

    # First node
    if idx == 0:
        if node_item_from:
            from_node_object_info = node_item_from.get("from_node_object_info", [])
        from_node_column_info = []

    # Middle nodes
    elif idx < len(unique_nodes) - 1:
        if node_item_from:
            from_node_object_info = node_item_from.get("from_node_object_info", [])
        if prev_node_item_to:
            from_node_column_info = prev_node_item_to.get("to_node_column_info", [])

    # Last node
    else:
        from_node_object_info = []
        if prev_node_item_to:
            from_node_column_info = prev_node_item_to.get("to_node_column_info", [])

    final_rearrange_code.append({
        "from_node": node,
        "from_node_object_info": from_node_object_info,
        "from_node_column_info": from_node_column_info
    })

print("final_rearrange_code",final_rearrange_code)



# ✅ Print result
# print("ffffffffffff",final_rearrange_code)

# first flow column info append into the final code
# Merge preserving order and keeping duplicates as in expected output
final_rearrange_code[0]['from_node_column_info'] = first_flow_column_info.copy()

# Append any remaining entries that have unique ToField not already included
existing_to_fields = {col['ToField'] for col in final_rearrange_code[0]['from_node_column_info']}

for col in first_flow_column_info:
    if col['ToField'] not in existing_to_fields:
        final_rearrange_code[0]['from_node_column_info'].append(col)

# Output
print("fffff",final_rearrange_code)

# #✅ Print result
# print("ffffffffffff",final_rearrange_code)


# ================================== final_output_node_object_column_info like existing_node_object_column_info================
print("\n================================== final_output_node_object_column_info like existing_node_object_column_info================\n")
for idx2 in final_rearrange_code:
    print(idx2)


#----------------------------------------------------------------------------

A = filtered_node_object_column_info
B = final_rearrange_code

# Merge B into A as before
B_dict = {item['from_node']: item for item in B}

# Create a new variable to store the final result
final_jsson_code = []

for a_item in A:
    from_node = a_item['from_node']
    updated_item = a_item.copy()  # Copy original data to preserve A
    if from_node in B_dict:
        b_item = B_dict[from_node]

        # Update from_node_object_info if B has values
        if b_item.get('from_node_object_info'):
            updated_item['from_node_object_info'] = b_item['from_node_object_info']

        # Update from_node_column_info if B has values
        if b_item.get('from_node_column_info'):
            updated_item['from_node_column_info'] = b_item['from_node_column_info']

    final_jsson_code.append(updated_item)


key_mapping = {
    "from_node": "node_name",
    "from_node_object_info": "object_info",
    "from_node_column_info": "column_info"
}

# Rename keys
renamed_final_json_code = [
    {key_mapping.get(k, k): v for k, v in item.items()}
    for item in final_jsson_code
]

print("final_jsson_code")

for ids in renamed_final_json_code:
    print(ids)


#--------------------- dump into the json file------------------------

# Convert list to dict for faster lookups
# Convert list to dict for faster lookups
node_update_map = {entry["node_name"]: entry for entry in renamed_final_json_code}

# Replace matching transformation data in JSON
for job_entry in data.get("jobsList", []):
    for transform_entry in job_entry.get("transformationsList", []):
        trans_name = transform_entry.get("nodeName")
        print("Processing:", trans_name)

        if trans_name in node_update_map:
            updated_entry = node_update_map[trans_name]
            print("Matched update for:", trans_name)

            # ✅ Replace only if updated entry is not empty, else keep existing
            if updated_entry.get("object_info"):
                transform_entry["objectInfo"] = updated_entry["object_info"]
                print("transform_entry",transform_entry)
            # else keep existing

            if updated_entry.get("column_info"):
                transform_entry["columnInfo"] = updated_entry["column_info"]

                # Update parentNodes from FromInstance in column_info (take first value)
                parentnodes = next(
                    (col.get("FromInstance") for col in updated_entry["column_info"] if col.get("FromInstance")), None)
                transform_entry["parentNodes"] = parentnodes
                print(transform_entry["parentNodes"])

                # # Update transType from FromInstanceType in column_info (take first value)
                # transtype = next((col.get("FromInstanceType") for col in updated_entry["column_info"] if
                #                   col.get("FromInstanceType")), None)
                # transform_entry["transType"] = transtype
                # print(transform_entry["transType"])

            # else keep existing

# remove dsjoiner part

# Loop through each job in jobsList
for job_entry in data.get("jobsList", []):
    # Filter out any transformations where nodeName starts with "dsJoiner"
    original_trans_list = job_entry.get("transformationsList", [])
    filtered_trans_list = [
        trans for trans in original_trans_list
        if not trans.get("nodeName", "").startswith("dsJoiner")
    ]
    job_entry["transformationsList"] = filtered_trans_list

# ✅ Store final result in variable
final_transformation_json = data

# ✅ Save back to the same file (overwrite)
with open(r"C:\Users\SSLTP11515\Downloads\new_fle_2.json", "w") as f:
    json.dump(data, f, indent=4)

print("✅ JSON file successfully updated!")











































