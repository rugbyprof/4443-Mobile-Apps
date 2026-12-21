# TODO app name

**TODO: one line that says what it does for whom.**

TODO: A short paragraph: the problem, and how the app solves it. Then 3 or 4 screenshots:

<p>
<img src="screenshots/TODO.png" width="180"> <img src="screenshots/TODO.png" width="180">
<img src="screenshots/TODO.png" width="180"> <img src="screenshots/TODO.png" width="180">
</p>

Documents: [proposal](docs/proposal.md), [design](docs/design.md), [test plan](docs/test-plan.md), [changelog](CHANGELOG.md).

## Run it

```bash
pip install -r ../../requirements.txt          # from the module folder (TODO: or your own)
flet run src/main.py
python -m pytest                                # TODO: how many tests
```

TODO: Anything else someone needs: a server to start, an address to set, environment variables.

| Variable | Default | |
| --- | --- | --- |
| `APP_STORAGE` | `sqlite` | `memory`: nothing is saved |
| `APP_DB` | `<data folder>/app.db` | another database file |

## Build it

```bash
flet build apk                                  # TODO: the platform you built for
```

Version and build number are in `pyproject.toml`.

## How it's built

TODO: The tree of `src/` with one line per file (see Recall's README), and a table: which course modules you used, and where.

| Course module | Where it is |
| --- | --- |
| TODO | TODO |
