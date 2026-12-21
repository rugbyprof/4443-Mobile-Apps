from dataclasses import dataclass

@dataclass(frozen=True)
class Palette:
    surface: str
    card: str
    text: str
    muted: str
    primary: str
    on_primary: str
    success: str
    warning: str
    error: str

LIGHT = Palette('#F4F7FB', '#FFFFFF', '#17243A', '#475569', '#2454A4', '#FFFFFF', '#166534', '#92400E', '#B91C1C')
DARK = Palette('#111827', '#1F2937', '#F1F5F9', '#CBD5E1', '#93C5FD', '#111827', '#86EFAC', '#FCD34D', '#FCA5A5')
SPACE = 12
RADIUS = 12
TITLE = 26
BODY = 16
CAPTION = 14

def luminance(hex_color):
    rgb = [int(hex_color[i:i+2], 16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return sum(v*w for v,w in zip(linear, (.2126,.7152,.0722)))

def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high+.05)/(low+.05)

def battery_status(value):
    if value < 65:
        return 'Critical', 'error'
    if value < 70:
        return 'Low battery', 'warning'
    return 'Battery OK', 'success'
