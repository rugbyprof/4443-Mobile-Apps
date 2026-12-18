# Run from the lesson root: python exercises/starter.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from api_client import DeviceAPI, APIError

api = DeviceAPI()
# TODO: implement a search and status filter UI using api.list().
# TODO: retain last successful records when refresh fails.
# TODO: add explicit retry and display stale-data status.
# TODO: confirm destructive operations and refresh after success.
if __name__ == '__main__':
    try:
        print(api.list())
    except APIError as exc:
        print(exc)
