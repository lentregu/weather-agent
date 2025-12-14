# Ejecución local con Docker

## Construir la imagen
```sh
docker build -t weather-agent -f docker/Dockerfile .
```

## Ejecutar el contenedor
```sh
docker run --rm -it weather-agent
```

Esto iniciará el agente y mostrará la interfaz conversacional en consola.
