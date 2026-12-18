-- Registro Cruz Roja: esquema PostgreSQL y limpieza mensual.
-- Ejecutar una sola vez en Supabase > SQL Editor, con el rol postgres.

create extension if not exists pg_cron with schema pg_catalog;

grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;

create table if not exists public.operarios (
    codigo text primary key,
    nombre text not null,
    apellido text not null,
    creado_utc text not null
);

create table if not exists public.turnos (
    id bigserial primary key,
    codigo text not null references public.operarios(codigo),
    entrada_utc text not null,
    entrada_celular text not null,
    entrada_zona text not null,
    salida_utc text,
    salida_celular text,
    salida_zona text
);

create unique index if not exists uq_turno_abierto
    on public.turnos(codigo) where salida_utc is null;
create unique index if not exists uq_turno_codigo_entrada
    on public.turnos(codigo, entrada_utc);
create index if not exists ix_turnos_entrada
    on public.turnos(entrada_utc desc);

create table if not exists public.intentos_admin (
    ip text not null,
    fallo_utc text not null
);
create index if not exists ix_intentos_admin
    on public.intentos_admin(ip, fallo_utc);

create table if not exists public.limpiezas_mensuales (
    mes text primary key,
    ejecutada_utc text not null,
    turnos_eliminados integer not null default 0
);

create table if not exists public.sesiones (
    sid_hash text primary key,
    administrador integer not null default 0,
    permiso_escaneo_hasta text,
    csrf text not null,
    expira_utc text not null
);

-- Las tablas no se exponen mediante la API pública de Supabase.
-- El servidor Render se conecta con DATABASE_URL (rol postgres) únicamente.
alter table public.operarios enable row level security;
alter table public.turnos enable row level security;
alter table public.intentos_admin enable row level security;
alter table public.limpiezas_mensuales enable row level security;
alter table public.sesiones enable row level security;
revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;

-- Ejecuta la limpieza una sola vez por mes. Mantiene operarios y turnos abiertos.
create or replace function public.limpiar_marcaciones_cruz_roja()
returns integer
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
    v_mes text;
    v_inicio_mes timestamptz;
    v_eliminados integer := 0;
begin
    perform pg_advisory_xact_lock(7319042026);

    v_mes := to_char(clock_timestamp() at time zone 'America/Costa_Rica', 'YYYY-MM');
    v_inicio_mes := date_trunc(
        'month', clock_timestamp() at time zone 'America/Costa_Rica'
    ) at time zone 'America/Costa_Rica';

    if exists (select 1 from public.limpiezas_mensuales where mes = v_mes) then
        return 0;
    end if;

    delete from public.turnos
    where salida_utc is not null
      and salida_utc::timestamptz < v_inicio_mes;
    get diagnostics v_eliminados = row_count;

    insert into public.limpiezas_mensuales(mes, ejecutada_utc, turnos_eliminados)
    values (v_mes, clock_timestamp()::text, v_eliminados)
    on conflict (mes) do nothing;

    delete from public.sesiones where expira_utc::timestamptz < clock_timestamp();
    delete from public.intentos_admin
      where fallo_utc::timestamptz < clock_timestamp() - interval '15 days';

    return v_eliminados;
end;
$$;

revoke all on function public.limpiar_marcaciones_cruz_roja() from public, anon, authenticated;
grant execute on function public.limpiar_marcaciones_cruz_roja() to postgres;

-- Supabase mantiene PostgreSQL en UTC. 06:00 UTC = 00:00 en Costa Rica.
-- El mismo nombre actualiza el trabajo si se ejecuta el script otra vez.
select cron.schedule(
    'cruz-roja-limpieza-mensual',
    '0 6 4 * *',
    'select public.limpiar_marcaciones_cruz_roja();'
);

-- Verificar que el trabajo quedó programado:
select jobid, jobname, schedule, command
from cron.job
where jobname = 'cruz-roja-limpieza-mensual';
