# pivometr

A Telegram bot that keeps track of drinks. Users write "I want to drink [drink]", and the bot logs it and builds leaderboards by litres.

## Features

- Log a drink: "I want to drink beer"
- `/top` - top drinkers, `/top [drink]` - top for a specific drink
- `/drinks` - list of available drinks (default + custom)
- `/add` / `/delete` - add or remove a drink
- `/lang en|ru` - choose language (EN and RU built in)
- Drink aliases (e.g. "beer" -> "пиво")
- Data stored in SQLite
- Support for a custom Telegram Bot API server (`BOT_API_URL`)

## Installation

```bash
git clone https://github.com/youruser/pivometr.git
cd pivometr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy the template and set your token:

```bash
cp .env.example .env
# edit BOT_TOKEN
```

| Variable      | Description                                              | Default       |
|---------------|----------------------------------------------------------|---------------|
| `BOT_TOKEN`   | Bot token from [@BotFather](https://t.me/BotFather)      | (required)    |
| `DB_PATH`     | Path to the SQLite database file                         | `pivometr.db` |
| `BOT_API_URL` | Custom Telegram Bot API server URL (leave empty for the default) | - |

## Run

```bash
python main.py
```

## Layout

```
main.py            # entry point, application setup
src/
  db.py            # SQLite storage
  handlers.py      # message and callback handlers
  aliases.py       # drink aliases
  i18n.py          # UI strings (en/ru)
```

## License

MIT


## Container

The repo ships a distroless `Containerfile`:

```sh
podman build -t docker.io/d7tun6/pivometr:latest .
podman run --rm --userns=keep-id -v ./userdata:/data docker.io/d7tun6/pivometr:latest
```

Code in the image is read-only at runtime; state lives in the `/data` mount.
Mount userdata at /data.
