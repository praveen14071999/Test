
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

    # Source Qualifier - SQ_RIM_Benchmark_Benchmark_list
query = """with jobs_type as ( select 'Security' as Job,2 as JobOrder union select 'Price' as Job, 3 as JobOrder union select 'Analytics' as Job, 4 as JobOrder ), family_type as ( select distinct Date,'' as id,FamilyCode,'' as FileId,'' as FileName from SOAETLStaging.stg.RIM_Benchmark_List where status='New' and FamilyCode !='BLEND' ) --BenchmarkList job select distinct Date,'' as id,'' as FamilyCode,'' Portfolio,'' as Benchmark,'Benchmark List' as Job ,1 JobOrder,File_Id as FileId,(select FILE_NAME from SOAETLStaging.stg.RIM_Benchmark_File_Audit where id=File_Id) as FileName from SOAETLStaging.stg.RIM_Benchmark_List where status='New' union --Security,Price,Analytics job select Date,'' as id,FamilyCode,'' Portfolio,'' as Benchmark,Job,JobOrder,'' as FileId,'' as FileName from jobs_type cross join family_type union --Benchmark job select Date,id,FamilyCode,'' Portfolio,BenchmarkCode as Benchmark,'Benchmark' as Job ,5 JobOrder,'' as FileId,'' as FileName from SOAETLStaging.stg.RIM_Benchmark_List where status='New' union --Benchmark Portfolio Calculation job select Date,'' as id,FamilyCode,'' Portfolio,BenchmarkCode as Benchmark,'Benchmark Portfolio Calculation' as Job ,6 JobOrder,'' as FileId,'' as FileName from SOAETLStaging.stg.RIM_Benchmark_List where status='New'""" 
SQ_RIM_Benchmark_Benchmark_list = spark.createDataFrame([], StructType([
    StructField('Date', StringType(), True),
    StructField('StgId', IntegerType(), True),
    StructField('FamilyCode', StringType(), True),
    StructField('Portfolio', StringType(), True),
    StructField('Benchmark', StringType(), True),
    StructField('Job', StringType(), True),
    StructField('JobOrder', IntegerType(), True),
    StructField('FileId', IntegerType(), True),
    StructField('FileName', StringType(), True),
    StructField('jkey', IntegerType(), True)
]))

DataSetId = ''
Username = ''
stage_record_filtr = ''

# Transformation - SRT_Job
SQ_RIM_Benchmark_Benchmark_list_input = SQ_RIM_Benchmark_Benchmark_list.select(col('JobOrder'), col('FamilyCode'), col('Portfolio'), col('Date'), col('Benchmark'), col('Job'), col('StgId'),col("jkey"))



SRT_Job = SQ_RIM_Benchmark_Benchmark_list_input.orderBy(['Date', 'FamilyCode', 'Portfolio', 'Benchmark', 'JobOrder'], ascending=[True, True, True, True, True])

# Transformation - EXP_Get_ExternalKey
SRT_Job_input = SRT_Job.select(col('Date'), col('FamilyCode'), col('Portfolio'), col('Benchmark'), col('Job'), col('JobOrder'), col('StgId'),col("jkey"))



EXP_Get_ExternalKey = SRT_Job_input.withColumn("o_ExternalKey", concat(date_format(to_date(col('Date').substr(1, 10), 'yyyy-MM-dd'), 'yyyyMMdd'), (lit('|')), col('Job'), (lit('|')), col('FamilyCode'), (lit('|')), (col('Portfolio')), (lit('|')), col('Benchmark')))

# Transformation  - LKP_BenchmarkJobControlId 
 
LKP_BenchmarkJobControlId_lkp_source = spark.createDataFrame([], StructType([
    StructField('NewLookupRow', IntegerType(), True),
    StructField('Id', IntegerType(), True),
    StructField('ExternalKey', StringType(), True),
    StructField('in_ExternalKey', StringType(), True)
]))
LKP_BenchmarkJobControlId_lkp_source_input = LKP_BenchmarkJobControlId_lkp_source.groupBy("ExternalKey").agg(first("Id").alias("Id"))

# Transformation - LKP_BenchmarkJobControlId
EXP_Get_ExternalKey_input = EXP_Get_ExternalKey.select(col('o_ExternalKey').alias('in_ExternalKey'),col("jkey"))

LKP_BenchmarkJobControlId =  LKP_BenchmarkJobControlId_lkp_source_input.join(EXP_Get_ExternalKey_input, ((LKP_BenchmarkJobControlId_lkp_source_input['ExternalKey'] == EXP_Get_ExternalKey_input['in_ExternalKey'])), how='left').select(LKP_BenchmarkJobControlId_lkp_source_input['Id'], LKP_BenchmarkJobControlId_lkp_source_input['ExternalKey'], EXP_Get_ExternalKey_input['in_ExternalKey'],EXP_Get_ExternalKey_input['jkey'],lit(None).alias('NewLookupRow'))

# Transformation - FIL_Only_New_record
LKP_BenchmarkJobControlId_input = LKP_BenchmarkJobControlId.select(col('NewLookupRow'), col('in_ExternalKey').alias('ExternalKey'),col("jkey"))



FIL_Only_New_record = LKP_BenchmarkJobControlId_input.filter(col("NewLookupRow") == lit(1))

# Transformation - EXP_Set_Value
FIL_Only_New_record_input = FIL_Only_New_record.select(col('ExternalKey'),col("jkey"))



EXP_Set_Value = FIL_Only_New_record_input.withColumn("o_DatasetId", lit(DataSetId))
EXP_Set_Value = EXP_Set_Value.withColumn("o_CreationDate", current_timestamp())
EXP_Set_Value = EXP_Set_Value.withColumn("o_CreatedBy", lit(Username))

# Target Column name change - Tgt_Ins_FIBenchmarkJobControlIdentity

Tgt_Ins_FIBenchmarkJobControlIdentity = EXP_Set_Value.select(
    col("ExternalKey").cast(StringType()).alias("ExternalKey"),
    col("o_DatasetId").cast(StringType()).alias("DataSetId"),
    col("o_CreationDate").cast(StringType()).alias("CreatedDate"),
    col("o_CreatedBy").cast(StringType()).alias("CreatedBy")
)