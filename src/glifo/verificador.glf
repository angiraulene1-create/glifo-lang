// Verificador básico de Glifo escrito en Glifo (self-host)
// Comprueba: nombres definidos/duplicados, aridad simple, uso de romper/continuar/devolver.
// Uso:
//   glifo ejecutar src/glifo/verificador.glf ejemplos/hola.glf

importar 'src/glifo/parser.glf' como parser

funcion v_nuevo() {
    devuelve {
        'errores': [],
        'advertencias': [],
        'ambitos': [{}],
        'funcs': {},
        'structs': {},
        'enums': {},
        'en_funcion': 0,
        'en_bucle': 0
    }
}

funcion v_err(v, msg) { v['errores'].agregar(texto_de(msg)) }
funcion v_warn(v, msg) { v['advertencias'].agregar(texto_de(msg)) }

funcion v_push(v) { v['ambitos'].agregar({}) }
funcion v_pop(v) {
    si longitud(v['ambitos']) > 1 {
        variable ult = longitud(v['ambitos']) - 1
        // reconstruir sin el último (compatibilidad bootstrap)
        variable nueva = []
        mutable i = 0
        mientras i < ult {
            nueva.agregar(v['ambitos'][i])
            i = i + 1
        }
        v['ambitos'] = nueva
    }
}

funcion v_def(v, nombre) {
    variable amb = v['ambitos'][longitud(v['ambitos']) - 1]
    amb[texto_de(nombre)] = verdadero
}

funcion v_definido(v, nombre) {
    variable n = texto_de(nombre)
    mutable i = longitud(v['ambitos']) - 1
    mientras i >= 0 {
        si contiene(v['ambitos'][i], n) { devuelve verdadero }
        i = i - 1
    }
    devuelve falso
}

funcion v_definir_builtins(v) {
    variable bs = ['escribir','imprimir','mostrar','longitud','rango','tipo_de','texto_de','entero_de','decimal_de',
        'leer_archivo','escribir_archivo','existe_archivo','claves','valores','contiene','mapear','filtrar','reducir',
        'sumar','maximo','minimo','absoluto','redondear','ordenar','invertir','enumerar','zip','emparejar','algunos','todos',
        'aplanar','unicos','tomar','saltar','rebanar','mayusculas','minusculas','recortar','reemplazar','dividir','unir',
        'empieza_con','termina_con','incluye','contiene_texto','a_json','desde_json','dormir','afirmar','afirmar_igual',
        'afirmar_verdadero','afirmar_falso','texto','entero','decimal','logico','lista','mapa','tipo','verdadero','falso','nulo',
        'Bien','Error','seguro','listar_dir','ruta_unir','es_archivo','es_carpeta','preguntar','preguntar_entero','preguntar_decimal','preguntar_si_no']
    para b en bs { v_def(v, b) }
}

funcion v_registrar_top(v, ast) {
    si no (es_mapa(ast) y contiene(ast, 'cuerpo')) { devuelve nulo }
    para n en ast['cuerpo'] {
        si no es_mapa(n) o no contiene(n, 'kind') { continuar }
        variable k = n['kind']
        si k == 'Funcion' {
            variable nombre = texto_de(n['nombre'])
            v['funcs'][nombre] = longitud(n['params'])
            v_def(v, nombre)
        }
        si k == 'Estructura' { v_def(v, texto_de(n['nombre'])); v['structs'][texto_de(n['nombre'])] = verdadero }
        si k == 'Enum' { v_def(v, texto_de(n['nombre'])); v['enums'][texto_de(n['nombre'])] = verdadero }
        si k == 'TipoAlias' { v_def(v, texto_de(n['nombre'])) }
        si k == 'Variable' { v_def(v, texto_de(n['nombre'])) }
        si k == 'Importar' {
            si n['alias'] != nulo { v_def(v, texto_de(n['alias'])) }
        }
        si k == 'DesdeImportar' {
            para nom en n['nombres'] { v_def(v, texto_de(nom)) }
        }
    }
}

funcion v_caminar_bloque(v, bloque) {
    si bloque == nulo { devuelve nulo }
    si no es_mapa(bloque) o no contiene(bloque, 'cuerpo') { devuelve nulo }
    v_push(v)
    para s en bloque['cuerpo'] { v_caminar_sent(v, s) }
    v_pop(v)
}

funcion v_caminar_sent(v, n) {
    si n == nulo o no es_mapa(n) o no contiene(n, 'kind') { devuelve nulo }
    variable k = n['kind']

    si k == 'Variable' {
        si n['valor'] != nulo { v_caminar_expr(v, n['valor']) }
        v_def(v, texto_de(n['nombre']))
        devuelve nulo
    }
    si k == 'Asignar' {
        v_caminar_objetivo(v, n['objetivo'])
        v_caminar_expr(v, n['valor'])
        devuelve nulo
    }
    si k == 'AsignarCompuesta' {
        v_caminar_objetivo(v, n['objetivo'])
        v_caminar_expr(v, n['valor'])
        devuelve nulo
    }
    si k == 'ExprSent' { v_caminar_expr(v, n['expr']); devuelve nulo }
    si k == 'Devuelve' {
        si v['en_funcion'] <= 0 { v_err(v, "'devuelve' fuera de función") }
        si n['valor'] != nulo { v_caminar_expr(v, n['valor']) }
        devuelve nulo
    }
    si k == 'Romper' {
        si v['en_bucle'] <= 0 { v_err(v, "'romper' fuera de bucle") }
        devuelve nulo
    }
    si k == 'Continuar' {
        si v['en_bucle'] <= 0 { v_err(v, "'continuar' fuera de bucle") }
        devuelve nulo
    }
    si k == 'Si' {
        v_caminar_expr(v, n['condicion'])
        v_caminar_bloque(v, n['entonces'])
        para rama en n['osi'] {
            v_caminar_expr(v, rama['condicion'])
            v_caminar_bloque(v, rama['bloque'])
        }
        si n['sino'] != nulo {
            si es_mapa(n['sino']) y contiene(n['sino'], 'kind') y n['sino']['kind'] == 'Si' {
                v_caminar_sent(v, n['sino'])
            } sino {
                v_caminar_bloque(v, n['sino'])
            }
        }
        devuelve nulo
    }
    si k == 'Mientras' {
        v_caminar_expr(v, n['condicion'])
        v['en_bucle'] = v['en_bucle'] + 1
        v_caminar_bloque(v, n['cuerpo'])
        v['en_bucle'] = v['en_bucle'] - 1
        devuelve nulo
    }
    si k == 'Para' {
        v_caminar_expr(v, n['iterable'])
        v['en_bucle'] = v['en_bucle'] + 1
        v_push(v)
        v_def(v, texto_de(n['nombre']))
        si n['nombre2'] != nulo y texto_de(n['nombre2']) != '' { v_def(v, texto_de(n['nombre2'])) }
        si es_mapa(n['cuerpo']) y contiene(n['cuerpo'], 'cuerpo') {
            para s en n['cuerpo']['cuerpo'] { v_caminar_sent(v, s) }
        }
        v_pop(v)
        v['en_bucle'] = v['en_bucle'] - 1
        devuelve nulo
    }
    si k == 'Repetir' {
        v['en_bucle'] = v['en_bucle'] + 1
        v_caminar_bloque(v, n['cuerpo'])
        v['en_bucle'] = v['en_bucle'] - 1
        v_caminar_expr(v, n['condicion'])
        devuelve nulo
    }
    si k == 'Funcion' {
        v_caminar_funcion(v, n)
        devuelve nulo
    }
    si k == 'Estructura' {
        para m en n['metodos'] { v_caminar_funcion(v, m) }
        devuelve nulo
    }
    si k == 'Intentar' {
        v_caminar_bloque(v, n['cuerpo'])
        si n['atrapar'] != nulo {
            v_push(v)
            v_def(v, texto_de(n['error_nombre']))
            si es_mapa(n['atrapar']) y contiene(n['atrapar'], 'cuerpo') {
                para s en n['atrapar']['cuerpo'] { v_caminar_sent(v, s) }
            }
            v_pop(v)
        }
        si n['finalmente'] != nulo { v_caminar_bloque(v, n['finalmente']) }
        devuelve nulo
    }
    si k == 'Lanzar' { v_caminar_expr(v, n['expr']); devuelve nulo }
    si k == 'Importar' {
        si n['alias'] != nulo { v_def(v, texto_de(n['alias'])) }
        sino {
            // definir nombre base del módulo
            variable ruta = texto_de(n['ruta'])
            v_def(v, ruta)
        }
        devuelve nulo
    }
    si k == 'DesdeImportar' {
        para nom en n['nombres'] { v_def(v, texto_de(nom)) }
        devuelve nulo
    }
    si k == 'TipoAlias' o k == 'Enum' { devuelve nulo }
    si k == 'Prueba' { v_caminar_bloque(v, n['cuerpo']); devuelve nulo }
    si k == 'Segun' o k == 'Coincide' {
        v_caminar_expr(v, n['expr'])
        para caso_n en n['casos'] {
            v_push(v)
            v_caminar_patron(v, caso_n['patron'])
            si caso_n['guardia'] != nulo { v_caminar_expr(v, caso_n['guardia']) }
            si es_mapa(caso_n['cuerpo']) y contiene(caso_n['cuerpo'], 'kind') y caso_n['cuerpo']['kind'] == 'Bloque' {
                para s en caso_n['cuerpo']['cuerpo'] { v_caminar_sent(v, s) }
            } sino {
                v_caminar_sent(v, caso_n['cuerpo'])
            }
            v_pop(v)
        }
        si n['defecto'] != nulo {
            si es_mapa(n['defecto']) y contiene(n['defecto'], 'kind') y n['defecto']['kind'] == 'Bloque' { v_caminar_bloque(v, n['defecto']) }
            sino { v_push(v); v_caminar_sent(v, n['defecto']); v_pop(v) }
        }
        devuelve nulo
    }
    si k == 'Mostrar' { v_caminar_expr(v, n['valor']); devuelve nulo }
    // fallback: intentar como expresión
    v_caminar_expr(v, n)
    devuelve nulo
}

funcion v_caminar_patron(v, p) {
    si p == nulo o no es_mapa(p) o no contiene(p, 'kind') { devuelve nulo }
    si p['kind'] == 'Ident' {
        variable nombre = texto_de(p['nombre'])
        si nombre != '_' y nombre != 'verdadero' y nombre != 'falso' y nombre != 'nulo' {
            // nombre en patrón puede ser binding; solo definir si no es tipo/constructor conocido
            si no contiene(v['structs'], nombre) y no contiene(v['enums'], nombre) {
                // podría ser binding (Bien(x)) se maneja en args de Llamada; Ident suelto: binding
            }
        }
    }
    si p['kind'] == 'Llamada' {
        para a en p['args'] {
            si es_mapa(a) y a['kind'] == 'Ident' { v_def(v, texto_de(a['nombre'])) }
            sino { v_caminar_patron(v, a) }
        }
    }
}

funcion v_caminar_funcion(v, fn) {
    v_push(v)
    v['en_funcion'] = v['en_funcion'] + 1
    para p en fn['params'] { v_def(v, texto_de(p['nombre'])) }
    si es_mapa(fn['cuerpo']) y contiene(fn['cuerpo'], 'cuerpo') {
        para s en fn['cuerpo']['cuerpo'] { v_caminar_sent(v, s) }
    }
    v['en_funcion'] = v['en_funcion'] - 1
    v_pop(v)
}

funcion v_caminar_objetivo(v, obj) {
    si obj == nulo o no es_mapa(obj) o no contiene(obj, 'kind') { devuelve nulo }
    variable k = obj['kind']
    si k == 'Ident' {
        variable nombre = texto_de(obj['nombre'])
        si no v_definido(v, nombre) {
            // asignación a nombre no definido: en Glifo puede crear implícito en runtime,
            // pero lo marcamos como advertencia suave
            v_warn(v, "nombre asignado sin declaración previa: '" + nombre + "'")
        }
        devuelve nulo
    }
    si k == 'Obtener' { v_caminar_expr(v, obj['objeto']); devuelve nulo }
    si k == 'Indice' { v_caminar_expr(v, obj['objeto']); v_caminar_expr(v, obj['indice']); devuelve nulo }
}

funcion v_caminar_expr(v, e) {
    si e == nulo o no es_mapa(e) o no contiene(e, 'kind') { devuelve nulo }
    variable k = e['kind']

    si k == 'Ident' {
        variable nombre = texto_de(e['nombre'])
        si no v_definido(v, nombre) {
            v_err(v, "nombre no definido: '" + nombre + "'")
        }
        devuelve nulo
    }
    si k == 'Llamada' {
        v_caminar_expr(v, e['callee'])
        para a en e['args'] { v_caminar_expr(v, a) }
        para narg en e['nombrados'] { v_caminar_expr(v, narg['valor']) }
        // aridad simple para funciones conocidas
        si es_mapa(e['callee']) y e['callee']['kind'] == 'Ident' {
            variable nombre = texto_de(e['callee']['nombre'])
            si contiene(v['funcs'], nombre) {
                variable esperado = v['funcs'][nombre]
                // solo advertencia (soporta defaults/variadicos en runtime)
                si longitud(e['args']) > esperado y esperado >= 0 {
                    v_warn(v, "llamada a '" + nombre + "' con " + texto_de(longitud(e['args'])) + " args (declara " + texto_de(esperado) + ")")
                }
            }
        }
        devuelve nulo
    }
    si k == 'Bin' { v_caminar_expr(v, e['izq']); v_caminar_expr(v, e['der']); devuelve nulo }
    si k == 'Unario' { v_caminar_expr(v, e['expr']); devuelve nulo }
    si k == 'Obtener' { v_caminar_expr(v, e['objeto']); devuelve nulo }
    si k == 'Indice' { v_caminar_expr(v, e['objeto']); v_caminar_expr(v, e['indice']); devuelve nulo }
    si k == 'Slice' {
        v_caminar_expr(v, e['objeto'])
        si e['inicio'] != nulo { v_caminar_expr(v, e['inicio']) }
        si e['fin'] != nulo { v_caminar_expr(v, e['fin']) }
        si e['paso'] != nulo { v_caminar_expr(v, e['paso']) }
        devuelve nulo
    }
    si k == 'Lista' { para it en e['elementos'] { v_caminar_expr(v, it) }; devuelve nulo }
    si k == 'Mapa' { para par en e['pares'] { v_caminar_expr(v, par[0]); v_caminar_expr(v, par[1]) }; devuelve nulo }
    si k == 'Rango' { v_caminar_expr(v, e['inicio']); v_caminar_expr(v, e['fin']); devuelve nulo }
    si k == 'Lambda' {
        v_push(v)
        para p en e['params'] { v_def(v, texto_de(p['nombre'])) }
        si es_mapa(e['cuerpo']) y contiene(e['cuerpo'], 'cuerpo') {
            para s en e['cuerpo']['cuerpo'] { v_caminar_sent(v, s) }
        }
        v_pop(v)
        devuelve nulo
    }
    si k == 'ComprensionLista' {
        v_caminar_expr(v, e['iterable'])
        v_push(v)
        v_def(v, texto_de(e['nombre']))
        si e['condicion'] != nulo { v_caminar_expr(v, e['condicion']) }
        v_caminar_expr(v, e['expr'])
        v_pop(v)
        devuelve nulo
    }
    si k == 'Propagar' { v_caminar_expr(v, e['expr']); devuelve nulo }
    si k == 'Esperar' { v_caminar_expr(v, e['expr']); devuelve nulo }
    si k == 'CadenaInterp' { devuelve nulo } // partes son texto crudo
    si k == 'Literal' o k == 'Agrupar' {
        si k == 'Agrupar' { v_caminar_expr(v, e['expr']) }
        devuelve nulo
    }
    devuelve nulo
}

funcion verificar_codigo(codigo) {
    variable ast = parser.parsear_codigo_fuente(codigo)
    variable v = v_nuevo()
    v_definir_builtins(v)
    v_registrar_top(v, ast)
    // caminar cuerpos de top-level
    si es_mapa(ast) y contiene(ast, 'cuerpo') {
        para s en ast['cuerpo'] { v_caminar_sent(v, s) }
    }
    devuelve v
}

funcion verificar_archivo(ruta) {
    variable codigo = leer_archivo(ruta)
    devuelve verificar_codigo(codigo)
}

funcion reportar(v, ruta) {
    para a en v['advertencias'] { escribir('advertencia: ' + ruta + ': ' + texto_de(a)) }
    para e en v['errores'] { escribir('error: ' + ruta + ': ' + texto_de(e)) }
    si longitud(v['errores']) == 0 y longitud(v['advertencias']) == 0 {
        escribir('OK  ' + ruta)
    }
    devuelve longitud(v['errores'])
}

funcion termina_con_glf(ruta) {
    variable n = longitud(ruta)
    si n < 4 { devuelve falso }
    devuelve texto_de(ruta[n - 4]) + texto_de(ruta[n - 3]) + texto_de(ruta[n - 2]) + texto_de(ruta[n - 1]) == '.glf'
}

funcion unir_ruta(base, nombre) {
    si termina_con(base, '/') { devuelve base + nombre }
    devuelve base + '/' + nombre
}

funcion verificar_directorio(dir) {
    variable entradas = listar_dir(dir)
    mutable errores = 0
    mutable archivos = 0
    para nombre en entradas {
        variable ruta = unir_ruta(dir, nombre)
        si es_carpeta(ruta) {
            errores = errores + verificar_directorio(ruta)
        } osi termina_con_glf(ruta) {
            archivos = archivos + 1
            intentar {
                variable v = verificar_archivo(ruta)
                errores = errores + reportar(v, ruta)
            } atrapar e {
                escribir('ERR ' + ruta)
                escribir('  ' + texto_de(e))
                errores = errores + 1
            }
        }
    }
    si archivos == 0 y errores == 0 { escribir('(sin .glf en ' + dir + ')') }
    devuelve errores
}

funcion principal(args) {
    escribir('Glifo verificador (self-host en Glifo)')
    mutable ruta = 'ejemplos/hola.glf'
    si es_lista(args) y longitud(args) > 0 { ruta = texto_de(args[0]) }
    intentar {
        si ruta == '--todo' o ruta == '--all' {
            mutable total = 0
            total = total + verificar_directorio('ejemplos')
            total = total + verificar_directorio('std')
            total = total + verificar_directorio('src/glifo')
            si total > 0 { escribir('RESULTADO: ' + texto_de(total) + ' error(es)') }
            sino { escribir('RESULTADO: OK') }
            devuelve nulo
        }
        si es_carpeta(ruta) {
            variable errs = verificar_directorio(ruta)
            si errs > 0 { escribir('RESULTADO: ' + texto_de(errs) + ' error(es)') }
            sino { escribir('RESULTADO: OK') }
            devuelve nulo
        }
        variable v = verificar_archivo(ruta)
        variable errs = reportar(v, ruta)
        si errs > 0 { escribir('Resultado: ' + texto_de(errs) + ' error(es)') }
        sino { escribir('Resultado: OK') }
    } atrapar e {
        escribir('ERROR: ' + texto_de(e))
    }
}
