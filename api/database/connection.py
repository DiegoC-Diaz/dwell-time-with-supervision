"""
Gestión centralizada de conexiones a PostgreSQL con ThreadedConnectionPool.
"""

import os
from typing import Optional
import psycopg2
from psycopg2 import pool
from dotenv import load_dotenv

load_dotenv()

_db_pool: Optional[pool.ThreadedConnectionPool] = None


class _PooledConnection:
    """
    Wrapper alrededor de psycopg2 connection que devuelve la conexión al pool
    cuando se invoca .close(), manteniendo compatibilidad con el código existente.
    """

    def __init__(self, conn, db_pool: pool.ThreadedConnectionPool):
        self._conn = conn
        self._pool = db_pool
        self._closed = False

    def cursor(self, *args, **kwargs):
        return self._conn.cursor(*args, **kwargs)

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        if not self._closed and self._conn is not None:
            self._closed = True
            try:
                self._pool.putconn(self._conn)
            except Exception:
                try:
                    self._conn.close()
                except Exception:
                    pass

    def __getattr__(self, name):
        return getattr(self._conn, name)


def _get_pool() -> Optional[pool.ThreadedConnectionPool]:
    global _db_pool
    if _db_pool is not None:
        return _db_pool

    try:
        _db_pool = pool.ThreadedConnectionPool(
            minconn=int(os.getenv("DB_POOL_MIN", "1")),
            maxconn=int(os.getenv("DB_POOL_MAX", "10")),
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "vision_analytics"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
        )
        return _db_pool
    except Exception as e:
        print(f"❌ Error al inicializar el pool de conexiones PostgreSQL: {e}")
        return None


def get_db_connection():
    """
    Obtiene una conexión activa desde el pool de PostgreSQL.
    """
    db_pool = _get_pool()
    if db_pool is not None:
        try:
            conn = db_pool.getconn()
            return _PooledConnection(conn, db_pool)
        except Exception as e:
            print(f"❌ Error al obtener conexión del pool PostgreSQL: {e}")

    # Fallback a conexión directa si el pool no está disponible
    try:
        return psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "vision_analytics"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
        )
    except Exception as e:
        print(f"❌ Error al conectar con PostgreSQL: {e}")
        return None
