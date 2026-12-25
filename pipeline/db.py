import os
import psycopg

URL = os.environ.get('IMPORT_GAP_DB', 'postgresql://gap:gap@127.0.0.1:5460/gap')


def connect():
    return psycopg.connect(URL)
