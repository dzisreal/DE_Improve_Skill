"""Kiểm tra Spark đọc được S3 local. Chạy smoke.py ở thư mục labs trước."""
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName('smoke').getOrCreate()
count = spark.read.parquet('s3a://lake/smoke').count()
assert count == 3, count
print(f'OK  Spark {spark.version} đọc được Parquet từ S3')
