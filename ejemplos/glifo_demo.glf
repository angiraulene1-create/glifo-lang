// Demo de Glifo: lenguaje en español de IXTELAVAR (Zavrex Tonal)

función saludar(nombre: texto) -> texto {
    devuelve "¡Hola, {nombre}!"
}

estructura Proyecto {
    nombre: texto
    version: texto
    activo: logico = verdadero

    función etiqueta() -> texto {
        devuelve "{yo.nombre} v{yo.version}"
    }
}

función principal() {
    constante empresa = "IXTELAVAR"
    variable p = Proyecto(nombre="Glifo", version="0.6.0")
    escribir(saludar(empresa))
    escribir("Proyecto: {p.etiqueta()}")
    escribir("Activo: {p.activo}")

    variable nums = [1, 2, 3, 4, 5]
    variable pares = [n para n en nums si n % 2 == 0]
    escribir("Pares: {pares}")
}
