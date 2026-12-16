// Tipado estático opcional (el verificador detecta errores antes de ejecutar)

funcion suma(a: entero, b: entero) -> entero {
    devuelve a + b
}

funcion saludo(nombre: texto) -> texto {
    devuelve "Hola, {nombre}"
}

estructura Punto {
    x: decimal
    y: decimal
}

funcion principal() {
    variable n: entero = suma(2, 3)
    variable msg: texto = saludo("Lumbre")
    variable p = Punto(x=1.0, y=2.0)

    imprimir(msg)
    imprimir("n = {n}")
    imprimir("p.x = {p.x}")
}
