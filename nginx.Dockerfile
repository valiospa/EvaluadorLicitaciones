# Usa la imagen oficial de Nginx como base
FROM nginx:1.25

# Copia la plantilla de configuración de Nginx.
# La imagen base de Nginx buscará archivos .template en este directorio,
# reemplazará las variables de entorno (como ${PORT}) y guardará el resultado
# en /etc/nginx/conf.d/default.conf, que es cargado automáticamente.
COPY nginx.conf /etc/nginx/templates/default.conf.template
