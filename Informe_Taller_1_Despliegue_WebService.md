# Taller 1: Creación y Despliegue de un Web Service en la Nube

**Programa:** Maestría en Computación para el Desarrollo de Aplicaciones Inteligentes — Universidad del Valle  
**Asignatura:** Computación Distribuida y Frameworks para el Desarrollo de Aplicaciones Inteligentes  
**Actividad:** Actividad 7 — Taller 1 (Evaluativa, 15%)  
**Estudiante:** Leonardo Bastidas (`leonardo.bastidas@correounivalle.edu.co`)  
**Fecha:** Diciembre 2026  

---

## Resumen Ejecutivo y Enlaces de Entrega

| Elemento | Referencia Verificada |
|---|---|
| **Repositorio GitHub (código fuente + `Dockerfile`)** | https://github.com/lejabamo/taller-1-webservice |
| **Imagen publicada en Docker Hub** | https://hub.docker.com/r/leobas007/colombia-weather-service (`1.0`, `latest`, `46.4 MB`) |
| **Instancia AWS EC2** | `taller1-weather-ec2` (`i-0070bcf08b7776b7b`) · `t3.micro` · Ubuntu (`us-east-2`) |
| **URL pública de demostración** | `http://18.116.235.9/` · `http://ec2-18-116-235-9.us-east-2.compute.amazonaws.com/` |
| **Endpoint de diagnóstico (`/health`)** | `http://18.116.235.9/health` (`hostname: 3b450561a3ca`, `status: ok`) |

---

## 1. Contexto Conceptual: De Proceso Local a Servicio de Red

Un **proceso** es una instancia de un programa en ejecución administrada por el sistema operativo, con su propio espacio de memoria y flujo de control. En su forma más simple (por ejemplo, ejecutar `python weather_service.py popayan`), el proceso recibe argumentos locales, consulta una fuente externa, imprime el resultado y finaliza.

Cuando dicho proceso se encapsula dentro de un servidor HTTP/WSGI (**Flask + Gunicorn**) vinculado a un puerto de red (`0.0.0.0:5000`), se transforma en un **servicio de red**: un proceso persistente capaz de recibir peticiones concurrentes sobre TCP/HTTP desde navegadores o aplicaciones cliente y responder con vistas HTML o estructuras JSON estandarizadas.

Al empaquetar el servicio en un **contenedor Docker**, se integra el código fuente, el intérprete de Python y todas sus dependencias en una imagen inmutable y portátil. Esto elimina inconsistencias entre entornos de desarrollo y producción, permitiendo publicar la imagen en un registro abierto (**Docker Hub**) y desplegarla de manera reproducible sobre una máquina virtual en la nube pública (**AWS EC2**).

```mermaid
flowchart LR
    C["Cliente externo (Navegador / REST)"] -->|HTTP :80 -> :5000| EC2["AWS EC2 — us-east-2 (18.116.235.9)"]
    subgraph EC2["Instancia Ubuntu t3.micro (Free Tier)"]
        subgraph DK["Contenedor Docker: leobas007/colombia-weather-service:1.0"]
            APP["Gunicorn + Flask (app.py)"] --> SVC["Módulo de negocio (weather_service.py)"]
        end
    end
    SVC -->|HTTPS GET| API["Open-Meteo API"]
    HUB["Docker Hub (leobas007)"] -.->|docker pull| DK
    GIT["GitHub (lejabamo/taller-1-webservice)"] -.->|Código fuente| HUB
```

---

## 2. Desarrollo del Web Service (Python + Flask)

Se diseñó **Monitor Climático de Colombia**, un servicio web ligero y autocontenido que consulta en tiempo real la API abierta de *Open-Meteo* para siete ciudades colombianas (Popayán, Cali, Bogotá, Medellín, Barranquilla, Cartagena y Pasto), calcula métricas agregadas a 7 días (temperatura promedio, mínima, máxima y precipitación acumulada) e incorpora un mecanismo de respaldo local (*fallback*) ante eventuales fallos de conectividad externa.

### Arquitectura de archivos
- `weather_service.py`: lógica de negocio ejecutable tanto desde línea de comandos (CLI) como importada por el servidor web.
- `app.py`: aplicación Flask con interfaz web (`GET /`) y endpoints REST (`GET /api/weather`, `GET /api/weather/<ciudad>`, `GET /api/cities`, `GET /health`).
- `templates/index.html`: interfaz web sobria y responsiva que muestra KPIs, pronóstico diario a 7 días y el identificador (`hostname`) del contenedor que atiende la solicitud.
- `test_app.py`: suite de 5 pruebas unitarias e integración (`unittest`), todas ejecutadas satisfactoriamente (`Ran 5 tests in 0.232s — OK`).

---

## 3. Contenerización con Docker y Validación Local

El archivo `Dockerfile` parte de la imagen oficial `python:3.11-slim`, instala únicamente las dependencias declaradas en `requirements.txt` (`Flask==3.1.0`, `requests==2.32.3`, `gunicorn==23.0.0`), crea un usuario no privilegiado (`appuser`) por buenas prácticas de seguridad y expone el puerto `5000` mediante **Gunicorn** (2 *workers*, 4 *threads*).

### Comandos ejecutados
```bash
docker build -t colombia-weather-service:1.0 .
docker run -d --name weather-test -p 5000:5000 colombia-weather-service:1.0
```

### Evidencia 1 — Dashboard del servicio ejecutándose en Docker local (`http://localhost:5000`)
![Dashboard local en Docker](evidencias/01_local_dashboard.png)

### Evidencia 2 — Endpoint de salud `/health` en Docker local
![Health endpoint local](evidencias/02_local_health.png)

---

## 4. Publicación en GitHub y Docker Hub

El código fuente, el `Dockerfile`, las pruebas y la documentación fueron versionados en Git y publicados en el repositorio público de GitHub:
- **GitHub:** https://github.com/lejabamo/taller-1-webservice

Posteriormente, la imagen se etiquetó y publicó en **Docker Hub** bajo el repositorio público `leobas007/colombia-weather-service` (tags `1.0` y `latest`, `linux/amd64`, tamaño comprimido `46.4 MB`, digest `sha256:608792f739e38babe0759405d3301abc4f4443c7a9fa3357026cb41f14ba024e`):

```bash
docker tag colombia-weather-service:1.0 leobas007/colombia-weather-service:1.0
docker tag colombia-weather-service:1.0 leobas007/colombia-weather-service:latest
docker push leobas007/colombia-weather-service:1.0
docker push leobas007/colombia-weather-service:latest
```

### Evidencia 3 — Repositorio público en GitHub
![Repositorio GitHub](evidencias/03_github_repo.png)

### Evidencia 4 — Imagen publicada en Docker Hub (`leobas007/colombia-weather-service`)
![Imagen en Docker Hub](evidencias/04_dockerhub_published.png)

---

## 5. Despliegue en Nube Pública (AWS EC2)

Se aprovisionó una máquina virtual en **Amazon Web Services (AWS EC2)** en la región `us-east-2` (Ohio), utilizando recursos elegibles para la capa gratuita (*Free Tier*):

- **Nombre:** `taller1-weather-ec2` (`i-0070bcf08b7776b7b`)
- **Tipo de instancia:** `t3.micro`
- **Sistema operativo:** Ubuntu Server (`amd64`, *Free tier eligible*)
- **Par de claves SSH:** `taller1-key` (RSA, `.pem`)
- **Grupo de seguridad:** tráfico **SSH (puerto 22)** y **HTTP (puerto 80)** habilitado desde Internet (`0.0.0.0/0`).

### Evidencia 5 — Configuración de la instancia EC2 y reglas de red (HTTP/SSH)
![Configuración EC2](evidencias/05_ec2_config.png)

### Evidencia 6 — Instancia `taller1-weather-ec2` en ejecución con IP pública `18.116.235.9`
![Instancia EC2 en ejecución](evidencias/06_ec2_running.png)

### Acondicionamiento de la máquina virtual y ejecución del contenedor vía SSH
Una vez en ejecución la instancia, se estableció conexión SSH con `taller1-key.pem`, se instaló Docker (`docker.io`), se habilitó al usuario `ubuntu` en el grupo `docker` y se desplegó el contenedor mapeando el puerto público `80` al puerto `5000` del contenedor:

```bash
ssh -i taller1-key.pem ubuntu@18.116.235.9
sudo apt-get update -y && sudo apt-get install -y docker.io
sudo systemctl enable --now docker
sudo usermod -aG docker ubuntu
sudo docker run -d --name weather-service --restart unless-stopped -p 80:5000 leobas007/colombia-weather-service:1.0
```

### Validación externa desde Internet
Se verificó la respuesta HTTP pública desde el exterior de la instancia:
- `GET http://18.116.235.9/health` → `{"hostname": "3b450561a3ca", "service": "colombia-weather-service", "status": "ok", "version": "1.0.0"}`
- `GET http://18.116.235.9/api/weather/popayan` → `{"city": "Popayán", "source": "open-meteo-live", "host_node": "3b450561a3ca", "current": {"temperature_c": 25.0, "humidity_pct": 54, "wind_kmh": 5.5, "precipitation_mm": 0.1}}`

### Evidencia 7 — Servicio web operando en la nube pública (`http://18.116.235.9/`)
![Servicio en vivo en AWS EC2](evidencias/07_ec2_live_dashboard.png)

---

## 6. Guía Detallada Paso a Paso (Resumen de Replicación)

Para comprender y replicar de principio a fin el flujo completo de despliegue:

1. **Separación de lógica y capa web (Python + Flask)**: Se escribió `weather_service.py` como módulo independiente que consulta *Open-Meteo* y calcula el promedio, mínimo y máximo a 7 días. Luego `app.py` expuso esa lógica en rutas HTTP (`/`, `/api/weather/<ciudad>`, `/health`) y se validó con `python -m unittest test_app.py -v` (5/5 pruebas aprobadas).
2. **Empaquetado en contenedor (`Dockerfile`)**: Se definió una imagen ligera basada en `python:3.11-slim`, se instalaron dependencias con `requirements.txt`, se configuró un usuario no-root (`appuser`) y se lanzó con `gunicorn` en el puerto `5000`. Se construyó con `docker build -t colombia-weather-service:1.0 .` y se probó localmente en `http://localhost:5000`.
3. **Control de versiones y registro público (GitHub + Docker Hub)**: Se versionó el proyecto en `https://github.com/lejabamo/taller-1-webservice` y se publicó la imagen inmutable en `leobas007/colombia-weather-service:1.0` mediante `docker tag` y `docker push`.
4. **Aprovisionamiento en nube pública (AWS EC2)**: Se lanzó una instancia Ubuntu `t3.micro` (*Free Tier*) en `us-east-2` con llave SSH (`taller1-key.pem`) y grupo de seguridad permitiendo puertos `22` (SSH) y `80` (HTTP).
5. **Despliegue remoto vía SSH**: Se restringieron permisos del archivo `.pem`, se estableció conexión `ssh -i taller1-key.pem ubuntu@18.116.235.9`, se instaló `docker.io` y se ejecutó `docker run -d --restart unless-stopped -p 80:5000 leobas007/colombia-weather-service:1.0`, dejando el servicio accesible públicamente desde cualquier navegador en `http://18.116.235.9/`.

---

## 7. Gestión Responsable de Recursos en AWS

Siguiendo la recomendación operativa de la guía del taller, una vez concluidas las pruebas, la verificación en vivo y la captura de evidencias de evaluación, la instancia `taller1-weather-ec2` (`i-0070bcf08b7776b7b`) debe detenerse/terminarse desde *EC2 → Instances → Instance state → Terminate instance* para evitar consumo innecesario de créditos en la cuenta de AWS.

---

## 7. Conclusiones

1. La separación entre la lógica de negocio (`weather_service.py`) y la capa de exposición HTTP (`app.py`) permitió validar el funcionamiento del proceso tanto por CLI como mediante servicio web REST.
2. El uso de Docker garantizó paridad total entre la ejecución local y el despliegue en AWS EC2, reduciendo el tiempo de puesta en marcha en la nube a un único comando `docker run`.
3. La publicación en GitHub y Docker Hub completa el ciclo reproducible de empaquetado, distribución y despliegue en infraestructura de nube pública.
