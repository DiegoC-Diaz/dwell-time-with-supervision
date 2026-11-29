import psycopg2.extras
from database.connection import get_db_connection
from database.detections import InsertDetectionTime, InsertMultipleDetectionTimes


def AverageTime(start_date_time, end_date_time):
    """
    Calcula el tiempo promedio de detección en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor() as cursor:
            query = """
                SELECT AVG(EXTRACT(EPOCH FROM (end_time - start_time)))
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s;
            """
            cursor.execute(query, (start_date_time, end_date_time))
            result = cursor.fetchone()

            if result and result[0] is not None:
                return round(float(result[0]), 2)
            return None
    except Exception as e:
        print(f"❌ Error en AverageTime: {e}")
        return None
    finally:
        connection.close()


def getDetectionRegistries(start_date_time, end_date_time):
    """
    Obtiene los registros de detección en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT * FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s;
            """
            cursor.execute(query, (start_date_time, end_date_time))
            return cursor.fetchall()
    except Exception as e:
        print(f"❌ Error en getDetectionRegistries: {e}")
        return None
    finally:
        connection.close()


def getDetectionRegistriesPerZone(start_date_time, end_date_time, zone):
    """
    Obtiene los registros de detección en un rango de fechas por zona
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT * FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s AND zone_id = %s;
            """
            cursor.execute(query, (start_date_time, end_date_time, zone))
            return cursor.fetchall()
    except Exception as e:
        print(f"❌ Error en getDetectionRegistriesPerZone: {e}")
        return None
    finally:
        connection.close()


def PeakHour(start_date_time, end_date_time):
    """
    Obtiene la hora pico (mayor cantidad de detecciones/visitantes) en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT
                    EXTRACT(HOUR FROM start_time)::int AS hour,
                    MIN(start_time::date) AS date,
                    COUNT(*) AS visitor_count
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s
                GROUP BY EXTRACT(HOUR FROM start_time)
                ORDER BY visitor_count DESC, SUM(time_s) DESC
                LIMIT 1;
            """
            cursor.execute(query, (start_date_time, end_date_time))
            result = cursor.fetchone()

            if result:
                return {
                    "hour": result["hour"],
                    "date": result["date"],
                }
            return None
    except Exception as e:
        print(f"❌ Error en PeakHour: {e}")
        return None
    finally:
        connection.close()


def PeakHourPerZone(start_date_time, end_date_time, zone):
    """
    Obtiene la hora pico (mayor cantidad de detecciones/visitantes) en un rango de fechas por zona
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT
                    EXTRACT(HOUR FROM start_time)::int AS hour,
                    MIN(start_time::date) AS date,
                    COUNT(*) AS visitor_count
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s AND zone_id = %s
                GROUP BY EXTRACT(HOUR FROM start_time)
                ORDER BY visitor_count DESC, SUM(time_s) DESC
                LIMIT 1;
            """
            cursor.execute(query, (start_date_time, end_date_time, zone))
            result = cursor.fetchone()

            if result:
                return {
                    "hour": result["hour"],
                    "date": result["date"],
                }
            return None
    except Exception as e:
        print(f"❌ Error en PeakHourPerZone: {e}")
        return None
    finally:
        connection.close()


def AverageTimePerZone(start_date_time, end_date_time, zone):
    """
    Calcula el tiempo promedio de detección por zona en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor() as cursor:
            query = """
                SELECT AVG(EXTRACT(EPOCH FROM (end_time - start_time)))
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s AND zone_id = %s;
            """
            cursor.execute(query, (start_date_time, end_date_time, zone))
            result = cursor.fetchone()

            if result and result[0] is not None:
                return round(float(result[0]), 2)
            return None
    except Exception as e:
        print(f"❌ Error en AverageTimePerZone: {e}")
        return None
    finally:
        connection.close()


def TotalVisitorsPerZone(start_date_time, end_date_time, zone):
    """
    Calcula el total de visitantes únicos en un rango de fechas por zona
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor() as cursor:
            query = """
                SELECT COUNT(DISTINCT id)
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s AND zone_id = %s;
            """
            cursor.execute(query, (start_date_time, end_date_time, zone))
            result = cursor.fetchone()

            if result and result[0] is not None:
                return int(result[0])
            return None
    except Exception as e:
        print(f"❌ Error en TotalVisitorsPerZone: {e}")
        return None
    finally:
        connection.close()


def MaxTimePerZone(start_date_time, end_date_time, zone):
    """
    Calcula el tiempo máximo de detección por zona en un rango de fechas
    """
    detections = getDetectionRegistriesPerZone(start_date_time, end_date_time, zone)
    if not detections:
        return []
    return max(detections, key=lambda x: x["time_s"])


def MaxTime(start_date_time, end_date_time):
    """
    Calcula el tiempo máximo de detección en un rango de fechas
    """
    detections = getDetectionRegistries(start_date_time, end_date_time)
    if not detections:
        return []
    return max(detections, key=lambda x: x["time_s"])


def MaxTimePerPerson(start_date_time, end_date_time):
    """
    Calcula el tiempo máximo que una persona estuvo en cualquier zona en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT * FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s
                ORDER BY time_s DESC
                LIMIT 1;
            """
            cursor.execute(query, (start_date_time, end_date_time))
            result = cursor.fetchone()

            if result:
                return {
                    "max_time_s": result["time_s"],
                    "zone_id": result["zone_id"],
                    "start_time": result["start_time"],
                    "end_time": result["end_time"],
                    "duration_minutes": round(result["time_s"] / 60, 2),
                }
            return None
    except Exception as e:
        print(f"❌ Error en MaxTimePerPerson: {e}")
        return None
    finally:
        connection.close()


def MaxTimePerPersonPerZone(start_date_time, end_date_time, zone):
    """
    Calcula el tiempo máximo que una persona estuvo en una zona específica en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
            query = """
                SELECT * FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s AND zone_id = %s
                ORDER BY time_s DESC
                LIMIT 1;
            """
            cursor.execute(query, (start_date_time, end_date_time, zone))
            result = cursor.fetchone()

            if result:
                return {
                    "max_time_s": result["time_s"],
                    "zone_id": result["zone_id"],
                    "start_time": result["start_time"],
                    "end_time": result["end_time"],
                    "duration_minutes": round(result["time_s"] / 60, 2),
                }
            return None
    except Exception as e:
        print(f"❌ Error en MaxTimePerPersonPerZone: {e}")
        return None
    finally:
        connection.close()


def TotalVisitors(start_date_time, end_date_time):
    """
    Calcula el total de visitantes únicos en un rango de fechas
    """
    connection = get_db_connection()
    if not connection:
        return None

    try:
        with connection.cursor() as cursor:
            query = """
                SELECT COUNT(DISTINCT id)
                FROM public.detection_times
                WHERE start_time >= %s AND end_time <= %s;
            """
            cursor.execute(query, (start_date_time, end_date_time))
            result = cursor.fetchone()

            if result and result[0] is not None:
                return int(result[0])
            return None
    except Exception as e:
        print(f"❌ Error en TotalVisitors: {e}")
        return None
    finally:
        connection.close()
