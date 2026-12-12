"""Cria no emulador a fila SQS e a tabela DynamoDB que o Terraform cria na AWS."""

import os

import boto3

QUEUE = os.environ.get("SQS_QUEUE_NAME", "solidary-donations")
TABLE = os.environ.get("AWS_DYNAMODB_TABLE", "SolidaryTechVolunteers")

sqs = boto3.client("sqs")
url = sqs.create_queue(QueueName=QUEUE)["QueueUrl"]
print(f"fila: {url}")

ddb = boto3.client("dynamodb")
if TABLE not in ddb.list_tables()["TableNames"]:
    ddb.create_table(
        TableName=TABLE,
        BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[
            {"AttributeName": "volunteer_id", "AttributeType": "S"},
            {"AttributeName": "ngo_id", "AttributeType": "N"},
        ],
        KeySchema=[{"AttributeName": "volunteer_id", "KeyType": "HASH"}],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "ngo_id-index",
                "KeySchema": [{"AttributeName": "ngo_id", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    )
print(f"tabela: {TABLE}")
