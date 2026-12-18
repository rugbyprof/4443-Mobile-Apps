# Local teaching bridge. HTTP failure is logged, not silently retried.
import json
import httpx
import paho.mqtt.client as mqtt

def connected(client, userdata, flags, reason_code, properties):
    if not reason_code.is_failure:
        client.subscribe('lab/sensors/+', qos=1)

def message(client, userdata, msg):
    try:
        data = json.loads(msg.payload)
        response = httpx.post('http://127.0.0.1:8000/publish',json=data,timeout=3)
        response.raise_for_status()
    except (ValueError,httpx.HTTPError) as exc:
        print('Dropped sample:',exc)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = connected
client.on_message = message
client.connect('127.0.0.1',1883)
try:
    client.loop_forever()
finally:
    client.disconnect()
