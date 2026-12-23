# Taller 1 — Despliegue de un Web Service en la Nube (Flask + Docker + AWS EC2)

**Curso:** Computación Distribuida y Frameworks para el Desarrollo de Aplicaciones Inteligentes  
**Programa:** Maestría en Computación para el Desarrollo de Aplicaciones Inteligentes — Universidad del Valle  
**Estudiante:** Leonardo Bastidas (`leonardo.bastidas@correounivalle.edu.co`)  

---

## 1. Descripción del Servicio

**Monitor Climático de Colombia** es un servicio web ligero desarrollado en **Python** con **Flask**, empaquetado como contenedor **Docker** y desplegado en una instancia **AWS EC2 (Ubuntu)**.  

El servicio consulta en tiempo real la API abierta de [Open-Meteo](https://open-meteo.com/) para siete ciudades principales de Colombia (Popayán, Cali, Bogotá, Medellín, Barranquilla, Cartagena y Pasto), calcula métricas agregadas a 7 días (temperatura promedio, mínima, máxima y precipitación acumulada) y cuenta con un mecanismo de respaldo local (*fallback*) para garantizar disponibilidad continua ante fallos de red externos.

---

## 2. De Proceso Local a Servicio de Red en la Nube

Un **proceso** es una instancia de un programa en ejecución dentro del sistema operativo (por ejemplo, `python weather_service.py popayan`, que recibe argumentos, consulta datos y finaliza). Al envolver esa lógica con un servidor HTTP/WSGI (**Flask + Gunicorn**) que escucha peticiones en un puerto TCP (`5000`), el proceso pasa a ser un **servicio de red** accesible por clientes humanos (navegadores) u otros sistemas (peticiones REST).

Empaquetar el servicio en un **contenedor Docker** encapsula el intérprete de Python, las librerías y el código fuente en una unidad portátil y reproducible, lista para ejecutarse de manera idéntica en un equipo local o en una máquina virtual en la nube pública (**AWS EC2**).

```mermaid
flowchart LR
    U["Cliente (Navegador / cURL)"] -->|HTTP :80 -> :5000| EC2["AWS EC2 (Ubuntu Linux)"]
    subgraph EC2["AWS EC2 — Instancia Pública"]
        subgraph DK["Contenedor Docker (python:3.11-slim)"]
            G["Gunicorn + Flask (app.py)"] --> W["Proceso de negocio (weather_service.py)"]
        end
    end
    W -->|HTTPS GET| OM["Open-Meteo API"]
    GH["GitHub / Docker Hub"] -.->|docker pull| DK
```

---

## 3. Estructura del Proyecto

```text
taller-1-webservice/
├── app.py                 # Servidor web Flask y endpoints REST
├── weather_service.py     # Módulo de negocio (ejecutable también por CLI)
├── templates/
│   └── index.html         # Interfaz web sobria y responsiva
├── requirements.txt       # Dependencias Python (Flask, requests, gunicorn)
├── Dockerfile             # Definición de imagen Docker (usuario no-root)
├── docker-compose.yml     # Orquestación local rápida
├── test_app.py            # Pruebas unitarias y de endpoints
└── README.md              # Documentación técnica y guía de despliegue
```

---

## 4. Endpoints Disponibles

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Interfaz web con selector de ciudad, KPIs y pronóstico a 7 días (`?city=popayan`). |
| `GET` | `/api/weather` | Respuesta JSON para la ciudad por defecto (`?city=cali`). |
| `GET` | `/api/weather/<ciudad>` | Respuesta JSON para una ciudad específica (`popayan`, `cali`, `bogota`, `medellin`, `barranquilla`, `cartagena`, `pasto`). |
| `GET` | `/api/cities` | Catálogo de ciudades soportadas con departamento y altitud. |
| `GET` | `/health` | Verificación de salud del servicio, versión y `hostname` del contenedor. |

---

## 5. Ejecución Local y Contenerización

### 5.1 Ejecución como proceso CLI y pruebas
```bash
python weather_service.py popayan
python -m unittest test_app.py -v
```

### 5.2 Construcción y ejecución en Docker
```bash
docker image build -t colombia-weather-service:1.0 .
docker container run --rm --name weather-service -p 5000:5000 colombia-weather-service:1.0
```
Acceder en navegador a: `http://localhost:5000` y `http://localhost:5000/health`.

### 5.3 Publicación en Docker Hub
```bash
docker image tag colombia-weather-service:1.0 <tu-usuario-dockerhub>/colombia-weather-service:1.0
docker login
docker image push <tu-usuario-dockerhub>/colombia-weather-service:1.0
```

---

## 6. Despliegue en AWS EC2 (Ubuntu)

1. Lanzar instancia **EC2 Ubuntu Server (Free Tier, `t2.micro` o `t3.micro`)** en `us-east-1` habilitando tráfico **SSH (22)** y **HTTP (80)** en el *Security Group*.
2. Conectarse por SSH con la llave `.pem` descargada:
   ```bash
   ssh -i "taller1-key.pem" ubuntu@<IP-PUBLICA-EC2>
   ```
3. Instalar Docker y habilitar al usuario `ubuntu`:
   ```bash
   sudo apt-get update && sudo apt-get install -y docker.io
   sudo usermod -aG docker ubuntu
   newgrp docker
   ```
4. Descargar y ejecutar el contenedor exponiendo el puerto HTTP `80`:
   ```bash
   docker run -d --name weather-service --restart unless-stopped -p 80:5000 <tu-usuario-dockerhub>/colombia-weather-service:1.0
   ```
5. Validar desde el navegador en `http://<IP-PUBLICA-EC2>/` y `http://<IP-PUBLICA-EC2>/health`.
6. **Cierre responsable de recursos**: una vez capturadas las evidencias y finalizada la evaluación, terminar la instancia desde *EC2 → Instances → Instance state → Terminate instance* para evitar consumo innecesario de créditos.
