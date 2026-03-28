#!/usr/bin/env python3
"""keyval_store — File-backed key-value store with TTL support.

Usage:
    keyval_store.py set mykey "myvalue"
    keyval_store.py get mykey
    keyval_store.py delete mykey
    keyval_store.py list
    keyval_store.py set mykey "temp" --ttl 60
    keyval_store.py search "pattern"
    keyval_store.py export > backup.json
    keyval_store.py import backup.json
    keyval_store.py stats
"""

import sys
import os
import json
import time
import re
import argparse
from pathlib import Path

DEFAULT_STORE = os.path.expanduser('~/.local/share/keyval/store.json')


def load_store(path):
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def save_store(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)


def clean_expired(data):
    now = time.time()
    expired = []
    for key, entry in data.items():
        if entry.get('ttl') and entry.get('created', 0) + entry['ttl'] < now:
            expired.append(key)
    for key in expired:
        del data[key]
    return data, len(expired)


def cmd_set(args):
    data = load_store(args.store)
    data, _ = clean_expired(data)
    
    entry = {
        'value': args.value,
        'created': time.time(),
        'updated': time.time(),
    }
    if args.ttl:
        entry['ttl'] = args.ttl
    if args.tags:
        entry['tags'] = args.tags.split(',')
    
    existed = args.key in data
    data[args.key] = entry
    save_store(args.store, data)
    print(f'{"Updated" if existed else "Set"} {args.key}')


def cmd_get(args):
    data = load_store(args.store)
    data, _ = clean_expired(data)
    
    if args.key not in data:
        if args.default is not None:
            print(args.default)
        else:
            print(f'Key not found: {args.key}', file=sys.stderr)
            sys.exit(1)
        return
    
    entry = data[args.key]
    if args.json:
        print(json.dumps(entry, indent=2))
    else:
        print(entry['value'])
    
    # Show TTL remaining
    if entry.get('ttl') and not args.json:
        remaining = entry['created'] + entry['ttl'] - time.time()
        if remaining > 0:
            print(f'  (expires in {int(remaining)}s)', file=sys.stderr)


def cmd_delete(args):
    data = load_store(args.store)
    if args.key in data:
        del data[args.key]
        save_store(args.store, data)
        print(f'Deleted {args.key}')
    else:
        print(f'Key not found: {args.key}')


def cmd_list(args):
    data = load_store(args.store)
    data, cleaned = clean_expired(data)
    if cleaned:
        save_store(args.store, data)
    
    if not data:
        print('Store is empty')
        return
    
    for key in sorted(data):
        entry = data[key]
        value = str(entry['value'])
        display = value[:50] + '...' if len(value) > 50 else value
        extras = []
        if entry.get('ttl'):
            remaining = entry['created'] + entry['ttl'] - time.time()
            extras.append(f'TTL:{int(remaining)}s')
        if entry.get('tags'):
            extras.append(f'tags:{",".join(entry["tags"])}')
        extra_str = f' ({", ".join(extras)})' if extras else ''
        print(f'  {key}: {display}{extra_str}')


def cmd_search(args):
    data = load_store(args.store)
    data, _ = clean_expired(data)
    
    pattern = re.compile(args.pattern, re.IGNORECASE)
    matches = {}
    for key, entry in data.items():
        if pattern.search(key) or pattern.search(str(entry['value'])):
            matches[key] = entry
    
    if not matches:
        print('No matches')
        return
    
    for key in sorted(matches):
        print(f'  {key}: {str(matches[key]["value"])[:60]}')


def cmd_export(args):
    data = load_store(args.store)
    data, _ = clean_expired(data)
    print(json.dumps(data, indent=2))


def cmd_import(args):
    with open(args.file) as f:
        new_data = json.load(f)
    
    data = load_store(args.store)
    
    if args.merge:
        data.update(new_data)
    else:
        data = new_data
    
    save_store(args.store, data)
    print(f'Imported {len(new_data)} keys')


def cmd_stats(args):
    data = load_store(args.store)
    data, cleaned = clean_expired(data)
    
    total_size = sum(len(str(e['value'])) for e in data.values())
    with_ttl = sum(1 for e in data.values() if e.get('ttl'))
    
    print(f'Keys:       {len(data)}')
    print(f'Expired:    {cleaned} (cleaned)')
    print(f'With TTL:   {with_ttl}')
    print(f'Total size: {total_size:,} bytes')
    print(f'Store file: {args.store}')


def main():
    p = argparse.ArgumentParser(description='File-backed key-value store')
    p.add_argument('--store', default=DEFAULT_STORE, help='Store file path')
    p.add_argument('--json', action='store_true')
    sub = p.add_subparsers(dest='cmd', required=True)

    s = sub.add_parser('set', help='Set a key')
    s.add_argument('key')
    s.add_argument('value')
    s.add_argument('--ttl', type=int, help='Time-to-live in seconds')
    s.add_argument('--tags', help='Comma-separated tags')
    s.set_defaults(func=cmd_set)

    s = sub.add_parser('get', help='Get a key')
    s.add_argument('key')
    s.add_argument('--default')
    s.set_defaults(func=cmd_get)

    s = sub.add_parser('delete', help='Delete a key')
    s.add_argument('key')
    s.set_defaults(func=cmd_delete)

    s = sub.add_parser('list', help='List all keys')
    s.set_defaults(func=cmd_list)

    s = sub.add_parser('search', help='Search keys and values')
    s.add_argument('pattern')
    s.set_defaults(func=cmd_search)

    s = sub.add_parser('export', help='Export store as JSON')
    s.set_defaults(func=cmd_export)

    s = sub.add_parser('import', help='Import from JSON file')
    s.add_argument('file')
    s.add_argument('--merge', action='store_true')
    s.set_defaults(func=cmd_import)

    s = sub.add_parser('stats', help='Store statistics')
    s.set_defaults(func=cmd_stats)

    args = p.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
