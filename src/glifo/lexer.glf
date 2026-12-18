// Lexer de Glifo escrito en Glifo (bootstrap self-host)
// Convierte código fuente en una lista de tokens.

estructura Token {
    kind: texto
    valor: cualquiera
    linea: entero
    col: entero
}

funcion token(kind, valor, linea, col) {
    devuelve Token(kind=kind, valor=valor, linea=linea, col=col)
}

funcion es_digito(c) {
    devuelve c >= '0' y c <= '9'
}

funcion es_letra(c) {
    si c == nulo o c == '' { devuelve falso }
    // letras ascii + _ + caracteres unicode (acentos/ñ)
    si c >= 'a' y c <= 'z' { devuelve verdadero }
    si c >= 'A' y c <= 'Z' { devuelve verdadero }
    si c == '_' { devuelve verdadero }
    // acentos/ñ comunes en español
    variable extras = 'áéíóúüñÁÉÍÓÚÜÑ'
    devuelve contiene_texto(extras, c)
}

funcion es_alnum(c) {
    devuelve es_letra(c) o es_digito(c)
}

funcion normalizar_clave(texto) {
    mutable t = minusculas(texto)
    t = reemplazar(t, 'á', 'a')
    t = reemplazar(t, 'é', 'e')
    t = reemplazar(t, 'í', 'i')
    t = reemplazar(t, 'ó', 'o')
    t = reemplazar(t, 'ú', 'u')
    t = reemplazar(t, 'ü', 'u')
    t = reemplazar(t, 'ñ', 'n')
    devuelve t
}

funcion palabras_clave() {
    devuelve {
        'funcion': 'FUNCION',
        'func': 'FUNCION',
        'fun': 'FUNCION',
        'devuelve': 'DEVUELVE',
        'retorna': 'DEVUELVE',
        'retornar': 'DEVUELVE',
        'devolver': 'DEVUELVE',
        'variable': 'VARIABLE',
        'var': 'VARIABLE',
        'mutable': 'MUTABLE',
        'constante': 'CONSTANTE',
        'sea': 'VARIABLE',
        'si': 'SI',
        'sino': 'SINO',
        'osi': 'OSI',
        'mientras': 'MIENTRAS',
        'repetir': 'REPETIR',
        'hasta': 'HASTA',
        'para': 'PARA',
        'en': 'EN',
        'romper': 'ROMPER',
        'continuar': 'CONTINUAR',
        'verdadero': 'VERDADERO',
        'falso': 'FALSO',
        'nulo': 'NULO',
        'nada': 'NULO',
        'y': 'Y',
        'o': 'O',
        'no': 'NO',
        'es': 'ES',
        'estructura': 'ESTRUCTURA',
        'enum': 'ENUMERACION',
        'enumeracion': 'ENUMERACION',
        'rasgo': 'RASGO',
        'trait': 'RASGO',
        'implementar': 'IMPLEMENTAR',
        'impl': 'IMPLEMENTAR',
        'importar': 'IMPORTAR',
        'desde': 'DESDE',
        'como': 'COMO',
        'modulo': 'MODULO',
        'publico': 'PUBLICO',
        'privado': 'PRIVADO',
        'intentar': 'INTENTAR',
        'atrapar': 'ATRAPAR',
        'lanzar': 'LANZAR_ERROR',
        'error': 'LANZAR_ERROR',
        'coincide': 'COINCIDE',
        'segun': 'SEGUN',
        'elegir': 'COINCIDE',
        'caso': 'CASO',
        'otro': 'OTRO',
        'asincrono': 'ASINCRONO',
        'async': 'ASINCRONO',
        'esperar': 'ESPERAR',
        'await': 'ESPERAR',
        'prueba': 'PRUEBA',
        'afirmar': 'AFIRMAR',
        'tipo': 'TIPO',
        'externo': 'EXTERNO'
    }
}

funcion lexear(codigo: texto) {
    variable kws = palabras_clave()
    variable tokens = []
    mutable i = 0
    mutable linea = 1
    mutable col = 1
    variable n = longitud(codigo)

    mientras i < n {
        variable c = codigo[i]
        variable linea0 = linea
        variable col0 = col

        // espacios y saltos
        si c == ' ' o c == caracter_de(9) o c == caracter_de(13) {
            i = i + 1
            col = col + 1
            continuar
        }
        si c == caracter_de(10) {
            i = i + 1
            linea = linea + 1
            col = 1
            continuar
        }

        // comentarios
        si c == '/' y i + 1 < n y codigo[i + 1] == '/' {
            mientras i < n y codigo[i] != caracter_de(10) {
                i = i + 1
                col = col + 1
            }
            continuar
        }
        si c == '/' y i + 1 < n y codigo[i + 1] == '*' {
            i = i + 2
            col = col + 2
            mutable cerrado = falso
            mientras i < n y no cerrado {
                si codigo[i] == '*' y i + 1 < n y codigo[i + 1] == '/' {
                    i = i + 2
                    col = col + 2
                    cerrado = verdadero
                } sino {
                    si codigo[i] == caracter_de(10) {
                        linea = linea + 1
                        col = 1
                    } sino {
                        col = col + 1
                    }
                    i = i + 1
                }
            }
            continuar
        }
        si c == '#' {
            mientras i < n y codigo[i] != caracter_de(10) {
                i = i + 1
                col = col + 1
            }
            continuar
        }

        // números
        si es_digito(c) {
            mutable num = ''
            mutable es_decimal = falso
            mientras i < n y es_digito(codigo[i]) {
                num = num + codigo[i]
                i = i + 1
                col = col + 1
            }
            si i + 1 < n y codigo[i] == '.' y es_digito(codigo[i + 1]) {
                es_decimal = verdadero
                num = num + '.'
                i = i + 1
                col = col + 1
                mientras i < n y es_digito(codigo[i]) {
                    num = num + codigo[i]
                    i = i + 1
                    col = col + 1
                }
            }
            si es_decimal {
                tokens.agregar(token('DECIMAL', decimal_de(num), linea0, col0))
            } sino {
                tokens.agregar(token('ENTERO', entero_de(num), linea0, col0))
            }
            continuar
        }

        // cadenas
        variable COMILLA_DOBLE = caracter_de(34)
        variable COMILLA_SIMPLE = caracter_de(39)
        variable BARRA_INV = caracter_de(92)
        si c == COMILLA_DOBLE o c == COMILLA_SIMPLE {
            variable comilla = c
            i = i + 1
            col = col + 1
            mutable valor = ''
            mutable cerrado = falso
            mutable es_interp = falso
            mutable partes = []
            mientras i < n y no cerrado {
                variable ch = codigo[i]
                si ch == comilla {
                    i = i + 1
                    col = col + 1
                    cerrado = verdadero
                } osi ch == BARRA_INV {
                    i = i + 1
                    col = col + 1
                    si i < n {
                        variable esc = codigo[i]
                        mutable real = esc
                        si esc == 'n' { real = caracter_de(10) }
                        osi esc == 't' { real = caracter_de(9) }
                        osi esc == 'r' { real = caracter_de(13) }
                        osi esc == COMILLA_DOBLE { real = COMILLA_DOBLE }
                        osi esc == COMILLA_SIMPLE { real = COMILLA_SIMPLE }
                        osi esc == BARRA_INV { real = BARRA_INV }
                        osi esc == caracter_de(123) { real = caracter_de(123) }
                        osi esc == caracter_de(125) { real = caracter_de(125) }
                        valor = valor + real
                        i = i + 1
                        col = col + 1
                    }
                } osi ch == caracter_de(123) y comilla == COMILLA_DOBLE {
                    es_interp = verdadero
                    si longitud(valor) > 0 {
                        partes.agregar({'tipo': 'texto', 'valor': valor})
                        valor = ''
                    }
                    i = i + 1
                    col = col + 1
                    mutable expr = ''
                    mutable prof = 1
                    mientras i < n y prof > 0 {
                        variable ce = codigo[i]
                        si ce == caracter_de(123) { prof = prof + 1 }
                        osi ce == caracter_de(125) { prof = prof - 1 }
                        si prof > 0 {
                            expr = expr + ce
                        }
                        si ce == caracter_de(10) { linea = linea + 1; col = 1 } sino { col = col + 1 }
                        i = i + 1
                    }
                    partes.agregar({'tipo': 'expr', 'valor': expr})
                } osi ch == caracter_de(10) {
                    lanzar 'Cadena sin cerrar en línea ' + texto_de(linea0)
                } sino {
                    valor = valor + ch
                    i = i + 1
                    col = col + 1
                }
            }
            si no cerrado {
                lanzar 'Cadena sin cerrar en línea ' + texto_de(linea0)
            }
            si es_interp {
                si longitud(valor) > 0 {
                    partes.agregar({'tipo': 'texto', 'valor': valor})
                }
                tokens.agregar(token('CADENA_INTERP', partes, linea0, col0))
            } sino {
                tokens.agregar(token('CADENA', valor, linea0, col0))
            }
            continuar
        }

        // identificadores y palabras clave
        si es_letra(c) {
            mutable ident = ''
            mientras i < n y es_alnum(codigo[i]) {
                ident = ident + codigo[i]
                i = i + 1
                col = col + 1
            }
            variable clave = normalizar_clave(ident)
            si contiene(kws, clave) {
                variable clase_kw = kws[clave]
                si clase_kw == 'VERDADERO' {
                    tokens.agregar(token('VERDADERO', verdadero, linea0, col0))
                } osi clase_kw == 'FALSO' {
                    tokens.agregar(token('FALSO', falso, linea0, col0))
                } osi clase_kw == 'NULO' {
                    tokens.agregar(token('NULO', nulo, linea0, col0))
                } sino {
                    tokens.agregar(token(clase_kw, ident, linea0, col0))
                }
            } sino {
                tokens.agregar(token('IDENT', ident, linea0, col0))
            }
            continuar
        }

        // operadores de 3 chars
        si i + 2 < n {
            variable t3 = c + codigo[i + 1] + codigo[i + 2]
            si t3 == '...' {
                tokens.agregar(token('PUNTOS3', t3, linea0, col0))
                i = i + 3; col = col + 3; continuar
            }
            si t3 == '..=' {
                tokens.agregar(token('RANGO_INC', t3, linea0, col0))
                i = i + 3; col = col + 3; continuar
            }
        }

        // operadores de 2 chars
        si i + 1 < n {
            variable t2 = c + codigo[i + 1]
            variable clase2 = ''
            si t2 == '==' { clase2 = 'IGUAL' }
            osi t2 == '!=' { clase2 = 'DISTINTO' }
            osi t2 == '<=' { clase2 = 'MENOR_IGUAL' }
            osi t2 == '>=' { clase2 = 'MAYOR_IGUAL' }
            osi t2 == '->' { clase2 = 'FLECHA' }
            osi t2 == '=>' { clase2 = 'FLECHA_GRUESA' }
            osi t2 == '&&' { clase2 = 'Y' }
            osi t2 == '||' { clase2 = 'O' }
            osi t2 == '::' { clase2 = 'DOBLE_DOS_PUNTOS' }
            osi t2 == '..' { clase2 = 'RANGO' }
            osi t2 == '??' { clase2 = 'DOBLE_INTERROGACION' }
            osi t2 == '?.' { clase2 = 'PUNTO_INTERROGACION' }
            osi t2 == '+=' { clase2 = 'MAS_IGUAL' }
            osi t2 == '-=' { clase2 = 'MENOS_IGUAL' }
            osi t2 == '*=' { clase2 = 'POR_IGUAL' }
            osi t2 == '/=' { clase2 = 'DIV_IGUAL' }
            osi t2 == '%=' { clase2 = 'MOD_IGUAL' }
            osi t2 == '|>' { clase2 = 'PIPE_ARROW' }
            osi t2 == '**' { clase2 = 'POTENCIA' }
            si clase2 != '' {
                tokens.agregar(token(clase2, t2, linea0, col0))
                i = i + 2; col = col + 2; continuar
            }
        }

        // 1 char
        variable clase1 = ''
        si c == '+' { clase1 = 'MAS' }
        osi c == '-' { clase1 = 'MENOS' }
        osi c == '*' { clase1 = 'POR' }
        osi c == '/' { clase1 = 'DIV' }
        osi c == '%' { clase1 = 'MOD' }
        osi c == '(' { clase1 = 'PAREN_IZQ' }
        osi c == ')' { clase1 = 'PAREN_DER' }
        osi c == caracter_de(123) { clase1 = 'LLAVE_IZQ' }
        osi c == caracter_de(125) { clase1 = 'LLAVE_DER' }
        osi c == '[' { clase1 = 'CORCH_IZQ' }
        osi c == ']' { clase1 = 'CORCH_DER' }
        osi c == ',' { clase1 = 'COMA' }
        osi c == ':' { clase1 = 'DOS_PUNTOS' }
        osi c == ';' { clase1 = 'PUNTO_COMA' }
        osi c == '=' { clase1 = 'ASIGNAR' }
        osi c == '<' { clase1 = 'MENOR' }
        osi c == '>' { clase1 = 'MAYOR' }
        osi c == '!' { clase1 = 'NO' }
        osi c == '.' { clase1 = 'PUNTO' }
        osi c == '?' { clase1 = 'INTERROGACION' }
        osi c == '|' { clase1 = 'PIPE' }
        osi c == '&' { clase1 = 'AMPER' }

        si clase1 != '' {
            tokens.agregar(token(clase1, c, linea0, col0))
            i = i + 1
            col = col + 1
            continuar
        }

        lanzar "Carácter inesperado '{c}' en línea {linea}, col {col}"
    }

    tokens.agregar(token('EOF', nulo, linea, col))
    devuelve tokens
}

funcion tokens_a_texto(tokens) {
    mutable salida = ''
    para t en tokens {
        salida = salida + texto_de(t.linea) + ':' + texto_de(t.col) + ' ' + t.tipo + ' ' + texto_de(t.valor) + "\n"
    }
    devuelve salida
}
