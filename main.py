connector_transformations_lookup_procedure = [
    [], [], [], [], [], [], [], [], [], [],
    [
        '# Transformation  - LKP_BenchmarkJobControlId - Lookup Source\n LKP_BenchmarkJobControlId_lkp_source = f"""SELECT Id,ExternalKey FROM Stg.FIBenchmarkJobControlIdentity WHERE DataSetId=\'$$DataSetId\'""" ',
        'LKP_BenchmarkJobControlId_lkp_source_input = LKP_BenchmarkJobControlId_lkp_source.groupBy("ExternalKey").agg(first("Id").alias("Id"))',
        '# Transformation - LKP_BenchmarkJobControlId\nEXP_Get_ExternalKey_input = EXP_Get_ExternalKey.select(col(\'o_new_ExternalKey\').alias(\'in_ExternalKey\'),col("jkey"))\n',
        "LKP_BenchmarkJobControlId =  LKP_BenchmarkJobControlId_lkp_source_input.join(EXP_Get_ExternalKey_input, ((LKP_BenchmarkJobControlId_lkp_source_input['ExternalKey'] == EXP_Get_ExternalKey_input['in_ExternalKey'])), how='left').select(LKP_BenchmarkJobControlId_lkp_source_input['Id'], LKP_BenchmarkJobControlId_lkp_source_input['ExternalKey'], EXP_Get_ExternalKey_input['in_ExternalKey'],EXP_Get_ExternalKey_input['jkey'])  "
    ],
    [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], []
]

# 🔹 Flatten the nested structure
flat_content = []
for block in connector_transformations_lookup_procedure:
    if isinstance(block, (list, tuple)):
        flat_content.extend(block)
    else:
        flat_content.append(block)

# 🔹 Clean each line and join with newlines
final_text = "\n".join(s.strip() for s in flat_content if s)

# 🔹 Write to file (optional)
with open("lookup_output.py", "w") as f:
    f.write(final_text)

print(final_text)
