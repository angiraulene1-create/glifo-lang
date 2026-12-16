// Glifo núcleo (experimental) - escrito en Glifo
// Demuestra auto-hospedaje: lexer + evaluador de expresiones en Glifo.
// Este módulo es parte del camino de bootstrap de Glifo.

estructura Token {
    tipo: texto
    valor: texto
}

funcion es_digito_texto(c) {
    devuelve c >= "0" y c <= "9"
}

funcion es_espacio_texto(c) {
    devuelve c == " " o c == "\n" o c == "\t" o c == "\r"
}

funcion tokenizar_expr(src: texto) {
    variable tokens = []
    mutable i = 0
    mientras i < longitud(src) {
        variable c = src[i]
        si es_espacio_texto(c) {
            i = i + 1
            continuar
        }
        si es_digito_texto(c) {
            mutable n = ""
            mientras i < longitud(src) y es_digito_texto(src[i]) {
                n = n + src[i]
                i = i + 1
            }
            tokens.agregar(Token(tipo="NUM", valor=n))
            continuar
        }
        si c == "+" o c == "-" o c == "*" o c == "/" o c == "(" o c == ")" {
            tokens.agregar(Token(tipo=c, valor=c))
            i = i + 1
            continuar
        }
        // identificador simple
        si (c >= "a" y c <= "z") o (c >= "A" y c <= "Z") o c == "_" {
            mutable nombre = ""
            mientras i < longitud(src) {
                variable ch = src[i]
                si (ch >= "a" y ch <= "z") o (ch >= "A" y ch <= "Z") o (ch >= "0" y ch <= "9") o ch == "_" {
                    nombre = nombre + ch
                    i = i + 1
                } sino {
                    romper
                }
            }
            tokens.agregar(Token(tipo="ID", valor=nombre))
            continuar
        }
        lanzar "Carácter inesperado: " + c
    }
    tokens.agregar(Token(tipo="EOF", valor=""))
    devuelve tokens
}

estructura Parser {
    tokens: lista
    pos: entero
}

funcion nuevo_parser(tokens) {
    devuelve Parser(tokens=tokens, pos=0)
}

funcion p_actual(p) {
    devuelve p.tokens[p.pos]
}

funcion p_comer(p, tipo) {
    variable t = p_actual(p)
    si t.tipo != tipo {
        lanzar "Se esperaba " + tipo + " y llegó " + t.tipo
    }
    p.pos = p.pos + 1
    devuelve t
}

funcion parsear_primario(p) {
    variable t = p_actual(p)
    si t.tipo == "NUM" {
        p.pos = p.pos + 1
        devuelve {"tipo": "num", "valor": entero_de(t.valor)}
    }
    si t.tipo == "ID" {
        p.pos = p.pos + 1
        devuelve {"tipo": "id", "nombre": t.valor}
    }
    si t.tipo == "(" {
        p_comer(p, "(")
        variable e = parsear_expr(p)
        p_comer(p, ")")
        devuelve e
    }
    si t.tipo == "-" {
        p_comer(p, "-")
        devuelve {"tipo": "neg", "expr": parsear_primario(p)}
    }
    lanzar "Expresión inesperada: " + t.tipo
}

funcion parsear_termino(p) {
    mutable izq = parsear_primario(p)
    mientras p_actual(p).tipo == "*" o p_actual(p).tipo == "/" {
        variable op = p_actual(p).tipo
        p.pos = p.pos + 1
        variable der = parsear_primario(p)
        izq = {"tipo": "bin", "op": op, "izq": izq, "der": der}
    }
    devuelve izq
}

funcion parsear_expr(p) {
    mutable izq = parsear_termino(p)
    mientras p_actual(p).tipo == "+" o p_actual(p).tipo == "-" {
        variable op = p_actual(p).tipo
        p.pos = p.pos + 1
        variable der = parsear_termino(p)
        izq = {"tipo": "bin", "op": op, "izq": izq, "der": der}
    }
    devuelve izq
}

funcion evaluar(nodo, env) {
    si nodo["tipo"] == "num" {
        devuelve nodo["valor"]
    }
    si nodo["tipo"] == "id" {
        variable nombre = nodo["nombre"]
        si contiene(env, nombre) {
            devuelve env[nombre]
        }
        lanzar "Variable no definida: " + nombre
    }
    si nodo["tipo"] == "neg" {
        devuelve 0 - evaluar(nodo["expr"], env)
    }
    si nodo["tipo"] == "bin" {
        variable a = evaluar(nodo["izq"], env)
        variable b = evaluar(nodo["der"], env)
        si nodo["op"] == "+" { devuelve a + b }
        si nodo["op"] == "-" { devuelve a - b }
        si nodo["op"] == "*" { devuelve a * b }
        si nodo["op"] == "/" { devuelve a / b }
    }
    lanzar "Nodo desconocido"
}

funcion evaluar_expresion(src, env) {
    variable tokens = tokenizar_expr(src)
    variable p = nuevo_parser(tokens)
    variable ast = parsear_expr(p)
    devuelve evaluar(ast, env)
}

funcion principal() {
    variable env = {"x": 10, "y": 5}
    variable e1 = "2 + 3 * 4"
    variable e2 = "(2 + 3) * 4"
    variable e3 = "x + y * 2"
    escribir("Glifo núcleo (self-hosted demo)")
    escribir("2 + 3 * 4 = {evaluar_expresion(e1, env)}")
    escribir("(2 + 3) * 4 = {evaluar_expresion(e2, env)}")
    escribir("x + y * 2 = {evaluar_expresion(e3, env)}")
    escribir("Tokens de 'x + 20':")
    para t en tokenizar_expr("x + 20") {
        escribir("  - {t.tipo} : {t.valor}")
    }
}
