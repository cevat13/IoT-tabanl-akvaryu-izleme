import json
import base64
import os
import boto3
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("TABLE_NAME", "AquariumReadings")
table = dynamodb.Table(TABLE_NAME)


def to_decimal(value):
    return Decimal(str(value))


def process_payload(payload):
    device_id = payload.get("deviceId") or payload.get("DeviceID")
    timestamp = payload.get("timestamp") or payload.get("Timestamp")
    temperature = payload.get("temperature") or payload.get("Temperature")
    ph = payload.get("ph") or payload.get("pH")

    if not device_id or not timestamp:
        raise ValueError("deviceId and timestamp are required.")

    item = {
        "DeviceID": device_id,
        "Timestamp": timestamp,
        "Temperature": to_decimal(temperature),
        "pH": to_decimal(ph)
    }

    table.put_item(Item=item)

    is_critical = float(ph) < 7.0 or float(ph) > 8.0

    if is_critical:
        print(
            f"[WARNING] Critical Level Alert | "
            f"deviceId={device_id} | timestamp={timestamp} | pH={ph}"
        )

    return is_critical


def lambda_handler(event, context):
    processed_records = 0
    critical_alerts = 0

    # Kinesis formatı varsa
    if "Records" in event:
        for record in event["Records"]:
            encoded_data = record["kinesis"]["data"]
            decoded_data = base64.b64decode(encoded_data).decode("utf-8")
            payload = json.loads(decoded_data)

            if process_payload(payload):
                critical_alerts += 1

            processed_records += 1

    # IoT Rule direkt Lambda'ya JSON gönderirse
    else:
        if process_payload(event):
            critical_alerts += 1

        processed_records = 1

    return {
        "statusCode": 200,
        "body": json.dumps({
            "processed_records": processed_records,
            "critical_alerts": critical_alerts,
            "table": TABLE_NAME
        })
    }