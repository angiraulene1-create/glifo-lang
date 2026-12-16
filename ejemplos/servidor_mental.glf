// Ejemplo conceptual: estilo servidor (muestra la sintaxis objetivo de Lumbre)
// Nota: este ejemplo muestra la forma declarativa; el runtime HTTP real
// se implementaría en la stdlib nativa.

estructura Tarea {
    id: entero
    titulo: texto
    hecha: logico = falso
}

funcion resumen(tareas: lista) -> texto {
    mutable pendientes = 0
    para t en tareas {
        si no t.hecha {
            pendientes = pendientes + 1
        }
    }
    devuelve "total={longitud(tareas)}, pendientes={pendientes}"
}

funcion principal() {
    mutable tareas = [
        Tarea(id=1, titulo="Aprender Lumbre", hecha=verdadero),
        Tarea(id=2, titulo="Escribir app", hecha=falso)
    ]

    imprimir("Tareas:")
    para t en tareas {
        variable marca = " "
        si t.hecha { marca = "x" }
        imprimir("- [{marca}] {t.id}: {t.titulo}")
    }
    imprimir(resumen(tareas))
}
