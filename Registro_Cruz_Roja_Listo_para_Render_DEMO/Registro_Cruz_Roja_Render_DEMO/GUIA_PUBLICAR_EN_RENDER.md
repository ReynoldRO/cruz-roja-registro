# Publicar gratis: Render Free + Supabase Free

## Qué cambia

Render Free tiene un sistema de archivos efímero. Esta versión deja de guardar las marcaciones en SQLite cuando se ejecuta en producción y usa PostgreSQL de Supabase. Así, reiniciar, suspender o volver a desplegar Render no borra las marcaciones.

## A. Crear la base de datos gratuita

1. Entrá a https://supabase.com y creá una cuenta.
2. Creá un proyecto con el plan Free. Guardá la contraseña de base de datos en un gestor seguro.
3. Esperá a que el proyecto termine de aprovisionarse.
4. Abrí **SQL Editor** y creá una consulta nueva.
5. Abrí el archivo `supabase/instalacion.sql` del ZIP, copiá todo su contenido y pegalo en SQL Editor.
6. Presioná **Run**. Al final debe aparecer el trabajo `cruz-roja-limpieza-mensual`.
7. Si el comando `CREATE EXTENSION pg_cron` da error, habilitá `pg_cron` en **Database > Extensions** y ejecutá otra vez el SQL.

## B. Obtener la conexión segura

1. En Supabase, presioná **Connect**.
2. Elegí **Session pooler** (no Direct connection, porque Render puede no tener ruta IPv6 hacia la conexión directa).
3. Copiá el URI PostgreSQL completo. Sustituí el marcador de contraseña por la contraseña que creaste, si el panel lo pide.
4. No compartás el URI: contiene credenciales con acceso a la base de datos.

## C. Configurar el Render que ya existe

1. Entrá a https://dashboard.render.com y abrí el servicio existente `registro-cruz-roja`.
2. Abrí **Environment**.
3. Agregá `DATABASE_URL` y pegá el URI Session pooler de Supabase.
4. Verificá estas variables:
   - `APP_ENV` = `production`
   - `MODO_DEMO_WEB` = `1`
   - `MODO_PRUEBA` = `0`
   - `COOKIE_SECURE` = `1`
   - `ADMIN_PASSWORD` = una contraseña administrativa larga y única
   - `COOKIE_SECRET` = un secreto aleatorio largo
5. Guardá los cambios.

No agregues un disco persistente ni cambies a un plan pagado. En el nuevo `render.yaml`, el plan es `free`.

## (Opcional) Conservar los registros que todavía existan

Antes de reemplazar el código, si el panel antiguo todavía muestra marcaciones, entrá a `/admin` y descargá **Historial CSV**. Los registros que ya desaparecieron del almacenamiento temporal no se pueden recuperar.

Después de ejecutar `supabase/instalacion.sql`, podés importar ese CSV desde tu computadora:

```powershell
python -m pip install -r requirements.txt
$env:DATABASE_URL = "PEGÁ_AQUÍ_EL_URI_SESSION_POOLER_DE_SUPABASE"
python migrar_csv_supabase.py .\marcaciones-cruz-roja.csv
Remove-Item Env:DATABASE_URL
```

No compartás el URI ni una captura de la terminal mientras la variable esté configurada.

## D. Reemplazar el código en GitHub

1. Descomprimí el ZIP.
2. Abrí el mismo repositorio conectado a Render.
3. Entrá a la carpeta raíz del proyecto (donde están `main.py`, `requirements.txt` y `render.yaml`).
4. Reemplazá los archivos por los nuevos, incluyendo `main.py`, `requirements.txt`, `render.yaml`, `.python-version`, `README.md`, `GUIA_PUBLICAR_EN_RENDER.md`, `supabase/` y `tests/`.
5. No subás `.env`, `DATABASE_URL`, contraseñas, `instance/config.json` ni archivos SQLite.
6. Hacé **Commit changes** en la rama que usa Render (normalmente `main`).
7. Render detectará el commit y hará el deploy. Si no, usá **Manual Deploy > Deploy latest commit**.

**Root Directory:** mantené el mismo que ya funciona en tu servicio. Si Render ejecuta `main.py` correctamente, no lo cambies.

## E. Comprobar que los datos persisten

1. Esperá a que Render muestre `Live`.
2. Abrí el formulario desde un celular y registrá una entrada y una salida ficticias.
3. Abrí `/admin` y comprobá que aparezcan la persona y las horas.
4. En Render, reiniciá el servicio.
5. Volvé a `/admin`: los registros deben seguir apareciendo porque están en Supabase.

Si Render muestra `Falta DATABASE_URL`, falta configurar esa variable en Environment. Si muestra un error de conexión, revisá que pegaste el URI **Session pooler** completo y la contraseña correcta.

## Limpieza mensual

El SQL crea un trabajo de Supabase Cron para las 06:00 UTC del día 4, equivalente a las 00:00 en Costa Rica. Borra turnos cerrados cuya salida sea anterior al primer día del mes actual. Conserva los operarios, los turnos abiertos y las marcaciones del mes en curso. La aplicación también ejecuta una limpieza de recuperación cuando inicia después del día 4.

Para revisar las ejecuciones, en Supabase abrí **Integrations > Cron** o ejecutá:

```sql
select *
from cron.job_run_details
where jobid = (select jobid from cron.job where jobname = 'cruz-roja-limpieza-mensual')
order by start_time desc
limit 10;
```

## Límites importantes de los planes gratuitos

- Render Free se suspende después de 15 minutos sin tráfico y puede tardar alrededor de un minuto en despertar. Su disco local se borra al suspenderse/reiniciarse; por eso no se usa para guardar marcaciones.
- Supabase Free ofrece 500 MB y puede pausar un proyecto con muy poca actividad durante 7 días. Los datos permanecen mientras está pausado, pero la web no podrá consultarlos hasta reactivar el proyecto. El uso diario suele ayudar a mantenerlo activo, pero no es una garantía.
- El plan gratuito no ofrece SLA ni respaldos automáticos diarios. Exportá el CSV de administración con regularidad y guardá copias seguras.
- La aplicación conserva el acceso directo sin QR y no autentica realmente al operario. No utilizar para asistencia oficial hasta implementar identidad individual, autorización y aprobación institucional.
