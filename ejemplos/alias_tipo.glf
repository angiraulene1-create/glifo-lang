// Alias de tipos (mejora legibilidad, el verificador los entiende)

tipo Entero = entero
tipo Texto = texto

funcion saludar(nombre: Texto) -> Texto {
    devuelve "Hola, {nombre}"
}

funcion principal() {
    variable edad: Entero = 25
    imprimir(saludar("Mundo"))
    imprimir("edad = {edad}")
}
