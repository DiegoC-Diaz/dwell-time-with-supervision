from ultralytics import YOLO
import supervision as sv
import numpy as np
from datetime import datetime, timedelta
from database.detections import InsertDetectionTime
from inference_engine.utils.general import find_in_list


class TrackedObject:
    """Clase para manejar información de objetos trackeados"""

    def __init__(self, tracker_id, zone_id, start_time):
        self.tracker_id = tracker_id
        self.zone_id = zone_id
        self.start_time = start_time
        self.end_time = None
        self.is_active = True

    def end_tracking(self, end_time):
        """Marca el fin del tracking del objeto"""
        self.end_time = end_time
        self.is_active = False

    def get_duration_seconds(self):
        """Calcula la duración en segundos"""
        if self.end_time and self.start_time:
            return int((self.end_time - self.start_time).total_seconds())
        return 0


class DetectionTimeManager:
    """Manejador para persistir detection times directamente en PostgreSQL (sin auto-llamadas HTTP)"""

    def send_detection_time(self, zone_id, time_s, start_time, end_time):
        """Guarda un detection time directamente en la base de datos"""
        try:
            start_str = (
                start_time.strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(start_time, datetime)
                else str(start_time)
            )
            end_str = (
                end_time.strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(end_time, datetime)
                else str(end_time)
            )

            inserted_id = InsertDetectionTime(
                zone_id=zone_id,
                time_s=time_s,
                start_time=start_str,
                end_time=end_str,
            )
            if inserted_id is not None:
                print(f"✅ Detection time registrado en DB: ID {inserted_id} (zona {zone_id}, {time_s}s)")
                return True
            else:
                print(f"❌ Error guardando detection time en DB para zona {zone_id}")
                return False
        except Exception as e:
            print(f"❌ Error en send_detection_time: {e}")
            return False


class TimeInZone:
    def __init__(
        self,
        polygons,
        start_time,
        weights_path="yolo11s.pt",
        classes: list[int] = [0],
        zone_id: int = 1,
    ):
        self.polygons = polygons
        self.start_time = start_time
        self.weights_path = weights_path
        self.zone_id = zone_id
        # Hiperparámetros para vista cenital (desde arriba)
        self.confidence = 0.5
        self.iou = 0.4
        self.classes = classes

        # Parámetros específicos para vista cenital
        self.min_detection_size = 20
        self.max_detection_size = 200

        # Manager para persistir detection times directamente en DB
        self.detection_manager = DetectionTimeManager()

        # Diccionario para trackear objetos activos: {tracker_id: TrackedObject}
        self.active_tracks = {}

    def init_model(self):
        """Inicializa el modelo YOLO con los pesos especificados"""
        if YOLO is None:
            raise ImportError("YOLO not available. Install ultralytics: pip install ultralytics")
        self.model = YOLO(self.weights_path)
        print(f"Modelo YOLO cargado: {self.weights_path}")
        print(f"Tiempo de inicio del video: {self.start_time}")

    def _get_start_datetime(self):
        """Convierte start_time a datetime object"""
        if isinstance(self.start_time, str):
            return datetime.strptime(self.start_time, "%Y-%m-%d %H:%M:%S")
        return self.start_time

    def handle_tracking_changes(self, current_tracker_ids, video_time):
        """Maneja los cambios en el tracking de objetos"""
        current_ids = set(current_tracker_ids) if current_tracker_ids is not None else set()
        previous_ids = set(self.active_tracks.keys())

        # Objetos nuevos (entraron al tracking)
        new_objects = current_ids - previous_ids
        for tracker_id in new_objects:
            if tracker_id is not None:
                tracked_obj = TrackedObject(tracker_id, self.zone_id, video_time)
                self.active_tracks[tracker_id] = tracked_obj
                print(f"🟢 Nuevo objeto trackeado: ID {tracker_id} en tiempo {video_time.strftime('%H:%M:%S')}")

        # Objetos que salieron del tracking
        lost_objects = previous_ids - current_ids
        for tracker_id in lost_objects:
            if tracker_id in self.active_tracks:
                tracked_obj = self.active_tracks[tracker_id]
                tracked_obj.end_tracking(video_time)

                # Guardar detection time en la base de datos
                duration = tracked_obj.get_duration_seconds()
                if duration > 0:
                    success = self.detection_manager.send_detection_time(
                        zone_id=self.zone_id,
                        time_s=duration,
                        start_time=tracked_obj.start_time,
                        end_time=tracked_obj.end_time,
                    )
                    if success:
                        print(f"📊 Detection time registrado: ID {tracker_id}, {duration}s")

                # Remover del tracking activo
                del self.active_tracks[tracker_id]
                print(f"🔴 Objeto perdido del tracking: ID {tracker_id}")

    def cleanup_active_tracks(self, end_time):
        """Limpia todos los objetos activos al final del procesamiento"""
        for tracker_id, tracked_obj in list(self.active_tracks.items()):
            tracked_obj.end_tracking(end_time)

            duration = tracked_obj.get_duration_seconds()
            if duration > 0:
                success = self.detection_manager.send_detection_time(
                    zone_id=self.zone_id,
                    time_s=duration,
                    start_time=tracked_obj.start_time,
                    end_time=tracked_obj.end_time,
                )
                if success:
                    print(f"📊 Detection time final registrado: ID {tracker_id}, {duration}s")

        self.active_tracks.clear()
        print("🧹 Tracking activo limpiado")

    def run_detections(self, video_path):
        video_info = sv.VideoInfo.from_video_path(video_path=video_path)
        tracker = sv.ByteTrack(
            minimum_matching_threshold=0.7,
            lost_track_buffer=60,
            track_activation_threshold=0.60,
            frame_rate=video_info.fps,
        )

        frames_generator = sv.get_video_frames_generator(video_path)

        zones = [
            sv.PolygonZone(
                polygon=polygon,
                triggering_anchors=(sv.Position.CENTER,),
            )
            for polygon in self.polygons
        ]

        frame_count = 0
        fps = video_info.fps
        start_datetime = self._get_start_datetime()

        for frame in frames_generator:
            video_time = start_datetime + timedelta(seconds=frame_count / fps)
            frame_count += 1

            results = self.model(frame, conf=self.confidence, iou=self.iou, verbose=False)[0]
            detections = sv.Detections.from_ultralytics(results)

            # Filtrar por clases deseadas (personas = clase 0)
            detections = detections[find_in_list(detections.class_id, self.classes)]
            if len(detections) > 0:
                detections = tracker.update_with_detections(detections)
            else:
                detections = sv.Detections.empty()

            # Filtrar detecciones para solo trackear las que están dentro de los polígonos
            detections_in_zones = sv.Detections.empty()
            if len(detections) > 0:
                zone_detections_list = []
                for zone in zones:
                    zone_detections = detections[zone.trigger(detections)]
                    if len(zone_detections) > 0:
                        zone_detections_list.append(zone_detections)

                if zone_detections_list:
                    if len(zone_detections_list) == 1:
                        detections_in_zones = zone_detections_list[0]
                    else:
                        combined_xyxy = np.concatenate([d.xyxy for d in zone_detections_list])
                        combined_confidence = np.concatenate([d.confidence for d in zone_detections_list])
                        combined_class_id = np.concatenate([d.class_id for d in zone_detections_list])

                        combined_tracker_id = None
                        if all(hasattr(d, "tracker_id") and d.tracker_id is not None for d in zone_detections_list):
                            combined_tracker_id = np.concatenate([d.tracker_id for d in zone_detections_list])

                        detections_in_zones = sv.Detections(
                            xyxy=combined_xyxy,
                            confidence=combined_confidence,
                            class_id=combined_class_id,
                            tracker_id=combined_tracker_id,
                        )

            current_tracker_ids = (
                detections_in_zones.tracker_id
                if hasattr(detections_in_zones, "tracker_id") and detections_in_zones.tracker_id is not None
                else []
            )
            self.handle_tracking_changes(current_tracker_ids, video_time)

        final_video_time = start_datetime + timedelta(seconds=frame_count / fps)
        self.cleanup_active_tracks(final_video_time)
