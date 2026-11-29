"""
Funciones de base de datos para gestión de procesos de análisis de video
"""

import psycopg2
import psycopg2.extras
from typing import List, Dict, Optional
from database.connection import get_db_connection


def _row_to_process_dict(row) -> Dict:
    status = row.get("status") or ("completed" if row["is_done"] else "processing")
    return {
        "id": row["id"],
        "zone_id": row["zone_id"],
        "process_name": row["process_name"],
        "model_id": row["model_id"],
        "start_time": row["start_time"].isoformat() if row["start_time"] else None,
        "end_time": row["end_time"].isoformat() if row["end_time"] else None,
        "video_path": row["video_path"],
        "processed_video_path": row.get("processed_video_path"),
        "status": status,
        "is_done": row["is_done"],
        "zone_name": row.get("zone_name"),
        "zone_type": row.get("zone_type"),
    }


def GetProcesses() -> Optional[List[Dict]]:
    """
    Obtiene todos los procesos
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT p.id, p.zone_id, p.process_name, p.model_id,
                       p.start_time, p.end_time, p.video_path,
                       p.processed_video_path, p.status, p.is_done,
                       z.zone_name, z.zone_type
                FROM public.processes p
                LEFT JOIN public.zones z ON p.zone_id = z.id
                ORDER BY p.id DESC;
            """
            cursor.execute(query)
            result = cursor.fetchall()
            return [_row_to_process_dict(row) for row in result] if result else []
    except Exception as e:
        print(f"❌ Error al obtener procesos: {e}")
        return None
    finally:
        connection.close()


def GetProcessById(process_id: int) -> Optional[Dict]:
    """
    Obtiene un proceso específico por ID
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT p.id, p.zone_id, p.process_name, p.model_id,
                       p.start_time, p.end_time, p.video_path,
                       p.processed_video_path, p.status, p.is_done,
                       z.zone_name, z.zone_type
                FROM public.processes p
                LEFT JOIN public.zones z ON p.zone_id = z.id
                WHERE p.id = %s;
            """
            cursor.execute(query, (process_id,))
            result = cursor.fetchone()
            return _row_to_process_dict(result) if result else None
    except Exception as e:
        print(f"❌ Error al obtener proceso por ID: {e}")
        return None
    finally:
        connection.close()


def InsertProcess(
    zone_id: int,
    process_name: str,
    model_id: str,
    start_time: str,
    end_time: str,
    video_path: str,
) -> Optional[int]:
    """
    Inserta un nuevo proceso en estado 'processing'
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor() as cursor:
            query = """
                INSERT INTO public.processes (zone_id, process_name, model_id, start_time, end_time, video_path, status, is_done)
                VALUES (%s, %s, %s, %s, %s, %s, 'processing', false)
                RETURNING id;
            """
            cursor.execute(query, (zone_id, process_name, model_id, start_time, end_time, video_path))
            inserted_id = cursor.fetchone()[0]
            connection.commit()

            if inserted_id and inserted_id > 0:
                print(f"✅ Proceso insertado exitosamente con ID: {inserted_id}")
                return inserted_id
            return None
    except Exception as e:
        print(f"❌ Error al insertar proceso: {e}")
        connection.rollback()
        return None
    finally:
        connection.close()


def UpdateProcess(
    process_id: int,
    process_name: str = None,
    model_id: str = None,
    start_time: str = None,
    end_time: str = None,
    video_path: str = None,
    processed_video_path: str = None,
    status: str = None,
    is_done: bool = None,
) -> bool:
    """
    Actualiza un proceso existente
    """
    connection = get_db_connection()
    if not connection:
        return False

    try:
        with connection.cursor() as cursor:
            update_fields = []
            params = []

            if process_name is not None:
                update_fields.append("process_name = %s")
                params.append(process_name)

            if model_id is not None:
                update_fields.append("model_id = %s")
                params.append(model_id)

            if start_time is not None:
                update_fields.append("start_time = %s")
                params.append(start_time)

            if end_time is not None:
                update_fields.append("end_time = %s")
                params.append(end_time)

            if video_path is not None:
                update_fields.append("video_path = %s")
                params.append(video_path)

            if processed_video_path is not None:
                update_fields.append("processed_video_path = %s")
                params.append(processed_video_path)

            if status is not None:
                update_fields.append("status = %s")
                params.append(status)

            if is_done is not None:
                update_fields.append("is_done = %s")
                params.append(is_done)

            if not update_fields:
                return True

            params.append(process_id)
            query = f"""
                UPDATE public.processes
                SET {', '.join(update_fields)}
                WHERE id = %s;
            """

            cursor.execute(query, params)
            affected_rows = cursor.rowcount
            connection.commit()

            if affected_rows > 0:
                print(f"✅ Proceso {process_id} actualizado exitosamente")
                return True
            return False
    except Exception as e:
        print(f"❌ Error al actualizar proceso: {e}")
        connection.rollback()
        return False
    finally:
        connection.close()


def DeleteProcess(process_id: int) -> bool:
    """
    Elimina un proceso
    """
    connection = get_db_connection()
    if not connection:
        return False

    try:
        with connection.cursor() as cursor:
            query = """
                DELETE FROM public.processes
                WHERE id = %s;
            """
            cursor.execute(query, (process_id,))
            affected_rows = cursor.rowcount
            connection.commit()
            return affected_rows > 0
    except Exception as e:
        print(f"❌ Error al eliminar proceso: {e}")
        connection.rollback()
        return False
    finally:
        connection.close()


def GetProcessesByZone(zone_id: int) -> Optional[List[Dict]]:
    """
    Obtiene todos los procesos de una zona específica
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT p.id, p.zone_id, p.process_name, p.model_id,
                       p.start_time, p.end_time, p.video_path,
                       p.processed_video_path, p.status, p.is_done,
                       z.zone_name, z.zone_type
                FROM public.processes p
                LEFT JOIN public.zones z ON p.zone_id = z.id
                WHERE p.zone_id = %s
                ORDER BY p.id DESC;
            """
            cursor.execute(query, (zone_id,))
            result = cursor.fetchall()
            return [_row_to_process_dict(row) for row in result] if result else []
    except Exception as e:
        print(f"❌ Error al obtener procesos por zona: {e}")
        return None
    finally:
        connection.close()
