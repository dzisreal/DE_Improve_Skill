#!/usr/bin/env python3
"""Kiểm tra cài đặt: S3 local -> ClickHouse. Chạy: uv run --env-file .env python smoke.py"""
import io
import os

import boto3
import clickhouse_connect
import pyarrow as pa
import pyarrow.parquet as pq

env = os.environ
s3 = boto3.client('s3', endpoint_url=env['S3_ENDPOINT'])
if 'lake' not in {b['Name'] for b in s3.list_buckets()['Buckets']}:
    s3.create_bucket(Bucket='lake')
buffer = io.BytesIO()
pq.write_table(pa.table({'id': [1, 2, 3]}), buffer)
s3.put_object(Bucket='lake', Key='smoke/part-0.parquet', Body=buffer.getvalue())
print('OK  S3 ghi được vào bucket lake')

client = clickhouse_connect.get_client(
    host=env['CLICKHOUSE_HOST'], port=int(env['CLICKHOUSE_PORT']),
    username=env['CLICKHOUSE_USER'], password=env['CLICKHOUSE_PASSWORD'])
count = client.query(
    'SELECT count() FROM s3({url:String}, {key:String}, {secret:String}, {fmt:String})',
    # ClickHouse chạy trong Docker nên dùng tên service s3, không dùng localhost.
    parameters={'url': 'http://s3:8333/lake/smoke/*.parquet', 'key': env['AWS_ACCESS_KEY_ID'],
                'secret': env['AWS_SECRET_ACCESS_KEY'], 'fmt': 'Parquet'}).result_rows[0][0]
assert count == 3, count
print(f'OK  ClickHouse {client.server_version} đọc được Parquet từ S3')
try:
    shards = client.query("SELECT uniqExact(hostName()) FROM cluster('lab', system.one)").result_rows[0][0]
    print(f'OK  Cụm lab có {shards} shard')
except clickhouse_connect.driver.exceptions.DatabaseError:
    print('--  ch2 chưa chạy: bình thường ở tuần 2, từ tuần 3 cần `docker compose up -d ch2`')
