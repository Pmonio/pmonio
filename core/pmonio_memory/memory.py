"""Pmonio local-first memory store. Python 3.12+, standard library only."""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'knowledge' / 'memory' / 'pmonio.sqlite3'


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('''CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL CHECK(length(trim(content)) > 0),
        project TEXT NOT NULL DEFAULT 'general',
        category TEXT NOT NULL DEFAULT 'fact',
        source TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project)')
    conn.commit()
    return conn


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def print_rows(rows):
    for row in rows:
        print(json.dumps(dict(row), ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description='Pmonio local memory manager')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('init')
    add = sub.add_parser('add')
    add.add_argument('content')
    add.add_argument('--project', default='general')
    add.add_argument('--category', default='fact')
    add.add_argument('--source', required=True)
    search = sub.add_parser('search')
    search.add_argument('query')
    search.add_argument('--project')
    search.add_argument('--limit', type=int, default=10)
    get = sub.add_parser('get')
    get.add_argument('id', type=int)
    update = sub.add_parser('update')
    update.add_argument('id', type=int)
    update.add_argument('content')
    delete = sub.add_parser('delete')
    delete.add_argument('id', type=int)
    delete.add_argument('--yes', action='store_true', help='Confirm deletion')
    args = parser.parse_args()
    conn = connect()
    try:
        if args.command == 'init':
            print(f'Initialized memory database: {DB}')
        elif args.command == 'add':
            if not args.content.strip() or not args.source.strip():
                parser.error('Content and source must not be blank')
            now = utcnow()
            with conn:
                cursor = conn.execute('''INSERT INTO memories
                    (content, project, category, source, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                    (args.content.strip(), args.project, args.category, args.source, now, now))
            print(f'Saved memory #{cursor.lastrowid}')
        elif args.command == 'search':
            if not args.query.strip():
                parser.error('Query must not be blank')
            sql = 'SELECT * FROM memories WHERE instr(lower(content), lower(?)) > 0'
            params = [args.query]
            if args.project:
                sql += ' AND project = ?'
                params.append(args.project)
            sql += ' ORDER BY updated_at DESC, id DESC LIMIT ?'
            params.append(max(1, min(args.limit, 100)))
            print_rows(conn.execute(sql, params).fetchall())
        elif args.command == 'get':
            row = conn.execute('SELECT * FROM memories WHERE id = ?', (args.id,)).fetchone()
            if row is None:
                raise SystemExit(f'Memory #{args.id} not found')
            print_rows([row])
        elif args.command == 'update':
            if not args.content.strip():
                parser.error('Content must not be blank')
            with conn:
                cursor = conn.execute('UPDATE memories SET content = ?, updated_at = ? WHERE id = ?',
                                      (args.content.strip(), utcnow(), args.id))
            print('Updated' if cursor.rowcount else 'Memory not found')
        elif args.command == 'delete':
            if not args.yes:
                parser.error('Deletion requires --yes')
            with conn:
                cursor = conn.execute('DELETE FROM memories WHERE id = ?', (args.id,))
            print('Deleted' if cursor.rowcount else 'Memory not found')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
