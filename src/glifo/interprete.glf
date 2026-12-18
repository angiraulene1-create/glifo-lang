// Interprete de Glifo escrito en Glifo (bootstrap self-host, etapa experimental)
// Ejecuta un subconjunto de Glifo a partir del AST producido por parser.glf.
// Uso:
//   glifo ejecutar src/glifo/interprete.glf ejemplos/hola.glf

importar 'src/glifo/parser.glf' como parser
importar 'src/glifo/lexer.glf' como lex

funcion ent_nuevo(padre) {
    devuelve { '__padre__': padre }
}

funcion ent_def(ent, nombre, valor) {
    ent[texto_de(nombre)] = valor
    devuelve valor
}

funcion ent_asignar(ent, nombre, valor) {
    mutable actual = ent
    variable clave = texto_de(nombre)
    mientras actual != nulo {
        si contiene(actual, clave) {
            actual[clave] = valor
            devuelve valor
        }
        actual = actual['__padre__']
    }
    // si no existe, define en entorno actual (modo permisivo bootstrap)
    ent[clave] = valor
    devuelve valor
}

funcion ent_obtener(ent, nombre) {
    mutable actual = ent
    variable clave = texto_de(nombre)
    mientras actual != nulo {
        si contiene(actual, clave) {
            devuelve actual[clave]
        }
        actual = actual['__padre__']
    }
    lanzar 'Nombre no definido: ' + clave
}

funcion formatear_valor(v) {
    si es_mapa(v) y contiene(v, '__enum__') y contiene(v, '__variante__') {
        devuelve texto_de(v['__variante__'])
    }
    si es_mapa(v) y contiene(v, '__struct__') {
        devuelve texto_de(v['__struct__']) + '(...)'
    }
    devuelve texto_de(v)
}

funcion es_verdad(v) {
    si v == nulo { devuelve falso }
    si v == falso { devuelve falso }
    si v == 0 { devuelve falso }
    si v == '' { devuelve falso }
    si es_lista(v) y longitud(v) == 0 { devuelve falso }
    si es_mapa(v) y longitud(claves(v)) == 0 {
        // mapa vacio es falso? en Python dict vacio es falso; pero AST nodos son mapas.
        // Evitar confundir nodos AST: solo si no tiene 'kind'
        si no contiene(v, 'kind') { devuelve falso }
    }
    devuelve verdadero
}

funcion hacer_rango(inicio, fin, inclusivo) {
    variable out = []
    mutable i = inicio
    si inclusivo {
        mientras i <= fin {
            out.agregar(i)
            i = i + 1
        }
    } sino {
        mientras i < fin {
            out.agregar(i)
            i = i + 1
        }
    }
    devuelve out
}

funcion iguales(a, b) { devuelve a == b }

funcion noop() { devuelve nulo }

funcion registrar_builtins(env) {
    ent_def(env, 'verdadero', verdadero)
    ent_def(env, 'falso', falso)
    ent_def(env, 'nulo', nulo)
    ent_def(env, 'longitud', longitud)
    ent_def(env, 'texto_de', texto_de)
    ent_def(env, 'entero_de', entero_de)
    ent_def(env, 'decimal_de', decimal_de)
    ent_def(env, 'tipo_de', tipo_de)
    ent_def(env, 'rango', rango)
    ent_def(env, 'claves', claves)
    ent_def(env, 'valores', valores)
    ent_def(env, 'contiene', contiene)
    ent_def(env, 'maximo', maximo)
    ent_def(env, 'minimo', minimo)
    ent_def(env, 'absoluto', absoluto)
    ent_def(env, 'redondear', redondear)
    ent_def(env, 'leer_archivo', leer_archivo)
    ent_def(env, 'existe_archivo', existe_archivo)
    ent_def(env, 'es_lista', es_lista)
    ent_def(env, 'es_mapa', es_mapa)
    ent_def(env, 'es_texto', es_texto)
    ent_def(env, 'es_numero', es_numero)
        ent_def(env, 'es_nulo', es_nulo)
    ent_def(env, 'enumerar', enumerar)
    ent_def(env, 'mayusculas', mayusculas)
    ent_def(env, 'minusculas', minusculas)
    ent_def(env, 'recortar', recortar)
    ent_def(env, 'reemplazar', reemplazar)
    ent_def(env, 'dividir', dividir)
    ent_def(env, 'unir', unir)
    ent_def(env, 'empieza_con', empieza_con)
    ent_def(env, 'termina_con', termina_con)
    ent_def(env, 'contiene_texto', contiene_texto)
    devuelve env
}

funcion nuevo_interprete() {
    variable global = ent_nuevo(nulo)
    registrar_builtins(global)
    devuelve { 'global': global, 'funcs': {}, 'structs': {} }
}

funcion eval_programa(it, nodo) {
    variable env = it['global']
    // registrar funciones y estructuras primero
    para s en nodo['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] == 'Funcion' {
                it['funcs'][texto_de(s['nombre'])] = s
            }
            si s['kind'] == 'Estructura' {
                it['structs'][texto_de(s['nombre'])] = s
            }
        }
    }
    mutable resultado = nulo
    para s en nodo['cuerpo'] {
        si no (es_mapa(s) y contiene(s, 'kind') y s['kind'] == 'Funcion' y texto_de(s['nombre']) != '__top__') {
            // ejecutar sentencias top-level y funciones? (funciones ya registradas)
        }
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] == 'Funcion' {
                // no ejecutar cuerpo ahora (ya registrada)
                variable _skip = 0
            } sino {
                resultado = eval_sent(it, s, env)
            }
        } sino {
            resultado = eval_sent(it, s, env)
        }
    }
    // si hay principal, ejecutarla
    si contiene(it['funcs'], 'principal') {
        devuelve llamar_funcion(it, 'principal', [], env)
    }
    devuelve resultado
}

funcion eval_bloque(it, nodo, env) {
    mutable res = nulo
    para s en nodo['cuerpo'] {
        res = eval_sent(it, s, env)
        si es_mapa(res) y contiene(res, '__control__') { devuelve res }
    }
    devuelve res
}

funcion asignar_objetivo(it, objetivo, valor, env) {
    si no es_mapa(objetivo) { lanzar 'Objetivo de asignación inválido' }
    variable k = objetivo['kind']
    si k == 'Ident' {
        ent_asignar(env, texto_de(objetivo['nombre']), valor)
        devuelve valor
    }
    si k == 'Indice' {
        variable obj = eval_expr(it, objetivo['objeto'], env)
        variable idx = eval_expr(it, objetivo['indice'], env)
        obj[idx] = valor
        devuelve valor
    }
    si k == 'Obtener' {
        variable obj = eval_expr(it, objetivo['objeto'], env)
        obj[texto_de(objetivo['nombre'])] = valor
        devuelve valor
    }
    lanzar 'No se puede asignar a nodo ' + texto_de(k)
}

funcion eval_sent(it, nodo, env) {
    si nodo == nulo { devuelve nulo }
    si no es_mapa(nodo) o no contiene(nodo, 'kind') { devuelve nodo }
    variable k = nodo['kind']

    si k == 'Programa' { devuelve eval_programa(it, nodo) }
    si k == 'Bloque' { devuelve eval_bloque(it, nodo, ent_nuevo(env)) }

    si k == 'ExprSent' { devuelve eval_expr(it, nodo['expr'], env) }

    si k == 'Variable' {
        variable nombre = texto_de(nodo['nombre'])
        mutable valor = nulo
        si nodo['valor'] != nulo {
            valor = eval_expr(it, nodo['valor'], env)
        }
        ent_def(env, nombre, valor)
        devuelve valor
    }

    si k == 'Asignar' {
        variable valor = eval_expr(it, nodo['valor'], env)
        devuelve asignar_objetivo(it, nodo['objetivo'], valor, env)
    }

    si k == 'AsignarCompuesta' {
        variable actual = eval_expr(it, nodo['objetivo'], env)
        variable der = eval_expr(it, nodo['valor'], env)
        variable op = texto_de(nodo['op'])
        mutable nuevo_val = actual
        si op == '+=' { nuevo_val = actual + der }
        osi op == '-=' { nuevo_val = actual - der }
        osi op == '*=' { nuevo_val = actual * der }
        osi op == '/=' { nuevo_val = actual / der }
        sino { lanzar 'Operador compuesto no soportado: ' + op }
        devuelve asignar_objetivo(it, nodo['objetivo'], nuevo_val, env)
    }

    si k == 'Si' {
        variable cond = eval_expr(it, nodo['condicion'], env)
        si es_verdad(cond) {
            devuelve eval_bloque(it, nodo['entonces'], ent_nuevo(env))
        }
        para rama en nodo['osi'] {
            si es_verdad(eval_expr(it, rama['condicion'], env)) {
                devuelve eval_bloque(it, rama['bloque'], ent_nuevo(env))
            }
        }
        si nodo['sino'] != nulo {
            variable s = nodo['sino']
            si es_mapa(s) y contiene(s, 'kind') y s['kind'] == 'Si' {
                devuelve eval_sent(it, s, env)
            }
            devuelve eval_bloque(it, s, ent_nuevo(env))
        }
        devuelve nulo
    }

    si k == 'Mientras' {
        mutable res = nulo
        mutable guard = 0
        mientras es_verdad(eval_expr(it, nodo['condicion'], env)) {
            res = eval_bloque(it, nodo['cuerpo'], ent_nuevo(env))
            si es_mapa(res) y contiene(res, '__control__') {
                si res['__control__'] == 'romper' { devuelve nulo }
                si res['__control__'] == 'continuar' { variable _nada = 0 }
                si res['__control__'] == 'retorno' { devuelve res }
            }
            guard = guard + 1
            si guard > 1000000 { lanzar 'Bucle infinito detectado (while)' }
        }
        devuelve res
    }

    si k == 'Para' {
        variable iterable = eval_expr(it, nodo['iterable'], env)
        mutable res = nulo
        variable nombre = texto_de(nodo['nombre'])
        mutable nombre2 = nulo
        si nodo['nombre2'] != nulo { nombre2 = texto_de(nodo['nombre2']) }

        // iteración sobre mapa: claves o pares clave/valor
        si es_mapa(iterable) y (no contiene(iterable, 'kind')) {
            para clave en claves(iterable) {
                variable local = ent_nuevo(env)
                si nombre2 == nulo {
                    ent_def(local, nombre, clave)
                } sino {
                    ent_def(local, nombre, clave)
                    ent_def(local, nombre2, iterable[clave])
                }
                res = eval_bloque(it, nodo['cuerpo'], local)
                si es_mapa(res) y contiene(res, '__control__') {
                    si res['__control__'] == 'romper' { devuelve nulo }
                    si res['__control__'] == 'continuar' { continuar }
                    si res['__control__'] == 'retorno' { devuelve res }
                }
            }
            devuelve res
        }

        para item en iterable {
            variable local = ent_nuevo(env)
            si nombre2 == nulo {
                ent_def(local, nombre, item)
            } sino {
                // par clave/valor o indice/valor
                si es_lista(item) y longitud(item) >= 2 {
                    ent_def(local, nombre, item[0])
                    ent_def(local, nombre2, item[1])
                } sino {
                    ent_def(local, nombre, item)
                    ent_def(local, nombre2, nulo)
                }
            }
            res = eval_bloque(it, nodo['cuerpo'], local)
            si es_mapa(res) y contiene(res, '__control__') {
                si res['__control__'] == 'romper' { devuelve nulo }
                si res['__control__'] == 'continuar' { continuar }
                si res['__control__'] == 'retorno' { devuelve res }
            }
        }
        devuelve res
    }

    si k == 'Devuelve' {
        mutable v = nulo
        si nodo['valor'] != nulo { v = eval_expr(it, nodo['valor'], env) }
        devuelve { '__control__': 'retorno', 'valor': v }
    }

    si k == 'Romper' { devuelve { '__control__': 'romper' } }
    si k == 'Continuar' { devuelve { '__control__': 'continuar' } }

    si k == 'Importar' {
        // import básico: ejecutar archivo y registrar funciones/structs en global
        variable ruta = texto_de(nodo['ruta'])
        variable sub = evaluar_archivo(it, ruta)
        si nodo['alias'] != nulo {
            ent_def(env, texto_de(nodo['alias']), sub)
        }
        devuelve sub
    }

    si k == 'Estructura' {
        it['structs'][texto_de(nodo['nombre'])] = nodo
        ent_def(env, texto_de(nodo['nombre']), nodo)
        devuelve nodo
    }

    si k == 'Enum' {
        variable enombre = texto_de(nodo['nombre'])
        variable eobj = { '__enum__': enombre }
        para v en nodo['variantes'] {
            variable vnombre = texto_de(v)
            eobj[vnombre] = { '__enum__': enombre, '__variante__': vnombre }
            ent_def(env, vnombre, eobj[vnombre])
            ent_def(env, enombre + '_' + vnombre, eobj[vnombre])
        }
        ent_def(env, enombre, eobj)
        devuelve eobj
    }

    si k == 'Mostrar' {
        variable v = eval_expr(it, nodo['valor'], env)
        escribir(v)
        devuelve v
    }

    si k == 'Funcion' {
        it['funcs'][texto_de(nodo['nombre'])] = nodo
        devuelve nulo
    }

    // fallback: evaluar como expresión (cubre nodos expr usados como sentencia)
    si k == 'Obtener' o k == 'Indice' o k == 'Llamada' o k == 'Bin' o k == 'Unario' o k == 'Literal' o k == 'Ident' o k == 'Lista' o k == 'Mapa' o k == 'CadenaInterp' o k == 'Rango' o k == 'Slice' {
        devuelve eval_expr(it, nodo, env)
    }
    escribir('WARN stmt no soportado en intérprete self-host: ' + texto_de(k))
    devuelve nulo
}

funcion instanciar_struct(it, nombre, args, nombrados, env) {
    variable defn = it['structs'][nombre]
    variable inst = { '__struct__': nombre }
    // defaults
    para campo en defn['campos'] {
        mutable v = nulo
        si campo['defecto'] != nulo { v = eval_expr(it, campo['defecto'], env) }
        inst[texto_de(campo['nombre'])] = v
    }
    // posicionales por orden de campos
    mutable i = 0
    mientras i < longitud(args) y i < longitud(defn['campos']) {
        variable cname = texto_de(defn['campos'][i]['nombre'])
        inst[cname] = args[i]
        i = i + 1
    }
    // nombrados
    para narg en nombrados {
        inst[texto_de(narg['nombre'])] = eval_expr(it, narg['valor'], env)
    }
    devuelve inst
}

funcion llamar_funcion_nodo(it, fnodo, args, nombrados, env, self_obj) {
    variable local = ent_nuevo(it['global'])
    si self_obj != nulo {
        ent_def(local, 'yo', self_obj)
        ent_def(local, 'self', self_obj)
    }
    variable params = fnodo['params']
    mutable i = 0
    mientras i < longitud(params) {
        variable p = params[i]
        mutable val = nulo
        si i < longitud(args) {
            val = args[i]
        } sino {
            // nombrado?
            mutable j = 0
            mutable encontrado = falso
            mientras j < longitud(nombrados) {
                si texto_de(nombrados[j]['nombre']) == texto_de(p['nombre']) {
                    val = eval_expr(it, nombrados[j]['valor'], env)
                    encontrado = verdadero
                }
                j = j + 1
            }
            si no encontrado y p['defecto'] != nulo { val = eval_expr(it, p['defecto'], local) }
        }
        ent_def(local, texto_de(p['nombre']), val)
        i = i + 1
    }
    variable res = eval_bloque(it, fnodo['cuerpo'], local)
    si es_mapa(res) y contiene(res, '__control__') y res['__control__'] == 'retorno' {
        devuelve res['valor']
    }
    devuelve nulo
}

funcion llamar_funcion(it, nombre, args, env_llamada) {
    si no contiene(it['funcs'], nombre) {
        // tal vez es builtin en env global
        variable f = ent_obtener(it['global'], nombre)
        devuelve llamar_host(f, args)
    }
    variable fnodo = it['funcs'][nombre]
    devuelve llamar_funcion_nodo(it, fnodo, args, [], env_llamada, nulo)
}

funcion llamar_valor(it, callee, args, env) {
    // callee puede ser nombre (Ident) o valor funcion (builtin host)
    si es_mapa(callee) y contiene(callee, 'kind') y callee['kind'] == 'Ident' {
        variable nombre = texto_de(callee['nombre'])
        // builtin/variable del entorno?
        si contiene(it['funcs'], nombre) {
            devuelve llamar_funcion(it, nombre, args, env)
        }
        variable f = ent_obtener(env, nombre)
        si tipo_de(f) == 'funcion' {
            // llamada dinamica host; limitada por aridad
            devuelve llamar_host(f, args)
        }
        lanzar 'No es función: ' + nombre
    }
    variable fv = eval_expr(it, callee, env)
    si tipo_de(fv) == 'funcion' { devuelve llamar_host(fv, args) }
    lanzar 'Llamada inválida'
}

funcion llamar_host(f, args) {
    variable n = longitud(args)
    si n == 0 { devuelve f() }
    si n == 1 { devuelve f(args[0]) }
    si n == 2 { devuelve f(args[0], args[1]) }
    si n == 3 { devuelve f(args[0], args[1], args[2]) }
    si n == 4 { devuelve f(args[0], args[1], args[2], args[3]) }
    si n == 5 { devuelve f(args[0], args[1], args[2], args[3], args[4]) }
    si n == 6 { devuelve f(args[0], args[1], args[2], args[3], args[4], args[5]) }
    lanzar 'Demasiados argumentos para llamada host (max 6 en intérprete bootstrap)'
}

funcion eval_expr(it, nodo, env) {
    si nodo == nulo { devuelve nulo }
    si no es_mapa(nodo) { devuelve nodo }
    si no contiene(nodo, 'kind') { devuelve nodo }
    variable k = nodo['kind']

    si k == 'Literal' { devuelve nodo['valor'] }

    si k == 'CadenaInterp' {
        mutable out = ''
        para parte en nodo['partes'] {
            si es_mapa(parte) y contiene(parte, 'tipo') y parte['tipo'] == 'expr' {
                out = out + formatear_valor(eval_expr(it, parsear_expr_texto(parte['valor']), env))
            } sino {
                out = out + texto_de(parte['valor'])
            }
        }
        devuelve out
    }

    si k == 'Ident' {
        variable nombre = texto_de(nodo['nombre'])
        si nombre == 'verdadero' { devuelve verdadero }
        si nombre == 'falso' { devuelve falso }
        si nombre == 'nulo' { devuelve nulo }
        si contiene(it['funcs'], nombre) { devuelve nombre } // referencia simple
        devuelve ent_obtener(env, nombre)
    }

    si k == 'Bin' {
        variable op = nodo['op']
        si op == 'y' {
            variable a = eval_expr(it, nodo['izq'], env)
            si no es_verdad(a) { devuelve falso }
            devuelve es_verdad(eval_expr(it, nodo['der'], env))
        }
        si op == 'o' {
            variable a = eval_expr(it, nodo['izq'], env)
            si es_verdad(a) { devuelve verdadero }
            devuelve es_verdad(eval_expr(it, nodo['der'], env))
        }
        si op == '??' {
            variable a = eval_expr(it, nodo['izq'], env)
            si a == nulo { devuelve eval_expr(it, nodo['der'], env) }
            devuelve a
        }
        variable izq = eval_expr(it, nodo['izq'], env)
        variable der = eval_expr(it, nodo['der'], env)
        si op == '+' { devuelve izq + der }
        si op == '-' { devuelve izq - der }
        si op == '*' { devuelve izq * der }
        si op == '/' { devuelve izq / der }
        si op == '%' { devuelve izq % der }
        si op == '**' { devuelve izq ** der }
        si op == 'IGUAL' o op == '==' { devuelve izq == der }
        si op == 'DISTINTO' o op == '!=' { devuelve izq != der }
        si op == 'MENOR' o op == '<' { devuelve izq < der }
        si op == 'MAYOR' o op == '>' { devuelve izq > der }
        si op == 'MENOR_IGUAL' o op == '<=' { devuelve izq <= der }
        si op == 'MAYOR_IGUAL' o op == '>=' { devuelve izq >= der }
        si op == 'EN' { devuelve contiene(der, izq) }
        si op == 'NO_EN' { devuelve no contiene(der, izq) }
        lanzar 'Operador no soportado: ' + texto_de(op)
    }

    si k == 'Unario' {
        variable v = eval_expr(it, nodo['expr'], env)
        si nodo['op'] == '-' { devuelve 0 - v }
        si nodo['op'] == 'no' { devuelve no es_verdad(v) }
        lanzar 'Unario no soportado: ' + texto_de(nodo['op'])
    }

    si k == 'Llamada' {
        variable args = []
        para a en nodo['args'] { args.agregar(eval_expr(it, a, env)) }
        variable nombrados = []
        si contiene(nodo, 'nombrados') y nodo['nombrados'] != nulo { nombrados = nodo['nombrados'] }
        variable callee = nodo['callee']

        // metodo: obj.metodo(...)
        si es_mapa(callee) y contiene(callee, 'kind') y callee['kind'] == 'Obtener' {
            variable obj = eval_expr(it, callee['objeto'], env)
            variable mnombre = texto_de(callee['nombre'])
            si es_mapa(obj) y contiene(obj, '__struct__') {
                variable sname = texto_de(obj['__struct__'])
                si contiene(it['structs'], sname) {
                    variable defn = it['structs'][sname]
                    para m en defn['metodos'] {
                        si texto_de(m['nombre']) == mnombre {
                            devuelve llamar_funcion_nodo(it, m, args, nombrados, env, obj)
                        }
                    }
                }
            }
            // metodo/builtin por nombre sobre host? fallback
            si es_mapa(obj) {
                si mnombre == 'claves' { devuelve claves(obj) }
                si mnombre == 'valores' { devuelve valores(obj) }
            }
            si es_lista(obj) {
                si mnombre == 'longitud' { devuelve longitud(obj) }
                si mnombre == 'agregar' { para a en args { obj.agregar(a) }; devuelve obj }
            }
            si es_texto(obj) {
                si mnombre == 'mayusculas' { devuelve mayusculas(obj) }
                si mnombre == 'minusculas' { devuelve minusculas(obj) }
                si mnombre == 'recortar' { devuelve recortar(obj) }
            }
            variable fvprop = nulo
            si es_mapa(obj) y contiene(obj, mnombre) { fvprop = obj[mnombre] }
            si tipo_de(fvprop) == 'funcion' o tipo_de(fvprop) == 'function' { devuelve llamar_host(fvprop, args) }
            lanzar 'Método no encontrado: ' + mnombre
        }

        si es_mapa(callee) y contiene(callee, 'kind') y callee['kind'] == 'Ident' {
            variable nombre = texto_de(callee['nombre'])
            si nombre == 'escribir' o nombre == 'imprimir' {
                si longitud(args) == 0 { escribir('') }
                osi longitud(args) == 1 { escribir(formatear_valor(args[0])) }
                sino {
                    mutable s = ''
                    mutable i = 0
                    mientras i < longitud(args) {
                        si i > 0 { s = s + ' ' }
                        s = s + formatear_valor(args[i])
                        i = i + 1
                    }
                    escribir(s)
                }
                devuelve nulo
            }
            si nombre == 'afirmar' {
                si longitud(args) == 0 o no es_verdad(args[0]) { lanzar 'Afirmación fallida' }
                devuelve verdadero
            }
            si nombre == 'rango' {
                si longitud(args) == 1 { devuelve hacer_rango(0, args[0], falso) }
                si longitud(args) == 2 { devuelve hacer_rango(args[0], args[1], falso) }
                si longitud(args) == 3 {
                    variable out = []
                    mutable i = args[0]
                    mientras i < args[1] { out.agregar(i); i = i + args[2] }
                    devuelve out
                }
            }
            si contiene(it['structs'], nombre) {
                devuelve instanciar_struct(it, nombre, args, nombrados, env)
            }
            si contiene(it['funcs'], nombre) {
                devuelve llamar_funcion_nodo(it, it['funcs'][nombre], args, nombrados, env, nulo)
            }
            // builtin global/host
            intentar {
                variable f = ent_obtener(env, nombre)
                si tipo_de(f) == 'funcion' o tipo_de(f) == 'function' { devuelve llamar_host(f, args) }
            } atrapar e {
                // continuar abajo
            }
        }
        // callee evaluado
        variable fv = eval_expr(it, callee, env)
        si tipo_de(fv) == 'funcion' o tipo_de(fv) == 'function' { devuelve llamar_host(fv, args) }
        si es_texto(fv) y contiene(it['funcs'], fv) { devuelve llamar_funcion(it, fv, args, env) }
        lanzar 'No se pudo llamar callee'
    }

    si k == 'Lista' {
        variable out = []
        para e en nodo['elementos'] { out.agregar(eval_expr(it, e, env)) }
        devuelve out
    }

    si k == 'ComprensionLista' {
        variable out = []
        variable iterable = eval_expr(it, nodo['iterable'], env)
        para item en iterable {
            variable local = ent_nuevo(env)
            ent_def(local, texto_de(nodo['nombre']), item)
            mutable ok = verdadero
            si nodo['condicion'] != nulo {
                ok = es_verdad(eval_expr(it, nodo['condicion'], local))
            }
            si ok {
                out.agregar(eval_expr(it, nodo['expr'], local))
            }
        }
        devuelve out
    }

    si k == 'Mapa' {
        variable out = {}
        para par en nodo['pares'] {
            variable kk = eval_expr(it, par[0], env)
            variable vv = eval_expr(it, par[1], env)
            out[kk] = vv
        }
        devuelve out
    }

    si k == 'Obtener' {
        variable obj = eval_expr(it, nodo['objeto'], env)
        variable nombre = texto_de(nodo['nombre'])
        si es_mapa(obj) y contiene(obj, nombre) { devuelve obj[nombre] }
        // metodos simples de lista/mapa/texto via host no directo aqui
        si nombre == 'longitud' { devuelve longitud(obj) }
        lanzar 'Propiedad no encontrada: ' + nombre
    }

    si k == 'Indice' {
        variable obj = eval_expr(it, nodo['objeto'], env)
        variable idx = eval_expr(it, nodo['indice'], env)
        devuelve obj[idx]
    }

    si k == 'Slice' {
        variable obj = eval_expr(it, nodo['objeto'], env)
        mutable ini = 0
        mutable fin = longitud(obj)
        mutable paso = 1
        si nodo['inicio'] != nulo { ini = eval_expr(it, nodo['inicio'], env) }
        si nodo['fin'] != nulo { fin = eval_expr(it, nodo['fin'], env) }
        si nodo['paso'] != nulo { paso = eval_expr(it, nodo['paso'], env) }
        // normalizar negativos
        si ini < 0 { ini = longitud(obj) + ini }
        si fin < 0 { fin = longitud(obj) + fin }
        si paso == 1 {
            variable out = []
            mutable i = ini
            mientras i < fin y i < longitud(obj) {
                si i >= 0 { out.agregar(obj[i]) }
                i = i + 1
            }
            si es_texto(obj) { devuelve unir('', out) }
            devuelve out
        }
        variable out = []
        mutable i = ini
        si paso > 0 {
            mientras i < fin y i < longitud(obj) {
                si i >= 0 { out.agregar(obj[i]) }
                i = i + paso
            }
        } sino {
            si nodo['inicio'] == nulo { i = longitud(obj) - 1 }
            si nodo['fin'] == nulo { fin = -1 }
            mientras i > fin y i >= 0 {
                out.agregar(obj[i])
                i = i + paso
            }
        }
        si es_texto(obj) { devuelve unir('', out) }
        devuelve out
    }

    si k == 'Rango' {
        variable ini = eval_expr(it, nodo['inicio'], env)
        variable fin = eval_expr(it, nodo['fin'], env)
        devuelve hacer_rango(ini, fin, nodo['inclusivo'])
    }

    si k == 'Agrupar' { devuelve eval_expr(it, nodo['expr'], env) }

    escribir('WARN expr no soportada: ' + texto_de(k))
    devuelve nulo
}

funcion parsear_expr_texto(texto_expr) {
    variable tokens = lex.lexear(texto_de(texto_expr))
    variable p = parser.nuevo_parser(tokens)
    devuelve parser.parsear_expresion(p)
}

funcion evaluar_archivo(it, ruta) {
    variable codigo = leer_archivo(ruta)
    variable ast = parser.parsear_codigo_fuente(codigo)
    // registrar decls del archivo importado en global
    para s en ast['cuerpo'] {
        si es_mapa(s) y contiene(s, 'kind') {
            si s['kind'] == 'Funcion' { it['funcs'][texto_de(s['nombre'])] = s }
            si s['kind'] == 'Estructura' { it['structs'][texto_de(s['nombre'])] = s }
        }
    }
    devuelve ast
}

funcion ejecutar_archivo(ruta) {
    variable it = nuevo_interprete()
    variable codigo = leer_archivo(ruta)
    variable ast = parser.parsear_codigo_fuente(codigo)
    devuelve eval_programa(it, ast)
}

funcion principal(args) {
    escribir('Glifo intérprete (self-host, experimental)')
    mutable ruta = 'ejemplos/hola.glf'
    si es_lista(args) y longitud(args) > 0 { ruta = texto_de(args[0]) }
    escribir('Ejecutando AST: ' + ruta)
    intentar {
        ejecutar_archivo(ruta)
    } atrapar e {
        escribir('ERROR intérprete self-host: ' + texto_de(e))
    }
}
