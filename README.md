# Real-Time Data Streaming and Processing
## IoT-Based Aquarium Temperature and pH Monitoring System (Simulated)

This project demonstrates a full cloud streaming pipeline for a **Cloud Computing** course. A Python-based IoT simulator publishes aquarium telemetry to **AWS IoT Core** using **MQTT**. AWS IoT Core forwards the data to **Amazon Kinesis Data Streams**, which triggers **AWS Lambda** for processing. Finally, the processed sensor readings are stored in **Amazon DynamoDB**.

The project also contains a simple analytics rule: if the incoming **pH** value is outside the **7.0 - 8.0** safe range, the Lambda function writes a **"Critical Level Alert"** message to CloudWatch Logs.

---

## 1. Project Purpose

The main goal is to learn and demonstrate:

- Real-time IoT data generation using MQTT
- Cloud ingestion with AWS IoT Core
- Stream processing with Kinesis and Lambda
- Persistent storage in DynamoDB
- Basic event-based analysis and alerting

This setup simulates an aquarium monitoring device that sends:

- **Temperature:** between **24°C and 28°C**
- **pH:** between **6.5 and 8.5**
- **Frequency:** every **5 seconds**

---

## 2. Architecture Diagram Description

```mermaid
flowchart LR
    A[Python Simulator\npaho-mqtt] -->|MQTT publish| B[AWS IoT Core]
    B -->|IoT Rule Action| C[Amazon Kinesis Data Streams]
    C -->|Event Source Mapping| D[AWS Lambda]
    D -->|PutItem| E[Amazon DynamoDB]
    D -->|Logs| F[Amazon CloudWatch Logs]
```

### Data Flow
1. The Python simulator acts like an IoT sensor.
2. It publishes JSON sensor data to the MQTT topic `aquarium/telemetry`.
3. AWS IoT Core receives the message securely with X.509 certificates.
4. An AWS IoT Rule forwards each MQTT message to a Kinesis Data Stream.
5. Lambda reads new records from Kinesis.
6. Lambda checks the pH value.
7. Lambda stores the result in DynamoDB and logs alerts if pH is critical.

---

## 3. Project Structure

```text
.
├── README.md
├── simulator.py
├── lambda_function.py
├── requirements.txt
└── iot_policy.json
```

---

## 4. Prerequisites

Before starting, make sure you have:

- An AWS account
- Permissions for AWS IoT Core, IAM, Kinesis, Lambda, DynamoDB, and CloudWatch
- Python 3.10+
- AWS CLI installed and configured
- Internet connection

Install Python dependency:

```bash
pip install -r requirements.txt
```

---

## 5. Step-by-Step AWS Configuration Guide

## Step 1 - Create an AWS IoT Thing and Download Certificates

1. Open **AWS IoT Core**.
2. Go to **Manage > All devices > Things**.
3. Click **Create thing**.
4. Choose **Create single thing**.
5. Name it:

```text
aquarium-sensor-001
```

6. Choose **Auto-generate a new certificate**.
7. Download these files and keep them safely:
   - Device certificate
   - Private key
   - Public key
   - Amazon Root CA 1
8. Activate the certificate.
9. Create or attach an IoT policy.

Use this sample IoT policy by replacing `YOUR_REGION` and `YOUR_ACCOUNT_ID`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["iot:Connect"],
      "Resource": ["arn:aws:iot:YOUR_REGION:YOUR_ACCOUNT_ID:client/aquarium-sensor-001"]
    },
    {
      "Effect": "Allow",
      "Action": ["iot:Publish"],
      "Resource": ["arn:aws:iot:YOUR_REGION:YOUR_ACCOUNT_ID:topic/aquarium/telemetry"]
    },
    {
      "Effect": "Allow",
      "Action": ["iot:Subscribe"],
      "Resource": ["arn:aws:iot:YOUR_REGION:YOUR_ACCOUNT_ID:topicfilter/aquarium/telemetry"]
    },
    {
      "Effect": "Allow",
      "Action": ["iot:Receive"],
      "Resource": ["arn:aws:iot:YOUR_REGION:YOUR_ACCOUNT_ID:topic/aquarium/telemetry"]
    }
  ]
}
```

10. Attach the policy to the certificate.
11. Attach the certificate to the Thing.

### Get your AWS IoT data endpoint

Run:

```bash
aws iot describe-endpoint --endpoint-type iot:Data-ATS
```

Example output:

```json
{
  "endpointAddress": "abc123defghijk-ats.iot.us-east-1.amazonaws.com"
}
```

Copy this value into `simulator.py`.

---

## Step 2 - Create the Kinesis Data Stream

1. Open **Amazon Kinesis**.
2. Go to **Data Streams**.
3. Click **Create data stream**.
4. Stream name:

```text
AquariumTelemetryStream
```

5. For a course demo, choose:
   - **Capacity mode:** On-demand, or
   - **Provisioned:** 1 shard
6. Create the stream.

---

## Step 3 - Create an IAM Role for AWS IoT Rule

AWS IoT needs permission to write to Kinesis.

1. Open **IAM**.
2. Create a role for **AWS service**.
3. Trusted entity type: **IoT**.
4. Attach a custom policy similar to this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "kinesis:PutRecord"
      ],
      "Resource": "arn:aws:kinesis:YOUR_REGION:YOUR_ACCOUNT_ID:stream/AquariumTelemetryStream"
    }
  ]
}
```

5. Save the role ARN.

---

## Step 4 - Create an AWS IoT Rule to Forward MQTT to Kinesis

1. In **AWS IoT Core**, go to **Message routing > Rules**.
2. Click **Create rule**.
3. Name:

```text
AquariumTelemetryToKinesisRule
```

4. SQL statement:

```sql
SELECT * FROM 'aquarium/telemetry'
```

5. Add action: **Send a message to a Kinesis stream**.
6. Choose stream:

```text
AquariumTelemetryStream
```

7. Partition key:

```text
${topic()}
```

8. Select the IAM role created in the previous step.
9. Create the rule.

---

## Step 5 - Create the DynamoDB Table

1. Open **DynamoDB**.
2. Click **Create table**.
3. Table name:

```text
AquariumReadings
```

4. Partition key:

```text
DeviceID
```

5. Sort key:

```text
Timestamp
```

6. Keep default settings for the course project.
7. Create the table.

This schema allows storing multiple timestamped readings for the same device.

---

## Step 6 - Create the Lambda Function

1. Open **AWS Lambda**.
2. Click **Create function**.
3. Choose **Author from scratch**.
4. Function name:

```text
ProcessAquariumTelemetry
```

5. Runtime:

```text
Python 3.12
```

6. Create the function.

### Add permissions to Lambda execution role

The Lambda role needs:

- CloudWatch Logs permissions
- DynamoDB `PutItem` permission on `AquariumReadings`

Example DynamoDB policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem"
      ],
      "Resource": "arn:aws:dynamodb:YOUR_REGION:YOUR_ACCOUNT_ID:table/AquariumReadings"
    }
  ]
}
```

### Add environment variable

In Lambda configuration, add:

```text
TABLE_NAME = AquariumReadings
```

### Upload the code

Paste the content of `lambda_function.py` into the Lambda editor.

---

## Step 7 - Add Kinesis Trigger to Lambda

1. Open the Lambda function.
2. Click **Add trigger**.
3. Select **Kinesis**.
4. Choose stream:

```text
AquariumTelemetryStream
```

5. Starting position:

```text
Latest
```

6. Batch size:

```text
100
```

7. Enable trigger.

Now, Lambda will automatically process new records from the Kinesis stream.

---

## 6. Code Snippets and Explanations

## 6.1 Sensor Simulator (`simulator.py`)

```python
import json
import random
import ssl
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

AWS_IOT_ENDPOINT = "YOUR_AWS_IOT_DATA_ENDPOINT"
CLIENT_ID = "aquarium-sensor-001"
THING_NAME = "aquarium-sensor-001"
TOPIC = "aquarium/telemetry"
ROOT_CA_PATH = "AmazonRootCA1.pem"
CERTIFICATE_PATH = "device-certificate.pem.crt"
PRIVATE_KEY_PATH = "private.pem.key"
PUBLISH_INTERVAL_SECONDS = 5

current_temperature = round(random.uniform(24.5, 27.5), 2)
current_ph = round(random.uniform(7.1, 7.8), 2)


def clamp(value, min_value, max_value):
    return max(min_value, min(value, max_value))


def generate_sensor_data():
    global current_temperature, current_ph
    current_temperature += random.uniform(-0.25, 0.25)
    current_ph += random.uniform(-0.12, 0.12)
    current_temperature = round(clamp(current_temperature, 24.0, 28.0), 2)
    current_ph = round(clamp(current_ph, 6.5, 8.5), 2)

    return {
        "deviceId": THING_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": current_temperature,
        "ph": current_ph
    }
```

### What this code does
- Generates realistic sensor values
- Keeps temperature in **24-28°C**
- Keeps pH in **6.5-8.5**
- Creates a JSON message for each reading

### Publishing loop

```python
client.publish(TOPIC, payload_json, qos=1)
time.sleep(PUBLISH_INTERVAL_SECONDS)
```

This sends one MQTT message every **5 seconds** to AWS IoT Core.

---

## 6.2 Lambda Processing (`lambda_function.py`)

```python
import base64
import json
import logging
import os
from decimal import Decimal

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("TABLE_NAME", "AquariumReadings")
table = dynamodb.Table(TABLE_NAME)


def to_decimal(value):
    return Decimal(str(value))


def lambda_handler(event, context):
    for record in event.get("Records", []):
        payload_bytes = base64.b64decode(record["kinesis"]["data"])
        payload = json.loads(payload_bytes.decode("utf-8"))

        device_id = payload["deviceId"]
        timestamp = payload["timestamp"]
        temperature = payload["temperature"]
        ph_value = payload["ph"]

        if ph_value < 7.0 or ph_value > 8.0:
            logger.warning(
                "Critical Level Alert | deviceId=%s | timestamp=%s | pH=%s",
                device_id,
                timestamp,
                ph_value,
            )

        table.put_item(
            Item={
                "DeviceID": device_id,
                "Timestamp": timestamp,
                "Temperature": to_decimal(temperature),
                "pH": to_decimal(ph_value),
            }
        )
```

### What this code does
- Receives records from Kinesis
- Decodes the Base64 payload
- Reads temperature and pH values
- Logs a **Critical Level Alert** if pH is outside **7.0-8.0**
- Saves all readings to DynamoDB

---

## 7. How to Run the Project

## 7.1 Place the certificate files next to `simulator.py`

Expected local files:

```text
AmazonRootCA1.pem
device-certificate.pem.crt
private.pem.key
simulator.py
```

## 7.2 Update `simulator.py`

Replace:

```python
AWS_IOT_ENDPOINT = "YOUR_AWS_IOT_DATA_ENDPOINT"
```

with your own ATS endpoint.

## 7.3 Run the simulator

```bash
python simulator.py
```

If the connection succeeds, the script will publish a reading every 5 seconds.

---

## 8. Example MQTT Payload

```json
{
  "deviceId": "aquarium-sensor-001",
  "timestamp": "2026-04-10T12:00:00+00:00",
  "temperature": 26.14,
  "ph": 7.42,
  "unit": {
    "temperature": "C",
    "ph": "pH"
  }
}
```

---

## 9. Testing and Verification

Use this checklist:

### AWS IoT Core
- Open **MQTT test client**
- Subscribe to:

```text
aquarium/telemetry
```

- Confirm messages are arriving

### Kinesis
- Confirm incoming records are visible in the stream metrics

### Lambda
- Open **Monitor > View CloudWatch logs**
- Check that records are being processed
- Confirm alerts appear when pH is outside the safe range

### DynamoDB
- Open the `AquariumReadings` table
- Check that items are stored with:
  - DeviceID
  - Timestamp
  - Temperature
  - pH

---

## 10. Expected Output

The final system demonstrates:

- Simulated IoT telemetry generation
- Secure MQTT communication with AWS IoT Core
- Streaming data ingestion into Kinesis
- Serverless processing with Lambda
- Persistent NoSQL storage in DynamoDB
- Real-time anomaly logging for pH values

---

## 11. Possible Improvements

You can mention these in class as future work:

- Add email/SNS alerts for critical pH levels
- Visualize readings in QuickSight or Grafana
- Add multiple aquarium devices
- Add oxygen or water-level sensors
- Create a dashboard web app

---

## 12. 10-Minute Video Presentation Outline

## 0:00 - 1:00 | Introduction
- Introduce yourself and the course project
- State the project title
- Explain the purpose: real-time IoT monitoring and cloud processing

## 1:00 - 2:00 | Problem Statement
- Explain why aquarium water quality matters
- Mention that temperature and pH are critical values
- Explain that the project simulates a real sensor because physical hardware is not required

## 2:00 - 3:00 | Architecture Overview
- Show the architecture diagram
- Explain the complete flow:
  - Python simulator
  - AWS IoT Core
  - Kinesis Data Stream
  - Lambda
  - DynamoDB
  - CloudWatch

## 3:00 - 4:30 | AWS IoT Core Setup
- Show the Thing you created
- Show certificate and policy attachment
- Show the MQTT topic `aquarium/telemetry`
- Briefly explain secure MQTT communication with certificates

## 4:30 - 5:30 | Kinesis Setup
- Show the stream `AquariumTelemetryStream`
- Explain that AWS IoT Rule forwards every MQTT message into the stream
- Show the IoT Rule SQL statement

## 5:30 - 7:00 | Lambda Code Walkthrough
- Open `lambda_function.py`
- Explain:
  - Kinesis event input
  - Base64 decoding
  - JSON parsing
  - pH threshold check
  - DynamoDB insertion
- Highlight the line that logs `Critical Level Alert`

## 7:00 - 8:00 | DynamoDB Table
- Show the `AquariumReadings` table
- Explain partition key and sort key
- Show sample stored records

## 8:00 - 9:00 | Live Demo
- Run `simulator.py`
- Show messages arriving in AWS IoT MQTT test client
- Show Lambda logs in CloudWatch
- Show inserted items in DynamoDB
- If possible, force out-of-range pH to demonstrate the alert log

## 9:00 - 10:00 | Conclusion
- Summarize what was achieved
- Mention the cloud services learned
- Mention possible future improvements
- Thank the audience

---

## 13. Short Demo Script You Can Speak

> Hello, this is my Cloud Computing course project titled **Real-Time Data Streaming and Processing: IoT-Based Aquarium Temperature and pH Monitoring System**. In this project, I simulated an IoT aquarium sensor using Python and the paho-mqtt library. The simulator publishes temperature and pH values every 5 seconds to AWS IoT Core using the MQTT protocol. Then, AWS IoT Core forwards the messages to Amazon Kinesis Data Streams. A Lambda function is triggered by new Kinesis records, analyzes the pH value, stores the readings in DynamoDB, and logs a critical alert if the pH is outside the safe range of 7.0 to 8.0. This project demonstrates secure IoT communication, real-time data streaming, serverless processing, and NoSQL storage in AWS.

---

## 14. Notes for Submission

For GitHub submission, upload:

- `README.md`
- `simulator.py`
- `lambda_function.py`
- `requirements.txt`
- Screenshots of AWS services
- Link to your demo video

Do **not** upload real private keys or real certificates to GitHub.
