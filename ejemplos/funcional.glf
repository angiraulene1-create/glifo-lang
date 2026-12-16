// Estilo funcional y utilidades integradas

funcion doble(x: entero) -> entero {
    devuelve x * 2
}

funcion es_par(x: entero) -> logico {
    devuelve x % 2 == 0
}

funcion principal() {
    variable nums = [1, 2, 3, 4, 5, 6]

    variable pares = filtrar(es_par, nums)
    variable doblados = mapear(doble, pares)
    variable total = sumar_lista(doblados)

    imprimir("nums: {nums}")
    imprimir("pares: {pares}")
    imprimir("doblados: {doblados}")
    imprimir("total: {total}")

    variable ordenado = ordenar([5, 2, 9, 1], reverso=verdadero)
    imprimir("ordenado desc: {ordenado}")

    variable nombre = "  Lumbre  "
    imprimir("recortado: '{nombre.recortar()}'")
    imprimir("mayúsculas: {nombre.recortar().mayusculas()}")
}
