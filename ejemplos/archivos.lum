// Archivos y JSON

funcion principal() {
    variable ruta = "/tmp/lumbre_demo.json"
    variable datos = {
        "lenguaje": "Lumbre",
        "version": "0.2.0",
        "caracteristicas": ["español", "seguro", "simple"]
    }

    escribir_archivo(ruta, a_json(datos))
    imprimir("escrito: {ruta}")

    variable leido = desde_json(leer_archivo(ruta))
    imprimir("lenguaje: {leido['lenguaje']}")
    imprimir("features: {leido['caracteristicas']}")
}
