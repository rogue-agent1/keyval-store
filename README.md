# keyval_store

File-backed key-value store with TTL, tags, search, and import/export.

## Usage

```bash
python3 keyval_store.py set mykey "myvalue"
python3 keyval_store.py set temp "expires" --ttl 60
python3 keyval_store.py set api_key "sk-123" --tags "secret,api"
python3 keyval_store.py get mykey
python3 keyval_store.py get missing --default "fallback"
python3 keyval_store.py delete mykey
python3 keyval_store.py list
python3 keyval_store.py search "api"
python3 keyval_store.py export > backup.json
python3 keyval_store.py import backup.json --merge
python3 keyval_store.py stats
```

## Features
- JSON file-backed persistence
- TTL with automatic expiry cleanup
- Tags for organization
- Regex search across keys and values
- Import/export with merge support

## Zero dependencies. Single file. Python 3.8+.
