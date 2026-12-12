#!/usr/bin/env bash
# Mostra (e consome) as mensagens da fila de doações no emulador do compose.
# Uso: scripts/sqs-messages.sh "<comando do compose>"   (o Makefile já passa o comando certo)
set -euo pipefail
COMPOSE=${1:-docker compose}
$COMPOSE exec -T moto python -c '
import json, boto3
q = boto3.client("sqs", endpoint_url="http://127.0.0.1:5000", region_name="us-east-1",
                 aws_access_key_id="test", aws_secret_access_key="test")
url = q.get_queue_url(QueueName="solidary-donations")["QueueUrl"]
msgs = q.receive_message(QueueUrl=url, MaxNumberOfMessages=10, MessageAttributeNames=["All"],
                         WaitTimeSeconds=2).get("Messages", [])
for m in msgs:
    attrs = {k: v["StringValue"] for k, v in m["MessageAttributes"].items()}
    print(json.dumps({"atributos": attrs, "corpo": json.loads(m["Body"])}, ensure_ascii=False))
    q.delete_message(QueueUrl=url, ReceiptHandle=m["ReceiptHandle"])
print(f"{len(msgs)} mensagem(ns)")
'
