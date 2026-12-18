from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
client = root / "client"
client.mkdir(exist_ok=True)
shutil.copy2(root / "main.py", client / "main.py")
shutil.copytree(root / "lab_monitor", client / "lab_monitor", dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
print("Client staged. Inspect client/ before building.")
