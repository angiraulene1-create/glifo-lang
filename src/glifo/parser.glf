// Parser mínimo de Glifo escrito en Glifo (bootstrap self-host)
// Produce AST como mapas/listas para un subconjunto útil del lenguaje.

importar 'src/glifo/lexer.glf' como lex

funcion nuevo_parser(tokens) {
    devuelve { 'tokens': tokens, 'pos': 0 }
}

funcion p_actual(p) {
    devuelve p['tokens'][p['pos']]
}

funcion p_mirar(p, k) {
    variable idx = p['pos'] + k
    si idx >= longitud(p['tokens']) {
        devuelve p['tokens'][longitud(p['tokens']) - 1]
    }
    devuelve p['tokens'][idx]
}

funcion p_fin(p) {
    devuelve p_actual(p).kind == 'EOF'
}

funcion p_es(p, tipo_esperado) {
    devuelve p_actual(p).kind == tipo_esperado
}

funcion p_avanzar(p) {
    variable t = p_actual(p)
    si t.kind != 'EOF' {
        p['pos'] = p['pos'] + 1
    }
    devuelve t
}

funcion p_comer(p, tipo_esperado, msg) {
    si p_actual(p).kind == tipo_esperado {
        devuelve p_avanzar(p)
    }
    variable t = p_actual(p)
    lanzar msg + ' (llegó ' + t.kind + ' en ' + texto_de(t.linea) + ':' + texto_de(t.col) + ')'
}

funcion p_coincidir(p, tipo_esperado) {
    si p_es(p, tipo_esperado) {
        p_avanzar(p)
        devuelve verdadero
    }
    devuelve falso
}

funcion p_es_nombre(p) {
    variable k = p_actual(p).kind
    devuelve k == 'IDENT' o k == 'TIPO' o k == 'Y' o k == 'O' o k == 'NO' o k == 'ES' o k == 'EN' o k == 'DESDE' o k == 'COMO' o k == 'MODULO' o k == 'HASTA' o k == 'OTRO' o k == 'CASO' o k == 'RASGO' o k == 'EXTERNO' o k == 'MOSTRAR' o k == 'AFIRMAR' o k == 'NUEVO' o k == 'IMPLEMENTA' o k == 'IMPLEMENTAR' o k == 'PUBLICO' o k == 'PRIVADO' o k == 'ESPERAR' o k == 'LANZAR_ERROR' o k == 'COINCIDE' o k == 'REPETIR' o k == 'INTENTAR' o k == 'ASINCRONO'
}

funcion p_nombre(p, msg) {
    si p_es_nombre(p) {
        devuelve p_avanzar(p)
    }
    variable t = p_actual(p)
    lanzar msg + ' (llegó ' + t.kind + ' en ' + texto_de(t.linea) + ':' + texto_de(t.col) + ')'
}

funcion recolectar_sentencias(p, limite) {
    variable acc = []
    mientras no p_es(p, limite) y no p_fin(p) {
        si p_es(p, 'PUNTO_COMA') {
            p_avanzar(p)
        } sino {
            acc.agregar(parsear_sentencia(p))
        }
    }
    devuelve acc
}

funcion cerrar_bloque(p, cuerpo) {
    p_comer(p, 'LLAVE_DER', "Se esperaba llave der")
    devuelve { 'kind': 'Bloque', 'cuerpo': cuerpo }
}

funcion parsear_programa(tokens) {
    variable p = nuevo_parser(tokens)
    variable nodos = recolectar_sentencias(p, 'EOF')
    devuelve { 'kind': 'Programa', 'cuerpo': nodos }
}

funcion parsear_bloque(p) {
    p_comer(p, 'LLAVE_IZQ', "Se esperaba llave izq")
    variable nodos = recolectar_sentencias(p, 'LLAVE_DER')
    p_comer(p, 'LLAVE_DER', "Se esperaba llave der")
    devuelve { 'kind': 'Bloque', 'cuerpo': nodos }
}

funcion parsear_sentencia(p) {
    si p_es(p, 'FUNCION') { devuelve parsear_funcion(p) }
    si p_es(p, 'ASINCRONO') {
        p_avanzar(p)
        p_comer(p, 'FUNCION', "Se esperaba 'funcion' despues de 'asincrono'")
        variable f = parsear_funcion_decl(p, verdadero)
        devuelve f
    }
    si p_es(p, 'VARIABLE') o p_es(p, 'MUTABLE') o p_es(p, 'CONSTANTE') { devuelve parsear_variable(p) }
    si p_es(p, 'SI') { devuelve parsear_si(p) }
    si p_es(p, 'MIENTRAS') { devuelve parsear_mientras(p) }
    si p_es(p, 'PARA') { devuelve parsear_para(p) }
    si p_es(p, 'REPETIR') { devuelve parsear_repetir(p) }
    si p_es(p, 'DEVUELVE') { devuelve parsear_devuelve(p) }
    si p_es(p, 'ROMPER') { p_avanzar(p); p_coincidir(p, 'PUNTO_COMA'); devuelve { 'kind': 'Romper' } }
    si p_es(p, 'CONTINUAR') { p_avanzar(p); p_coincidir(p, 'PUNTO_COMA'); devuelve { 'kind': 'Continuar' } }
    si p_es(p, 'IMPORTAR') { devuelve parsear_importar(p) }
    si p_es(p, 'DESDE') { devuelve parsear_desde_importar(p) }
    si p_es(p, 'ESTRUCTURA') { devuelve parsear_estructura(p) }
    si p_es(p, 'ENUMERACION') { devuelve parsear_enum(p) }
    si p_es(p, 'MOSTRAR') { devuelve parsear_mostrar(p) }
    si p_es(p, 'PRUEBA') { devuelve parsear_prueba(p) }
    si p_es(p, 'TIPO') { devuelve parsear_tipo_alias(p) }
    si p_es(p, 'INTENTAR') { devuelve parsear_intentar(p) }
    si p_es(p, 'LANZAR_ERROR') { devuelve parsear_lanzar(p) }
    si p_es(p, 'SEGUN') o p_es(p, 'COINCIDE') { devuelve parsear_segun(p) }

    // asignación o expresión
    variable expr = parsear_expresion(p)
    si p_es(p, 'ASIGNAR') {
        p_avanzar(p)
        variable valor = parsear_expresion(p)
        p_coincidir(p, 'PUNTO_COMA')
        devuelve { 'kind': 'Asignar', 'objetivo': expr, 'valor': valor }
    }
    si p_es(p, 'MAS_IGUAL') o p_es(p, 'MENOS_IGUAL') o p_es(p, 'POR_IGUAL') o p_es(p, 'DIV_IGUAL') {
        variable op = p_avanzar(p).valor
        variable valor = parsear_expresion(p)
        p_coincidir(p, 'PUNTO_COMA')
        devuelve { 'kind': 'AsignarCompuesta', 'objetivo': expr, 'op': op, 'valor': valor }
    }
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'ExprSent', 'expr': expr }
}

funcion parsear_funcion(p) {
    p_comer(p, 'FUNCION', "Se esperaba 'funcion'")
    devuelve parsear_funcion_decl(p, falso)
}

funcion parsear_funcion_decl(p, es_asincrona) {
    variable nombre = p_nombre(p, 'Se esperaba nombre de funcion').valor
    p_comer(p, 'PAREN_IZQ', "Se esperaba paren izq")
    variable params = []
    mientras no p_es(p, 'PAREN_DER') y no p_fin(p) {
        variable pnom = p_nombre(p, 'Se esperaba nombre de parametro').valor
        mutable tipo_decl = nulo
        si p_coincidir(p, 'DOS_PUNTOS') {
            tipo_decl = p_avanzar(p).valor
            // tipos genericos simples lista<T>
            si p_es(p, 'MENOR') {
                p_avanzar(p)
                mutable prof = 1
                mutable extra = '<'
                mientras no p_fin(p) y prof > 0 {
                    si p_es(p, 'MENOR') { prof = prof + 1 }
                    si p_es(p, 'MAYOR') { prof = prof - 1 }
                    extra = extra + texto_de(p_avanzar(p).valor)
                }
                tipo_decl = texto_de(tipo_decl) + extra
            }
        }
        mutable defecto = nulo
        si p_coincidir(p, 'ASIGNAR') {
            defecto = parsear_expresion(p)
        }
        params.agregar({ 'nombre': pnom, 'tipo_decl': tipo_decl, 'defecto': defecto })
        si no p_coincidir(p, 'COMA') { romper }
    }
    p_comer(p, 'PAREN_DER', "Se esperaba paren der")
    mutable tipo_retorno = nulo
    si p_coincidir(p, 'FLECHA') {
        tipo_retorno = p_avanzar(p).valor
        si p_es(p, 'MENOR') {
            p_avanzar(p)
            mutable prof2 = 1
            mutable extra2 = '<'
            mientras no p_fin(p) y prof2 > 0 {
                si p_es(p, 'MENOR') { prof2 = prof2 + 1 }
                si p_es(p, 'MAYOR') { prof2 = prof2 - 1 }
                extra2 = extra2 + texto_de(p_avanzar(p).valor)
            }
            tipo_retorno = texto_de(tipo_retorno) + extra2
        }
    }
    variable cuerpo = parsear_bloque(p)
    devuelve { 'kind': 'Funcion', 'nombre': nombre, 'params': params, 'retorno': tipo_retorno, 'cuerpo': cuerpo, 'asincrona': es_asincrona }
}

funcion parsear_repetir(p) {
    p_comer(p, 'REPETIR', "Se esperaba 'repetir'")
    // repetir N veces { ... }
    si no p_es(p, 'LLAVE_IZQ') {
        // podria ser repetir N veces
        variable expr = parsear_expresion(p)
        si p_es(p, 'IDENT') y texto_de(p_actual(p).valor) == 'veces' {
            p_avanzar(p)
            variable cuerpo = parsear_bloque(p)
            devuelve { 'kind': 'RepetirVeces', 'veces': expr, 'cuerpo': cuerpo }
        }
        // repetir { } hasta/mientras cond (raro) - fallback
        si p_es(p, 'LLAVE_IZQ') {
            variable cuerpo2 = parsear_bloque(p)
            si p_coincidir(p, 'HASTA') {
                variable cond = parsear_expresion(p)
                p_coincidir(p, 'PUNTO_COMA')
                devuelve { 'kind': 'RepetirHasta', 'cuerpo': cuerpo2, 'condicion': cond }
            }
            si p_coincidir(p, 'MIENTRAS') {
                variable cond2 = parsear_expresion(p)
                p_coincidir(p, 'PUNTO_COMA')
                devuelve { 'kind': 'RepetirMientras', 'cuerpo': cuerpo2, 'condicion': cond2 }
            }
            devuelve { 'kind': 'RepetirHasta', 'cuerpo': cuerpo2, 'condicion': { 'kind': 'Literal', 'valor': verdadero, 'tipo_lit': 'logico' } }
        }
    }
    variable cuerpo = parsear_bloque(p)
    si p_coincidir(p, 'HASTA') {
        variable cond = parsear_expresion(p)
        p_coincidir(p, 'PUNTO_COMA')
        devuelve { 'kind': 'RepetirHasta', 'cuerpo': cuerpo, 'condicion': cond }
    }
    si p_coincidir(p, 'MIENTRAS') {
        variable cond = parsear_expresion(p)
        p_coincidir(p, 'PUNTO_COMA')
        devuelve { 'kind': 'RepetirMientras', 'cuerpo': cuerpo, 'condicion': cond }
    }
    devuelve { 'kind': 'RepetirMientras', 'cuerpo': cuerpo, 'condicion': { 'kind': 'Literal', 'valor': verdadero, 'tipo_lit': 'logico' } }
}

funcion parsear_intentar(p) {
    p_comer(p, 'INTENTAR', "Se esperaba 'intentar'")
    variable cuerpo = parsear_bloque(p)
    mutable nombre_err = 'e'
    mutable cuerpo_atrapar = nulo
    mutable cuerpo_finalmente = nulo
    si p_coincidir(p, 'ATRAPAR') {
        si p_es(p, 'IDENT') { nombre_err = texto_de(p_avanzar(p).valor) }
        cuerpo_atrapar = parsear_bloque(p)
    }
    si p_coincidir(p, 'FINALMENTE') {
        cuerpo_finalmente = parsear_bloque(p)
    }
    devuelve { 'kind': 'Intentar', 'cuerpo': cuerpo, 'error_nombre': nombre_err, 'atrapar': cuerpo_atrapar, 'finalmente': cuerpo_finalmente }
}

funcion parsear_lanzar(p) {
    p_comer(p, 'LANZAR_ERROR', "Se esperaba 'lanzar'")
    variable expr = parsear_expresion(p)
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'Lanzar', 'expr': expr }
}

funcion parsear_segun(p) {
    si p_es(p, 'SEGUN') o p_es(p, 'COINCIDE') { p_avanzar(p) }
    sino { p_avanzar(p) }
    variable expr = parsear_expresion(p)
    p_comer(p, 'LLAVE_IZQ', "Se esperaba llave izq")
    variable casos = []
    mutable defecto = nulo
    mientras no p_es(p, 'LLAVE_DER') y no p_fin(p) {
        si p_coincidir(p, 'CASO') {
            variable patron = parsear_expresion(p)
            mutable guardia = nulo
            si p_coincidir(p, 'SI') { guardia = parsear_expresion(p) }
            p_coincidir(p, 'FLECHA_GRUESA')
            si p_coincidir(p, 'FLECHA') { } // tolerar ->
            variable cuerpo_caso = nulo
            si p_es(p, 'LLAVE_IZQ') { cuerpo_caso = parsear_bloque(p) }
            sino {
                // permitir sentencias como 'devuelve ...' dentro de caso
                si p_es(p, 'DEVUELVE') o p_es(p, 'ROMPER') o p_es(p, 'CONTINUAR') o p_es(p, 'LANZAR_ERROR') {
                    cuerpo_caso = parsear_sentencia(p)
                } sino {
                    cuerpo_caso = parsear_expresion(p); p_coincidir(p, 'PUNTO_COMA'); p_coincidir(p, 'COMA')
                }
            }
            casos.agregar({ 'patron': patron, 'guardia': guardia, 'cuerpo': cuerpo_caso })
        } osi p_coincidir(p, 'OTRO') {
            p_coincidir(p, 'FLECHA_GRUESA')
            si p_coincidir(p, 'FLECHA') { }
            si p_es(p, 'LLAVE_IZQ') { defecto = parsear_bloque(p) }
            sino { defecto = parsear_expresion(p); p_coincidir(p, 'PUNTO_COMA'); p_coincidir(p, 'COMA') }
        } sino {
            p_avanzar(p)
        }
    }
    p_comer(p, 'LLAVE_DER', "Se esperaba llave der")
    devuelve { 'kind': 'Segun', 'expr': expr, 'casos': casos, 'defecto': defecto }
}

funcion parsear_desde_importar(p) {
    p_comer(p, 'DESDE', "Se esperaba 'desde'")
    mutable ruta = ''
    si p_es(p, 'CADENA') {
        ruta = texto_de(p_avanzar(p).valor)
    } sino {
        ruta = texto_de(p_nombre(p, 'Se esperaba ruta').valor)
        mutable sigue_ruta = verdadero
        mientras sigue_ruta {
            si p_coincidir(p, 'PUNTO') {
                ruta = ruta + '.' + texto_de(p_nombre(p, 'Se esperaba parte de ruta').valor)
            } osi p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                ruta = ruta + '.' + texto_de(p_nombre(p, 'Se esperaba parte de ruta').valor)
            } sino {
                sigue_ruta = falso
            }
        }
    }
    p_comer(p, 'IMPORTAR', "Se esperaba 'importar'")
    variable nombres = []
    mientras no p_fin(p) y no p_es(p, 'PUNTO_COMA') {
        nombres.agregar(p_nombre(p, 'Se esperaba nombre importado').valor)
        si no p_coincidir(p, 'COMA') { romper }
    }
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'DesdeImportar', 'ruta': ruta, 'nombres': nombres }
}

funcion parsear_tipo_alias(p) {
    p_comer(p, 'TIPO', "Se esperaba 'tipo'")
    variable nombre = p_nombre(p, 'Se esperaba nombre de tipo').valor
    p_comer(p, 'ASIGNAR', "Se esperaba '=' en alias de tipo")
    // consumir tipo como texto simple hasta ; o fin de linea estructural
    variable tipo_val = p_avanzar(p).valor
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'TipoAlias', 'nombre': nombre, 'tipo_valor': texto_de(tipo_val) }
}

funcion parsear_variable(p) {
    variable kind = p_avanzar(p).kind
    variable nombre = p_nombre(p, 'Se esperaba nombre de variable').valor
    mutable tipo_decl = nulo
    si p_coincidir(p, 'DOS_PUNTOS') {
        tipo_decl = p_comer(p, 'IDENT', 'Se esperaba tipo').valor
    }
    mutable valor = nulo
    si p_coincidir(p, 'ASIGNAR') {
        valor = parsear_expresion(p)
    }
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'Variable', 'mutabilidad': kind, 'nombre': nombre, 'tipo_decl': tipo_decl, 'valor': valor }
}

funcion parsear_si(p) {
    p_comer(p, 'SI', "Se esperaba 'si'")
    variable condicion = parsear_expresion(p)
    variable entonces = parsear_bloque(p)
    variable otros = []
    mientras p_coincidir(p, 'OSI') {
        variable cond2 = parsear_expresion(p)
        variable bloque2 = parsear_bloque(p)
        otros.agregar({ 'condicion': cond2, 'bloque': bloque2 })
    }
    mutable sino_bloque = nulo
    si p_coincidir(p, 'SINO') {
        si p_es(p, 'SI') {
            // sino si ...
            sino_bloque = parsear_si(p)
        } sino {
            sino_bloque = parsear_bloque(p)
        }
    }
    devuelve { 'kind': 'Si', 'condicion': condicion, 'entonces': entonces, 'osi': otros, 'sino': sino_bloque }
}

funcion parsear_mientras(p) {
    p_comer(p, 'MIENTRAS', "Se esperaba 'mientras'")
    variable condicion = parsear_expresion(p)
    variable cuerpo = parsear_bloque(p)
    devuelve { 'kind': 'Mientras', 'condicion': condicion, 'cuerpo': cuerpo }
}

funcion parsear_para(p) {
    p_comer(p, 'PARA', "Se esperaba 'para'")
    variable nombre = p_nombre(p, 'Se esperaba variable de iteracion').valor
    mutable nombre2 = nulo
    si p_coincidir(p, 'COMA') {
        nombre2 = p_nombre(p, 'Se esperaba segunda variable de iteracion').valor
    }
    p_comer(p, 'EN', "Se esperaba 'en'")
    variable iterable = parsear_expresion(p)
    variable cuerpo = parsear_bloque(p)
    devuelve { 'kind': 'Para', 'nombre': nombre, 'nombre2': nombre2, 'iterable': iterable, 'cuerpo': cuerpo }
}

funcion parsear_devuelve(p) {
    p_comer(p, 'DEVUELVE', "Se esperaba 'devuelve'")
    mutable valor = nulo
    si no p_es(p, 'PUNTO_COMA') y no p_es(p, 'LLAVE_DER') {
        valor = parsear_expresion(p)
    }
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'Devuelve', 'valor': valor }
}

funcion parsear_importar(p) {
    p_comer(p, 'IMPORTAR', "Se esperaba 'importar'")
    mutable ruta = ''
    si p_es(p, 'CADENA') {
        ruta = texto_de(p_avanzar(p).valor)
    } sino {
        ruta = texto_de(p_nombre(p, 'Se esperaba ruta de modulo').valor)
        mutable sigue_ruta = verdadero
        mientras sigue_ruta {
            si p_coincidir(p, 'PUNTO') {
                ruta = ruta + '.' + texto_de(p_nombre(p, 'Se esperaba parte de ruta').valor)
            } osi p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                ruta = ruta + '.' + texto_de(p_nombre(p, 'Se esperaba parte de ruta').valor)
            } sino {
                sigue_ruta = falso
            }
        }
    }
    mutable alias = nulo
    si p_coincidir(p, 'COMO') {
        alias = p_nombre(p, 'Se esperaba alias').valor
    }
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'Importar', 'ruta': ruta, 'alias': alias }
}

funcion parsear_estructura(p) {
    p_comer(p, 'ESTRUCTURA', "Se esperaba 'estructura'")
    variable nombre = p_nombre(p, 'Se esperaba nombre de estructura').valor
    p_comer(p, 'LLAVE_IZQ', "Se esperaba llave izq")
    variable campos = []
    variable metodos = []
    mientras no p_es(p, 'LLAVE_DER') y no p_fin(p) {
        si p_es(p, 'PUNTO_COMA') { p_avanzar(p); continuar }
        si p_es(p, 'FUNCION') {
            metodos.agregar(parsear_funcion(p))
            continuar
        }
        variable cname = p_nombre(p, 'Se esperaba nombre de campo').valor
        mutable ctipo = nulo
        si p_coincidir(p, 'DOS_PUNTOS') { ctipo = p_comer(p, 'IDENT', 'Se esperaba tipo').valor }
        mutable cdef = nulo
        si p_coincidir(p, 'ASIGNAR') { cdef = parsear_expresion(p) }
        p_coincidir(p, 'PUNTO_COMA')
        campos.agregar({ 'nombre': cname, 'tipo_decl': ctipo, 'defecto': cdef })
    }
    p_comer(p, 'LLAVE_DER', "Se esperaba llave der")
    devuelve { 'kind': 'Estructura', 'nombre': nombre, 'campos': campos, 'metodos': metodos }
}

funcion parsear_enum(p) {
    p_comer(p, 'ENUMERACION', "Se esperaba 'enumeracion'")
    variable nombre = p_nombre(p, 'Se esperaba nombre de enum').valor
    p_comer(p, 'LLAVE_IZQ', "Se esperaba llave izq")
    variable variantes = []
    mientras no p_es(p, 'LLAVE_DER') y no p_fin(p) {
        si p_es(p, 'COMA') o p_es(p, 'PUNTO_COMA') { p_avanzar(p); continuar }
        variantes.agregar(p_nombre(p, 'Se esperaba variante').valor)
        p_coincidir(p, 'COMA')
    }
    p_comer(p, 'LLAVE_DER', "Se esperaba llave der")
    devuelve { 'kind': 'Enum', 'nombre': nombre, 'variantes': variantes }
}

funcion parsear_mostrar(p) {
    p_avanzar(p)
    variable valor = parsear_expresion(p)
    p_coincidir(p, 'PUNTO_COMA')
    devuelve { 'kind': 'Mostrar', 'valor': valor }
}

funcion parsear_prueba(p) {
    p_comer(p, 'PRUEBA', "Se esperaba 'prueba'")
    variable nombre = texto_de(p_comer(p, 'CADENA', 'Se esperaba nombre de prueba').valor)
    variable cuerpo = parsear_bloque(p)
    devuelve { 'kind': 'Prueba', 'nombre': nombre, 'cuerpo': cuerpo }
}

// === Expresiones (precedencia) ===

funcion parsear_expresion(p) { devuelve parsear_pipeline(p) }

funcion parsear_pipeline(p) {
    mutable izq = parsear_o(p)
    mientras p_es(p, 'PIPE_ARROW') {
        p_avanzar(p)
        variable der = parsear_o(p)
        // a |> f  => f(a) ; a |> f(x) => f(a,x)
        si der['kind'] == 'Llamada' {
            // insertar izq como primer arg
            variable nargs = [izq]
            para a en der['args'] { nargs.agregar(a) }
            der['args'] = nargs
            izq = der
        } sino {
            izq = { 'kind': 'Llamada', 'callee': der, 'args': [izq], 'nombrados': [] }
        }
    }
    devuelve izq
}

funcion parsear_o(p) {
    mutable izq = parsear_y(p)
    mientras p_es(p, 'O') {
        p_avanzar(p)
        variable der = parsear_y(p)
        izq = { 'kind': 'Bin', 'op': 'o', 'izq': izq, 'der': der }
    }
    // null coalescing ??
    mientras p_es(p, 'DOBLE_INTERROGACION') {
        p_avanzar(p)
        variable der = parsear_y(p)
        izq = { 'kind': 'Bin', 'op': '??', 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_y(p) {
    mutable izq = parsear_igualdad(p)
    mientras p_es(p, 'Y') {
        p_avanzar(p)
        variable der = parsear_igualdad(p)
        izq = { 'kind': 'Bin', 'op': 'y', 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_igualdad(p) {
    mutable izq = parsear_comparacion(p)
    mientras p_es(p, 'IGUAL') o p_es(p, 'DISTINTO') {
        variable op = p_avanzar(p).kind
        variable der = parsear_comparacion(p)
        izq = { 'kind': 'Bin', 'op': op, 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_comparacion(p) {
    mutable izq = parsear_rango(p)
    mutable sigue = verdadero
    mientras sigue {
        si p_es(p, 'MENOR') o p_es(p, 'MAYOR') o p_es(p, 'MENOR_IGUAL') o p_es(p, 'MAYOR_IGUAL') {
            variable op = p_avanzar(p).kind
            variable der = parsear_rango(p)
            izq = { 'kind': 'Bin', 'op': op, 'izq': izq, 'der': der }
        } osi p_es(p, 'EN') {
            p_avanzar(p)
            variable der = parsear_rango(p)
            izq = { 'kind': 'Bin', 'op': 'EN', 'izq': izq, 'der': der }
        } osi p_es(p, 'NO') y p_mirar(p,1).kind == 'EN' {
            p_avanzar(p) // no
            p_avanzar(p) // en
            variable der = parsear_rango(p)
            izq = { 'kind': 'Bin', 'op': 'NO_EN', 'izq': izq, 'der': der }
        } sino {
            sigue = falso
        }
    }
    devuelve izq
}

funcion parsear_rango(p) {
    mutable izq = parsear_suma(p)
    si p_es(p, 'RANGO') o p_es(p, 'RANGO_INC') {
        variable op = p_avanzar(p).kind
        variable der = parsear_suma(p)
        devuelve { 'kind': 'Rango', 'inicio': izq, 'fin': der, 'inclusivo': op == 'RANGO_INC' }
    }
    devuelve izq
}

funcion parsear_suma(p) {
    mutable izq = parsear_termino(p)
    mientras p_es(p, 'MAS') o p_es(p, 'MENOS') {
        variable op = p_avanzar(p).valor
        variable der = parsear_termino(p)
        izq = { 'kind': 'Bin', 'op': op, 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_termino(p) {
    mutable izq = parsear_potencia(p)
    mientras p_es(p, 'POR') o p_es(p, 'DIV') o p_es(p, 'MOD') {
        variable op = p_avanzar(p).valor
        variable der = parsear_potencia(p)
        izq = { 'kind': 'Bin', 'op': op, 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_potencia(p) {
    mutable izq = parsear_unario(p)
    si p_es(p, 'POTENCIA') {
        p_avanzar(p)
        variable der = parsear_potencia(p)
        izq = { 'kind': 'Bin', 'op': '**', 'izq': izq, 'der': der }
    }
    devuelve izq
}

funcion parsear_unario(p) {
    si p_es(p, 'MENOS') {
        p_avanzar(p)
        devuelve { 'kind': 'Unario', 'op': '-', 'expr': parsear_unario(p) }
    }
    si p_es(p, 'NO') y p_mirar(p,1).kind != 'EN' {
        p_avanzar(p)
        devuelve { 'kind': 'Unario', 'op': 'no', 'expr': parsear_unario(p) }
    }
    devuelve parsear_llamada(p)
}

funcion parsear_llamada(p) {
    mutable expr = parsear_primario(p)
    mutable sigue = verdadero
    mientras sigue {
        si p_coincidir(p, 'PAREN_IZQ') {
            variable args = []
            variable nombrados = []
            mientras no p_es(p, 'PAREN_DER') y no p_fin(p) {
                // argumento nombrado: nombre = expr
                si p_es_nombre(p) y p_mirar(p, 1).kind == 'ASIGNAR' {
                    variable n = p_avanzar(p).valor
                    p_comer(p, 'ASIGNAR', "Se esperaba '='")
                    variable v = parsear_expresion(p)
                    nombrados.agregar({ 'nombre': n, 'valor': v })
                } sino {
                    args.agregar(parsear_expresion(p))
                }
                si no p_coincidir(p, 'COMA') { romper }
            }
            p_comer(p, 'PAREN_DER', "Se esperaba paren der")
            expr = { 'kind': 'Llamada', 'callee': expr, 'args': args, 'nombrados': nombrados }
        } osi p_coincidir(p, 'PUNTO') {
            variable nombre = p_nombre(p, 'Se esperaba nombre de propiedad').valor
            expr = { 'kind': 'Obtener', 'objeto': expr, 'nombre': nombre }
        } osi p_coincidir(p, 'CORCH_IZQ') {
            // slice o indice
            si p_es(p, 'DOS_PUNTOS') o p_es(p, 'DOBLE_DOS_PUNTOS') {
                // [:fin] o [::paso] o [:fin:paso]
                mutable fin = nulo
                mutable paso = nulo
                si p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                    si no p_es(p, 'CORCH_DER') { paso = parsear_expresion(p) }
                } sino {
                    p_comer(p, 'DOS_PUNTOS', "Se esperaba ':'")
                    si no p_es(p, 'CORCH_DER') y no p_es(p, 'DOS_PUNTOS') y no p_es(p, 'DOBLE_DOS_PUNTOS') {
                        fin = parsear_expresion(p)
                    }
                    si p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                        si no p_es(p, 'CORCH_DER') { paso = parsear_expresion(p) }
                    } osi p_coincidir(p, 'DOS_PUNTOS') {
                        si no p_es(p, 'CORCH_DER') { paso = parsear_expresion(p) }
                    }
                }
                p_comer(p, 'CORCH_DER', "Se esperaba corchete der")
                expr = { 'kind': 'Slice', 'objeto': expr, 'inicio': nulo, 'fin': fin, 'paso': paso }
            } sino {
                variable indice = parsear_expresion(p)
                si p_es(p, 'DOS_PUNTOS') o p_es(p, 'DOBLE_DOS_PUNTOS') {
                    // inicio:fin[:paso] o inicio::paso
                    mutable fin2 = nulo
                    mutable paso2 = nulo
                    si p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                        si no p_es(p, 'CORCH_DER') { paso2 = parsear_expresion(p) }
                    } sino {
                        p_comer(p, 'DOS_PUNTOS', "Se esperaba ':'")
                        si no p_es(p, 'CORCH_DER') y no p_es(p, 'DOS_PUNTOS') y no p_es(p, 'DOBLE_DOS_PUNTOS') {
                            fin2 = parsear_expresion(p)
                        }
                        si p_coincidir(p, 'DOBLE_DOS_PUNTOS') {
                            si no p_es(p, 'CORCH_DER') { paso2 = parsear_expresion(p) }
                        } osi p_coincidir(p, 'DOS_PUNTOS') {
                            si no p_es(p, 'CORCH_DER') { paso2 = parsear_expresion(p) }
                        }
                    }
                    p_comer(p, 'CORCH_DER', "Se esperaba corchete der")
                    expr = { 'kind': 'Slice', 'objeto': expr, 'inicio': indice, 'fin': fin2, 'paso': paso2 }
                } sino {
                    p_comer(p, 'CORCH_DER', "Se esperaba corchete der")
                    expr = { 'kind': 'Indice', 'objeto': expr, 'indice': indice }
                }
            }
        } osi p_coincidir(p, 'INTERROGACION') {
            expr = { 'kind': 'Propagar', 'expr': expr }
        } sino {
            sigue = falso
        }
    }
    devuelve expr
}

funcion parsear_primario(p) {
    si p_es(p, 'ENTERO') { variable t = p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': t.valor, 'tipo_lit': 'entero' } }
    si p_es(p, 'DECIMAL') { variable t = p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': t.valor, 'tipo_lit': 'decimal' } }
    si p_es(p, 'CADENA') { variable t = p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': t.valor, 'tipo_lit': 'texto' } }
    si p_es(p, 'CADENA_INTERP') { variable t = p_avanzar(p); devuelve { 'kind': 'CadenaInterp', 'partes': t.valor } }
    si p_es(p, 'VERDADERO') { p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': verdadero, 'tipo_lit': 'logico' } }
    si p_es(p, 'FALSO') { p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': falso, 'tipo_lit': 'logico' } }
    si p_es(p, 'NULO') { p_avanzar(p); devuelve { 'kind': 'Literal', 'valor': nulo, 'tipo_lit': 'nulo' } }
    // lambda fn(x) => expr  o  fn(x) { ... }
    si p_es(p, 'IDENT') y texto_de(p_actual(p).valor) == 'fn' {
        p_avanzar(p)
        p_comer(p, 'PAREN_IZQ', "Se esperaba '(' en fn")
        variable params_fn = []
        mientras no p_es(p, 'PAREN_DER') y no p_fin(p) {
            variable pn = p_nombre(p, 'Se esperaba parametro fn').valor
            params_fn.agregar({ 'nombre': pn, 'tipo_decl': nulo, 'defecto': nulo })
            si no p_coincidir(p, 'COMA') { romper }
        }
        p_comer(p, 'PAREN_DER', "Se esperaba ')' en fn")
        si p_coincidir(p, 'FLECHA_GRUESA') {
            variable cuerpo_expr = parsear_expresion(p)
            devuelve { 'kind': 'Lambda', 'params': params_fn, 'cuerpo': { 'kind': 'Bloque', 'cuerpo': [{ 'kind': 'Devuelve', 'valor': cuerpo_expr }] } }
        }
        variable cuerpo_b = parsear_bloque(p)
        devuelve { 'kind': 'Lambda', 'params': params_fn, 'cuerpo': cuerpo_b }
    }
    si p_es(p, 'IDENT') { variable t = p_avanzar(p); devuelve { 'kind': 'Ident', 'nombre': t.valor } }
    si p_es(p, 'ESPERAR') { p_avanzar(p); devuelve { 'kind': 'Esperar', 'expr': parsear_unario(p) } }
    si p_es(p, 'IDENT') y texto_de(p_actual(p).valor) == 'seguro' {
        p_avanzar(p)
        si p_es(p, 'LLAVE_IZQ') {
            variable bloque = parsear_bloque(p)
            variable lam = { 'kind': 'Lambda', 'params': [], 'cuerpo': bloque }
            devuelve { 'kind': 'Llamada', 'callee': { 'kind': 'Ident', 'nombre': 'seguro' }, 'args': [lam], 'nombrados': [] }
        }
        variable e = parsear_unario(p)
        devuelve { 'kind': 'Llamada', 'callee': { 'kind': 'Ident', 'nombre': 'seguro' }, 'args': [e], 'nombrados': [] }
    }
    si p_es_nombre(p) { variable t = p_avanzar(p); devuelve { 'kind': 'Ident', 'nombre': t.valor } }

    si p_coincidir(p, 'PAREN_IZQ') {
        variable e = parsear_expresion(p)
        p_comer(p, 'PAREN_DER', "Se esperaba paren der")
        devuelve e
    }

    si p_coincidir(p, 'CORCH_IZQ') {
        // lista vacia
        si p_es(p, 'CORCH_DER') {
            p_avanzar(p)
            devuelve { 'kind': 'Lista', 'elementos': [] }
        }
        variable primero = parsear_expresion(p)
        // comprension: [expr para nombre en iterable (si cond)?]
        si p_es(p, 'PARA') {
            p_avanzar(p)
            variable nombre = p_nombre(p, 'Se esperaba nombre en comprension').valor
            p_comer(p, 'EN', "Se esperaba 'en' en comprension")
            variable iterable = parsear_expresion(p)
            mutable condicion = nulo
            si p_coincidir(p, 'SI') {
                condicion = parsear_expresion(p)
            }
            p_comer(p, 'CORCH_DER', "Se esperaba corchete der")
            devuelve { 'kind': 'ComprensionLista', 'expr': primero, 'nombre': nombre, 'iterable': iterable, 'condicion': condicion }
        }
        variable elementos = [primero]
        mientras p_coincidir(p, 'COMA') {
            si p_es(p, 'CORCH_DER') { romper }
            elementos.agregar(parsear_expresion(p))
        }
        p_comer(p, 'CORCH_DER', "Se esperaba corchete der")
        devuelve { 'kind': 'Lista', 'elementos': elementos }
    }

    si p_coincidir(p, 'LLAVE_IZQ') {
        variable pares = []
        mientras no p_es(p, 'LLAVE_DER') y no p_fin(p) {
            variable k = parsear_expresion(p)
            p_comer(p, 'DOS_PUNTOS', "Se esperaba dos puntos en mapa")
            variable v = parsear_expresion(p)
            pares.agregar([k, v])
            si no p_coincidir(p, 'COMA') { romper }
        }
        p_comer(p, 'LLAVE_DER', "Se esperaba llave der en mapa")
        devuelve { 'kind': 'Mapa', 'pares': pares }
    }

    variable t = p_actual(p)
    lanzar 'Expresión inesperada: ' + t.kind + ' en ' + texto_de(t.linea) + ':' + texto_de(t.col)
}

funcion parsear_codigo_fuente(codigo) {
    variable tokens = lex.lexear(codigo)
    devuelve parsear_programa(tokens)
}
