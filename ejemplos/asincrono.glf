// Concurrencia simple y asincronía

funcion trabajador(nombre: texto, veces: entero) {
    para i en 1..=veces {
        imprimir("[{nombre}] paso {i}")
    }
}

asincrono funcion tarea(nombre: texto) -> texto {
    imprimir("inicia {nombre}")
    devuelve "listo: {nombre}"
}

asincrono funcion principal() {
    // hilos ligeros (lanzar)
    lanzar trabajador("A", 3)
    lanzar trabajador("B", 3)

    variable r = esperar tarea("async")
    imprimir(r)
}
