# Cambios

Cada versión del repositorio y de cada Skill. Los paquetes de cada versión (el `.skill`, el manual y el ejemplo) están en la [página de versiones](https://github.com/energia-lumera/skills/releases).

## 1.1.0 · 3 de diciembre de 2026

La primera versión pública del repositorio.

### prediseno-fv 1.1.0

- **La primera versión publicada en GitHub**, con licencia MIT.
- **Una numeración nueva.** Antes de publicarse, la Skill se repartió como paquete con otra numeración, de la 1.4.0 a la 1.22.1. La 1.1.0 parte de la 1.22.1: con el mismo `diseno.yaml` da las mismas cifras y los mismos planos (en el ejemplo ABC, los dos `resumen.json` coinciden campo por campo, salvo la fecha y el número del motor). Un proyecto hecho con esa numeración es anterior a esta versión.
- **La estructura predeterminada no nombra ninguna marca.** En losa de concreto, en cualquier país, un proyecto nuevo parte de una lastrada genérica con rieles (módulo horizontal, 10°, 0,5 m entre filas), como supuesto hasta tener el proveedor. La lastrada con platinas de Alurack, la del ejemplo ABC, sigue disponible si se pide.
- **Las buenas prácticas de estanqueidad** salen en la memoria de cálculo solo en lámina o panel sándwich, donde la fijación perfora la cubierta.
- **Las notas de los planos y de la memoria** ya no remiten a documentos del desarrollo, y los mensajes de librerías faltantes remiten al entorno propio de la Skill.
- **Los comentarios del código** conservan la numeración anterior: cuentan cuándo y por qué se tomó cada decisión del motor.
- **Qué hace:** del croquis de campo y las fichas de los equipos a un prediseño completo: hasta 16 planos (PL-00 a PL-15), cálculo eléctrico verificado con el NEC 2023, protección contra descargas atmosféricas con la NFPA 780-2026, producción con el año típico de PVGIS, sombras hora a hora, estructura con el detalle de sus piezas, cantidades, DXF y modelo 3D, con una versión por cada cambio.
- **Se instala** como plugin de Claude Code (`lumera@lumera-skills`) o copiando la carpeta.
