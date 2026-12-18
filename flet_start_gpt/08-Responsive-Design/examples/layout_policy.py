"""Pure layout policy; widths are logical pixels, not device names."""
def columns(width):
    if width >= 1200:
        return 4
    if width >= 600:
        return 2
    return 1

def orientation(width, height):
    return "landscape" if width > height else "portrait" if height > width else "square"
