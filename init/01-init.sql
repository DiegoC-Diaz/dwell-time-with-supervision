-- Esquema de Base de Datos: Vision Analytics (Docker Init Script)

-- 1. Tabla: public.zones (debe crearse primero por las llaves foráneas)
CREATE TABLE IF NOT EXISTS public.zones
(
    id SERIAL PRIMARY KEY,
    zone_name character varying(100) NOT NULL UNIQUE,
    zone_type character varying(50) NOT NULL,
    coordinates jsonb NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);

-- 2. Tabla: public.detection_times
CREATE TABLE IF NOT EXISTS public.detection_times
(
    id BIGSERIAL PRIMARY KEY,
    zone_id integer NOT NULL,
    time_s integer NOT NULL,
    start_time timestamp with time zone NOT NULL,
    end_time timestamp with time zone NOT NULL,
    CONSTRAINT detection_times_zone_id_fkey FOREIGN KEY (zone_id)
        REFERENCES public.zones (id) ON DELETE CASCADE
);

-- Índices para acelerar las consultas de métricas y KPIs por fecha y zona
CREATE INDEX IF NOT EXISTS idx_detection_times_start_end
    ON public.detection_times (start_time, end_time);

CREATE INDEX IF NOT EXISTS idx_detection_times_zone_start_end
    ON public.detection_times (zone_id, start_time, end_time);

-- 3. Tabla: public.processes
CREATE TABLE IF NOT EXISTS public.processes
(
    id BIGSERIAL PRIMARY KEY,
    zone_id integer NOT NULL,
    process_name character varying(255) NOT NULL,
    model_id character varying(50) NOT NULL,
    start_time timestamp with time zone NOT NULL,
    end_time timestamp with time zone NOT NULL,
    video_path character varying(255),
    processed_video_path character varying(255),
    status character varying(30) NOT NULL DEFAULT 'processing',
    is_done boolean NOT NULL DEFAULT false,
    CONSTRAINT processes_zone_id_fkey FOREIGN KEY (zone_id)
        REFERENCES public.zones (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_processes_zone_id
    ON public.processes (zone_id);
