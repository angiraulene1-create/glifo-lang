// Ejemplo completo de Lumbre
importar std::matematica como mat
importar std::json como json

estructura Punto {
    x: decimal
    y: decimal
}

funcion distancia(a: Punto, b: Punto) -> decimal {
    variable dx = a.x - b.x
    variable dy = a.y - b.y
    devuelve (dx * dx + dy * dy) ** 0.5
}

funcion clasificar_edad(edad: entero) -> texto {
    si edad < 13 {
        devuelve "niñez"
    } sino si edad < 18 {
        devuelve "adolescencia"
    } sino si edad < 65 {
        devuelve "adultez"
    } sino {
        devuelve "mayor"
    }
}

funcion factorial(n: entero) -> entero {
    si n <= 1 {
        devuelve 1
    }
    devuelve n * factorial(n - 1)
}

funcion principal() {
    imprimir("=== Lumbre: demo completa ===")

    // Estructuras
    variable p1 = Punto(x=0.0, y=0.0)
    variable p2 = Punto(x=3.0, y=4.0)
    imprimir("Distancia: {distancia(p1, p2)}")

    // Condicionales
    para edad en [8, 15, 30, 70] {
        imprimir("edad {edad} -> {clasificar_edad(edad)}")
    }

    // Bucles y funciones
    para i en 1..=6 {
        imprimir("factorial({i}) = {factorial(i)}")
    }

    // Listas y mapas (JSON nativo)
    variable persona = {"nombre": "Ada", "lenguajes": ["Lumbre", "Python", "Rust"]}
    imprimir("Persona: {persona['nombre']}")
    imprimir("JSON: {a_json(persona)}")

    // Mientras
    mutable n = 5
    mientras n > 0 {
        imprimir("cuenta regresiva: {n}")
        n = n - 1
    }
    imprimir("¡despegue!")
}
