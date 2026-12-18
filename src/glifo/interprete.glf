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

funcion es_tupla_o_lista(v) {
    si es_lista(v) { devuelve verdadero }
    si tipo_de(v) == 'tuple' { devuelve verdadero }
    devuelve falso
}

funcion mk_bien(v) { devuelve { '__resultado__': 'Bien', 'valor': v } }
funcion mk_error(e) { devuelve { '__resultado__': 'Error', 'valor': e } }
funcion es_resultado(v) { devuelve es_mapa(v) y contiene(v, '__resultado__') }
funcion es_lambda_val(v) { devuelve es_mapa(v) y contiene(v, '__lambda__') }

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
    // host/builtins extra (bootstrap Python)
    ent_def(env, 'imprimir', escribir)
    ent_def(env, 'mostrar', escribir)
    ent_def(env, 'a_json', a_json)
    ent_def(env, 'desde_json', desde_json)
    ent_def(env, 'escribir_archivo', escribir_archivo)
    ent_def(env, 'dormir', dormir)
    ent_def(env, 'tipo', tipo_de)
    ent_def(env, 'texto', texto_de)
    ent_def(env, 'entero', entero_de)
    ent_def(env, 'decimal', decimal_de)
    ent_def(env, 'tipo', tipo_de)
    // lista/mapa omitidos: no son builtins nombrados en host

    ent_def(env, 'filtrar', filtrar)
    ent_def(env, 'mapear', mapear)
    ent_def(env, 'reducir', reducir)
    ent_def(env, 'texto', texto_de)
    ent_def(env, 'entero', entero_de)
    ent_def(env, 'decimal', decimal_de)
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

funcion eval_sent_o_bloque(it, nodo, env) {
    si es_mapa(nodo) y contiene(nodo, 'kind') y nodo['kind'] == 'Bloque' {
        devuelve eval_bloque(it, nodo, env)
    }
    devuelve eval_sent(it, nodo, env)
}

funcion empatar_patron(it, patron, sujeto, env) {
    # patron literal
    si es_mapa(patron) y contiene(patron, 'kind') {
        si patron['kind'] == 'Literal' {
            si sujeto == patron['valor'] { devuelve { 'ok': verdadero, 'binds': {} } }
            devuelve { 'ok': falso, 'binds': {} }
        }
        si patron['kind'] == 'Ident' {
            variable nombre = texto_de(patron['nombre'])
            si nombre == '_' { devuelve { 'ok': verdadero, 'binds': {} } }
            # si coincide con nombre de variante/constructor conocido
            devuelve { 'ok': verdadero, 'binds': { nombre: sujeto } }
        }
        si patron['kind'] == 'Llamada' y es_mapa(patron['callee']) y patron['callee']['kind'] == 'Ident' {
            variable pname = texto_de(patron['callee']['nombre'])
            # Bien(v) / Error(e)
            si es_resultado(sujeto) y sujeto['__resultado__'] == pname {
                mutable binds = {}
                si longitud(patron['args']) > 0 {
                    variable argp = patron['args'][0]
                    si es_mapa(argp) y argp['kind'] == 'Ident' {
                        binds[texto_de(argp['nombre'])] = sujeto['valor']
                    }
                }
                devuelve { 'ok': verdadero, 'binds': binds }
            }
            # variantes enum como Nombre(v) no soportado completo; nombre simple
            si es_mapa(sujeto) y contiene(sujeto, '__variante__') y texto_de(sujeto['__variante__']) == pname {
                devuelve { 'ok': verdadero, 'binds': {} }
            }
            devuelve { 'ok': falso, 'binds': {} }
        }
    }
    # fallback igualdad
    variable pv = eval_expr(it, patron, env)
    si pv == sujeto { devuelve { 'ok': verdadero, 'binds': {} } }
    devuelve { 'ok': falso, 'binds': {} }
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
        mutable nombre2 = ''
        si nodo['nombre2'] != nulo { nombre2 = texto_de(nodo['nombre2']) }

        // iteración sobre mapa: claves o pares clave/valor
        si es_mapa(iterable) y (no contiene(iterable, 'kind')) {
            para clave en claves(iterable) {
                variable local = ent_nuevo(env)
                si nombre2 == '' {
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
            si nombre2 == '' {
                ent_def(local, nombre, item)
            } sino {
                // par clave/valor o indice/valor
                si es_tupla_o_lista(item) y longitud(item) >= 2 {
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
        variable ruta = resolver_ruta_import(texto_de(nodo['ruta']))
        si no existe_archivo(ruta) {
            // módulo no disponible en modo self-host (ej. std.json) -> stub vacío
            si nodo['alias'] != nulo { ent_def(env, texto_de(nodo['alias']), {}) }
            escribir('WARN: import no resuelto en intérprete self-host: ' + texto_de(nodo['ruta']))
            devuelve nulo
        }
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
    si k == 'Segun' o k == 'Coincide' {
        variable sujeto = eval_expr(it, nodo['expr'], env)
        para caso_n en nodo['casos'] {
            variable resm = empatar_patron(it, caso_n['patron'], sujeto, env)
            si resm['ok'] {
                variable local = ent_nuevo(env)
                para kv en claves(resm['binds']) {
                    ent_def(local, kv, resm['binds'][kv])
                }
                si caso_n['guardia'] != nulo {
                    si no es_verdad(eval_expr(it, caso_n['guardia'], local)) { continuar }
                }
                devuelve eval_sent_o_bloque(it, caso_n['cuerpo'], local)
            }
        }
        si nodo['defecto'] != nulo {
            devuelve eval_sent_o_bloque(it, nodo['defecto'], ent_nuevo(env))
        }
        devuelve nulo
    }

    si k == 'Intentar' {
        intentar {
            devuelve eval_bloque(it, nodo['cuerpo'], ent_nuevo(env))
        } atrapar e {
            si nodo['atrapar'] != nulo {
                variable local = ent_nuevo(env)
                ent_def(local, texto_de(nodo['error_nombre']), texto_de(e))
                devuelve eval_bloque(it, nodo['atrapar'], local)
            }
            devuelve nulo
        } finalmente {
            si nodo['finalmente'] != nulo {
                eval_bloque(it, nodo['finalmente'], ent_nuevo(env))
            }
        }
    }

    si k == 'Lanzar' {
        // en modo self-host tratamos 'lanzar tarea(...)' como ejecución inline
        // (la forma 'lanzar <expr error>' se usa poco; preferimos compatibilidad async)
        si es_mapa(nodo) y contiene(nodo, 'expr') {
            devuelve eval_expr(it, nodo['expr'], env)
        }
        devuelve nulo
    }

    si k == 'Prueba' {
        intentar {
            eval_bloque(it, nodo['cuerpo'], ent_nuevo(env))
            escribir('  [OK] ' + texto_de(nodo['nombre']))
            devuelve { '__test__': verdadero, 'ok': verdadero }
        } atrapar e {
            escribir('  [FALLO] ' + texto_de(nodo['nombre']) + ': ' + texto_de(e))
            devuelve { '__test__': verdadero, 'ok': falso }
        }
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

funcion llamar_lambda(it, lam, args, nombrados, env) {
    variable local = ent_nuevo(lam['__env__'])
    variable params = lam['params']
    mutable i = 0
    mientras i < longitud(params) {
        variable p = params[i]
        mutable val = nulo
        si i < longitud(args) { val = args[i] }
        sino {
            mutable j = 0
            mutable encontrado = falso
            mientras j < longitud(nombrados) {
                si texto_de(nombrados[j]['nombre']) == texto_de(p['nombre']) {
                    val = eval_expr(it, nombrados[j]['valor'], env)
                    encontrado = verdadero
                }
                j = j + 1
            }
            si no encontrado y contiene(p, 'defecto') y p['defecto'] != nulo { val = eval_expr(it, p['defecto'], local) }
        }
        ent_def(local, texto_de(p['nombre']), val)
        i = i + 1
    }
    variable res = eval_bloque(it, lam['cuerpo'], local)
    si es_mapa(res) y contiene(res, '__control__') y res['__control__'] == 'retorno' {
        devuelve res['valor']
    }
    devuelve res
}

funcion llamar_funcion_nodo(it, fnodo, args, nombrados, env, self_obj) {
    variable local = ent_nuevo(it['global'])
    si self_obj != nulo {
        ent_def(local, 'yo', self_obj)
        ent_def(local, 'self', self_obj)
    }
    variable params = fnodo['params']
    mutable i = 0
    mutable arg_i = 0
    mientras i < longitud(params) {
        variable p = params[i]
        variable pname = texto_de(p['nombre'])
        // si es método, el primer param (yo/self) ya está ligado
        si self_obj != nulo y (pname == 'yo' o pname == 'self') {
            i = i + 1
            continuar
        }
        mutable val = nulo
        si arg_i < longitud(args) {
            val = args[arg_i]
        } sino {
            // nombrado?
            mutable j = 0
            mutable encontrado = falso
            mientras j < longitud(nombrados) {
                si texto_de(nombrados[j]['nombre']) == pname {
                    val = eval_expr(it, nombrados[j]['valor'], env)
                    encontrado = verdadero
                }
                j = j + 1
            }
            si no encontrado y p['defecto'] != nulo { val = eval_expr(it, p['defecto'], local) }
        }
        ent_def(local, pname, val)
        arg_i = arg_i + 1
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

funcion llamar_valor_simple(it, f, args, env) {
    si es_lambda_val(f) { devuelve llamar_lambda(it, f, args, [], env) }
    si tipo_de(f) == 'funcion' o tipo_de(f) == 'function' { devuelve llamar_host(f, args) }
    si es_texto(f) y contiene(it['funcs'], f) { devuelve llamar_funcion(it, f, args, env) }
    lanzar 'Valor no es llamable'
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

    si k == 'Esperar' {
        // modo self-host bootstrap: ejecución síncrona
        devuelve eval_expr(it, nodo['expr'], env)
    }

    si k == 'Llamada' {
        variable callee = nodo['callee']
        variable nombrados = []
        si contiene(nodo, 'nombrados') y nodo['nombrados'] != nulo { nombrados = nodo['nombrados'] }

        # seguro(...) debe evaluar perezosamente y capturar errores
        si es_mapa(callee) y contiene(callee, 'kind') y callee['kind'] == 'Ident' y texto_de(callee['nombre']) == 'seguro' {
            si longitud(nodo['args']) < 1 { devuelve mk_error('seguro requiere argumento') }
            intentar {
                variable arg0 = nodo['args'][0]
                si es_mapa(arg0) y contiene(arg0, 'kind') y arg0['kind'] == 'Lambda' {
                    devuelve mk_bien(llamar_lambda(it, eval_expr(it, arg0, env), [], [], env))
                }
                devuelve mk_bien(eval_expr(it, arg0, env))
            } atrapar e {
                devuelve mk_error(texto_de(e))
            }
        }

        variable args = []
        para a en nodo['args'] { args.agregar(eval_expr(it, a, env)) }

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
            si nombre == 'Bien' {
                variable v = nulo
                si longitud(args) > 0 { v = args[0] }
                devuelve mk_bien(v)
            }
            si nombre == 'Error' {
                variable v = nulo
                si longitud(args) > 0 { v = args[0] }
                devuelve mk_error(v)
            }

            si nombre == 'mapear' {
                # mapear(fn, lista)
                si longitud(args) == 2 {
                    variable f = args[0]
                    variable sec = args[1]
                    variable out = []
                    para item en sec { out.agregar(llamar_valor_simple(it, f, [item], env)) }
                    devuelve out
                }
            }
            si nombre == 'filtrar' {
                si longitud(args) == 2 {
                    variable f = args[0]
                    variable sec = args[1]
                    variable out = []
                    para item en sec {
                        si es_verdad(llamar_valor_simple(it, f, [item], env)) { out.agregar(item) }
                    }
                    devuelve out
                }
            }
            si nombre == 'reducir' {
                si longitud(args) == 3 {
                    variable f = args[0]
                    mutable acc = args[1]
                    variable sec = args[2]
                    para item en sec { acc = llamar_valor_simple(it, f, [acc, item], env) }
                    devuelve acc
                }
            }
            si nombre == 'para_cada' {
                si longitud(args) == 2 {
                    variable f = args[0]
                    variable sec = args[1]
                    para item en sec { llamar_valor_simple(it, f, [item], env) }
                    devuelve nulo
                }
            }
            si nombre == 'afirmar_igual' {
                si longitud(args) >= 2 y args[0] != args[1] { lanzar 'Afirmación fallida: ' + texto_de(args[0]) + ' != ' + texto_de(args[1]) }
                devuelve verdadero
            }
            si nombre == 'afirmar_verdadero' {
                si longitud(args) < 1 o no es_verdad(args[0]) { lanzar 'Afirmación fallida: esperado verdadero' }
                devuelve verdadero
            }
            si nombre == 'afirmar_falso' {
                si longitud(args) < 1 o es_verdad(args[0]) { lanzar 'Afirmación fallida: esperado falso' }
                devuelve verdadero
            }
            si nombre == 'a_json' {
                # delegar al host (json.dumps) via builtin global si existe
                intentar { variable f = ent_obtener(env, 'a_json'); si tipo_de(f) == 'function' { devuelve llamar_host(f, args) } } atrapar e { variable _n = 0 }
            }
            si nombre == 'desde_json' {
                intentar { variable f = ent_obtener(env, 'desde_json'); si tipo_de(f) == 'function' { devuelve llamar_host(f, args) } } atrapar e { variable _n = 0 }
            }
            si nombre == 'escribir_archivo' {
                intentar { variable f = ent_obtener(env, 'escribir_archivo'); si tipo_de(f) == 'function' { devuelve llamar_host(f, args) } } atrapar e { variable _n = 0 }
            }
            si nombre == 'leer_archivo' {
                intentar { variable f = ent_obtener(env, 'leer_archivo'); si tipo_de(f) == 'function' { devuelve llamar_host(f, args) } } atrapar e { variable _n = 0 }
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
        si es_mapa(fv) y contiene(fv, '__lambda__') {
            devuelve llamar_lambda(it, fv, args, nombrados, env)
        }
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

    si k == 'Lambda' {
        # devolver callable host-envuelto como mapa funcion
        devuelve { '__lambda__': verdadero, 'params': nodo['params'], 'cuerpo': nodo['cuerpo'], '__env__': env }
    }

    si k == 'Propagar' {
        variable v = eval_expr(it, nodo['expr'], env)
        si es_mapa(v) y contiene(v, '__resultado__') {
            si texto_de(v['__resultado__']) == 'Error' {
                devuelve { '__control__': 'retorno', 'valor': v }
            }
            devuelve v['valor']
        }
        devuelve v
    }

    si k == 'Agrupar' { devuelve eval_expr(it, nodo['expr'], env) }

    escribir('WARN expr no soportada: ' + texto_de(k))
    devuelve nulo
}

funcion resolver_ruta_import(ruta) {
    variable original = texto_de(ruta)
    mutable r = texto_de(ruta)
    si existe_archivo(r) { devuelve r }
    // std.matematica -> std/matematica.glf
    si contiene_texto(r, '.') y no contiene_texto(r, '/') {
        r = reemplazar(r, '.', '/')
    }
    si existe_archivo(r) { devuelve r }
    si existe_archivo(r + '.glf') { devuelve r + '.glf' }
    // módulo std no implementado en .glf: dejar que el caller decida (saltear)
    devuelve original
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
