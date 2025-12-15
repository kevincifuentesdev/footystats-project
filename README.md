# Footystats Project

Proyecto para extracción y procesamiento de datos de partidos de fútbol desde la API de Footystats. Genera datasets personalizados en formato CSV con información de cuotas, probabilidades, estadísticas de equipos y más.

## Requisitos Previos

- Python 3.8 o superior
- Conexión a internet
- Sistema operativo: Linux, macOS o Windows

## Instalación Paso a Paso

### 1. Instalar Poetry (Gestor de Dependencias)

Poetry es una herramienta para gestionar dependencias y entornos virtuales en Python.

#### En Linux/macOS

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

#### En Windows (PowerShell)

```powershell
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -
```

#### Verificar la instalación

```bash
poetry --version
```

Si el comando no se reconoce, agrega Poetry al PATH:

**Linux/macOS:**

```bash
export PATH="$HOME/.local/bin:$PATH"
```

**Windows:** Agrega `%APPDATA%\Python\Scripts` a las variables de entorno PATH.

### 2. Clonar o Descargar el Proyecto

Para clonar el repositorio en la linea de comandos usar:

```bash
git clone https://github.com/kevincifuentesdev/footystats-project.git

cd footystats_project
```

O simplemente navega a la carpeta del proyecto:

```bash
cd /ruta/al/footystats_project
```

### 3. Configurar el Entorno Virtual con Poetry

Poetry creará automáticamente un entorno virtual para el proyecto.

Primero, configura Poetry para crear el entorno virtual dentro de la carpeta del proyecto:

```bash
poetry config virtualenvs.in-project true
```

Luego, instala las dependencias:

```bash
poetry install
```

Este comando:

- Crea un entorno virtual aislado en la carpeta `.venv` del proyecto
- Instala todas las dependencias necesarias del proyecto
- Configura el proyecto para su uso

### 4. Activar el Entorno Virtual

#### Activar en Linux/macOS

```bash
eval $(poetry env activate)
```

#### En Windows (Powershell)

```bash
Invoke-Expression (poetry env activate)
```

### ¿Cómo saber si está activado?

Verás que tu terminal cambia para indicar que el entorno virtual está activo (aparecerá el nombre del proyecto entre paréntesis).

#### Indicador en Linux/macOS

```bash
(test-project-for-test) $  # Ingresado al Virtualenv
```

#### Indicador en Windows (Powershell)

```bash
(test-project-for-test) PS1> # Ingresado al Virtualenv
```

**Alternativa:** Ejecutar comandos sin activar el shell:

```bash
poetry run python main.py
```

## Uso del Programa

### Ejecución del Programa Principal

Con el entorno virtual activado:

```bash
python main.py
```

### Flujo de Uso

1. **Ingresar horas de anticipación:**

   ```bash
   Indique la cantidad de horas: 24
   ```

   Esto buscará partidos que ocurran en las próximas 24 horas.

2. **Seleccionar carpeta de salida:**
   - Se abrirá una ventana de diálogo
   - Selecciona la carpeta donde deseas guardar los archivos CSV y JSON
   - Haz clic en "Aceptar"

3. **Esperar la descarga:**
   - El programa descargará información de todos los partidos encontrados
   - Verás mensajes de progreso en la terminal
   - Se mostrarán estadísticas de descarga y validación

4. **Resultados generados:**
   El programa genera 2 archivos en la carpeta seleccionada:

   - `matches_raw_YYYY-MM-DD.json` - Datos crudos completos en formato JSON
   - `matches_custom_YYYY-MM-DD.csv` - Dataset procesado con columnas seleccionadas

### Formato del CSV Generado

El archivo CSV utiliza:

- **Separador de columnas:** `;` (punto y coma)
- **Separador decimal:** `,` (coma)
- **Codificación:** UTF-8 con BOM (compatible con Excel)
- **Formato de fecha:** `dd-mm-yyyy HH:MM:SS` (zona horaria: America/Bogota)

### Columnas del Dataset

El dataset incluye:

#### Información Básica

- `league_name` - Nombre de la liga
- `match_date` - Fecha y hora del partido
- `home_name`, `away_name` - Nombres de los equipos
- `season` - Temporada

#### Estadísticas PPG (Points Per Game)

- `home_ppg`, `away_ppg` - Puntos por partido
- `pre_match_home_ppg`, `pre_match_away_ppg` - PPG antes del partido
- `pre_match_teamA_overall_ppg`, `pre_match_teamB_overall_ppg` - PPG general

#### Cuotas y Probabilidades

- `odds_ft_1`, `odds_ft_x`, `odds_ft_2` - Cuotas 1X2
- `odds_ft_over/under XX` - Cuotas over/under (0.5, 1.5, 2.5, 3.5)
- `odd_oXX_potential` - Probabilidad calculada de cada cuota (100/cuota)
- `oXX_potential` - Potencial de la API
- `gap_oXX` - Diferencia entre potential y probabilidad de cuota
- `odds_btts_yes/no` - Cuotas BTTS (Ambos equipos marcan)
- `odds_team_a/b_cs_yes/no` - Cuotas Clean Sheet
- `odds_doublechance_XX` - Cuotas doble oportunidad
- Cuotas de primer y segundo tiempo
- Cuotas DNB (Draw No Bet)

#### Potenciales y Estadísticas

- Potenciales de goles (o45, o35, o25, etc.)
- Potenciales de corners, tarjetas, offsides
- Estadísticas promedio

## Estructura del Proyecto

```bash
footystats_project/
├── main.py                 # Archivo principal de ejecución
├── pyproject.toml         # Configuración de Poetry y dependencias
├── README.md              # Este archivo
├── output/                # Carpeta de ejemplo para archivos generados
├── src/
│   ├── connection/        # Módulos de conexión a la API
│   │   ├── api_client.py
│   │   ├── api_service.py
│   │   └── api_request.py
│   ├── data_processing/   # Procesamiento de datos
│   │   └── data_processor.py
│   ├── dataset/           # Construcción de datasets
│   │   └── dataset_builder.py
│   ├── filter/            # Filtros de partidos
│   │   └── match_filter.py
│   └── utilities/         # Utilidades y helpers
│       ├── config.py
│       └── helpers.py
```

## Comandos Útiles de Poetry

### Ver dependencias instaladas

```bash
poetry show
```

### Actualizar dependencias

```bash
poetry update
```

### Agregar una nueva dependencia

```bash
poetry add nombre-paquete
```

### Salir del entorno virtual

```bash
exit
```

### Verificar el entorno virtual

```bash
poetry env info
```

## Configuración Avanzada

### Variables de Entorno

El proyecto utiliza variables de entorno para la configuración de la API de Footystats.

#### Crear el archivo .env

El archivo `.env` debe estar ubicado en la **raíz del proyecto** (en la misma carpeta que `main.py`).

**Crear el archivo desde la terminal:**

```bash
# En Linux/macOS
touch .env

# En Windows (PowerShell)
New-Item -Path .env -ItemType File
```

**Estructura del archivo .env:**

```env
# API Key de Footystats
API_KEY="tu_api_key_aqui"

# URL base de la API
API_BASE_URL="https://api.football-data-api.com"

# Tiempo máximo de respuesta
API_TIMEOUT=Aqui un número entero
```

**Ejemplo con valores reales:**

```env
API_KEY="test58793"
API_BASE_URL="https://api.football-data-api.com"
API_TIMEOUT=30
```

**Importante:**

- Reemplaza `tu_api_key_aqui` con tu clave API real de Footystats
- No compartas tu archivo `.env` con nadie (ya está incluido en `.gitignore`)
- Si no tienes una API key, debes obtenerla desde [Footystats](https://footystats.org/)

#### Verificar que el archivo existe

```bash
# En Linux/macOS
ls -la | grep .env

# En Windows (PowerShell)
Get-ChildItem -Force | Where-Object { $_.Name -eq ".env" }
```

### Personalización del Dataset

Para modificar las columnas del dataset, edita el archivo `main.py`:

```python
dataset_columns = [
    'league_name',
    'match_date',
    # ... añade o quita columnas según necesites
]
```

## 🆕 Módulo de Verificación de Partidos

### Descripción

Nueva funcionalidad que permite **auditar y verificar los resultados** de partidos basándose en mercados específicos y gaps de probabilidad. Esta herramienta te ayuda a validar si tus predicciones fueron acertadas.

### Características Principales

✅ **Carga de Datasets**: Importa archivos CSV generados previamente  
✅ **Filtrado por Gap**: Define un gap mínimo para filtrar partidos  
✅ **Selección de Mercados**: Elige qué mercados verificar (Over/Under, BTTS, Corners, etc.)  
✅ **Verificación Asíncrona**: Consulta el estado real de los partidos en la API  
✅ **Generación de Auditoría**: Crea un archivo CSV con los resultados  

### Mercados Soportados

| Tipo | Mercados Disponibles |
|------|---------------------|
| **Goles Full Time** | o05, u05, o15, u15, o25, u25, o35, u35, o45, u45 |
| **Primer Tiempo** | o05HT, o15HT |
| **Segundo Tiempo** | o05_2H, o15_2H |
| **Ambos Anotan** | btts, btts_fhg, btts_2hg |
| **Corners** | corners_o85, corners_o95, corners_o105 |

### Cómo Usar desde la GUI

1. **Ejecuta el programa** y haz clic en el botón **"Verificar Partidos"**

2. **Selecciona el Dataset CSV** previamente generado

3. **Carga los Mercados** disponibles en el dataset

4. **Configura la Verificación**:
   - Define el **Gap Mínimo** (ejemplo: 5.0)
   - Selecciona los **Mercados** a verificar

5. **Selecciona la Carpeta** de salida para los resultados

6. **Inicia la Verificación** y espera los resultados

7. **Resultado**: Se genera el archivo `match_verified_YYYY-MM-DD.csv` con:
   - Liga, fecha y equipos
   - Mercado verificado
   - Gap del mercado
   - Indicador: "Yes" si acertaste, "No" si fallaste

### Ejemplo de Salida

```csv
league_name,match_date,home_name,away_name,market,market_gap,indicator
Premier League,2024-01-15 20:00,Arsenal,Chelsea,o25,6.5,Yes
La Liga,2024-01-15 18:30,Barcelona,Real Madrid,btts,4.2,No
Serie A,2024-01-16 19:45,Juventus,Milan,o15HT,3.8,Yes
```

---

## Solución de Problemas

### Error: "poetry: command not found"

Asegúrate de que Poetry esté en tu PATH. Reinicia la terminal después de instalar.

### Error: "No se seleccionó ninguna carpeta"

Debes seleccionar una carpeta válida en el diálogo. Si lo cancelas, el programa terminará.

### Error de conexión a la API

Verifica tu conexión a internet y las credenciales de la API.

### Números con formato incorrecto en Excel

El CSV usa formato europeo (`;` y `,`). Si Excel no lo reconoce automáticamente:

1. Abre Excel
2. Ve a Datos → Desde texto/CSV
3. Selecciona el archivo
4. Configura: Delimitador: `;`, Decimal: `,`

## Notas Adicionales

- El programa descarga partidos de forma asíncrona (hasta 25 simultáneos)
- Los tiempos de ejecución dependen de la cantidad de partidos encontrados
- Los archivos se sobrescriben si ya existen con el mismo nombre
- Todos los horarios están en zona horaria de Colombia (America/Bogota)

## Licencia

Este proyecto es de uso privado.
