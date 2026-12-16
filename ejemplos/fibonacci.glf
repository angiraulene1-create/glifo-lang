// Recursión y bucles

funcion fib(n: entero) -> entero {
    si n <= 1 {
        devuelve n
    }
    devuelve fib(n - 1) + fib(n - 2)
}

funcion principal() {
    imprimir("Fibonacci:")
    para i en 0..10 {
        imprimir("fib({i}) = {fib(i)}")
    }
}
