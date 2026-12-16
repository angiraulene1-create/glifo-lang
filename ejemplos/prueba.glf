// Prueba simple estilo "lumbre prueba"

funcion sumar(a: entero, b: entero) -> entero {
    devuelve a + b
}

funcion prueba_suma() {
    afirmar(sumar(2, 3) == 5, "2+3 debe ser 5")
    afirmar(sumar(-1, 1) == 0, "-1+1 debe ser 0")
    imprimir("ok: prueba_suma")
}

funcion prueba_texto() {
    variable s = "lumbre"
    afirmar(longitud(s) == 6, "longitud")
    afirmar(s.mayusculas() == "LUMBRE", "mayusculas")
    imprimir("ok: prueba_texto")
}

funcion principal() {
    prueba_suma()
    prueba_texto()
    imprimir("Todas las pruebas pasaron")
}
