# Registro de personal · Cruz Roja

Versión gratuita para Render Free + Supabase Free.

- Render aloja el formulario móvil y el panel administrativo.
- PostgreSQL de Supabase guarda los datos fuera del sistema de archivos efímero de Render.
- La lista de operarios, marcaciones y horas mensuales se conserva entre reinicios y despliegues de Render.
- Supabase Cron limpia los turnos cerrados anteriores al mes actual el día 4 a las 00:00 de Costa Rica (06:00 UTC). Mantiene la ficha de operarios y los turnos abiertos.
- El formulario público sigue en modo directo para móviles (sin QR), como en la versión anterior.

## Configuración necesaria

1. Crear un proyecto gratuito en https://supabase.com.
2. Abrir SQL Editor y ejecutar `supabase/instalacion.sql`.
3. En Supabase > Connect, copiar el URI de **Session pooler**. No usar la clave anon ni service_role.
4. En Render > servicio `registro-cruz-roja` > Environment, agregar `DATABASE_URL` con ese URI.
5. Configurar `APP_ENV=production`, `MODO_DEMO_WEB=1` y `COOKIE_SECURE=1`.
6. Desplegar la rama conectada a Render.

`DATABASE_URL` es un secreto del servidor. No subirlo a GitHub, HTML ni JavaScript.

## Desarrollo local

Sin `DATABASE_URL`, la app usa SQLite local para pruebas.

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

## Límites del plan gratuito

Render Free puede tardar cerca de un minuto en despertar después de 15 minutos sin tráfico. Supabase Free incluye 500 MB y puede pausar proyectos con muy poca actividad durante una semana; al reactivarlo, los datos se conservan. No es un SLA ni un servicio institucional con disponibilidad garantizada.

## Seguridad

El formulario directo sin QR no verifica la identidad real de la persona; el código de operario y el User-Agent no son autenticación. Esta versión es para pruebas controladas. Antes de utilizarla como registro oficial de asistencia, agregar autenticación individual y controles de autorización aprobados por la Cruz Roja.
