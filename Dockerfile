# Usa una imagen oficial de Python ligera
FROM python:3.11-slim

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copia primero el archivo de dependencias para aprovechar la caché de Docker
COPY requirements.txt .

# Instala las librerías de Python sin guardar caché para que pese menos
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo el resto del código del backend (incluyendo tu carpeta /app y app.py)
COPY . .

# Expone el puerto en el que corre tu FastAPI por defecto
EXPOSE 8000

# Comando definitivo para arrancar tu API en producción
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]