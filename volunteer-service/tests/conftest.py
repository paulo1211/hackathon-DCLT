import os

# app.py cria a aplicação no import; o moto intercepta as chamadas à AWS
os.environ.setdefault("AWS_DYNAMODB_TABLE", "SolidaryTechVolunteers")
os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.pop("AWS_ENDPOINT_URL", None)

import boto3
import pytest
from app import create_app
from config import Config
from moto import mock_aws
from repository import VolunteerRepository

TABLE = "SolidaryTechVolunteers"


def create_table():
    # mesma tabela que o Terraform vai criar
    boto3.client("dynamodb", region_name="us-east-1").create_table(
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


@pytest.fixture
def aws():
    with mock_aws():
        create_table()
        yield


@pytest.fixture
def repository(aws):
    return VolunteerRepository(TABLE, "us-east-1", "ngo_id-index", ping_cache_seconds=0)


@pytest.fixture
def client(repository):
    app = create_app(repository=repository, config=Config(table_name=TABLE))
    return app.test_client()
