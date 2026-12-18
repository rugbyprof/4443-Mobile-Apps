import json
import math
from datetime import datetime

class Latest:
    def __init__(self):
        self.stream = None
        self.seq = 0
        self.readings = {}

    def accept(self, raw):
        try:
            msg = json.loads(raw)
            stream, seq, sensor, value = (msg[k] for k in ('stream','seq','sensor','value'))
            stamp = datetime.fromisoformat(msg['timestamp'])
            if (not isinstance(stream, str) or not stream or type(seq) is not int or seq < 1
                or sensor not in ('temperature','humidity','light')
                or type(value) not in (int,float) or not math.isfinite(value)
                or msg.get('unit') != {'temperature':'C','humidity':'%','light':'lx'}[sensor] or stamp.tzinfo is None):
                return False
        except (ValueError, TypeError, KeyError, OverflowError):
            return False
        if stream != self.stream:
            self.stream, self.seq = stream, 0
            self.readings.clear()
        if seq <= self.seq:
            return False
        self.seq = seq
        self.readings[sensor] = msg
        return True

def backoff(attempt):
    return min(30, 2 ** min(attempt, 5))
