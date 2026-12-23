# Actividad 7 — Taller 1: Creación y Despliegue de un Web Service en la Nube

**Universidad del Valle · Facultad de Ingeniería**  
**Programa:** Maestría en Computación para el Desarrollo de Aplicaciones Inteligentes  
**Asignatura:** Computación Distribuida y Frameworks para Aplicaciones Inteligentes  
**Estudiante:** Ing. Leonardo Javier Bastidas Moreno (`leonardo.bastidas@correounivalle.edu.co`)  
**Fecha:** Diciembre 2026  

---

## Introducción y objetivos

Este documento describe el desarrollo, la contenerización, la publicación y el despliegue en nube pública de un servicio web construido en Python con Flask (**Monitor Climático de Colombia**), correspondiente al Taller 1 (Actividad 7, 15 % de la evaluación del curso). El objetivo principal es recorrer de forma práctica y verificable el paso de un script local por línea de comandos a un servicio HTTP/REST empaquetado en Docker y expuesto desde una máquina virtual en Amazon Web Services (AWS EC2).

En la guía original del taller el escenario de referencia utiliza `yfinance` para consultar precios bursátiles y calcular promedios. Para esta entrega se adaptó el mismo patrón cliente–servidor a un dominio meteorológico para siete ciudades de Colombia mediante la API abierta de Open-Meteo, que no requiere claves privadas de autenticación y resulta menos susceptible a bloqueos por tasa de consultas desde direcciones IP de proveedores de nube pública.

### Resumen de fases y entregables

| Fase del Taller | Alcance técnico implementado | Evidencia verificada |
|---|---|---|
| **Fase 1 — Contexto y arquitectura** | Paso de proceso local a servicio de red, adaptación del dominio y arquitectura en capas (Flask, Gunicorn, Docker y AWS EC2). | Diagrama de arquitectura (Figura 1) y documentación en `README.md`. |
| **Fase 2 — Desarrollo del servicio web** | Módulo de consulta y cálculo (`weather_service.py`), servidor Flask (`app.py`) para siete ciudades colombianas y ruta de respaldo demostrativa (`fallback-cache`). | Suite de 5 pruebas automatizadas (`test_app.py`): 5/5 aprobadas en 0,210 s. |
| **Fase 3 — Contenerización y publicación** | Imagen Docker (`python:3.11-slim`, usuario no privilegiado `appuser`, Gunicorn en puerto `5000`), repositorio Git y publicación en Docker Hub. | GitHub: `lejabamo/taller-1-webservice`<br/>Docker Hub: `leobas007/colombia-weather-service:1.0` (46,4 MB; Figuras 2A–2D). |
| **Fase 4 — Despliegue en AWS EC2** | Instancia Ubuntu `t3.micro` en `us-east-2`, reglas de red (SSH 22 y HTTP 80) y despliegue del contenedor vía SSH. | Instancia `i-0070bcf08b7776b7b` en ejecución; URL pública `http://18.116.235.9/` y `/health` (Figuras 3A, 3B y 4). |
| **Fase 5 — Replicación, costos y cierre** | Pasos de replicación, recomendaciones de seguridad de red (SSH/HTTPS), control de costos en AWS y conclusiones. | Comandos verificados y análisis operativo en la Sección 5. |

### Enlaces públicos de verificación (revisión en vivo)

| Recurso / Endpoint | URL interactiva verificada |
|---|---|
| **Repositorio GitHub (código y `Dockerfile`)** | [https://github.com/lejabamo/taller-1-webservice](https://github.com/lejabamo/taller-1-webservice) |
| **Imagen pública en Docker Hub** | [https://hub.docker.com/r/leobas007/colombia-weather-service](https://hub.docker.com/r/leobas007/colombia-weather-service) (tags `1.0` y `latest`) |
| **Servicio web en vivo (IP pública)** | [http://18.116.235.9/](http://18.116.235.9/) |
| **Servicio web en vivo (DNS público)** | [http://ec2-18-116-235-9.us-east-2.compute.amazonaws.com/](http://ec2-18-116-235-9.us-east-2.compute.amazonaws.com/) |
| **Endpoint de salud (`/health`)** | [http://18.116.235.9/health](http://18.116.235.9/health) (`status: ok`, `hostname: 3b450561a3ca`) |
| **Endpoint REST (`/api/weather/popayan`)** | [http://18.116.235.9/api/weather/popayan](http://18.116.235.9/api/weather/popayan) |

*Nota metodológica: las capturas incluidas corresponden a ejecuciones reales realizadas el 23/12/2026 en Docker Desktop local y en la instancia pública `taller1-weather-ec2` (región `us-east-2`). Se omitieron identificadores internos de la cuenta AWS que no son necesarios para la verificación académica.*

---

## 1. Contexto Conceptual: De Proceso Local a Servicio de Red

### 1.1 Proceso local, servicio de red y contenedor

Un proceso es una instancia de un programa en ejecución administrada por el sistema operativo, con espacio de memoria aislado y un ciclo de vida acotado. Al ejecutar `python weather_service.py popayan`, el proceso solicita los datos a Open-Meteo, calcula las métricas agregadas, imprime la respuesta JSON en la consola y termina.

Para exponer esa funcionalidad a través de la red, el módulo se integra en una aplicación Flask servida mediante Gunicorn sobre `0.0.0.0:5000`. A partir de ese momento el proceso permanece activo atendiendo peticiones HTTP concurrentes desde navegadores o clientes REST, separando al consumidor del entorno en el que se ejecuta el código.

La contenerización con Docker agrupa el intérprete de Python, las librerías declaradas y los archivos de la aplicación en una imagen portable. Esto reduce las diferencias de configuración entre el equipo local y el servidor remoto en AWS EC2, facilitando el despliegue mediante la descarga de la imagen desde Docker Hub.

---

## 2. Desarrollo del Web Service en Python y Flask

### 2.1 Diseño modular, cálculo de métricas y respaldo demostrativo

El servicio separa la lógica de consulta (`weather_service.py`), las rutas HTTP (`app.py`) y la plantilla HTML (`templates/index.html`). Cubre siete ciudades colombianas (Popayán, Cali, Bogotá, Medellín, Barranquilla, Cartagena y Pasto).

Para cada uno de los siete días del pronóstico devuelto por Open-Meteo, la temperatura media diaria se calcula como el punto medio entre la temperatura máxima y la mínima pronosticadas: `temp_avg_c = (temp_max_c + temp_min_c) / 2`, redondeada a un decimal. El promedio semanal (`avg_temp_c`) corresponde a la media aritmética de esos siete valores diarios, también redondeada a un decimal, junto con el mínimo global, el máximo global y la precipitación acumulada.

En caso de fallo de red, tiempo de espera agotado (5 s) o error HTTP del proveedor externo, el servicio activa el modo `fallback-cache`, que genera valores sintéticos demostrativos a partir de referencias base por ciudad. Esta salida se etiqueta explícitamente como `"source": "fallback-cache"` tanto en la interfaz web como en el JSON para distinguirla de las mediciones reales de Open-Meteo y permitir pruebas locales o demostraciones cuando el proveedor externo no responde.

### 2.2 Endpoints disponibles y pruebas automatizadas

| Método | Ruta HTTP | Comportamiento verificado |
|---|---|---|
| `GET` | `/` | Vista web con selector de ciudad (`?city=popayan`), indicadores actuales, pronóstico diario a 7 días y `hostname` del contenedor. |
| `GET` | `/api/weather/<ciudad>` | Respuesta JSON con clima actual, resumen semanal y detalle diario. Retorna HTTP `404` si la ciudad no está soportada. |
| `GET` | `/api/cities` | Listado JSON de las siete ciudades disponibles con departamento y altitud. |
| `GET` | `/health` | Estado operativo del servicio (`ok`), versión (`1.0.0`), `hostname` del contenedor y marca temporal UTC. |

```bash
python -m unittest test_app.py -v
# Ran 5 tests in 0.210s — OK
```

---

## 3. Contenerización con Docker y Publicación en Repositorios

### 3.1 Definición del `Dockerfile` y publicación

La imagen se construyó sobre `python:3.11-slim` fijando versiones en `requirements.txt` (`Flask==3.1.0`, `requests==2.32.3`, `gunicorn==23.0.0`). Para reducir los privilegios del proceso dentro del contenedor se creó el usuario no-root `appuser` y se configuró Gunicorn en el puerto `5000` (2 *workers*, 4 *threads*). La imagen final pesa 46,4 MB comprimidos y fue publicada en Docker Hub bajo `leobas007/colombia-weather-service` (tags `1.0` y `latest`).

```dockerfile
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=5000 DEFAULT_CITY=popayan
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY weather_service.py app.py ./
COPY templates ./templates
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "app:app"]
```

```bash
docker build -t colombia-weather-service:1.0 .
docker tag colombia-weather-service:1.0 leobas007/colombia-weather-service:1.0
docker push leobas007/colombia-weather-service:1.0
```

- **Figura 2A:** `evidencias/report_01.png` (dashboard local en `http://localhost:5000`).
- **Figura 2B:** `evidencias/report_02.png` (endpoint `/health` local).
- **Figura 2C:** `evidencias/report_03.png` (repositorio público en GitHub).
- **Figura 2D:** `evidencias/report_04.png` (imagen publicada en Docker Hub).

---

## 4. Despliegue en Nube Pública (AWS EC2) y Verificación en Vivo

Se creó la instancia `taller1-weather-ec2` (`i-0070bcf08b7776b7b`) en AWS EC2 (`us-east-2`, Ohio) de tipo `t3.micro` con Ubuntu Server, par de claves RSA `taller1-key.pem` y grupo de seguridad con tráfico SSH (22) y HTTP (80) habilitado (Figuras 3A y 3B).

Dado que el script inicial de *User Data* no completó la instalación de Docker en el primer arranque, se realizó el acondicionamiento por SSH desde Windows (previo ajuste de permisos del archivo `.pem` mediante `icacls`), instalando `docker.io` y levantando el contenedor con mapeo `-p 80:5000`:

```bash
ssh -i taller1-key.pem ubuntu@18.116.235.9
sudo apt-get update -y && sudo apt-get install -y docker.io
sudo systemctl enable --now docker && sudo usermod -aG docker ubuntu
sudo docker run -d --name weather-service --restart unless-stopped -p 80:5000 leobas007/colombia-weather-service:1.0
```

- **Figura 3A:** `evidencias/report_05.png` (configuración EC2 y reglas de red).
- **Figura 3B:** `evidencias/report_06.png` (instancia `taller1-weather-ec2` en ejecución con IP `18.116.235.9`).
- **Figura 4:** `evidencias/report_07.png` (servicio operando en vivo desde `http://18.116.235.9/`).

---

## 5. Guía de Replicación, Seguridad, Costos y Conclusiones

### 5.1 Pasos para replicar el despliegue
1. Ejecutar `python -m unittest test_app.py -v` para validar los cinco casos de prueba.
2. Construir la imagen con `docker build -t colombia-weather-service:1.0 .` y probarla localmente en `http://localhost:5000`.
3. Etiquetar y publicar la imagen en Docker Hub (`docker tag` y `docker push`).
4. Lanzar una instancia Ubuntu `t3.micro` en AWS EC2 con los puertos 22 y 80 habilitados y descargar el par de claves `.pem`.
5. Conectarse por SSH, instalar `docker.io`, ejecutar `docker run -d --restart unless-stopped -p 80:5000 leobas007/colombia-weather-service:1.0` y comprobar `http://<IP-PUBLICA>/` y `/health`.

### 5.2 Seguridad de red y control de costos en AWS
- **Restricción de acceso SSH y cifrado:** durante la práctica el puerto 22 se dejó abierto a `0.0.0.0/0` de manera temporal (como advierte la propia consola de AWS en la Figura 3A). En un despliegue operativo se debe restringir la regla de entrada SSH únicamente a la dirección IP pública autorizada (`<IP>/32`) o sustituir SSH por *AWS Systems Manager Session Manager*, además de servir el tráfico web sobre HTTPS (puerto 443) detrás de un proxy inverso o balanceador con certificado TLS.
- **Condiciones de capa gratuita y cierre de recursos:** la instancia `t3.micro` se creó bajo los recursos elegibles del plan gratuito vigente de la cuenta AWS (*AWS Free Tier*, sujeto a los créditos y límites actuales del plan asignado a cuentas nuevas, los cuales difieren del esquema histórico fijo de 750 horas mensuales). Al finalizar la evaluación del taller, se debe terminar la instancia desde *EC2 → Instances → Instance state → Terminate instance* para evitar cargos inesperados.

### 5.3 Conclusiones

1. El servicio quedó operativo en `http://18.116.235.9/` y `/health`, respondiendo con datos en vivo de Open-Meteo y superando las cinco pruebas automatizadas locales (`0,210 s`) con una imagen de 46,4 MB publicada en Docker Hub.
2. Aunque la imagen Docker evitó instalar manualmente Python y las dependencias de Flask en el servidor remoto, la ejecución en AWS EC2 presentó diferencias prácticas frente al entorno local en Windows: gestión de permisos del archivo `.pem` con `icacls`, instalación de `docker.io` vía SSH tras no ejecutarse el *User Data* en el primer arranque y configuración explícita del *Security Group* para tráfico entrante.
3. El mapeo de puertos `-p 80:5000` permitió mantener el servidor WSGI escuchando en un puerto no privilegiado (`5000`) bajo el usuario `appuser` dentro del contenedor, mientras el host EC2 expone el puerto HTTP estándar (`80`) sin requerir puertos explícitos en la URL pública.
4. Como limitaciones del despliegue actual se identifican la exposición por HTTP sin TLS/HTTPS, la regla temporal de SSH en `0.0.0.0/0`, la ejecución en una única instancia sin balanceo ni escalado automático y el carácter estrictamente sintético del modo `fallback-cache` ante indisponibilidad del proveedor externo.

---

## Referencias

- Amazon Web Services. (2025). *Amazon EC2 User Guide: Get started with Amazon EC2*. https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EC2_GetStarted.html
- Docker Inc. (2025). *Dockerfile reference*. https://docs.docker.com/reference/dockerfile/
- Open-Meteo. (2025). *Weather Forecast API Documentation*. https://open-meteo.com/en/docs
- Pallets Projects. (2025). *Flask Documentation (3.1.x)*. https://flask.palletsprojects.com/en/stable/
- Sanabria, J. (2023). *Taller 01 — Despliegue de Servicios de Red v1.0*. Maestría en Computación para el Desarrollo de Aplicaciones Inteligentes, Universidad del Valle.
