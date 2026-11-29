import os
import shutil
import subprocess
from typing import Optional
from datetime import datetime, timedelta
from ultralytics import YOLO
import supervision as sv
import numpy as np
from database.detections import InsertDetectionTime
from inference_engine.utils.general import find_in_list
from inference_engine.utils.timers import FPSBasedTimer

COLORS = sv.ColorPalette.from_hex(["#E6194B", "#3CB44B", "#FFE119", "#3C76D1"])
COLOR_ANNOTATOR = sv.ColorAnnotator(color=COLORS)
LABEL_ANNOTATOR = sv.LabelAnnotator(
    color=COLORS, text_color=sv.Color.from_hex("#000000")
)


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
        self.confidence = 0.5
        self.iou = 0.4
        self.classes = classes
        self.min_detection_size = 20
        self.max_detection_size = 200
        self.detection_manager = DetectionTimeManager()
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

    def _annotate_frame(
        self,
        frame: np.ndarray,
        detections: sv.Detections,
        zones: list[sv.PolygonZone],
        timers: list[FPSBasedTimer],
    ) -> np.ndarray:
        """
        Dibuja polígonos de zonas, bounding boxes generales, IDs de persona
        y cronómetro MM:SS para cada persona dentro de las zonas.
        """
        annotated_frame = frame.copy()

        if len(detections) > 0:
            box_annotator = sv.BoxAnnotator()
            annotated_frame = box_annotator.annotate(
                scene=annotated_frame,
                detections=detections,
            )

            if (
                hasattr(detections, "tracker_id")
                and detections.tracker_id is not None
                and len(detections.tracker_id) == len(detections)
            ):
                valid_tracker_ids = [tid for tid in detections.tracker_id if tid is not None]
                if len(valid_tracker_ids) == len(detections.tracker_id):
                    tracker_labels = [f"ID: {tracker_id}" for tracker_id in detections.tracker_id]
                    label_annotator = sv.LabelAnnotator()
                    annotated_frame = label_annotator.annotate(
                        scene=annotated_frame,
                        detections=detections,
                        labels=tracker_labels,
                    )

        for idx, zone in enumerate(zones):
            annotated_frame = sv.draw_polygon(
                scene=annotated_frame,
                polygon=zone.polygon,
                color=COLORS.by_idx(idx),
            )

            if (
                len(detections) > 0
                and hasattr(detections, "tracker_id")
                and detections.tracker_id is not None
                and len(detections.tracker_id) > 0
            ):
                detections_in_zone = detections[zone.trigger(detections)]
            else:
                detections_in_zone = sv.Detections.empty()

            if len(detections_in_zone) > 0:
                time_in_zone = timers[idx].tick(detections_in_zone)
            else:
                time_in_zone = []

            custom_color_lookup = np.full(detections_in_zone.class_id.shape, idx)

            annotated_frame = COLOR_ANNOTATOR.annotate(
                scene=annotated_frame,
                detections=detections_in_zone,
                custom_color_lookup=custom_color_lookup,
            )
            labels = (
                [
                    f"#{tracker_id} {int(time // 60):02d}:{int(time % 60):02d}"
                    for tracker_id, time in zip(detections_in_zone.tracker_id, time_in_zone)
                ]
                if len(detections_in_zone) > 0 and detections_in_zone.tracker_id is not None
                else []
            )
            annotated_frame = LABEL_ANNOTATOR.annotate(
                scene=annotated_frame,
                detections=detections_in_zone,
                labels=labels,
                custom_color_lookup=custom_color_lookup,
            )

        return annotated_frame

    def run_detections(self, video_path: str, output_video_path: Optional[str] = None) -> Optional[str]:
        """
        Procesa el video con YOLO + ByteTrack, registra tiempos de permanencia en DB
        y si se especifica `output_video_path`, genera el video anotado en formato MP4 (H.264).
        """
        video_info = sv.VideoInfo.from_video_path(video_path=video_path)
        use_sv_bytetrack = hasattr(sv, "ByteTrack")
        tracker = (
            sv.ByteTrack(
                minimum_matching_threshold=0.7,
                lost_track_buffer=60,
                track_activation_threshold=0.60,
                frame_rate=video_info.fps,
            )
            if use_sv_bytetrack
            else None
        )

        frames_generator = sv.get_video_frames_generator(video_path)

        zones = [
            sv.PolygonZone(
                polygon=polygon,
                triggering_anchors=(sv.Position.CENTER,),
            )
            for polygon in self.polygons
        ]
        timers = [FPSBasedTimer(video_info.fps) for _ in zones]

        frame_count = 0
        fps = video_info.fps or 30
        start_datetime = self._get_start_datetime()

        temp_raw_output = f"{output_video_path}.raw.mp4" if output_video_path else None
        video_sink = sv.VideoSink(target_path=temp_raw_output, video_info=video_info) if temp_raw_output else None

        try:
            if video_sink:
                video_sink.__enter__()

            for frame in frames_generator:
                video_time = start_datetime + timedelta(seconds=frame_count / fps)
                frame_count += 1

                if use_sv_bytetrack and tracker is not None:
                    results = self.model(frame, conf=self.confidence, iou=self.iou, verbose=False)[0]
                    detections = sv.Detections.from_ultralytics(results)
                    detections = detections[find_in_list(detections.class_id, self.classes)]
                    if len(detections) > 0:
                        detections = tracker.update_with_detections(detections)
                    else:
                        detections = sv.Detections.empty()
                else:
                    # Compatible con supervision >= 0.28 usando ByteTrack nativo de Ultralytics
                    results = self.model.track(
                        frame,
                        persist=True,
                        conf=self.confidence,
                        iou=self.iou,
                        classes=self.classes,
                        tracker="bytetrack.yaml",
                        verbose=False,
                    )[0]
                    detections = sv.Detections.from_ultralytics(results)
                    if len(detections) == 0 or detections.tracker_id is None:
                        detections = sv.Detections.empty()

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

                if video_sink:
                    annotated_frame = self._annotate_frame(frame, detections, zones, timers)
                    video_sink.write_frame(annotated_frame)

        finally:
            if video_sink:
                video_sink.__exit__(None, None, None)

        final_video_time = start_datetime + timedelta(seconds=frame_count / fps)
        self.cleanup_active_tracks(final_video_time)

        # Optimizar el video de salida con FFmpeg (H.264 + faststart) para reproducción universal
        if output_video_path and temp_raw_output and os.path.isfile(temp_raw_output):
            try:
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-i",
                        temp_raw_output,
                        "-c:v",
                        "libx264",
                        "-preset",
                        "fast",
                        "-crf",
                        "23",
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart",
                        output_video_path,
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                os.remove(temp_raw_output)
                print(f"🎥 Video procesado H.264 generado en: {output_video_path}")
            except Exception as e:
                print(f"⚠️ FFmpeg H.264 falló ({e}), conservando MP4 estándar de OpenCV")
                shutil.move(temp_raw_output, output_video_path)

            return output_video_path

        return None
