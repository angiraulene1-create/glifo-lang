// Ejemplo que el verificador debe rechazar (tipos incompatibles)

funcion suma(a: entero, b: entero) -> entero {
    devuelve a + b
}

funcion principal() {
    variable x: entero = "hola"
    variable y = suma("1", 2)
    imprimir(x, y)
}
