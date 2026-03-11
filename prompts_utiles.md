# Prompts Utiles que permiten resolver algunos flujos de trabajo

## Rellenar documentos o formularios acerca de la experiencia del equipo

### Prerequisitos
1. Haber evaluado uno o varios CVs de candidatos para el equipo de trabajo

### Prompt

```
Con los datos del cv de "Rodrigo López Acevedo" rellena el siguiente documento acerca de la experiencia del equipo que esta en Drive https://docs.google.com/document/d/1S_Iclwk68zMu_rd0hyQIOwZCRYwgz8tI/edit?usp=drive_link&ouid=101183356220887651692&rtpof=true&sd=true
```

## PDFs que pesan mas de 10MB - Ej.: Licitaciones escaneadas

### Prerequisitos
1. Dividir los PDFs y que las partes no superen los 8MB

### Pasos
1. Subir cada parte del PDF
2. Ingresar el prompt "Esta una parte de una licitación, las ire cargando hasta cargarla completamente"
3. Subir la ultima parte del PDF, ingresar el prompt "Analiza esta licitación"

## Analisis de CVs solo supliendo los requerimientos para los perfiles

### Pasos
1. Subir el PDF con los requerimientos para los perfiles
2. Ingresar el prompt "Estos son los requerimientos tecnicos de una licitación"
3. Subir los CVs e ingresar el prompt "Analiza estos CVs"

