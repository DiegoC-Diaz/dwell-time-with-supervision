from database.connection import get_db_connection


def InsertDetectionTime(zone_id, time_s, start_time, end_time):
    """
    Inserta un nuevo registro en detection_times
    """
    connection = get_db_connection()
    if not connection:
        return None

    cursor = None
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO public.detection_times (zone_id, time_s, start_time, end_time)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
        """
        cursor.execute(query, (zone_id, time_s, start_time, end_time))
        inserted_id = cursor.fetchone()[0]
        connection.commit()
        print(f"✅ Detection time insertado exitosamente con ID: {inserted_id}")
        return inserted_id
    except Exception as e:
        print(f"❌ Error al insertar detection_time: {e}")
        connection.rollback()
        return None
    finally:
        if cursor:
            cursor.close()
        connection.close()


def InsertMultipleDetectionTimes(detection_data_list):
    """
    Inserta múltiples registros en detection_times en lote
    """
    connection = get_db_connection()
    if not connection:
        return 0

    cursor = None
    try:
        cursor = connection.cursor()
        query = """
            INSERT INTO public.detection_times (zone_id, time_s, start_time, end_time)
            VALUES (%s, %s, %s, %s);
        """
        params_list = [
            (data["zone_id"], data["time_s"], data["start_time"], data["end_time"])
            for data in detection_data_list
        ]
        cursor.executemany(query, params_list)
        inserted_count = cursor.rowcount
        connection.commit()
        print(f"✅ Se insertaron {inserted_count} detection times exitosamente")
        return inserted_count
    except Exception as e:
        print(f"❌ Error al insertar múltiples detection_times: {e}")
        connection.rollback()
        return 0
    finally:
        if cursor:
            cursor.close()
        connection.close()
