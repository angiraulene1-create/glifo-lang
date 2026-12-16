// elegir/coincide y operadores útiles

funcion describir(n: entero) -> texto {
    elegir n {
        caso 0 => devuelve "cero"
        caso 1 => devuelve "uno"
        caso 2 => devuelve "dos"
        otro => devuelve "otro"
    }
}

funcion principal() {
    para i en 0..4 {
        imprimir("{i} -> {describir(i)}")
    }

    variable xs = [10, 20, 30, 40, 50]
    imprimir(xs[1:4])
    imprimir(xs[::-1])

    si 20 en xs { imprimir("20 está en la lista") }
    si 99 no en xs { imprimir("99 no está en la lista") }

    variable nombre = nulo
    imprimir(nombre ?? "sin nombre")
}
