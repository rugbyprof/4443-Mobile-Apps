from inventory import Inventory

class Removal:
    """One pending undo snapshot; a later removal replaces it."""
    def __init__(self, inventory: Inventory):
        self.inventory = inventory
        self.last = None

    def remove(self, key):
        device = self.inventory.devices[key]
        self.inventory.remove(key)
        self.last = device
        return device

    def undo(self):
        if self.last is None:
            return False
        if self.last.id in self.inventory.devices:
            return False
        self.inventory.devices[self.last.id] = self.last
        self.last = None
        return True
