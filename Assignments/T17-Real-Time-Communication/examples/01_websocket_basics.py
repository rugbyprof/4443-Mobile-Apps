"""
Example 01 - WebSockets in the terminal
=======================================
(Start the server first, in another terminal: python server/live_server.py)

HTTP is a conversation where only the client speaks first: ask, get an
answer, done. A WEBSOCKET starts as an HTTP request ("let's upgrade"),
and then the connection STAYS OPEN, and EITHER side can send a message
at any time:

    async with websockets.connect("ws://127.0.0.1:8000/echo") as ws:
        await ws.send("hello")          # client -> server
        reply = await ws.recv()         # wait for the next message from the server

Three short demos, no Flet:

  1. /echo     you send, it answers: like HTTP, but on one open connection
  2. /ticker   the server sends by ITSELF, once a second, without being asked
  3. /score    two connections in one room: one sends, and BOTH hear about it

Run it:
    python examples/01_websocket_basics.py
"""

import asyncio
import json
import os
import time

import websockets

SERVER = os.environ.get("LIVE_SERVER", "ws://127.0.0.1:8000")


async def echo_demo():
    print("\n1. ECHO: one connection, several messages")
    async with websockets.connect(f"{SERVER}/echo") as ws:      # ONE handshake...
        for text in ["hello", "is anyone there?", "bye"]:
            start = time.perf_counter()
            await ws.send(text)                                  # ...then messages both ways
            reply = json.loads(await ws.recv())
            ms = (time.perf_counter() - start) * 1000
            print(f"   sent {text!r:20} got back {reply['you_sent']!r:20} in {ms:.1f} ms")
    print("   (the connection closes when the `async with` block ends)")


async def ticker_demo():
    print("\n2. TICKER: the server talks first")
    async with websockets.connect(f"{SERVER}/ticker") as ws:
        print("   we send nothing at all, and still:")
        for _ in range(4):
            message = json.loads(await ws.recv())                # waits until the server sends
            print(f"   the server says n = {message['n']}")
    print("   With HTTP you'd have to ask \"anything new?\" every second (POLLING). Example 03 compares them.")


async def room_demo():
    print("\n3. A ROOM: two people, one scoreboard")
    room = f"{SERVER}/score/DEMO01"
    async with websockets.connect(f"{room}?player=ana&name=Ana") as ana, \
               websockets.connect(f"{room}?player=ben&name=Ben") as ben:

        async def next_message(ws, wanted):                      # skip messages we don't care about
            while True:
                message = json.loads(await asyncio.wait_for(ws.recv(), 5))
                if message["type"] == wanted:
                    return message

        welcome = await next_message(ana, "welcome")
        print(f"   Ana joins. The server's welcome includes the whole room, version {welcome['state']['version']}")

        await ana.send(json.dumps({"type": "add", "player": "ben", "points": 3, "req": 1}))
        print("   Ana sends: give Ben 3 points")

        for who, ws in [("Ana", ana), ("Ben", ben)]:
            message = await next_message(ws, "state")
            while message["cause"] is None:                      # presence updates (someone came online)
                message = await next_message(ws, "state")
            scores = {p["name"]: p["score"] for p in message["state"]["players"]}
            print(f"   {who} hears: {message['cause']['text']!r} -> scores {scores}, version {message['state']['version']}")

        await ben.send(json.dumps({"type": "add", "player": "nobody", "points": 1, "req": 2}))
        refusal = await next_message(ben, "error")
        print(f"   Ben asks for something impossible. Only Ben hears: {refusal['message']!r} (req {refusal['req']})")
    print("   The SERVER changed the score and told everyone. Clients only ask.")


async def main():
    print(f"Talking to {SERVER}")
    try:
        await echo_demo()
        await ticker_demo()
        await room_demo()
    except OSError:
        print("\nCan't connect. Start the server first:  python server/live_server.py")


if __name__ == "__main__":
    asyncio.run(main())
