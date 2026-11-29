"""
Módulo de integración con Azure Blob Storage (compatible con Azurite en local y Azure real en producción)
con caché local en /data/videos para procesamiento de video con OpenCV/YOLO.
"""

import os
import re
import shutil
from datetime import datetime
from typing import Optional, List, Dict, Any
from azure.storage.blob import BlobServiceClient, ContentSettings

# Connection string por defecto de Azurite apuntando al servicio `azurite` de Docker Compose
DEFAULT_AZURITE_CONN_STR = (
    "DefaultEndpointsProtocol=http;"
    "AccountName=devstoreaccount1;"
    "AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;"
    "BlobEndpoint=http://azurite:10000/devstoreaccount1;"
)

VIDEOS_BASE_DIR = os.getenv("VIDEOS_DIR", "/data/videos")
RAW_VIDEOS_DIR = os.path.join(VIDEOS_BASE_DIR, "raw")
PROCESSED_VIDEOS_DIR = os.path.join(VIDEOS_BASE_DIR, "processed")

AZURE_CONTAINER_RAW = os.getenv("AZURE_CONTAINER_RAW", "videos-raw")
AZURE_CONTAINER_PROCESSED = os.getenv("AZURE_CONTAINER_PROCESSED", "videos-processed")


def _ensure_local_dirs() -> None:
    os.makedirs(RAW_VIDEOS_DIR, exist_ok=True)
    os.makedirs(PROCESSED_VIDEOS_DIR, exist_ok=True)


def get_blob_service_client() -> Optional[BlobServiceClient]:
    """
    Retorna un BlobServiceClient conectado a Azure Blob Storage o Azurite.
    """
    conn_str = os.getenv("AZURE_STORAGE_CONNECTION_STRING", DEFAULT_AZURITE_CONN_STR)
    if not conn_str:
        return None
    try:
        return BlobServiceClient.from_connection_string(conn_str)
    except Exception as e:
        print(f"⚠️ Error al crear BlobServiceClient: {e}")
        return None


def ensure_blob_containers() -> bool:
    """
    Asegura que existan los directorios locales y los contenedores en Azure Blob Storage / Azurite.
    """
    _ensure_local_dirs()
    client = get_blob_service_client()
    if not client:
        return False

    try:
        for container_name in (AZURE_CONTAINER_RAW, AZURE_CONTAINER_PROCESSED):
            container_client = client.get_container_client(container_name)
            if not container_client.exists():
                container_client.create_container()
                print(f"✅ Contenedor Azure Blob creado: {container_name}")
        return True
    except Exception as e:
        print(f"⚠️ No se pudieron verificar/crear los contenedores en Azure Blob Storage: {e}")
        return False


def sanitize_filename(filename: str) -> str:
    """
    Limpia el nombre de archivo para evitar caracteres especiales o path traversal.
    """
    base = os.path.basename(filename or "video.mp4")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "video.mp4"


def save_and_upload_raw_video(file_obj, original_filename: str) -> Dict[str, Any]:
    """
    Guarda un archivo de video subido en la caché local (/data/videos/raw)
    y lo sube al contenedor `videos-raw` de Azure Blob Storage.
    """
    _ensure_local_dirs()
    safe_name = sanitize_filename(original_filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    blob_name = f"{timestamp}_{safe_name}"
    local_path = os.path.join(RAW_VIDEOS_DIR, blob_name)

    # 1. Guardar en disco local del contenedor para acceso inmediato
    with open(local_path, "wb") as out_file:
        shutil.copyfileobj(file_obj, out_file)

    size_bytes = os.path.getsize(local_path)
    azure_uploaded = False

    # 2. Subir a Azure Blob Storage / Azurite
    client = get_blob_service_client()
    if client:
        try:
            ensure_blob_containers()
            blob_client = client.get_blob_client(container=AZURE_CONTAINER_RAW, blob=blob_name)
            with open(local_path, "rb") as data:
                blob_client.upload_blob(
                    data,
                    overwrite=True,
                    content_settings=ContentSettings(content_type="video/mp4"),
                )
            azure_uploaded = True
            print(f"☁️ Video subido a Azure Blob Storage ({AZURE_CONTAINER_RAW}/{blob_name})")
        except Exception as e:
            print(f"⚠️ Video guardado localmente pero falló la subida a Azure Blob: {e}")

    return {
        "blob_name": blob_name,
        "original_filename": safe_name,
        "video_path": blob_name,
        "local_path": local_path,
        "size_bytes": size_bytes,
        "azure_uploaded": azure_uploaded,
    }


def list_available_raw_videos() -> List[Dict[str, Any]]:
    """
    Lista los videos disponibles combinando Azure Blob Storage (`videos-raw`) y la caché local.
    """
    _ensure_local_dirs()
    videos_by_name: Dict[str, Dict[str, Any]] = {}

    # 1. Consultar Azure Blob Storage
    client = get_blob_service_client()
    if client:
        try:
            container_client = client.get_container_client(AZURE_CONTAINER_RAW)
            if container_client.exists():
                for blob in container_client.list_blobs():
                    videos_by_name[blob.name] = {
                        "blob_name": blob.name,
                        "video_path": blob.name,
                        "size_bytes": blob.size,
                        "created_at": blob.last_modified.isoformat() if blob.last_modified else None,
                        "source": "azure",
                    }
        except Exception as e:
            print(f"⚠️ No se pudo listar Azure Blob Storage: {e}")

    # 2. Completar con archivos en caché local (/data/videos/raw y /data/videos)
    for folder in (RAW_VIDEOS_DIR, VIDEOS_BASE_DIR):
        if os.path.isdir(folder):
            for entry in os.listdir(folder):
                full_path = os.path.join(folder, entry)
                if os.path.isfile(full_path) and entry.lower().endswith((".mp4", ".avi", ".mov", ".mkv", ".webm")):
                    if entry not in videos_by_name:
                        stat = os.stat(full_path)
                        videos_by_name[entry] = {
                            "blob_name": entry,
                            "video_path": entry,
                            "size_bytes": stat.st_size,
                            "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            "source": "local",
                        }

    videos = list(videos_by_name.values())
    videos.sort(key=lambda v: v.get("created_at") or "", reverse=True)
    return videos


def resolve_raw_video_to_local(video_ref: str) -> str:
    """
    Dado un nombre de blob o ruta de video, devuelve una ruta local existente en el contenedor.
    Si el archivo no está en disco local pero sí en Azure Blob Storage, lo descarga a /data/videos/raw/.
    """
    _ensure_local_dirs()

    # Si ya es una ruta absoluta o relativa existente en el contenedor
    if os.path.isfile(video_ref):
        return video_ref

    blob_name = os.path.basename(video_ref)
    candidate_paths = [
        os.path.join(RAW_VIDEOS_DIR, blob_name),
        os.path.join(VIDEOS_BASE_DIR, blob_name),
    ]
    for path in candidate_paths:
        if os.path.isfile(path):
            return path

    # Intentar descargar desde Azure Blob Storage
    target_local_path = os.path.join(RAW_VIDEOS_DIR, blob_name)
    client = get_blob_service_client()
    if client:
        try:
            blob_client = client.get_blob_client(container=AZURE_CONTAINER_RAW, blob=blob_name)
            if blob_client.exists():
                print(f"⬇️ Descargando video '{blob_name}' desde Azure Blob Storage a {target_local_path}...")
                with open(target_local_path, "wb") as f:
                    download_stream = blob_client.download_blob()
                    download_stream.readinto(f)
                print(f"✅ Video descargado localmente: {target_local_path}")
                return target_local_path
        except Exception as e:
            print(f"❌ Error descargando '{blob_name}' desde Azure Blob Storage: {e}")

    raise FileNotFoundError(
        f"No se encontró el video '{video_ref}' ni en caché local ({RAW_VIDEOS_DIR}) ni en Azure Blob Storage ({AZURE_CONTAINER_RAW})."
    )


def upload_processed_video(local_processed_path: str, blob_name: Optional[str] = None) -> str:
    """
    Sube un video ya procesado y anotado por YOLO al contenedor `videos-processed` de Azure Blob Storage.
    Retorna el nombre del blob procesado.
    """
    _ensure_local_dirs()
    if not os.path.isfile(local_processed_path):
        raise FileNotFoundError(f"El video procesado no existe en: {local_processed_path}")

    final_blob_name = blob_name or os.path.basename(local_processed_path)

    client = get_blob_service_client()
    if client:
        try:
            ensure_blob_containers()
            blob_client = client.get_blob_client(container=AZURE_CONTAINER_PROCESSED, blob=final_blob_name)
            with open(local_processed_path, "rb") as data:
                blob_client.upload_blob(
                    data,
                    overwrite=True,
                    content_settings=ContentSettings(content_type="video/mp4"),
                )
            print(f"☁️ Video procesado subido a Azure Blob Storage ({AZURE_CONTAINER_PROCESSED}/{final_blob_name})")
        except Exception as e:
            print(f"⚠️ No se pudo subir el video procesado a Azure Blob Storage (se conserva en caché local): {e}")

    return final_blob_name


def resolve_processed_video_to_local(processed_ref: str) -> str:
    """
    Obtiene la ruta local del video procesado. Si no está en /data/videos/processed,
    lo descarga desde el contenedor `videos-processed` de Azure Blob Storage.
    """
    _ensure_local_dirs()

    if os.path.isfile(processed_ref):
        return processed_ref

    blob_name = os.path.basename(processed_ref)
    local_path = os.path.join(PROCESSED_VIDEOS_DIR, blob_name)
    if os.path.isfile(local_path):
        return local_path

    client = get_blob_service_client()
    if client:
        try:
            blob_client = client.get_blob_client(container=AZURE_CONTAINER_PROCESSED, blob=blob_name)
            if blob_client.exists():
                print(f"⬇️ Descargando video procesado '{blob_name}' desde Azure Blob Storage...")
                with open(local_path, "wb") as f:
                    download_stream = blob_client.download_blob()
                    download_stream.readinto(f)
                return local_path
        except Exception as e:
            print(f"❌ Error descargando video procesado desde Azure Blob: {e}")

    raise FileNotFoundError(f"Video procesado '{processed_ref}' no encontrado.")
