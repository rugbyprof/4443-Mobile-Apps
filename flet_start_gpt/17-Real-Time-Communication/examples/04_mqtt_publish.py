import json, time, random
import paho.mqtt.client as mqtt

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect('127.0.0.1',1883)
client.loop_start()
try:
    while True:
        info = client.publish('lab/sensors/temperature',json.dumps({'sensor':'temperature','value':random.randint(18,30)}),qos=1)
        info.wait_for_publish(timeout=5)
        time.sleep(2)
finally:
    client.disconnect()
    client.loop_stop()
