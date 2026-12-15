// Variables, tipos y control de flujo

funcion saludar(nombre: texto) -> texto {
    devuelve "Hola, {nombre}!"
}

funcion clasificar(n: entero) -> texto {
    si n < 0 {
        devuelve "negativo"
    } sino si n == 0 {
        devuelve "cero"
    } sino {
        devuelve "positivo"
    }
}

funcion principal() {
    variable nombre = "Raúl"
    imprimir(saludar(nombre))

    para i en 0..5 {
        imprimir("i = {i} -> {clasificar(i - 2)}")
    }

    mutable suma = 0
    para n en 1..=10 {
        suma = suma + n
    }
    imprimir("Suma 1..10 = {suma}")

    variable cuadrados = [1, 4, 9, 16, 25]
    imprimir("Cuadrados: {cuadrados}")
    imprimir("Cantidad: {longitud(cuadrados)}")
}
