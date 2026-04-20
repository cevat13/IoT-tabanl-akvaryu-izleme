import json
import random
import ssl
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

# ==============================
# UPDATE THESE VALUES
# ==============================
AWS_IOT_ENDPOINT = "a2line5szndy4u-ats.iot.eu-central-1.amazonaws.com"  # e.g. abc123-ats.iot.us-east-1.amazonaws.com
CLIENT_ID = "aquarium-sensor-001"
THING_NAME = "aquarium-sensor-001"
TOPIC = "aquarium/telemetry"
ROOT_CA_PATH = "AmazonRootCA1.pem"
CERTIFICATE_PATH = "device-certificate.pem.crt"
PRIVATE_KEY_PATH = "private.pem.key"
PUBLISH_INTERVAL_SECONDS = 5

# Starting values for a more realistic drifting simulation
current_temperature = round(random.uniform(24.5, 27.5), 2)
current_ph = round(random.uniform(7.1, 7.8), 2)


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("Connected to AWS IoT Core successfully.")
    else:
        print(f"Connection failed with code: {rc}")


def on_publish(client, userdata, mid):
    print(f"Message published. mid={mid}")


def clamp(value, min_value, max_value):
    return max(min_value, min(value, max_value))


def generate_sensor_data():
    global current_temperature, current_ph

    # Apply small drift to make values look realistic over time
    current_temperature += random.uniform(-0.25, 0.25)
    current_ph += random.uniform(-0.12, 0.12)

    # Keep them inside the requested realistic range
    current_temperature = round(clamp(current_temperature, 24.0, 28.0), 2)
    current_ph = round(clamp(current_ph, 6.5, 8.5), 2)

    payload = {
        "deviceId": THING_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": current_temperature,
        "ph": current_ph,
        "unit": {
            "temperature": "C",
            "ph": "pH"
        }
    }
    return payload


def create_client():
    client = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_publish = on_publish

    client.tls_set(
        ca_certs=ROOT_CA_PATH,
        certfile=CERTIFICATE_PATH,
        keyfile=PRIVATE_KEY_PATH,
        cert_reqs=ssl.CERT_REQUIRED,
        tls_version=ssl.PROTOCOL_TLS_CLIENT,
    )
    client.tls_insecure_set(False)
    return client


def main():
    client = create_client()
    client.connect(AWS_IOT_ENDPOINT, port=8883, keepalive=60)
    client.loop_start()

    try:
        while True:
            payload = generate_sensor_data()
            payload_json = json.dumps(payload)
            print(f"Publishing to {TOPIC}: {payload_json}")
            client.publish(TOPIC, payload_json, qos=1)
            time.sleep(PUBLISH_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopping simulator...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
