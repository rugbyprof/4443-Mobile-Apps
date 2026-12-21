<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L17
name: L17
title: Real-time Communication
description: WebSockets, broadcasting, reconnecting clients and optional MQTT integration.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 17 — Real-time Communication

<!-- progress:start -->
<p align="center"><img src="./images/progress-17.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## Objectives

Build a live dashboard, distinguish polling from push, validate messages, manage connection lifecycles, and explain MQTT delivery guarantees. No hardware or paid services are required. Allow 120–180 minutes.

## 1. Setup

From this lesson directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app
```

Use separate terminals with the same virtual environment activated. The server defaults to localhost. Use one worker: its subscriber queues are process-local. Stop each example with Ctrl+C. This is an unauthenticated teaching server, not a public deployment.

## 2. Polling versus push

| Method | Direction | Typical use |
|---|---|---|
| HTTP polling | Client requests | Occasional updates |
| Long polling | Client requests, server waits | Compatibility |
| SSE | Server to client | Notifications |
| WebSocket | Bidirectional | Interactive live applications |
| MQTT | Broker-mediated publish/subscribe | IoT telemetry |

Polling 50 clients every two seconds creates 25 requests per second even without changes. Push avoids repeated application requests, but persistent connections still consume resources and may require keepalives. Push does not guarantee instantaneous delivery.

## 3. First WebSocket

Run `python examples/01_receive.py`. The `/ws` endpoint sends five or more simulated temperature messages, one per second. The client exits after five. Each connection has its own stream, unlike the shared broadcast example below.

```python
async with connect('ws://127.0.0.1:8000/ws') as ws:
    print(await ws.recv())
```

A WebSocket begins with an HTTP handshake, then exchanges frames over a persistent connection. Both peers can send messages independently. Our first example only uses server-to-client messages. `wss://` protects traffic using TLS; `ws://` does not.

## 4. Shared telemetry

![Telemetry architecture](images/architecture.svg)

Run `python examples/02_publish.py` in another terminal. It submits three readings every cycle using POST. The server validates the sample, assigns a sequence number and UTC receipt timestamp, then broadcasts to clients connected to `/live`.

| Endpoint | Purpose |
|---|---|
| GET /health | Health check |
| WS /ws | Independent simulated stream |
| POST /publish | Validate and broadcast telemetry |
| WS /live | Shared live stream |

Try a manual sample:

```bash
curl -X POST http://127.0.0.1:8000/publish \
  -H 'Content-Type: application/json' \
  -d '{"sensor":"temperature","value":24.5}'
```

Example response (identifiers and timestamps vary):

```json
{
  "stream": "example-stream",
  "seq": 1,
  "sensor": "temperature",
  "value": 24.5,
  "unit": "C",
  "timestamp": "2026-12-17T20:00:00+00:00"
}
```

The server validates sensor names and finite numeric values. Units are assigned by the server. The timestamp represents receipt, not necessarily measurement time. Production systems should include device identity and measurement time as separate fields.

### Broadcasting and backpressure

Each subscriber receives a bounded asyncio queue. Publishing uses nonblocking queue operations. A full queue drops the oldest sample. This prevents an unbounded backlog for a slow subscriber. It is appropriate for disposable telemetry, not checkout transactions. The server remembers only the most recent event, not a full snapshot or replay log.

The WebSocket handler runs separate send and receive tasks; receiving detects disconnects even when no telemetry arrives. When either task finishes, the handler removes its queue and cancels remaining work.

## 5. Live Flet dashboard

```bash
flet run examples/03_dashboard.py
```

Press Start. Open a second instance and press Start there too. Both receive the same published events. Stop one client and observe that the other continues. The dashboard uses `page.run_task()` and asynchronous WebSocket receive operations. It preserves the most recent reading for each sensor and displays its timestamp.

The `Latest` class validates incoming messages and rejects repeated or older sequence numbers within a stream. A new stream identifier indicates a server restart and clears old readings. This assumes a single ordered connection; it is not a general distributed deduplication algorithm.

## 6. Reconnection and lifecycle

![Connection lifecycle](images/reconnect.svg)

A network failure is normal. The client retries with delays of 1, 2, 4, 8, 16 and then 30 seconds. Successful samples reset the backoff. Production clients should add randomized jitter to avoid synchronized reconnect storms. WebSocket ping/pong detects some transport failures; the 15-second receive timeout is a separate application-level idle policy. A healthy but quiet publisher can trigger that timeout.

Stop cancels the task and advances a generation token so late responses cannot update the stopped screen. Disconnect also requests cancellation. A newly connected dashboard waits for samples; previous readings may still be old. Inspect timestamps rather than interpreting connection status as freshness. A production dashboard should calculate per-sensor age and show stale indicators individually.

### Experiment

1. Start the server, publisher and two dashboards.
2. Stop the publisher. Wait 15 seconds and observe the idle/retry status.
3. Restart the publisher and observe recovery.
4. Stop the server. Restart it, then restart the publisher (the publisher exits on HTTP failure).
5. Confirm that a new stream ID permits sequence numbers to restart.
6. Press Start repeatedly, then Stop. Verify only one active listener updates the screen.

## 7. Optional MQTT integration

![MQTT architecture](images/mqtt.svg)

MQTT uses a broker. Publishers send messages to topics; subscribers receive matching messages without knowing publisher addresses. The optional Python bridge subscribes to `lab/sensors/+` and forwards JSON to FastAPI. The Flet dashboard remains unchanged.

| Topic | Meaning |
|---|---|
| lab/sensors/temperature | Temperature readings |
| lab/sensors/+ | Exactly one level below sensors |
| lab/# | All descendants of lab, including lab itself |

QoS 0 is at most once; QoS 1 is at least once and can duplicate; QoS 2 provides exactly-once protocol delivery between MQTT peers, not exactly-once application transactions. Retained messages provide the latest retained value for a topic to new matching subscribers, not a historical log. The examples use QoS 1 without retained messages.

On Debian/Ubuntu, install Mosquitto if permitted:

```bash
sudo apt install mosquitto mosquitto-clients
python -m pip install -r requirements-mqtt.txt
```

Use a local broker. If a service is already running, do not start another on the same port. Otherwise create a local-only configuration:

```text
listener 1883 127.0.0.1
allow_anonymous true
```

Save as `mosquitto-local.conf`, then run `mosquitto -c mosquitto-local.conf`. Anonymous access is only for local exercises. Start FastAPI and the dashboard, then in separate terminals:

```bash
python examples/05_mqtt_bridge.py
python examples/04_mqtt_publish.py
```

The bridge uses a synchronous HTTP call in its MQTT callback for simplicity. This can delay broker processing; production code should hand off work to a bounded worker queue. The bridge does not deduplicate MQTT deliveries or persist messages. Do not use this design for reliable checkout events.

## 8. Network and security

`LAB_WS_URL` overrides the WebSocket endpoint; `LAB_API_URL` overrides the HTTP publisher address. Use the address reachable from the environment executing Python, not necessarily the device displaying Flet. See Lesson 12 for LAN and emulator considerations. Do not expose this unauthenticated server or anonymous broker to public networks. Production requires TLS, authentication, authorization, rate limits, message size limits and monitoring. A connection is not proof of identity.

## 9. Testing

```bash
python -m unittest discover -s tests -v
```

Tests use FastAPI TestClient to verify the first stream, broadcast to two subscribers, and invalid input rejection. Pure Python tests cover duplicate rejection, malformed messages and backoff. No Flet GUI is required. Manually test disconnect, recovery and multiple clients as above.

## 10. Mini-lab: Real-time Equipment Checkout

![Inventory revision notifications](images/revision.svg)

Extend the persistent equipment checkout application from Lessons 14–15. Unlike sensor readings, checkout changes must never be silently discarded as authoritative transactions. Keep SQLite and REST authoritative. Send WebSocket notifications only after a successful commit. A notification should carry an equipment ID, operation and revision. Clients refresh the REST snapshot on reconnect, revision gaps and change notifications. A commit followed by a crash before notification is possible; periodic reconciliation or a transactional outbox addresses this limitation.

Requirements:

- Preserve server-side quantity constraints and transactions.
- Broadcast committed changes to at least two clients.
- Use an injectable connection or event provider.
- Prevent duplicate listener tasks and reject stale responses.
- Refresh authoritative state on reconnect; label cached state.
- Demonstrate simultaneous checkout attempts without negative stock.
- Include at least six automated tests, including invalid input and revision gaps.
- Submit source, setup instructions and screenshots of two clients and recovery.

Suggested rubric: correctness and transactions 35%, real-time lifecycle 30%, architecture and tests 25%, documentation 10%.

## 11. Review questions

1. Why does a WebSocket not eliminate all network overhead?
2. What happens when a subscriber consumes messages too slowly?
3. Why is a stream identifier useful alongside a sequence number?
4. How does MQTT QoS 1 differ from QoS 2?
5. Why should a checkout notification follow a database commit?
6. How can a client recover after missing a notification?
7. Why should reconnect delays include jitter in production?

## References

- https://fastapi.tiangolo.com/advanced/websockets/
- https://websockets.readthedocs.io/
- https://flet.dev/docs/
- https://mosquitto.org/documentation/
- https://eclipse.dev/paho/files/paho.mqtt.python/html/

The examples are standalone teaching implementations, not a complete integration of the previous architecture. The optional MQTT bridge and Flet GUI require local runtime verification. Next: Lesson 18 — Testing.
