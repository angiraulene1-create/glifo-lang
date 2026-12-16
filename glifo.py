#!/usr/bin/env python3
"""Glifo 0.6.0 - Lenguaje de programación en español.

Implementación: intérprete con lexer + parser + AST + evaluador.
Uso:
  python3 glifo.py ejecutar archivo.glf
  python3 glifo.py compilar archivo.glf
  python3 glifo.py probar archivo.glf
  python3 glifo.py repl
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional
import sys
import os
import json as _json
import math
import time
import traceback
import re

VERSION = "0.6.0"

# =========================
# Errores
# =========================

class ErrorGlifo(Exception):
    def __init__(self, mensaje: str, linea: int = 0, col: int = 0):
        self.mensaje = mensaje
        self.linea = linea
        self.col = col
        super().__init__(self.__str__())

    def __str__(self) -> str:
        if self.linea:
            return f"Error en línea {self.linea}, col {self.col}: {self.mensaje}"
        return f"Error: {self.mensaje}"


class ErrorLexer(ErrorGlifo):
    pass


class ErrorParser(ErrorGlifo):
    pass


class ErrorEjecucion(ErrorGlifo):
    pass


class Retorno(Exception):
    def __init__(self, valor: Any):
        self.valor = valor


class RomperBucle(Exception):
    pass


class ContinuarBucle(Exception):
    pass

# =========================
# Lexer
# =========================

@dataclass
class Token:
    tipo: str
    valor: Any
    linea: int
    col: int


PALABRAS_CLAVE = {
    'funcion': 'FUNCION',
    'función': 'FUNCION',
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
    'cada': 'CADA',
    'en': 'EN',
    'romper': 'ROMPER',
    'continuar': 'CONTINUAR',
    'verdadero': 'VERDADERO',
    'falso': 'FALSO',
    'nulo': 'NULO',
    'Nada': 'NADA',
    'Algo': 'ALGO',
    'Bien': 'BIEN',
    'Error': 'ERROR',
    'y': 'Y',
    'o': 'O',
    'no': 'NO',
    'es': 'ES',
    'estructura': 'ESTRUCTURA',
    'clase': 'ESTRUCTURA',
    'enumeracion': 'ENUMERACION',
    'enum': 'ENUMERACION',
    'enumeracion': 'ENUMERACION',
    'enumeración': 'ENUMERACION',
    'rasgo': 'RASGO',
    'interfaz': 'RASGO',
    'implementa': 'IMPLEMENTA',
    'modulo': 'MODULO',
    'importar': 'IMPORTAR',
    'desde': 'DESDE',
    'como': 'COMO',
    'coincide': 'COINCIDE',
    'elegir': 'COINCIDE',
    'caso': 'CASO',
    'otro': 'OTRO',
    'segun': 'SEGUN',
    'intentar': 'INTENTAR',
    'atrapar': 'ATRAPAR',
    'capturar': 'ATRAPAR',
    'finalmente': 'FINALMENTE',
    'lanzar_error': 'LANZAR_ERROR',
    'lanzar': 'LANZAR',
    'asincrono': 'ASINCRONO',
    'asincrona': 'ASINCRONO',
    'esperar': 'ESPERAR',
    'nuevo': 'NUEVO',
    'externo': 'EXTERNO',
    'sistema': 'SISTEMA',
    'comptime': 'COMPTIME',
    'publico': 'PUBLICO',
    'privado': 'PRIVADO',
    'tipo': 'TIPO',
    'prueba': 'PRUEBA',
    'afirmar': 'AFIRMAR',
    'de': 'DE',  # para "para cada x de ..."
    'pasar': 'PASAR',
    'lógico': 'IDENT',
    'asíncrono': 'ASINCRONO',
    'según': 'SEGUN',
    'también': 'OSI',
    'si_no': 'SINO',
    'sí': 'SI',
    'módulo': 'MODULO',
    'máximo': 'IDENT',
    'mínimo': 'IDENT',
    'número': 'IDENT',
    'carácter': 'IDENT',
}


class Lexer:
    def __init__(self, fuente: str):
        self.fuente = fuente
        self.i = 0
        self.linea = 1
        self.col = 1
        self.n = len(fuente)

    def eof(self) -> bool:
        return self.i >= self.n

    def peek(self, k: int = 0) -> str:
        j = self.i + k
        if j >= self.n:
            return '\0'
        return self.fuente[j]

    def avanzar(self) -> str:
        if self.i >= self.n:
            return '\0'
        c = self.fuente[self.i]
        self.i += 1
        if c == '\n':
            self.linea += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def match(self, s: str) -> bool:
        if self.fuente.startswith(s, self.i):
            for _ in s:
                self.avanzar()
            return True
        return False

    def agregar(self, tokens: list[Token], tipo: str, valor: Any, linea: int, col: int):
        tokens.append(Token(tipo, valor, linea, col))

    def tokenizar(self) -> list[Token]:
        tokens: list[Token] = []
        while not self.eof():
            c = self.peek()
            linea, col = self.linea, self.col

            # espacios
            if c in ' \t\r\n':
                self.avanzar()
                continue

            # comentarios
            if c == '/' and self.peek(1) == '/':
                while not self.eof() and self.peek() != '\n':
                    self.avanzar()
                continue
            if c == '/' and self.peek(1) == '*':
                self.avanzar(); self.avanzar()
                while not self.eof():
                    if self.peek() == '*' and self.peek(1) == '/':
                        self.avanzar(); self.avanzar()
                        break
                    self.avanzar()
                continue
            if c == '#':
                # comentario estilo python (y shebang ya manejado por caller si acaso)
                while not self.eof() and self.peek() != '\n':
                    self.avanzar()
                continue

            # números
            if c.isdigit():
                self.leer_numero(tokens, linea, col)
                continue

            # strings
            if c == '"' or c == "'":
                self.leer_cadena(tokens, linea, col)
                continue

            # identificadores / palabras clave
            if c.isalpha() or c == '_' or ord(c) > 127:
                self.leer_identificador(tokens, linea, col)
                continue

            # operadores y puntuación
            if self.match('...'):
                self.agregar(tokens, 'PUNTOS3', '...', linea, col); continue
            if self.match('..='):
                self.agregar(tokens, 'RANGO_INC', '..=', linea, col); continue
            if self.match('..'):
                self.agregar(tokens, 'RANGO', '..', linea, col); continue
            if self.match('??'):
                self.agregar(tokens, 'DOBLE_INTERROGACION', '??', linea, col); continue
            if self.match('=='):
                self.agregar(tokens, 'IGUAL', '==', linea, col); continue
            if self.match('!='):
                self.agregar(tokens, 'DISTINTO', '!=', linea, col); continue
            if self.match('<='):
                self.agregar(tokens, 'MENOR_IGUAL', '<=', linea, col); continue
            if self.match('>='):
                self.agregar(tokens, 'MAYOR_IGUAL', '>=', linea, col); continue
            if self.match('&&'):
                self.agregar(tokens, 'Y', '&&', linea, col); continue
            if self.match('||'):
                self.agregar(tokens, 'O', '||', linea, col); continue
            if self.match('|>'):
                self.agregar(tokens, 'PIPE_ARROW', '|>', linea, col); continue
            if self.match('->'):
                self.agregar(tokens, 'FLECHA', '->', linea, col); continue
            if self.match('=>'):
                self.agregar(tokens, 'FLECHA_GRUESA', '=>', linea, col); continue
            if self.match('+='):
                self.agregar(tokens, 'MAS_IGUAL', '+=', linea, col); continue
            if self.match('-='):
                self.agregar(tokens, 'MENOS_IGUAL', '-=', linea, col); continue
            if self.match('**'):
                self.agregar(tokens, 'POTENCIA', '**', linea, col); continue
            if self.match('*='):
                self.agregar(tokens, 'POR_IGUAL', '*=', linea, col); continue
            if self.match('/='):
                self.agregar(tokens, 'DIV_IGUAL', '/=', linea, col); continue
            if self.match('%='):
                self.agregar(tokens, 'MOD_IGUAL', '%=', linea, col); continue
            if self.match('::'):
                self.agregar(tokens, 'DOBLE_DOS_PUNTOS', '::', linea, col); continue
            if self.match('<-'):
                self.agregar(tokens, 'FLECHA_IZQ', '<-', linea, col); continue

            simples = {
                '+': 'MAS', '-': 'MENOS', '*': 'POR', '/': 'DIV', '%': 'MOD',
                '(': 'PAREN_IZQ', ')': 'PAREN_DER',
                '{': 'LLAVE_IZQ', '}': 'LLAVE_DER',
                '[': 'CORCH_IZQ', ']': 'CORCH_DER',
                ',': 'COMA', ':': 'DOS_PUNTOS', ';': 'PUNTO_COMA',
                '=': 'ASIGNAR', '<': 'MENOR', '>': 'MAYOR',
                '!': 'NO', '.': 'PUNTO', '?': 'INTERROGACION', '|': 'PIPE',
            }
            if c in simples:
                self.avanzar()
                self.agregar(tokens, simples[c], c, linea, col)
                continue

            raise ErrorLexer(f"Carácter inesperado: {c!r}", linea, col)

        self.agregar(tokens, 'EOF', None, self.linea, self.col)
        return tokens

    def leer_numero(self, tokens: list[Token], linea: int, col: int):
        inicio = self.i
        while not self.eof() and self.peek().isdigit():
            self.avanzar()
        es_decimal = False
        if not self.eof() and self.peek() == '.' and self.peek(1).isdigit():
            es_decimal = True
            self.avanzar()  # .
            while not self.eof() and self.peek().isdigit():
                self.avanzar()
        texto = self.fuente[inicio:self.i]
        if es_decimal:
            self.agregar(tokens, 'DECIMAL', float(texto), linea, col)
        else:
            self.agregar(tokens, 'ENTERO', int(texto), linea, col)

    def leer_cadena(self, tokens: list[Token], linea: int, col: int):
        comilla = self.avanzar()  # " o '
        # triple?
        if self.peek() == comilla and self.peek(1) == comilla:
            self.avanzar(); self.avanzar()
            return self.leer_cadena_triple(tokens, comilla, linea, col)
        partes: list[Any] = []  # str o ('expr', texto_expr)
        buf: list[str] = []
        while not self.eof():
            c = self.peek()
            if c == comilla:
                self.avanzar()
                break
            if c == '\\':
                self.avanzar()
                if self.eof():
                    break
                e = self.avanzar()
                escapes = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', '"': '"', "'": "'", '{': '{', '}': '}'}
                buf.append(escapes.get(e, e))
                continue
            if c == '{' and comilla == '"':
                # interpolación
                if buf:
                    partes.append(''.join(buf)); buf = []
                self.avanzar()  # {
                expr = self._leer_expr_interpolacion()
                partes.append(('expr', expr))
                continue
            if c == '\n':
                raise ErrorLexer("Cadena sin cerrar", linea, col)
            buf.append(self.avanzar())
        else:
            raise ErrorLexer("Cadena sin cerrar", linea, col)
        if buf:
            partes.append(''.join(buf))
        # simplificar
        if len(partes) == 0:
            self.agregar(tokens, 'CADENA', '', linea, col)
        elif len(partes) == 1 and isinstance(partes[0], str):
            self.agregar(tokens, 'CADENA', partes[0], linea, col)
        else:
            # normalizar a lista mixta
            norm = []
            for p in partes:
                if isinstance(p, str):
                    norm.append(('texto', p))
                else:
                    norm.append(p)
            self.agregar(tokens, 'CADENA_INTERP', norm, linea, col)

    def _leer_expr_interpolacion(self) -> str:
        # lee hasta } balanceando
        depth = 1
        chars: list[str] = []
        while not self.eof() and depth > 0:
            c = self.peek()
            if c == '"' or c == "'":
                # consumir string interna
                q = self.avanzar()
                chars.append(q)
                while not self.eof() and self.peek() != q:
                    if self.peek() == '\\':
                        chars.append(self.avanzar())
                        if not self.eof():
                            chars.append(self.avanzar())
                    else:
                        chars.append(self.avanzar())
                if not self.eof():
                    chars.append(self.avanzar())
                continue
            if c == '{':
                depth += 1
                chars.append(self.avanzar())
                continue
            if c == '}':
                depth -= 1
                if depth == 0:
                    self.avanzar()
                    break
                chars.append(self.avanzar())
                continue
            chars.append(self.avanzar())
        return ''.join(chars).strip()

    def leer_cadena_triple(self, tokens: list[Token], comilla: str, linea: int, col: int):
        buf: list[str] = []
        fin = comilla * 3
        while not self.eof():
            if self.fuente.startswith(fin, self.i):
                self.avanzar(); self.avanzar(); self.avanzar()
                break
            buf.append(self.avanzar())
        else:
            raise ErrorLexer("Cadena triple sin cerrar", linea, col)
        self.agregar(tokens, 'CADENA', ''.join(buf), linea, col)

    def leer_identificador(self, tokens: list[Token], linea: int, col: int):
        inicio = self.i
        while not self.eof():
            c = self.peek()
            if c.isalnum() or c == '_' or ord(c) > 127:
                self.avanzar()
            else:
                break
        texto = self.fuente[inicio:self.i]
        clave = texto.lower()
        clave_norm = (clave
            .replace('á','a').replace('é','e').replace('í','i')
            .replace('ó','o').replace('ú','u').replace('ü','u').replace('ñ','n'))
        tipo = PALABRAS_CLAVE.get(clave) or PALABRAS_CLAVE.get(clave_norm) or 'IDENT'
        valor: Any = texto
        if tipo == 'VERDADERO':
            valor = True
        elif tipo == 'FALSO':
            valor = False
        elif tipo in ('NULO', 'NADA'):
            valor = None
        self.agregar(tokens, tipo, valor, linea, col)

# =========================
# AST
# =========================

class Nodo: ...
class Expr(Nodo): ...
class Sent(Nodo): ...

@dataclass
class Programa(Nodo):
    sentencias: list[Sent]

# --- Expresiones ---
@dataclass
class Literal(Expr):
    valor: Any

@dataclass
class CadenaInterp(Expr):
    partes: list  # ('texto', str) | ('expr', str)

@dataclass
class Identificador(Expr):
    nombre: str
    linea: int = 0
    col: int = 0

@dataclass
class Binaria(Expr):
    izq: Expr
    op: str
    der: Expr
    linea: int = 0
    col: int = 0

@dataclass
class Unaria(Expr):
    op: str
    der: Expr
    linea: int = 0
    col: int = 0

@dataclass
class Asignacion(Expr):
    nombre: str
    valor: Expr
    linea: int = 0
    col: int = 0

@dataclass
class AsignacionIndice(Expr):
    objeto: Expr
    indice: Expr
    valor: Expr
    linea: int = 0
    col: int = 0

@dataclass
class AsignacionAtributo(Expr):
    objeto: Expr
    nombre: str
    valor: Expr
    linea: int = 0
    col: int = 0

@dataclass
class Llamada(Expr):
    callee: Expr
    args: list[Expr]
    kwargs: list[tuple[str, Expr]] = field(default_factory=list)
    linea: int = 0
    col: int = 0

@dataclass
class Obtener(Expr):
    objeto: Expr
    nombre: str
    linea: int = 0
    col: int = 0

@dataclass
class Indice(Expr):
    objeto: Expr
    indice: Expr
    linea: int = 0
    col: int = 0

@dataclass
class Corte(Expr):
    objeto: Expr
    inicio: Optional[Expr]
    fin: Optional[Expr]
    paso: Optional[Expr] = None
    linea: int = 0
    col: int = 0

@dataclass
class ListaExpr(Expr):
    elementos: list[Expr]

@dataclass
class ComprensionLista(Expr):
    expr: Expr
    nombres: list[str]
    iterable: Expr
    condicion: Optional[Expr] = None

@dataclass
class MapaExpr(Expr):
    pares: list[tuple[Expr, Expr]]

@dataclass
class RangoExpr(Expr):
    inicio: Expr
    fin: Expr
    inclusivo: bool = False

@dataclass
class LambdaExpr(Expr):
    params: list[str]
    cuerpo: Expr | list[Sent]

@dataclass
class Ternaria(Expr):
    condicion: Expr
    si_verdad: Expr
    si_falso: Expr

@dataclass
class EsperarExpr(Expr):
    expr: Expr

@dataclass
class PropagarExpr(Expr):
    expr: Expr
    linea: int = 0
    col: int = 0

# --- Sentencias ---
@dataclass
class SentExpr(Sent):
    expr: Expr

@dataclass
class SentVar(Sent):
    nombre: str
    tipo_anot: Optional[str]
    valor: Optional[Expr]
    mutable: bool = False
    constante: bool = False
    linea: int = 0
    col: int = 0

@dataclass
class SentTipoAlias(Sent):
    nombre: str
    tipo: str
    linea: int = 0
    col: int = 0

@dataclass
class Bloque(Sent):
    sentencias: list[Sent]

@dataclass
class SentSi(Sent):
    condicion: Expr
    entonces: Bloque
    sino: Optional[Sent] = None  # Bloque o SentSi

@dataclass
class SentMientras(Sent):
    condicion: Expr
    cuerpo: Bloque

@dataclass
class SentPara(Sent):
    nombres: list[str]
    iterable: Expr
    cuerpo: Bloque
    linea: int = 0
    col: int = 0

@dataclass
class SentFuncion(Sent):
    nombre: str
    params: list[tuple[str, Optional[str], Optional[Expr]]]  # (nombre, tipo, default)
    retorno: Optional[str]
    cuerpo: Bloque
    asincrona: bool = False

@dataclass
class SentDevuelve(Sent):
    valor: Optional[Expr]

@dataclass
class SentRomper(Sent):
    pass

@dataclass
class SentContinuar(Sent):
    pass

@dataclass
class SentPasar(Sent):
    pass

@dataclass
class SentEstructura(Sent):
    nombre: str
    campos: list[tuple[str, Optional[str], Optional[Expr]]]  # (nombre, tipo, default)
    metodos: list[SentFuncion] = field(default_factory=list)

@dataclass
class SentEnum(Sent):
    nombre: str
    variantes: list[str]

@dataclass
class SentImportar(Sent):
    ruta: str
    alias: Optional[str] = None

@dataclass
class SentDesdeImportar(Sent):
    ruta: str
    nombres: list[str]

@dataclass
class SentIntentar(Sent):
    cuerpo: Bloque
    nombre_error: str
    atrapado: Bloque
    finalmente: Optional[Bloque] = None

@dataclass
class SentLanzarError(Sent):
    expr: Expr

@dataclass
class SentCoincide(Sent):
    expr: Expr
    casos: list[tuple[Any, Optional[str], list[Sent]]]  # (patron, binding, cuerpo)
    otro: Optional[list[Sent]] = None

@dataclass
class SentSegun(Sent):
    expr: Expr
    casos: list[tuple[str, Optional[str], list[Sent]]]  # (tipo_patron 'Bien'/'Error'/'_', binding, cuerpo)

@dataclass
class SentAsignar(Sent):
    objetivo: Expr
    valor: Expr
    op: str = '='
    linea: int = 0
    col: int = 0

# =========================
# Parser
# =========================

class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def actual(self) -> Token:
        return self.tokens[self.pos]

    def mirar(self, k: int = 0) -> Token:
        j = self.pos + k
        if j >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[j]

    def fin(self) -> bool:
        return self.actual().tipo == 'EOF'

    def verificar(self, *tipos: str) -> bool:
        return self.actual().tipo in tipos

    def avanzar(self) -> Token:
        t = self.actual()
        if t.tipo != 'EOF':
            self.pos += 1
        return t

    def consumir(self, tipo: str, msg: str = '') -> Token:
        if self.actual().tipo == tipo:
            return self.avanzar()
        t = self.actual()
        raise ErrorParser(msg or f"Se esperaba {tipo} y se encontró {t.tipo} ({t.valor!r})", t.linea, t.col)

    def coincidir(self, *tipos: str) -> Optional[Token]:
        if self.actual().tipo in tipos:
            return self.avanzar()
        return None

    # --- programa ---
    def parsear(self) -> Programa:
        sentencias: list[Sent] = []
        while not self.fin():
            # tolerar ; sueltos
            if self.verificar('PUNTO_COMA'):
                self.avanzar()
                continue
            s = self.declaracion()
            if s is not None:
                sentencias.append(s)
        return Programa(sentencias)

    def declaracion(self) -> Optional[Sent]:
        if self.verificar('FUNCION'):
            self.avanzar()
            return self.decl_funcion(False)
        if self.verificar('ASINCRONO'):
            self.avanzar()
            self.consumir('FUNCION', "Se esperaba 'funcion' después de 'asincrono'")
            return self.decl_funcion(True)
        if self.verificar('ESTRUCTURA'):
            return self.decl_estructura()
        if self.verificar('ENUMERACION'):
            return self.decl_enum()
        if self.verificar('IMPORTAR'):
            return self.decl_importar()
        if self.verificar('DESDE'):
            # puede ser 'desde ... importar ...' o parte de for; aquí top-level
            return self.decl_desde_importar()
        if self.verificar('MODULO'):
            self.avanzar()
            # consumir nombre::nombre
            nombre = self.consumir('IDENT', 'Se esperaba nombre de módulo').valor
            while self.coincidir('DOBLE_DOS_PUNTOS', 'PUNTO'):
                nombre += '.' + self.consumir('IDENT', 'Se esperaba nombre de módulo').valor
            self.coincidir('PUNTO_COMA')
            return SentImportar(nombre, alias='__modulo__')
        if self.verificar('TIPO'):
            # alias de tipo: tipo X = ...
            tok = self.avanzar()
            nombre = self.consumir('IDENT', 'Se esperaba nombre de tipo').valor
            self.consumir('ASIGNAR', "Se esperaba '=' en alias de tipo")
            tipo = self._leer_tipo()
            self.coincidir('PUNTO_COMA')
            return SentTipoAlias(nombre, tipo, tok.linea, tok.col)
        return self.sentencia()

    def _saltar_tipo(self):
        # consume tokens de tipo hasta ; o newline lógico o { o EOF
        depth = 0
        while not self.fin():
            t = self.actual()
            if t.tipo in ('MENOR', 'PAREN_IZQ', 'CORCH_IZQ'):
                depth += 1
                self.avanzar()
            elif t.tipo in ('MAYOR', 'PAREN_DER', 'CORCH_DER'):
                if depth == 0 and t.tipo == 'MAYOR':
                    break
                depth = max(0, depth - 1)
                self.avanzar()
            elif depth == 0 and t.tipo in ('PUNTO_COMA', 'LLAVE_IZQ', 'LLAVE_DER', 'ASIGNAR'):
                break
            elif depth == 0 and t.tipo in ('FUNCION', 'ESTRUCTURA', 'ENUMERACION', 'VARIABLE', 'MUTABLE', 'CONSTANTE', 'SI', 'PARA', 'MIENTRAS'):
                break
            else:
                self.avanzar()

    def decl_funcion(self, asincrona: bool) -> SentFuncion:
        nombre = self.consumir('IDENT', 'Se esperaba nombre de función').valor
        self.consumir('PAREN_IZQ', "Se esperaba '('")
        params = self._parametros()
        self.consumir('PAREN_DER', "Se esperaba ')'")
        retorno = None
        if self.coincidir('FLECHA', 'DOS_PUNTOS'):
            retorno = self._leer_tipo()
        cuerpo = self.bloque()
        return SentFuncion(nombre, params, retorno, cuerpo, asincrona)

    def _parametros(self) -> list[tuple[str, Optional[str], Optional[Expr]]]:
        params = []
        if self.verificar('PAREN_DER'):
            return params
        while True:
            t = self.actual()
            if t.tipo == 'IDENT':
                nombre = self.avanzar().valor
            elif t.tipo in PALABRAS_CLAVE.values():
                tok = self.avanzar()
                nombre = tok.valor if isinstance(tok.valor, str) else tok.tipo.lower()
                # normalizar booleans/nulos no deberían ser nombres
                if t.tipo in ('VERDADERO','FALSO','NULO','NADA'):
                    raise ErrorParser("Nombre de parámetro no válido", tok.linea, tok.col)
            else:
                raise ErrorParser('Se esperaba nombre de parámetro', t.linea, t.col)
            tipo = None
            defecto = None
            if self.coincidir('DOS_PUNTOS'):
                tipo = self._leer_tipo()
            if self.coincidir('ASIGNAR'):
                defecto = self.expresion()
            params.append((nombre, tipo, defecto))
            if not self.coincidir('COMA'):
                break
        return params

    def _leer_tipo(self) -> str:
        # lee un tipo: entero, lista<entero>, mapa<texto, entero>, A | B, A?
        def leer_uno():
            partes = []
            t = self.actual()
            if t.tipo != 'IDENT':
                return 'cualquiera'
            partes.append(str(t.valor))
            self.avanzar()
            # calificado: mod.Tipo
            while self.verificar('PUNTO'):
                partes.append('.')
                self.avanzar()
                if self.verificar('IDENT'):
                    partes.append(str(self.actual().valor))
                    self.avanzar()
                else:
                    break
            # genéricos
            if self.verificar('MENOR'):
                partes.append('<')
                self.avanzar()
                primero = True
                while not self.verificar('MAYOR') and not self.fin():
                    if not primero:
                        if self.coincidir('COMA'):
                            partes.append(', ')
                    primero = False
                    partes.append(leer_uno())
                    if self.verificar('MAYOR'):
                        break
                    # evitar bucle infinito
                    if not self.verificar('COMA'):
                        break
                if self.verificar('MAYOR'):
                    partes.append('>')
                    self.avanzar()
            if self.verificar('INTERROGACION'):
                partes.append('?')
                self.avanzar()
            if self.verificar('CORCH_IZQ'):
                self.avanzar()
                if self.verificar('CORCH_DER'):
                    self.avanzar()
                partes.append('[]')
            return ''.join(partes)

        resultado = leer_uno()
        # uniones A | B
        while self.verificar('PIPE'):
            self.avanzar()
            resultado += ' | ' + leer_uno()
        return resultado or 'cualquiera'

    def bloque(self) -> Bloque:
        self.consumir('LLAVE_IZQ', "Se esperaba '{'")
        sentencias: list[Sent] = []
        while not self.verificar('LLAVE_DER') and not self.fin():
            if self.verificar('PUNTO_COMA'):
                self.avanzar(); continue
            s = self.declaracion()
            if s is not None:
                sentencias.append(s)
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return Bloque(sentencias)

    def decl_estructura(self) -> SentEstructura:
        self.consumir('ESTRUCTURA')
        nombre = self.consumir('IDENT', 'Se esperaba nombre de estructura').valor
        self.consumir('LLAVE_IZQ', "Se esperaba '{'")
        campos: list[tuple[str, Optional[str], Optional[Expr]]] = []
        metodos: list[SentFuncion] = []
        while not self.verificar('LLAVE_DER') and not self.fin():
            if self.verificar('PUNTO_COMA'):
                self.avanzar(); continue
            if self.verificar('FUNCION'):
                self.avanzar()
                metodos.append(self.decl_funcion(False))
                continue
            if self.verificar('ASINCRONO'):
                self.avanzar(); self.consumir('FUNCION')
                metodos.append(self.decl_funcion(True))
                continue
            # campo: nombre: tipo = defecto
            if self.verificar('IDENT') or self.actual().tipo in PALABRAS_CLAVE.values():
                t = self.avanzar()
                cname = t.valor if isinstance(t.valor, str) else str(t.valor)
                # si el token fue una palabra clave usada como nombre de campo
                if t.tipo != 'IDENT':
                    # recuperar nombre textual original
                    cname = str(t.valor) if isinstance(t.valor, str) else t.tipo.lower()
                ctipo = None
                cdef = None
                if self.coincidir('DOS_PUNTOS'):
                    ctipo = self._leer_tipo()
                if self.coincidir('ASIGNAR'):
                    cdef = self.expresion()
                self.coincidir('COMA', )
                self.coincidir('PUNTO_COMA')
                campos.append((cname, ctipo, cdef))
            else:
                raise ErrorParser(f"Token inesperado en estructura: {self.actual().valor!r}", self.actual().linea, self.actual().col)
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return SentEstructura(nombre, campos, metodos)

    def decl_enum(self) -> SentEnum:
        self.consumir('ENUMERACION')
        nombre = self.consumir('IDENT', 'Se esperaba nombre de enumeración').valor
        self.consumir('LLAVE_IZQ', "Se esperaba '{'")
        variantes = []
        while not self.verificar('LLAVE_DER') and not self.fin():
            if self.verificar('PUNTO_COMA') or self.verificar('COMA'):
                self.avanzar(); continue
            v = self.consumir('IDENT', 'Se esperaba nombre de variante').valor
            # saltar (datos) si hay
            if self.coincidir('PAREN_IZQ'):
                depth = 1
                while not self.fin() and depth > 0:
                    if self.verificar('PAREN_IZQ'): depth += 1
                    elif self.verificar('PAREN_DER'): depth -= 1
                    self.avanzar()
            variantes.append(v)
            self.coincidir('COMA')
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return SentEnum(nombre, variantes)

    def decl_importar(self) -> SentImportar:
        self.consumir('IMPORTAR')
        # soportar: importar "ruta/archivo.glf" como alias
        if self.verificar('CADENA'):
            ruta = str(self.avanzar().valor)
        else:
            ruta = self._leer_ruta_modulo()
        alias = None
        if self.coincidir('COMO'):
            alias = self.consumir('IDENT', 'Se esperaba alias').valor
        self.coincidir('PUNTO_COMA')
        return SentImportar(ruta, alias)

    def decl_desde_importar(self) -> SentDesdeImportar:
        self.consumir('DESDE')
        if self.verificar('CADENA'):
            ruta = str(self.avanzar().valor)
        else:
            ruta = self._leer_ruta_modulo()
        self.consumir('IMPORTAR', "Se esperaba 'importar'")
        nombres = []
        while True:
            n = self.consumir('IDENT', 'Se esperaba nombre').valor
            nombres.append(n)
            if not self.coincidir('COMA'):
                break
        self.coincidir('PUNTO_COMA')
        return SentDesdeImportar(ruta, nombres)

    def _leer_ruta_modulo(self) -> str:
        partes = [self.consumir('IDENT', 'Se esperaba nombre de módulo').valor]
        while self.verificar('DOBLE_DOS_PUNTOS') or self.verificar('PUNTO'):
            self.avanzar()
            partes.append(self.consumir('IDENT', 'Se esperaba nombre de módulo').valor)
        return '.'.join(partes)

    # --- sentencias ---
    def sentencia(self) -> Sent:
        if self.verificar('VARIABLE', 'MUTABLE', 'CONSTANTE', 'SEA'):
            return self.decl_var()
        if self.verificar('SI'):
            return self.sent_si()
        if self.verificar('MIENTRAS'):
            return self.sent_mientras()
        if self.verificar('REPETIR'):
            return self.sent_repetir()
        if self.verificar('PARA'):
            return self.sent_para()
        if self.verificar('DEVUELVE'):
            return self.sent_devuelve()
        if self.verificar('ROMPER'):
            t = self.avanzar(); self.coincidir('PUNTO_COMA'); return SentRomper()
        if self.verificar('CONTINUAR'):
            t = self.avanzar(); self.coincidir('PUNTO_COMA'); return SentContinuar()
        if self.verificar('PASAR'):
            t = self.avanzar(); self.coincidir('PUNTO_COMA'); return SentPasar()
        if self.verificar('INTENTAR'):
            return self.sent_intentar()
        if self.verificar('LANZAR_ERROR'):
            self.avanzar()
            expr = self.expresion(); self.coincidir('PUNTO_COMA')
            return SentLanzarError(expr)
        if self.verificar('COINCIDE'):
            return self.sent_coincide()
        if self.verificar('SEGUN'):
            return self.sent_segun()
        if self.verificar('LLAVE_IZQ'):
            return self.bloque()
        if self.verificar('AFIRMAR'):
            # afirmar(cond, msg?)
            t = self.avanzar()
            self.consumir('PAREN_IZQ')
            args = [self.expresion()]
            if self.coincidir('COMA'):
                args.append(self.expresion())
            self.consumir('PAREN_DER')
            self.coincidir('PUNTO_COMA')
            return SentExpr(Llamada(Identificador('afirmar', t.linea, t.col), args, [], t.linea, t.col))

        if self.verificar('PRUEBA'):
            return self.sent_prueba()

        # asignación o expresión
        return self.sent_expr_o_asignacion()

    def decl_var(self) -> SentVar:
        tok = self.avanzar()  # variable/mutable/constante/sea
        mutable = tok.tipo == 'MUTABLE'
        constante = tok.tipo == 'CONSTANTE'
        tok_n = self.actual()
        if tok_n.tipo == 'IDENT':
            nombre = self.avanzar().valor
        elif tok_n.tipo in ('Y','O','ES','TIPO'):
            nombre = self.avanzar().valor
        else:
            raise ErrorParser('Se esperaba nombre de variable', tok_n.linea, tok_n.col)
        tipo = None
        if self.coincidir('DOS_PUNTOS'):
            tipo = self._leer_tipo()
        valor = None
        if self.coincidir('ASIGNAR'):
            valor = self.expresion()
        self.coincidir('PUNTO_COMA')
        return SentVar(nombre, tipo, valor, mutable, constante, tok.linea, tok.col)

    def sent_si(self) -> SentSi:
        self.consumir('SI')
        condicion = self.expresion()
        entonces = self.bloque()
        sino = None
        if self.verificar('OSI'):
            # osi como 'sino si'
            self.avanzar()
            # construir un if anidado
            condicion2 = self.expresion()
            entonces2 = self.bloque()
            # encadenar osi adicionales / sino
            resto = None
            if self.verificar('OSI'):
                # retroceder no; manejar recursivo hack: construimos manualmente
                # más fácil: parsear como si fuera 'si' ya consumido
                # truco: envolver en sentencia compuesta
                pass
            # manejar cadena de osi/sino
            if self.verificar('OSI'):
                resto = self._sent_osi_chain()
            elif self.coincidir('SINO'):
                if self.verificar('SI'):
                    resto = self.sent_si()
                else:
                    resto = self.bloque()
            sino = SentSi(condicion2, entonces2, resto)
        elif self.coincidir('SINO'):
            if self.verificar('SI'):
                sino = self.sent_si()
            else:
                sino = self.bloque()
        return SentSi(condicion, entonces, sino)

    def _sent_osi_chain(self) -> SentSi:
        self.consumir('OSI')
        condicion = self.expresion()
        entonces = self.bloque()
        sino = None
        if self.verificar('OSI'):
            sino = self._sent_osi_chain()
        elif self.coincidir('SINO'):
            if self.verificar('SI'):
                sino = self.sent_si()
            else:
                sino = self.bloque()
        return SentSi(condicion, entonces, sino)

    def sent_mientras(self) -> SentMientras:
        self.consumir('MIENTRAS')
        condicion = self.expresion()
        cuerpo = self.bloque()
        return SentMientras(condicion, cuerpo)


    def sent_repetir(self) -> Sent:
        tok = self.consumir('REPETIR')
        # repetir { ... }
        if self.verificar('LLAVE_IZQ'):
            cuerpo = self.bloque()
            # repetir { ... } hasta condicion
            if self.verificar('HASTA'):
                self.avanzar()
                condicion = self.expresion()
                self.coincidir('PUNTO_COMA')
                return Bloque([cuerpo, SentMientras(Unaria('no', condicion), cuerpo)])
            # repetir { ... } mientras condicion
            if self.verificar('MIENTRAS'):
                self.avanzar()
                condicion = self.expresion()
                self.coincidir('PUNTO_COMA')
                return Bloque([cuerpo, SentMientras(condicion, cuerpo)])
            return Bloque([cuerpo, SentMientras(Literal(True), cuerpo)])
        # repetir N veces { ... }
        veces = self.expresion()
        # consumir 'veces' si aparece
        if self.verificar('IDENT') and self.actual().valor == 'veces':
            self.avanzar()
        cuerpo = self.bloque()
        # desugar a para __i en rango(0, N)
        nombre = '__repetir_i__'
        return SentPara([nombre], Llamada(Identificador('rango', tok.linea, tok.col), [veces], [], tok.linea, tok.col), cuerpo, tok.linea, tok.col)

    def sent_para(self) -> SentPara:
        tok = self.consumir('PARA')
        # para cada x en ...  / para x en ...
        if self.verificar('CADA'):
            self.avanzar()
        nombres = []
        nombres.append(self.consumir('IDENT', "Se esperaba variable de iteración").valor)
        while self.coincidir('COMA'):
            nombres.append(self.consumir('IDENT', "Se esperaba variable de iteración").valor)
        # soportar "de/en"
        if not self.coincidir('EN'):
            self.consumir('DE', "Se esperaba 'en' en bucle para")
        iterable = self.expresion()
        cuerpo = self.bloque()
        return SentPara(nombres, iterable, cuerpo, tok.linea, tok.col)

    def sent_devuelve(self) -> SentDevuelve:
        t = self.avanzar()
        if self.verificar('PUNTO_COMA', 'LLAVE_DER'):
            self.coincidir('PUNTO_COMA')
            return SentDevuelve(None)
        # si la siguiente línea empieza con algo que no puede ser inicio de expr, devuelve vacío
        expr = self.expresion()
        self.coincidir('PUNTO_COMA')
        return SentDevuelve(expr)

    def sent_prueba(self) -> SentFuncion:
        tok = self.avanzar()  # prueba
        nombre = 'prueba'
        if self.verificar('CADENA'):
            nombre = 'prueba_' + re.sub(r'[^a-zA-Z0-9_áéíóúñÁÉÍÓÚÑ]+', '_', str(self.avanzar().valor)).strip('_').lower()
        elif self.verificar('IDENT'):
            nombre = 'prueba_' + str(self.avanzar().valor)
        cuerpo = self.bloque()
        return SentFuncion(nombre, [], None, cuerpo, False)

    def sent_intentar(self) -> SentIntentar:
        self.consumir('INTENTAR')
        cuerpo = self.bloque()
        nombre_error = 'error'
        atrapado = Bloque([])
        finalmente = None
        if self.verificar('ATRAPAR'):
            self.avanzar()
            if self.verificar('IDENT'):
                nombre_error = self.avanzar().valor
            atrapado = self.bloque()
        if self.verificar('FINALMENTE') or (self.verificar('IDENT') and self.actual().valor == 'finalmente'):
            self.avanzar()
            finalmente = self.bloque()
        return SentIntentar(cuerpo, nombre_error, atrapado, finalmente)

    def sent_coincide(self) -> SentCoincide:
        self.consumir('COINCIDE')
        expr = self.expresion()
        self.consumir('LLAVE_IZQ', "Se esperaba '{' en coincide")
        casos = []
        otro = None
        while not self.verificar('LLAVE_DER') and not self.fin():
            if self.verificar('PUNTO_COMA'):
                self.avanzar(); continue
            if self.verificar('OTRO'):
                self.avanzar()
                if self.coincidir('FLECHA_GRUESA'):
                    cuerpo = self._cuerpo_caso()
                else:
                    cuerpo = self._cuerpo_caso()
                otro = cuerpo
                continue
            if self.verificar('CASO'):
                self.avanzar()
                patron, binding = self._leer_patron()
                self.consumir('FLECHA_GRUESA', "Se esperaba '=>' en caso")
                cuerpo = self._cuerpo_caso()
                casos.append((patron, binding, cuerpo))
                continue
            # token inesperado
            raise ErrorParser(f"Se esperaba 'caso' u 'otro' en coincide, se encontró {self.actual().valor!r}", self.actual().linea, self.actual().col)
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return SentCoincide(expr, casos, otro)

    def _leer_patron(self):
        # patrones simples: literal, identificador, Nombre(binding), _
        t = self.actual()
        if t.tipo in ('ENTERO', 'DECIMAL', 'CADENA', 'VERDADERO', 'FALSO', 'NULO', 'NADA'):
            self.avanzar()
            return ('literal', t.valor), None
        if t.tipo == 'IDENT':
            nombre = self.avanzar().valor
            if nombre == '_':
                return ('comodin', None), None
            # Nombre(binding) o Nombre
            if self.coincidir('PAREN_IZQ'):
                if self.verificar('IDENT'):
                    binding = self.avanzar().valor
                else:
                    binding = None
                self.consumir('PAREN_DER', "Se esperaba ')'")
                return ('variante', nombre), binding
            # mayúscula = enum/variante literal, minúscula = binding
            if nombre[0].isupper():
                return ('nombre', nombre), None
            return ('binding', nombre), nombre
        raise ErrorParser(f"Patrón no válido: {t.valor!r}", t.linea, t.col)

    def _cuerpo_caso(self) -> list[Sent]:
        if self.verificar('LLAVE_IZQ'):
            return self.bloque().sentencias
        # una sola sentencia/expresión hasta siguiente caso/otro/}
        if self.verificar('CASO', 'OTRO', 'LLAVE_DER'):
            return [SentPasar()]
        s = self.sentencia()
        return [s]

    def sent_segun(self) -> SentSegun:
        self.consumir('SEGUN')
        expr = self.expresion()
        self.consumir('LLAVE_IZQ', "Se esperaba '{' en segun")
        casos = []
        while not self.verificar('LLAVE_DER') and not self.fin():
            if self.verificar('PUNTO_COMA'):
                self.avanzar(); continue
            self.consumir('CASO', "Se esperaba 'caso' en segun")
            # caso Bien(x) => ... / caso Error(e) => ... / caso _ => ...
            t = self.actual()
            if t.tipo in ('IDENT', 'BIEN', 'ERROR', 'ALGO', 'NADA', 'OTRO'):
                tipo_pat = str(self.avanzar().valor) if t.valor is not None else t.tipo.lower()
                # normalizar tokens especiales
                if t.tipo == 'BIEN': tipo_pat = 'Bien'
                if t.tipo == 'ERROR': tipo_pat = 'Error'
                if t.tipo == 'ALGO': tipo_pat = 'Algo'
                if t.tipo == 'NADA': tipo_pat = 'Nada'
            else:
                raise ErrorParser("Se esperaba patrón", t.linea, t.col)
            binding = None
            if self.coincidir('PAREN_IZQ'):
                if self.verificar('IDENT'):
                    binding = self.avanzar().valor
                self.consumir('PAREN_DER')
            self.consumir('FLECHA_GRUESA', "Se esperaba '=>'")
            cuerpo = self._cuerpo_caso()
            casos.append((tipo_pat, binding, cuerpo))
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return SentSegun(expr, casos)

    def sent_expr_o_asignacion(self) -> Sent:
        expr = self.expresion()
        # asignación compuesta
        if self.verificar('ASIGNAR', 'MAS_IGUAL', 'MENOS_IGUAL', 'POR_IGUAL', 'DIV_IGUAL', 'MOD_IGUAL'):
            tok_op = self.avanzar()
            op = tok_op.valor
            valor = self.expresion()
            self.coincidir('PUNTO_COMA')
            linea = getattr(expr, 'linea', tok_op.linea)
            col = getattr(expr, 'col', tok_op.col)
            if isinstance(expr, Identificador):
                if op == '=':
                    return SentAsignar(expr, valor, '=', linea, col)
                op_map = {'+=': '+', '-=': '-', '*=': '*', '/=': '/', '%=': '%'}
                return SentAsignar(expr, Binaria(expr, op_map[op], valor), '=', linea, col)
            if isinstance(expr, Obtener):
                if op == '=':
                    return SentAsignar(expr, valor, '=', linea, col)
                op_map = {'+=': '+', '-=': '-', '*=': '*', '/=': '/', '%=': '%'}
                return SentAsignar(expr, Binaria(expr, op_map[op], valor), '=', linea, col)
            if isinstance(expr, Indice):
                if op == '=':
                    return SentAsignar(expr, valor, '=', linea, col)
                op_map = {'+=': '+', '-=': '-', '*=': '*', '/=': '/', '%=': '%'}
                return SentAsignar(expr, Binaria(expr, op_map[op], valor), '=', linea, col)
            raise ErrorParser("Objetivo de asignación no válido", tok_op.linea, tok_op.col)
        self.coincidir('PUNTO_COMA')
        return SentExpr(expr)

    # --- expresiones (precedencia) ---
    def expresion(self) -> Expr:
        return self._o_logico()

    def _o_logico(self) -> Expr:
        expr = self._y_logico()
        while self.verificar('O'):
            op = self.avanzar().valor
            der = self._y_logico()
            expr = Binaria(expr, 'o', der)
        return expr

    def _y_logico(self) -> Expr:
        expr = self._igualdad()
        while self.verificar('Y'):
            op = self.avanzar().valor
            der = self._igualdad()
            expr = Binaria(expr, 'y', der)
        return expr

    def _igualdad(self) -> Expr:
        expr = self._comparacion()
        while self.verificar('IGUAL', 'DISTINTO'):
            op = self.avanzar().tipo
            der = self._comparacion()
            expr = Binaria(expr, '==' if op == 'IGUAL' else '!=', der)
        return expr

    def _comparacion(self) -> Expr:
        expr = self._rango()
        while self.verificar('MENOR', 'MAYOR', 'MENOR_IGUAL', 'MAYOR_IGUAL', 'EN', 'NO', 'ES'):
            # 'no en'
            if self.verificar('NO') and self.mirar(1).tipo == 'EN':
                self.avanzar()  # no
                self.avanzar()  # en
                der = self._rango()
                expr = Binaria(expr, 'no_en', der)
                continue
            # 'no es'
            if self.verificar('NO') and self.mirar(1).tipo == 'ES':
                self.avanzar()  # no
                self.avanzar()  # es
                der = self._rango()
                expr = Binaria(expr, 'no_es', der)
                continue
            if self.verificar('EN'):
                self.avanzar()
                der = self._rango()
                expr = Binaria(expr, 'en', der)
                continue
            if self.verificar('ES'):
                self.avanzar()
                der = self._rango()
                expr = Binaria(expr, 'es', der)
                continue
            tok = self.avanzar()
            der = self._rango()
            mapa = {'MENOR': '<', 'MAYOR': '>', 'MENOR_IGUAL': '<=', 'MAYOR_IGUAL': '>='}
            expr = Binaria(expr, mapa[tok.tipo], der)
        return expr

    def _rango(self) -> Expr:
        expr = self._termino()
        if self.verificar('RANGO', 'RANGO_INC'):
            inclusivo = self.avanzar().tipo == 'RANGO_INC'
            der = self._termino()
            expr = RangoExpr(expr, der, inclusivo)
        return expr

    def _nulo_coalesce(self) -> Expr:
        # a ?? b
        expr = self._o_logico()
        if self.verificar('DOBLE_INTERROGACION'):
            self.avanzar()
            der = self._nulo_coalesce()
            # desugar: si expr es nulo usa der
            expr = Binaria(expr, '??', der)
        return expr

    def expresion(self) -> Expr:
        return self._pipe()

    def _pipe(self) -> Expr:
        expr = self._nulo_coalesce()
        while self.verificar('PIPE_ARROW'):
            tok = self.avanzar()
            der = self._nulo_coalesce()
            # x |> f        => f(x)
            # x |> f(a,b)   => f(x,a,b)
            if isinstance(der, Llamada):
                der.args = [expr] + der.args
                expr = der
            else:
                expr = Llamada(der, [expr], [], tok.linea, tok.col)
        return expr

    def _termino(self) -> Expr:
        expr = self._factor()
        while self.verificar('MAS', 'MENOS'):
            op = self.avanzar().valor
            der = self._factor()
            expr = Binaria(expr, op, der)
        return expr

    def _factor(self) -> Expr:
        expr = self._potencia()
        while self.verificar('POR', 'DIV', 'MOD'):
            op = self.avanzar().valor
            der = self._potencia()
            expr = Binaria(expr, op, der)
        return expr

    def _potencia(self) -> Expr:
        expr = self._unario()
        if self.verificar('POTENCIA'):
            op = self.avanzar().valor
            der = self._potencia()  # right-associative
            expr = Binaria(expr, op, der)
        return expr

    def _unario(self) -> Expr:
        if self.verificar('NO'):
            self.avanzar()
            return Unaria('no', self._unario())
        if self.verificar('MENOS'):
            self.avanzar()
            return Unaria('-', self._unario())
        if self.verificar('ESPERAR'):
            self.avanzar()
            return EsperarExpr(self._unario())
        if self.verificar('NUEVO'):
            self.avanzar()
            # nuevo canal(...) o nuevo Tipo(...)
            expr = self._llamada()
            # si es Identificador 'canal', convertir a llamada nuevo_canal
            if isinstance(expr, Identificador) and expr.nombre == 'canal':
                return Llamada(Identificador('nuevo_canal'), [])
            if isinstance(expr, Llamada) and isinstance(expr.callee, Identificador) and expr.callee.nombre == 'canal':
                return Llamada(Identificador('nuevo_canal'), expr.args, expr.kwargs)
            return expr
        return self._postfijo()

    def _postfijo(self) -> Expr:
        expr = self._llamada()
        # propagación ? (estilo Rust) pero no ?? ni ?.
        if self.verificar('INTERROGACION') and self.mirar(1).tipo not in ('INTERROGACION', 'PUNTO'):
            tok = self.avanzar()
            expr = PropagarExpr(expr, tok.linea, tok.col)
        return expr

    def _llamada(self) -> Expr:
        expr = self._primario()
        while True:
            if self.coincidir('PAREN_IZQ'):
                args, kwargs = self._argumentos()
                self.consumir('PAREN_DER', "Se esperaba ')'")
                expr = Llamada(expr, args, kwargs)
            elif self.coincidir('PUNTO'):
                t = self.actual()
                if t.tipo == 'IDENT':
                    nombre = self.avanzar().valor
                elif t.tipo in PALABRAS_CLAVE.values():
                    tok = self.avanzar()
                    nombre = tok.valor if isinstance(tok.valor, str) else tok.tipo.lower()
                else:
                    raise ErrorParser("Se esperaba nombre de propiedad", t.linea, t.col)
                expr = Obtener(expr, nombre)
            elif self.coincidir('CORCH_IZQ'):
                # slice: [inicio:fin] o [inicio:fin:paso] o índice normal
                if self.verificar('DOS_PUNTOS'):
                    # [:fin] o [:fin:paso] o [:]
                    inicio = None
                    self.avanzar()
                    fin = None
                    if not self.verificar('CORCH_DER', 'DOS_PUNTOS', 'DOBLE_DOS_PUNTOS'):
                        fin = self.expresion()
                    paso = None
                    if self.verificar('DOBLE_DOS_PUNTOS'):
                        self.avanzar()
                        if not self.verificar('CORCH_DER'):
                            paso = self.expresion()
                    elif self.coincidir('DOS_PUNTOS'):
                        if not self.verificar('CORCH_DER'):
                            paso = self.expresion()
                    self.consumir('CORCH_DER', "Se esperaba ']'")
                    expr = Corte(expr, inicio, fin, paso)
                elif self.verificar('DOBLE_DOS_PUNTOS'):
                    # [::paso]
                    self.avanzar()
                    inicio = None
                    fin = None
                    paso = None
                    if not self.verificar('CORCH_DER'):
                        paso = self.expresion()
                    self.consumir('CORCH_DER', "Se esperaba ']'")
                    expr = Corte(expr, inicio, fin, paso)
                else:
                    inicio = self.expresion()
                    if self.verificar('DOS_PUNTOS'):
                        self.avanzar()
                        fin = None
                        if not self.verificar('CORCH_DER', 'DOS_PUNTOS', 'DOBLE_DOS_PUNTOS'):
                            fin = self.expresion()
                        paso = None
                        if self.verificar('DOBLE_DOS_PUNTOS'):
                            self.avanzar()
                            if not self.verificar('CORCH_DER'):
                                paso = self.expresion()
                        elif self.coincidir('DOS_PUNTOS'):
                            if not self.verificar('CORCH_DER'):
                                paso = self.expresion()
                        self.consumir('CORCH_DER', "Se esperaba ']'")
                        expr = Corte(expr, inicio, fin, paso)
                    elif self.verificar('DOBLE_DOS_PUNTOS'):
                        self.avanzar()
                        paso = None
                        if not self.verificar('CORCH_DER'):
                            paso = self.expresion()
                        self.consumir('CORCH_DER', "Se esperaba ']'")
                        expr = Corte(expr, inicio, None, paso)
                    else:
                        self.consumir('CORCH_DER', "Se esperaba ']'")
                        expr = Indice(expr, inicio)
            else:
                break
        return expr

    def _argumentos(self) -> tuple[list[Expr], list[tuple[str, Expr]]]:
        args = []
        kwargs = []
        if self.verificar('PAREN_DER'):
            return args, kwargs
        while True:
            # named arg: nombre=expr (pero cuidado con ==)
            t = self.actual()
            es_nombre = t.tipo == 'IDENT' or t.tipo in PALABRAS_CLAVE.values()
            if es_nombre and self.mirar(1).tipo == 'ASIGNAR':
                tok = self.avanzar()
                nombre = tok.valor if isinstance(tok.valor, str) else str(tok.valor)
                self.avanzar()  # =
                kwargs.append((nombre, self.expresion()))
            else:
                args.append(self.expresion())
            if not self.coincidir('COMA'):
                break
        return args, kwargs

    def _primario(self) -> Expr:
        t = self.actual()
        if t.tipo == 'ENTERO':
            self.avanzar(); return Literal(t.valor)
        if t.tipo == 'DECIMAL':
            self.avanzar(); return Literal(t.valor)
        if t.tipo == 'CADENA':
            self.avanzar(); return Literal(t.valor)
        if t.tipo == 'CADENA_INTERP':
            self.avanzar(); return CadenaInterp(t.valor)
        if t.tipo == 'VERDADERO':
            self.avanzar(); return Literal(True)
        if t.tipo == 'FALSO':
            self.avanzar(); return Literal(False)
        if t.tipo in ('NULO', 'NADA'):
            self.avanzar(); return Literal(None)
        if t.tipo == 'BIEN':
            tok = self.avanzar()
            return Identificador('Bien', tok.linea, tok.col)
        if t.tipo == 'ERROR':
            tok = self.avanzar()
            return Identificador('Error', tok.linea, tok.col)
        if t.tipo == 'ALGO':
            tok = self.avanzar()
            return Identificador('Algo', tok.linea, tok.col)

        # lambda estilo JS/Rust: fn(x) => expr
        if t.tipo == 'IDENT' and t.valor == 'fn' and self.mirar(1).tipo == 'PAREN_IZQ':
            return self._lambda_fn()

        if t.tipo == 'IDENT' and t.valor == 'seguro':
            tok = self.avanzar()
            expr = self._unario()
            # si ya es lambda, pasarla directo; si es llamada/expresión, envolver para ejecución diferida
            if isinstance(expr, LambdaExpr):
                return Llamada(Identificador('seguro', tok.linea, tok.col), [expr], [], tok.linea, tok.col)
            return Llamada(Identificador('seguro', tok.linea, tok.col), [LambdaExpr([], [SentDevuelve(expr)])], [], tok.linea, tok.col)

        if t.tipo == 'IDENT':
            self.avanzar()
            return Identificador(t.valor, t.linea, t.col)

        # permitir algunas palabras clave como identificadores en contexto de expresión
        if t.tipo in ('LANZAR', 'TIPO', 'PRUEBA'):
            self.avanzar()
            nombre = t.valor if isinstance(t.valor, str) else t.tipo.lower()
            return Identificador(nombre, t.linea, t.col)

        # Heurística: permitir 'y', 'o', 'es' como nombre de variable cuando
        # no pueden actuar como operador en esta posición.
        if t.tipo in ('Y', 'O', 'ES'):
            sig = self.mirar(1).tipo
            # si lo siguiente no puede ser inicio de expresión/operando derecho, es un identificador
            if sig in ('PAREN_DER', 'COMA', 'CORCH_DER', 'LLAVE_DER', 'PUNTO_COMA',
                       'DOS_PUNTOS', 'ASIGNAR', 'RANGO', 'RANGO_INC', 'FLECHA',
                       'FLECHA_GRUESA', 'INTERROGACION', 'PIPE', 'DOBLE_DOS_PUNTOS',
                       'EOF'):
                self.avanzar()
                nombre = t.valor if isinstance(t.valor, str) else t.tipo.lower()
                return Identificador(nombre, t.linea, t.col)

        if t.tipo == 'PAREN_IZQ':
            self.avanzar()
            expr = self.expresion()
            self.consumir('PAREN_DER', "Se esperaba ')'")
            return expr

        if t.tipo == 'CORCH_IZQ':
            return self._lista()

        if t.tipo == 'LLAVE_IZQ':
            return self._mapa()

        if t.tipo == 'FUNCION':
            # lambda: funcion(x) { ... }  (forma corta)
            return self._lambda_func()

        if t.tipo == 'IDENT' and t.valor == 'fn':
            # lambda estilo JS/Rust: fn(x) => expr  o fn(x) { ... }
            return self._lambda_fn()

        raise ErrorParser(f"Expresión inesperada: {t.valor!r} ({t.tipo})", t.linea, t.col)

    def _lista(self) -> Expr:
        self.consumir('CORCH_IZQ')
        if self.verificar('CORCH_DER'):
            self.avanzar()
            return ListaExpr([])
        primera = self.expresion()
        # comprensión: [expr para x en iter (si cond)?]
        if self.verificar('PARA'):
            self.avanzar()
            if self.verificar('CADA'):
                self.avanzar()
            nombres = [self.consumir('IDENT', "Se esperaba variable").valor]
            while self.coincidir('COMA'):
                nombres.append(self.consumir('IDENT', "Se esperaba variable").valor)
            if not self.coincidir('EN'):
                self.consumir('DE', "Se esperaba 'en'")
            iterable = self.expresion()
            condicion = None
            if self.verificar('SI'):
                self.avanzar()
                condicion = self.expresion()
            self.consumir('CORCH_DER', "Se esperaba ']'")
            return ComprensionLista(primera, nombres, iterable, condicion)
        # lista normal
        elems = [primera]
        while self.coincidir('COMA'):
            if self.verificar('CORCH_DER'):
                break
            elems.append(self.expresion())
        self.consumir('CORCH_DER', "Se esperaba ']'")
        return ListaExpr(elems)

    def _mapa(self) -> MapaExpr:
        self.consumir('LLAVE_IZQ')
        pares = []
        if not self.verificar('LLAVE_DER'):
            while True:
                if self.verificar('LLAVE_DER'):
                    break
                clave = self.expresion()
                self.consumir('DOS_PUNTOS', "Se esperaba ':' en mapa")
                valor = self.expresion()
                pares.append((clave, valor))
                if not self.coincidir('COMA'):
                    break
        self.consumir('LLAVE_DER', "Se esperaba '}'")
        return MapaExpr(pares)

    def _lambda_func(self) -> LambdaExpr:
        self.consumir('FUNCION')
        self.consumir('PAREN_IZQ')
        params = []
        if not self.verificar('PAREN_DER'):
            while True:
                nombre = self.consumir('IDENT').valor
                if self.coincidir('DOS_PUNTOS'):
                    self._leer_tipo()
                params.append(nombre)
                if not self.coincidir('COMA'):
                    break
        self.consumir('PAREN_DER')
        if self.coincidir('FLECHA'):
            self._leer_tipo()
        # cuerpo: bloque o expresión
        if self.verificar('LLAVE_IZQ'):
            cuerpo = self.bloque().sentencias
        else:
            cuerpo = self.expresion()
        return LambdaExpr(params, cuerpo)

    def _lambda_fn(self) -> LambdaExpr:
        self.consumir('IDENT')  # fn
        self.consumir('PAREN_IZQ')
        params = []
        if not self.verificar('PAREN_DER'):
            while True:
                nombre = self.consumir('IDENT').valor
                if self.coincidir('DOS_PUNTOS'):
                    self._leer_tipo()
                params.append(nombre)
                if not self.coincidir('COMA'):
                    break
        self.consumir('PAREN_DER')
        if self.coincidir('FLECHA_GRUESA'):
            cuerpo = self.expresion()
            return LambdaExpr(params, cuerpo)
        if self.coincidir('FLECHA'):
            self._leer_tipo()
        if self.verificar('LLAVE_IZQ'):
            return LambdaExpr(params, self.bloque().sentencias)
        return LambdaExpr(params, self.expresion())

# =========================
# Runtime / Evaluador
# =========================

class Entorno:
    def __init__(self, padre: Optional[Entorno] = None):
        self.valores: dict[str, Any] = {}
        self.constantes: set[str] = set()
        self.padre = padre

    def definir(self, nombre: str, valor: Any, constante: bool = False):
        self.valores[nombre] = valor
        if constante:
            self.constantes.add(nombre)
        elif nombre in self.constantes:
            self.constantes.discard(nombre)

    def obtener(self, nombre: str) -> Any:
        if nombre in self.valores:
            return self.valores[nombre]
        if self.padre:
            return self.padre.obtener(nombre)
        raise ErrorEjecucion(f"Variable no definida: '{nombre}'")

    def asignar(self, nombre: str, valor: Any):
        if nombre in self.valores:
            if nombre in self.constantes:
                raise ErrorEjecucion(f"No se puede reasignar la constante '{nombre}'")
            self.valores[nombre] = valor
            return
        if self.padre:
            try:
                self.padre._asignar_existente(nombre, valor)
                return
            except KeyError:
                pass
        # si no existe, la crea en el ámbito actual (modo flexible)
        self.valores[nombre] = valor

    def _asignar_existente(self, nombre: str, valor: Any):
        if nombre in self.valores:
            if nombre in self.constantes:
                raise ErrorEjecucion(f"No se puede reasignar la constante '{nombre}'")
            self.valores[nombre] = valor
            return
        if self.padre:
            self.padre._asignar_existente(nombre, valor)
            return
        raise KeyError(nombre)


@dataclass
class FuncionGlifo:
    decl: SentFuncion
    cierre: Entorno

    def __call__(self, interprete: 'Interprete', args: list[Any], kwargs: dict[str, Any]):
        entorno = Entorno(self.cierre)
        # asignar params
        for i, (nombre, _tipo, defecto) in enumerate(self.decl.params):
            if i < len(args):
                entorno.definir(nombre, args[i])
            elif nombre in kwargs:
                entorno.definir(nombre, kwargs[nombre])
            elif defecto is not None:
                entorno.definir(nombre, interprete.evaluar(defecto, self.cierre))
            else:
                entorno.definir(nombre, None)
        # kwargs extra
        for k, v in kwargs.items():
            if k not in entorno.valores:
                entorno.definir(k, v)
        try:
            interprete.ejecutar_bloque(self.decl.cuerpo.sentencias, entorno)
        except Retorno as r:
            return r.valor
        return None

    def __repr__(self):
        return f"<funcion {self.decl.nombre}>"


@dataclass
class EstructuraGlifo:
    nombre: str
    campos: list[tuple[str, Optional[str], Optional[Expr]]]
    metodos: dict[str, FuncionGlifo]

    def instanciar(self, interprete: 'Interprete', args: list[Any], kwargs: dict[str, Any]):
        inst = InstanciaGlifo(self)
        # defaults
        for (nombre, _tipo, defecto) in self.campos:
            if defecto is not None:
                inst.campos[nombre] = interprete.evaluar(defecto, interprete.global_env)
            else:
                inst.campos[nombre] = None
        # posicionales
        for i, (nombre, _, _) in enumerate(self.campos):
            if i < len(args):
                inst.campos[nombre] = args[i]
        # nombrados
        for k, v in kwargs.items():
            inst.campos[k] = v
        return inst

    def __repr__(self):
        return f"<estructura {self.nombre}>"


@dataclass
class InstanciaGlifo:
    estructura: EstructuraGlifo
    campos: dict[str, Any] = field(default_factory=dict)

    def obtener(self, nombre: str):
        if nombre in self.campos:
            return self.campos[nombre]
        if nombre in self.estructura.metodos:
            return self.estructura.metodos[nombre]
        raise ErrorEjecucion(f"'{self.estructura.nombre}' no tiene campo '{nombre}'")

    def asignar(self, nombre: str, valor: Any):
        self.campos[nombre] = valor

    def __repr__(self):
        campos = ', '.join(f"{k}={v!r}" for k, v in self.campos.items())
        return f"{self.estructura.nombre}({campos})"


class ResultadoGlifo:
    def __init__(self, ok: bool, valor: Any):
        self.ok = ok
        self.valor = valor
        self.error = None if ok else valor

    def es_bien(self): return self.ok
    def es_error(self): return not self.ok
    def desenvolver(self):
        if not self.ok:
            raise ErrorEjecucion(f"Error desenvuelto: {self.valor!r}")
        return self.valor

    def __repr__(self):
        return f"Bien({self.valor!r})" if self.ok else f"Error({self.valor!r})"


class Interprete:
    def __init__(self):
        self.global_env = Entorno()
        self._cargar_builtins()
        self._nombre_fuente = '<programa>'
        self._codigo_fuente = ''
        self._linea_actual = 0
        self._col_actual = 0

    def _cargar_builtins(self):
        g = self.global_env
        def _a_texto(v):
            if v is True: return 'verdadero'
            if v is False: return 'falso'
            if v is None: return 'nulo'
            if isinstance(v, list): return '[' + ', '.join(_a_texto(x) for x in v) + ']'
            if isinstance(v, dict): return '{' + ', '.join(_a_texto(k) + ': ' + _a_texto(vv) for k, vv in v.items()) + '}'
            return str(v)
        def _imprimir(*a, **kw):
            sep = kw.get('sep', ' ')
            fin = kw.get('fin', '\n')
            print(sep.join(_a_texto(x) for x in a), end=fin)
        g.definir('imprimir', _imprimir)
        g.definir('mostrar', _imprimir)
        g.definir('escribir', _imprimir)
        g.definir('mostrar_linea', _imprimir)
        g.definir('leer_texto', lambda p='': input(p))
        g.definir('entrada', lambda p='': input(p))
        g.definir('longitud', lambda x: len(x))
        g.definir('rango', lambda *a: list(range(*a)))
        g.definir('tipo_de', lambda x: type(x).__name__)
        g.definir('texto_de', lambda x: str(x))
        g.definir('entero_de', lambda x: int(x))
        g.definir('decimal_de', lambda x: float(x))
        g.definir('lista_de', lambda x: list(x))
        g.definir('mapa_de', lambda x: dict(x))
        g.definir('absoluto', abs)
        g.definir('redondear', round)
        g.definir('maximo', max)
        g.definir('minimo', min)
        g.definir('sumar_lista', sum)
        g.definir('ordenar', lambda s, clave=None, reverso=False: sorted(s, key=clave, reverse=reverso))
        g.definir('mapear', lambda fn, s: list(map(lambda x: self._llamar(fn, [x]), s)))
        g.definir('filtrar', lambda fn, s: list(filter(lambda x: self._llamar(fn, [x]), s)))
        g.definir('reducir', lambda fn, s, inicial=None: self._reducir(fn, s, inicial))
        g.definir('enumerar', lambda s, inicio=0: list(enumerate(s, inicio)))
        g.definir('emparejar', lambda *a: list(zip(*a)))
        g.definir('algun', any)
        g.definir('todos', all)
        g.definir('cualquiera', any)
        g.definir('afirmar', self._afirmar)
        g.definir('a_json', lambda obj: _json.dumps(self._a_python(obj), ensure_ascii=False, indent=2))
        g.definir('desde_json', lambda t: _json.loads(t))
        g.definir('leer_archivo', lambda ruta, codificacion='utf-8': open(ruta, 'r', encoding=codificacion).read())
        g.definir('escribir_archivo', lambda ruta, contenido, codificacion='utf-8': open(ruta, 'w', encoding=codificacion).write(contenido))
        g.definir('existe_archivo', lambda ruta: os.path.exists(ruta))
        g.definir('dormir', lambda s: time.sleep(s))
        g.definir('Bien', lambda v=None: ResultadoGlifo(True, v))
        g.definir('Error', lambda v=None: ResultadoGlifo(False, v))
        g.definir('Algo', lambda v=None: v)
        g.definir('nuevo_canal', lambda cap=0: _Canal(cap))
        g.definir('lanzar', self._lanzar)
        g.definir('claves', lambda m: list(m.keys()) if isinstance(m, dict) else list(m))
        g.definir('valores', lambda m: list(m.values()) if isinstance(m, dict) else list(m))
        g.definir('es_nulo', lambda x: x is None)
        g.definir('es_numero', lambda x: isinstance(x, (int, float)) and not isinstance(x, bool))
        g.definir('es_texto', lambda x: isinstance(x, str))
        g.definir('es_lista', lambda x: isinstance(x, list))
        g.definir('es_mapa', lambda x: isinstance(x, dict))
        g.definir('contiene', lambda col, x: x in col)
        g.definir('invertir', lambda x: list(reversed(x)) if not isinstance(x, str) else x[::-1])
        g.definir('concatenar', lambda *xs: ''.join(str(x) for x in xs))
        g.definir('repetir_texto', lambda s, n: str(s) * int(n))
        g.definir('unir', lambda sep, xs: str(sep).join(str(x) for x in xs))
        g.definir('dividir', lambda s, sep=None: str(s).split(sep))
        g.definir('reemplazar', lambda s, a, b: str(s).replace(a, b))
        g.definir('piso', lambda x: math.floor(x))
        g.definir('techo', lambda x: math.ceil(x))
        g.definir('raiz', lambda x: math.sqrt(x))
        g.definir('potencia', lambda a, b: a ** b)
        g.definir('seno', lambda x: math.sin(x))
        g.definir('sen', lambda x: math.sin(x))
        g.definir('coseno', lambda x: math.cos(x))
        g.definir('cos', lambda x: math.cos(x))
        g.definir('tangente', lambda x: math.tan(x))
        g.definir('tan', lambda x: math.tan(x))
        g.definir('log', lambda x: math.log(x))
        g.definir('log10', lambda x: math.log10(x))
        g.definir('PI', math.pi)
        g.definir('E', math.e)
        g.definir('verdadero', True)
        g.definir('falso', False)
        g.definir('nulo', None)
        # aliases estilo SQL/funcional
        g.definir('donde', lambda sec, fn: list(filter(lambda x: self._llamar(fn, [x]), sec)))
        g.definir('seleccionar', lambda sec, fn: list(map(lambda x: self._llamar(fn, [x]), sec)))
        g.definir('tomar', lambda sec, n: list(sec)[:int(n)])
        g.definir('saltar', lambda sec, n: list(sec)[int(n):])
        g.definir('primero', lambda sec, defecto=None: (list(sec)[0] if list(sec) else defecto))
        g.definir('ultimo', lambda sec, defecto=None: (list(sec)[-1] if list(sec) else defecto))
        g.definir('plano', lambda sec: [y for x in sec for y in (x if isinstance(x, list) else [x])])
        g.definir('unicos', lambda sec: list(dict.fromkeys(sec)))
        g.definir('contar', lambda sec, fn=None: len(list(sec)) if fn is None else len([x for x in sec if self._llamar(fn,[x])]))
        g.definir('afirmar_igual', lambda a,b,msg='No son iguales': (_ for _ in ()).throw(ErrorEjecucion(str(msg)+f': {a!r} != {b!r}')) if a!=b else True)
        g.definir('afirmar_verdadero', lambda v,msg='No es verdadero': (_ for _ in ()).throw(ErrorEjecucion(str(msg))) if not v else True)
        g.definir('afirmar_falso', lambda v,msg='No es falso': (_ for _ in ()).throw(ErrorEjecucion(str(msg))) if v else True)
        g.definir('aleatorio', lambda a=0,b=1: __import__('random').random()*(b-a)+a if isinstance(a,float) or isinstance(b,float) else __import__('random').randint(a,b))
        g.definir('mezclar', lambda sec: __import__('random').sample(list(sec), len(list(sec))))
        g.definir('elegir_al_azar', lambda sec: __import__('random').choice(list(sec)))
        g.definir('ahora', lambda: time.time())
        g.definir('pausa', lambda s: time.sleep(s))
        g.definir('entorno', lambda k, d=None: os.environ.get(k, d))
        g.definir('salir', lambda code=0: (_ for _ in ()).throw(SystemExit(code)))
        g.definir('codigo_de', lambda c: ord(str(c)[0]) if c else 0)
        g.definir('caracter_de', lambda n: chr(int(n)))
        g.definir('es_digito', lambda c: str(c).isdigit())
        g.definir('es_letra', lambda c: (str(c).isalpha() or str(c) == '_' ))
        g.definir('es_espacio', lambda c: str(c).isspace())
        g.definir('es_alfanumerico', lambda c: (str(c).isalnum() or str(c) == '_'))
        g.definir('contiene_texto', lambda s, sub: str(sub) in str(s))
        g.definir('empieza_con', lambda s, pref: str(s).startswith(str(pref)))
        g.definir('termina_con', lambda s, suf: str(s).endswith(str(suf)))
        g.definir('recortar', lambda s: str(s).strip())
        g.definir('minusculas', lambda s: str(s).lower())
        g.definir('mayusculas', lambda s: str(s).upper())
        def _seguro(fn, *args):
            try:
                return ResultadoGlifo(True, self._llamar(fn, list(args)))
            except Exception as e:
                msg = e.mensaje if isinstance(e, ErrorGlifo) else str(e)
                return ResultadoGlifo(False, msg)
        g.definir('seguro', _seguro)

    def _afirmar(self, cond, msg='Afirmación fallida'):
        if not cond:
            raise ErrorEjecucion(str(msg))
        return True

    def _a_python(self, obj):
        if isinstance(obj, InstanciaGlifo):
            return {k: self._a_python(v) for k, v in obj.campos.items()}
        if isinstance(obj, list):
            return [self._a_python(x) for x in obj]
        if isinstance(obj, dict):
            return {self._a_python(k): self._a_python(v) for k, v in obj.items()}
        return obj

    def _reducir(self, fn, sec, inicial):
        it = iter(sec)
        if inicial is None:
            acc = next(it)
        else:
            acc = inicial
        for x in it:
            acc = self._llamar(fn, [acc, x])
        return acc

    def _lanzar(self, fn, *args):
        import threading
        def run():
            try:
                self._llamar(fn, list(args))
            except Exception as e:
                print(f"[error en tarea]: {e}", file=sys.stderr)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        return t

    def _llamar(self, callee: Any, args: list[Any], kwargs: dict[str, Any] | None = None):
        kwargs = kwargs or {}
        if isinstance(callee, FuncionGlifo):
            return callee(self, args, kwargs)
        if isinstance(callee, EstructuraGlifo):
            return callee.instanciar(self, args, kwargs)
        if callable(callee):
            try:
                return callee(*args, **kwargs)
            except TypeError:
                # intentar sin kwargs
                return callee(*args)
        raise ErrorEjecucion(f"No se puede llamar a {callee!r}")

    # ---- ejecución ----
    def ejecutar(self, programa: Programa):
        resultado = None
        for s in programa.sentencias:
            resultado = self.ejecutar_sent(s, self.global_env)
        return resultado

    def ejecutar_bloque(self, sentencias: list[Sent], entorno: Entorno):
        for s in sentencias:
            self.ejecutar_sent(s, entorno)

    def ejecutar_sent(self, s: Sent, env: Entorno):
        if hasattr(s, 'linea') and getattr(s, 'linea', 0):
            self._linea_actual = s.linea
            self._col_actual = getattr(s, 'col', 0)
        if isinstance(s, SentExpr):
            return self.evaluar(s.expr, env)
        if isinstance(s, SentVar):
            valor = self.evaluar(s.valor, env) if s.valor is not None else None
            try:
                env.definir(s.nombre, valor, constante=getattr(s, 'constante', False))
            except ErrorEjecucion as e:
                if not e.linea: e.linea = self._linea_actual; e.col = self._col_actual
                raise
            return valor
        if isinstance(s, SentAsignar):
            valor = self.evaluar(s.valor, env)
            try:
                self._asignar_objetivo(s.objetivo, valor, env)
            except ErrorEjecucion as e:
                if not e.linea: e.linea = self._linea_actual; e.col = self._col_actual
                raise
            return valor
        if isinstance(s, Bloque):
            # nuevo ámbito léxico
            nuevo = Entorno(env)
            self.ejecutar_bloque(s.sentencias, nuevo)
            return None
        if isinstance(s, SentSi):
            if self._es_verdad(self.evaluar(s.condicion, env)):
                return self.ejecutar_sent(s.entonces, env)
            elif s.sino is not None:
                if isinstance(s.sino, Bloque):
                    return self.ejecutar_sent(s.sino, env)
                else:
                    return self.ejecutar_sent(s.sino, env)
            return None
        if isinstance(s, SentMientras):
            while self._es_verdad(self.evaluar(s.condicion, env)):
                try:
                    self.ejecutar_sent(s.cuerpo, env)
                except RomperBucle:
                    break
                except ContinuarBucle:
                    continue
            return None
        if isinstance(s, SentPara):
            iterable = self.evaluar(s.iterable, env)
            if isinstance(iterable, dict):
                if len(s.nombres) == 2:
                    iterable = list(iterable.items())
                else:
                    iterable = list(iterable.keys())
            try:
                it = iter(iterable)
            except TypeError:
                raise ErrorEjecucion(f"Valor no iterable: {iterable!r}")
            for item in it:
                if len(s.nombres) == 1:
                    env.definir(s.nombres[0], item)
                else:
                    # desempaquetar
                    try:
                        vals = list(item)
                    except Exception:
                        vals = [item]
                    for i, nombre in enumerate(s.nombres):
                        env.definir(nombre, vals[i] if i < len(vals) else None)
                try:
                    self.ejecutar_sent(s.cuerpo, env)
                except RomperBucle:
                    break
                except ContinuarBucle:
                    continue
            return None
        if isinstance(s, SentFuncion):
            fn = FuncionGlifo(s, env)
            env.definir(s.nombre, fn)
            return fn
        if isinstance(s, SentDevuelve):
            valor = self.evaluar(s.valor, env) if s.valor is not None else None
            raise Retorno(valor)
        if isinstance(s, SentRomper):
            raise RomperBucle()
        if isinstance(s, SentContinuar):
            raise ContinuarBucle()
        if isinstance(s, SentPasar):
            return None
        if isinstance(s, SentEstructura):
            metodos = {}
            est = EstructuraGlifo(s.nombre, s.campos, metodos)
            # métodos
            for m in s.metodos:
                metodos[m.nombre] = FuncionGlifo(m, env)
            env.definir(s.nombre, est)
            return est
        if isinstance(s, SentEnum):
            # crear objeto simple con variantes
            enum_obj = {}
            for i, v in enumerate(s.variantes, 1):
                enum_obj[v] = v  # simple: la variante es su nombre
            env.definir(s.nombre, type(s.nombre, (), enum_obj))
            # también definir cada variante como accesible via Nombre.Variante
            return None
        if isinstance(s, SentImportar):
            self._importar(s.ruta, s.alias, env)
            return None
        if isinstance(s, SentDesdeImportar):
            self._importar_desde(s.ruta, s.nombres, env)
            return None
        if isinstance(s, SentTipoAlias):
            # alias de tipo: solo metadata para el verificador/runtime
            env.definir(s.nombre, s.tipo, constante=True)
            return None
        if isinstance(s, SentIntentar):
            try:
                self.ejecutar_sent(s.cuerpo, env)
            except (ErrorEjecucion, ErrorGlifo, Exception) as e:
                if isinstance(e, (Retorno, RomperBucle, ContinuarBucle)):
                    raise
                nuevo = Entorno(env)
                msg = e.mensaje if isinstance(e, ErrorGlifo) else str(e)
                nuevo.definir(s.nombre_error, msg)
                self.ejecutar_bloque(s.atrapado.sentencias, nuevo)
            finally:
                if s.finalmente:
                    self.ejecutar_bloque(s.finalmente.sentencias, env)
            return None
        if isinstance(s, SentLanzarError):
            valor = self.evaluar(s.expr, env)
            raise ErrorEjecucion(str(valor))
        if isinstance(s, SentCoincide):
            return self._ejecutar_coincide(s, env)
        if isinstance(s, SentSegun):
            return self._ejecutar_segun(s, env)

        raise ErrorEjecucion(f"Sentencia no soportada: {type(s).__name__}")

    def _asignar_objetivo(self, objetivo: Expr, valor: Any, env: Entorno):
        if isinstance(objetivo, Identificador):
            env.asignar(objetivo.nombre, valor)
        elif isinstance(objetivo, Obtener):
            obj = self.evaluar(objetivo.objeto, env)
            if isinstance(obj, InstanciaGlifo):
                obj.asignar(objetivo.nombre, valor)
            elif isinstance(obj, dict):
                obj[objetivo.nombre] = valor
            else:
                setattr(obj, objetivo.nombre, valor)
        elif isinstance(objetivo, Indice):
            obj = self.evaluar(objetivo.objeto, env)
            idx = self.evaluar(objetivo.indice, env)
            obj[idx] = valor
        else:
            raise ErrorEjecucion("Objetivo de asignación no válido")

    def _ejecutar_coincide(self, s: SentCoincide, env: Entorno):
        val = self.evaluar(s.expr, env)
        for patron, binding, cuerpo in s.casos:
            ok, binds = self._coincide_patron(patron, val, env)
            if ok:
                nuevo = Entorno(env)
                for k, v in binds.items():
                    nuevo.definir(k, v)
                for st in cuerpo:
                    self.ejecutar_sent(st, nuevo)
                return None
        if s.otro:
            nuevo = Entorno(env)
            for st in s.otro:
                self.ejecutar_sent(st, nuevo)
        return None

    def _coincide_patron(self, patron, val, env):
        tipo = patron[0]
        if tipo == 'literal':
            return (val == patron[1]), {}
        if tipo == 'comodin':
            return True, {}
        if tipo == 'binding':
            return True, {patron[1]: val}
        if tipo == 'nombre':
            nombre = patron[1]
            # comparar con valor o con variante enum
            try:
                objetivo = env.obtener(nombre)
                return (val == objetivo or val == nombre), {}
            except Exception:
                return (val == nombre), {}
        if tipo == 'variante':
            nombre = patron[1]
            # chequeo simple por nombre de clase/variante
            if isinstance(val, ResultadoGlifo):
                if nombre == 'Bien' and val.ok:
                    return True, {}
                if nombre == 'Error' and not val.ok:
                    return True, {}
            if isinstance(val, InstanciaGlifo) and val.estructura.nombre == nombre:
                return True, {}
            # por igualdad de nombre
            return (val == nombre), {}
        return False, {}

    def _ejecutar_segun(self, s: SentSegun, env: Entorno):
        val = self.evaluar(s.expr, env)
        for tipo_pat, binding, cuerpo in s.casos:
            ok = False
            bind_val = None
            if tipo_pat == 'Bien':
                if isinstance(val, ResultadoGlifo) and val.ok:
                    ok = True; bind_val = val.valor
            elif tipo_pat == 'Error':
                if isinstance(val, ResultadoGlifo) and not val.ok:
                    ok = True; bind_val = val.valor
            elif tipo_pat == '_' or tipo_pat == 'otro':
                ok = True
            else:
                # comparar literal/nombre
                try:
                    obj = env.obtener(tipo_pat)
                    ok = (val == obj)
                except Exception:
                    ok = (val == tipo_pat)
            if ok:
                nuevo = Entorno(env)
                if binding:
                    nuevo.definir(binding, bind_val)
                for st in cuerpo:
                    self.ejecutar_sent(st, nuevo)
                return None
        return None

    # ---- evaluación ----
    def evaluar(self, e: Optional[Expr], env: Entorno) -> Any:
        if e is None:
            return None
        if hasattr(e, 'linea') and getattr(e, 'linea', 0):
            self._linea_actual = e.linea
            self._col_actual = getattr(e, 'col', 0)
        try:
            return self._evaluar(e, env)
        except ErrorEjecucion as ex:
            if not ex.linea:
                ex.linea = self._linea_actual
                ex.col = self._col_actual
            raise
        except (Retorno, RomperBucle, ContinuarBucle):
            raise
        except Exception as ex:
            err = ErrorEjecucion(str(ex), self._linea_actual, self._col_actual)
            raise err

    def _evaluar(self, e: Optional[Expr], env: Entorno) -> Any:
        if e is None:
            return None
        if isinstance(e, Literal):
            return e.valor
        if isinstance(e, CadenaInterp):
            return self._eval_interp(e, env)
        if isinstance(e, Identificador):
            return env.obtener(e.nombre)
        if isinstance(e, ListaExpr):
            return [self.evaluar(x, env) for x in e.elementos]
        if isinstance(e, ComprensionLista):
            iterable = self.evaluar(e.iterable, env)
            if isinstance(iterable, dict):
                iterable = list(iterable.items())
            resultado = []
            for item in iterable:
                local = Entorno(env)
                if len(e.nombres) == 1:
                    local.definir(e.nombres[0], item)
                else:
                    try:
                        vals = list(item)
                    except Exception:
                        vals = [item]
                    for i, n in enumerate(e.nombres):
                        local.definir(n, vals[i] if i < len(vals) else None)
                if e.condicion is not None and not self._es_verdad(self.evaluar(e.condicion, local)):
                    continue
                resultado.append(self.evaluar(e.expr, local))
            return resultado
        if isinstance(e, MapaExpr):
            return {self.evaluar(k, env): self.evaluar(v, env) for k, v in e.pares}
        if isinstance(e, RangoExpr):
            ini = self.evaluar(e.inicio, env)
            fin = self.evaluar(e.fin, env)
            if e.inclusivo:
                return list(range(int(ini), int(fin) + 1))
            return list(range(int(ini), int(fin)))
        if isinstance(e, Unaria):
            val = self.evaluar(e.der, env)
            if e.op == '-':
                return -val
            if e.op == 'no':
                return not self._es_verdad(val)
            raise ErrorEjecucion(f"Operador unario desconocido: {e.op}")
        if isinstance(e, Binaria):
            return self._eval_binaria(e, env)
        if isinstance(e, Asignacion):
            val = self.evaluar(e.valor, env)
            env.asignar(e.nombre, val)
            return val
        if isinstance(e, Obtener):
            obj = self.evaluar(e.objeto, env)
            return self._obtener_prop(obj, e.nombre)
        if isinstance(e, Indice):
            obj = self.evaluar(e.objeto, env)
            idx = self.evaluar(e.indice, env)
            try:
                return obj[idx]
            except Exception as ex:
                raise ErrorEjecucion(f"Índice no válido: {ex}")
        if isinstance(e, Corte):
            obj = self.evaluar(e.objeto, env)
            inicio = self.evaluar(e.inicio, env) if e.inicio else None
            fin = self.evaluar(e.fin, env) if e.fin else None
            paso = self.evaluar(e.paso, env) if e.paso else None
            try:
                return obj[inicio:fin:paso]
            except Exception as ex:
                raise ErrorEjecucion(f"Corte no válido: {ex}")
        if isinstance(e, Llamada):
            return self._eval_llamada(e, env)
        if isinstance(e, LambdaExpr):
            return self._eval_lambda(e, env)
        if isinstance(e, EsperarExpr):
            # en este intérprete sin event loop completo, evaluamos directamente
            return self.evaluar(e.expr, env)
        if isinstance(e, PropagarExpr):
            val = self.evaluar(e.expr, env)
            if isinstance(val, ResultadoGlifo):
                if val.ok:
                    return val.valor
                raise Retorno(val)  # propaga error como retorno temprano
            if val is None:
                raise Retorno(None)
            return val
        raise ErrorEjecucion(f"Expresión no soportada: {type(e).__name__}")

    def _eval_interp(self, e: CadenaInterp, env: Entorno) -> str:
        partes = []
        for tipo, contenido in e.partes:
            if tipo == 'texto':
                partes.append(contenido)
            else:
                # parsear y evaluar la expresión embebida
                try:
                    sub = self._evaluar_texto_expr(contenido, env)
                    partes.append(str(sub))
                except Exception as ex:
                    partes.append(f"{{{contenido}?}}")
        return ''.join(partes)

    def _evaluar_texto_expr(self, texto: str, env: Entorno) -> Any:
        lx = Lexer(texto)
        tokens = lx.tokenizar()
        p = Parser(tokens)
        expr = p.expresion()
        return self.evaluar(expr, env)

    def _eval_binaria(self, e: Binaria, env: Entorno) -> Any:
        # corto-circuito
        if e.op == 'y':
            izq = self.evaluar(e.izq, env)
            return self.evaluar(e.der, env) if self._es_verdad(izq) else izq
        if e.op == 'o':
            izq = self.evaluar(e.izq, env)
            return izq if self._es_verdad(izq) else self.evaluar(e.der, env)
        if e.op == '??':
            izq = self.evaluar(e.izq, env)
            return self.evaluar(e.der, env) if izq is None else izq

        izq = self.evaluar(e.izq, env)
        der = self.evaluar(e.der, env)
        op = e.op
        if op == '+':
            if isinstance(izq, list) and isinstance(der, list):
                return izq + der
            if isinstance(izq, str) or isinstance(der, str):
                return str(izq) + str(der)
            return izq + der
        if op == '-': return izq - der
        if op == '*':
            if isinstance(izq, str) and isinstance(der, int):
                return izq * der
            if isinstance(der, str) and isinstance(izq, int):
                return der * izq
            return izq * der
        if op == '**': return izq ** der
        if op == '/':
            if der == 0:
                raise ErrorEjecucion("División por cero")
            return izq / der
        if op == '%': return izq % der
        if op == '==': return izq == der
        if op == '!=': return izq != der
        if op == '<': return izq < der
        if op == '>': return izq > der
        if op == '<=': return izq <= der
        if op == '>=': return izq >= der
        if op == 'en': return izq in der
        if op == 'no_en': return izq not in der
        if op == 'es': return izq is der or izq == der
        if op == 'no_es': return (izq is not der) and (izq != der)
        raise ErrorEjecucion(f"Operador desconocido: {op}")

    def _eval_llamada(self, e: Llamada, env: Entorno):
        args = [self.evaluar(a, env) for a in e.args]
        kwargs = {k: self.evaluar(v, env) for k, v in e.kwargs}

        # método ligado (acceso a método de instancia)
        if isinstance(e.callee, Obtener):
            obj = self.evaluar(e.callee.objeto, env)
            nombre = e.callee.nombre
            # método de instancia de estructura
            if isinstance(obj, InstanciaGlifo):
                if nombre in obj.estructura.metodos:
                    fn = obj.estructura.metodos[nombre]
                    return self._llamar_metodo(fn, obj, args, kwargs)
                # campo callable
                if nombre in obj.campos and callable(obj.campos[nombre]):
                    return self._llamar(obj.campos[nombre], args, kwargs)
            # métodos nativos de listas/strings/dicts/resultados
            nat = self._metodo_nativo(obj, nombre, args, kwargs)
            if nat is not _NO_METODO:
                return nat
            # propiedad callable (ej. modulo.func)
            prop = self._obtener_prop(obj, nombre)
            return self._llamar(prop, args, kwargs)

        callee = self.evaluar(e.callee, env)
        return self._llamar(callee, args, kwargs)

    def _llamar_metodo(self, fn: FuncionGlifo, obj: InstanciaGlifo, args, kwargs):
        entorno = Entorno(fn.cierre)
        params = fn.decl.params
        # ligar siempre 'yo' para métodos; también aceptar 'yo/self/este' como primer param explícito
        extra_args = list(args)
        params_iter = list(params)
        if params_iter and params_iter[0][0] in ('yo', 'self', 'este'):
            entorno.definir(params_iter[0][0], obj)
            params_iter = params_iter[1:]
        else:
            entorno.definir('yo', obj)
            entorno.definir('este', obj)
        for i, (nombre, _tipo, defecto) in enumerate(params_iter):
            if i < len(extra_args):
                entorno.definir(nombre, extra_args[i])
            elif nombre in kwargs:
                entorno.definir(nombre, kwargs[nombre])
            elif defecto is not None:
                entorno.definir(nombre, self.evaluar(defecto, fn.cierre))
            else:
                entorno.definir(nombre, None)
        try:
            self.ejecutar_bloque(fn.decl.cuerpo.sentencias, entorno)
        except Retorno as r:
            return r.valor
        return None

    def _metodo_nativo(self, obj, nombre, args, kwargs):
        # strings
        if isinstance(obj, str):
            if nombre == 'mayusculas': return obj.upper()
            if nombre == 'minusculas': return obj.lower()
            if nombre == 'recortar': return obj.strip()
            if nombre == 'dividir': return obj.split(args[0] if args else None)
            if nombre == 'reemplazar': return obj.replace(args[0], args[1])
            if nombre == 'empieza_con': return obj.startswith(args[0])
            if nombre == 'termina_con': return obj.endswith(args[0])
            if nombre == 'contiene': return args[0] in obj
            if nombre == 'incluye': return args[0] in obj
            if nombre == 'longitud': return len(obj)
            if nombre == 'partir': return obj.split(args[0] if args else None)
        # listas
        if isinstance(obj, list):
            if nombre == 'agregar': obj.append(args[0]); return None
            if nombre == 'anadir': obj.append(args[0]); return None
            if nombre == 'quitar':
                obj.remove(args[0]); return None
            if nombre == 'contiene': return args[0] in obj
            if nombre == 'incluye': return args[0] in obj
            if nombre == 'longitud': return len(obj)
            if nombre == 'unir': return (args[0] if args else '').join(str(x) for x in obj)
            if nombre == 'ordenar':
                obj.sort(); return obj
            if nombre == 'invertir':
                obj.reverse(); return obj
            if nombre == 'sacar': return obj.pop(args[0] if args else -1)
        # dicts
        if isinstance(obj, dict):
            if nombre == 'claves': return list(obj.keys())
            if nombre == 'valores': return list(obj.values())
            if nombre == 'items': return list(obj.items())
            if nombre == 'contiene': return args[0] in obj
            if nombre == 'obtener': return obj.get(args[0], args[1] if len(args) > 1 else None)
            if nombre == 'longitud': return len(obj)
            if nombre == 'tiene': return args[0] in obj
        # Resultado
        if isinstance(obj, ResultadoGlifo):
            if nombre == 'es_bien': return obj.es_bien()
            if nombre == 'es_error': return obj.es_error()
            if nombre == 'desenvolver': return obj.desenvolver()
        return _NO_METODO

    def _eval_lambda(self, e: LambdaExpr, env: Entorno):
        # convertir a FuncionGlifo
        decl = SentFuncion('<lambda>', [(p, None, None) for p in e.params], None,
                           Bloque(e.cuerpo if isinstance(e.cuerpo, list) else [SentDevuelve(e.cuerpo)]),
                           False)
        return FuncionGlifo(decl, env)

    def _obtener_prop(self, obj: Any, nombre: str) -> Any:
        if isinstance(obj, InstanciaGlifo):
            val = obj.campos.get(nombre, _NO_METODO)
            if val is not _NO_METODO:
                return val
            if nombre in obj.estructura.metodos:
                return obj.estructura.metodos[nombre]
            raise ErrorEjecucion(f"'{obj.estructura.nombre}' no tiene '{nombre}'")
        if isinstance(obj, ResultadoGlifo):
            if nombre == 'ok': return obj.ok
            if nombre == 'valor': return obj.valor
            if nombre == 'error': return obj.error
        if isinstance(obj, dict):
            if nombre in obj:
                return obj[nombre]
            if nombre == 'claves': return lambda: list(obj.keys())
            if nombre == 'valores': return lambda: list(obj.values())
            if nombre == 'longitud': return lambda: len(obj)
        if isinstance(obj, str):
            if nombre == 'longitud': return len(obj)
        if isinstance(obj, list):
            if nombre == 'longitud': return len(obj)
        # módulo/objeto python
        if hasattr(obj, nombre):
            return getattr(obj, nombre)
        # enum class
        if isinstance(obj, type) and hasattr(obj, nombre):
            return getattr(obj, nombre)
        raise ErrorEjecucion(f"No se puede obtener propiedad '{nombre}' de {type(obj).__name__}")

    def _es_verdad(self, v: Any) -> bool:
        if v is None or v is False:
            return False
        if v == 0 or v == '' or v == [] or v == {}:
            return False
        return True

    def _importar(self, ruta: str, alias: Optional[str], env: Entorno):
        # archivo .glf/.lum local (tiene prioridad para módulos del proyecto)
        if ruta.endswith('.glf') or ruta.endswith('.lum') or '/' in ruta or ruta.startswith('.'):
            candidatos = [ruta, os.path.join(os.path.dirname(self._nombre_fuente or ''), ruta)]
        else:
            ruta_arch_glf = ruta.replace('.', '/') + '.glf'
            ruta_arch_lum = ruta.replace('.', '/') + '.lum'
            candidatos = [
                ruta_arch_glf,
                ruta_arch_lum,
                os.path.join(os.path.dirname(self._nombre_fuente or ''), ruta_arch_glf),
                os.path.join(os.path.dirname(self._nombre_fuente or ''), ruta_arch_lum),
            ]
        for cand in candidatos:
            if cand and os.path.exists(cand):
                with open(cand, 'r', encoding='utf-8') as f:
                    codigo = f.read()
                sub = Interprete()
                sub._nombre_fuente = cand
                sub._codigo_fuente = codigo
                prog = parsear_codigo(codigo)
                sub.ejecutar(prog)
                nombre = alias or ruta.split('.')[-1]
                mod = {k: v for k, v in sub.global_env.valores.items()}
                env.definir(nombre, mod)
                return
        # módulos estándar mapeados
        mapa = {
            'std.json': ('json', _json),
            'std.matematica': ('mat', math),
            'std.math': ('mat', math),
            'std.tiempo': ('tiempo', time),
            'std.sistema': ('sistema', os),
            'std.os': ('os', os),
        }
        if ruta in mapa:
            nombre, mod = mapa[ruta]
            env.definir(alias or nombre, mod)
            return
        # intentar import python
        try:
            import importlib
            mod = importlib.import_module(ruta)
            env.definir(alias or ruta.split('.')[-1], mod)
        except Exception as e:
            raise ErrorEjecucion(f"No se pudo importar '{ruta}': {e}")

    def _importar_desde(self, ruta: str, nombres: list[str], env: Entorno):
        mapa = {
            'std.json': _json,
            'std.matematica': math,
            'std.math': math,
            'std.tiempo': time,
            'std.sistema': os,
        }
        mod = mapa.get(ruta)
        if mod is not None:
            for n in nombres:
                if hasattr(mod, n):
                    env.definir(n, getattr(mod, n))
                else:
                    raise ErrorEjecucion(f"'{n}' no existe en '{ruta}'")
            return
        # fallback
        self._importar(ruta, None, env)
        mod_obj = env.obtener(ruta.split('.')[-1])
        for n in nombres:
            if isinstance(mod_obj, dict) and n in mod_obj:
                env.definir(n, mod_obj[n])
            elif hasattr(mod_obj, n):
                env.definir(n, getattr(mod_obj, n))


_NO_METODO = object()


class _Canal:
    def __init__(self, capacidad=0):
        import queue
        self._q = queue.Queue(maxsize=capacidad)
    def enviar(self, v): self._q.put(v)
    def recibir(self): return self._q.get()
    def cerrar(self): pass
    def __repr__(self): return '<canal>'



# =========================
# Verificador estático (básico)
# =========================

class Verificador:
    def __init__(self):
        self.errores: list[str] = []
        self.advertencias: list[str] = []
        self.ambitos: list[dict[str, str]] = [dict()]  # nombre -> tipo
        self.consts: list[set[str]] = [set()]
        self.funcs: dict[str, tuple[int, list[str], Optional[str]]] = {}  # nombre -> (min_aridad, tipos_params, retorno)
        self.structs: dict[str, dict[str, str]] = {}
        self.enums: dict[str, list[str]] = {}
        self.type_aliases: dict[str, str] = {}
        self._ret_esperado: Optional[str] = None

    def push(self): self.ambitos.append(dict()); self.consts.append(set())
    def pop(self): 
        if len(self.ambitos) > 1: self.ambitos.pop(); self.consts.pop()
    def definir(self, n, t='cualquiera', constante=False):
        self.ambitos[-1][n] = t
        if constante: self.consts[-1].add(n)
    def es_const(self, n):
        return any(n in c for c in reversed(self.consts))
    def definido(self, n):
        return any(n in a for a in reversed(self.ambitos))
    def tipo_de_nombre(self, n):
        for a in reversed(self.ambitos):
            if n in a: return a[n]
        return None

    def err(self, msg, nodo=None):
        linea = getattr(nodo, 'linea', 0) if nodo else 0
        pref = f"Línea {linea}: " if linea else ""
        self.errores.append(pref + msg)

    def warn(self, msg, nodo=None):
        linea = getattr(nodo, 'linea', 0) if nodo else 0
        pref = f"Línea {linea}: " if linea else ""
        self.advertencias.append(pref + msg)

    def _norm_tipo(self, t: Optional[str]) -> str:
        if not t: return 'cualquiera'
        t = t.strip()
        mapa = {
            'entero':'entero','entero32':'entero','entero64':'entero','byte':'entero',
            'decimal':'decimal','decimal32':'decimal','numero':'decimal',
            'texto':'texto','cadena':'texto','string':'texto',
            'logico':'logico','bool':'logico','booleano':'logico',
            'lista':'lista','mapa':'mapa','diccionario':'mapa','conjunto':'lista',
            'vacio':'vacio','void':'vacio','nulo':'nulo',
            'cualquiera':'cualquiera','dinamico':'cualquiera','any':'cualquiera',
            'funcion':'funcion','función':'funcion',
        }
        base = t.split('<')[0].strip()
        base_lower = base.lower()
        # resolver alias de tipo conocido
        if hasattr(self, 'type_aliases') and base in self.type_aliases:
            return self._norm_tipo(self.type_aliases[base])
        if hasattr(self, 'type_aliases') and base_lower in self.type_aliases:
            return self._norm_tipo(self.type_aliases[base_lower])
        return mapa.get(base_lower, base_lower)

    def _tipos_compatibles(self, esperado: str, real: str) -> bool:
        e = self._norm_tipo(esperado)
        r = self._norm_tipo(real)
        if e in ('cualquiera','desconocido','') or r in ('cualquiera','desconocido',''):
            return True
        if e == r:
            return True
        # entero cabe en decimal
        if e == 'decimal' and r == 'entero':
            return True
        # opcion/nulo
        if r == 'nulo' and (e.startswith('opcion') or e == 'nulo' or e == 'cualquiera'):
            return True
        return False

    def _inferir_tipo(self, e: Expr) -> str:
        if e is None: return 'vacio'
        if isinstance(e, Literal):
            if isinstance(e.valor, bool): return 'logico'
            if isinstance(e.valor, int): return 'entero'
            if isinstance(e.valor, float): return 'decimal'
            if isinstance(e.valor, str): return 'texto'
            if e.valor is None: return 'nulo'
            return 'cualquiera'
        if isinstance(e, CadenaInterp): return 'texto'
        if isinstance(e, ListaExpr): return 'lista'
        if isinstance(e, ComprensionLista): return 'lista'
        if isinstance(e, MapaExpr): return 'mapa'
        if isinstance(e, RangoExpr): return 'lista'
        if isinstance(e, LambdaExpr): return 'funcion'
        if isinstance(e, Identificador):
            t = self.tipo_de_nombre(e.nombre)
            return t or 'desconocido'
        if isinstance(e, Binaria):
            if e.op in ('==','!=','<','>','<=','>=','y','o','en','no_en','es','no_es'):
                return 'logico'
            if e.op in ('+','-','*','/','%','**'):
                izq = self._inferir_tipo(e.izq)
                der = self._inferir_tipo(e.der)
                if e.op == '+' and ('texto' in (izq,der)):
                    return 'texto'
                if izq == 'decimal' or der == 'decimal' or e.op == '/':
                    return 'decimal' if (izq in ('entero','decimal') and der in ('entero','decimal')) else izq
                if izq == 'entero' and der == 'entero':
                    return 'entero'
                return izq if izq != 'desconocido' else der
            if e.op == '??':
                return self._inferir_tipo(e.izq)
        if isinstance(e, Unaria):
            if e.op == 'no': return 'logico'
            if e.op == '-': return self._inferir_tipo(e.der)
        if isinstance(e, Llamada):
            if isinstance(e.callee, Identificador):
                f = self.funcs.get(e.callee.nombre)
                if f and f[2]:
                    return self._norm_tipo(f[2])
                # builtins comunes
                ret = {
                    'longitud':'entero','texto_de':'texto','entero_de':'entero','decimal_de':'decimal',
                    'lista_de':'lista','mapa_de':'mapa','a_json':'texto','desde_json':'cualquiera',
                    'mapear':'lista','filtrar':'lista','ordenar':'lista','claves':'lista','valores':'lista',
                    'sumar_lista':'decimal','maximo':'decimal','minimo':'decimal','absoluto':'decimal',
                    'raiz':'decimal','piso':'entero','techo':'entero','redondear':'decimal',
                    'tipo_de':'texto','leer_texto':'texto','entrada':'texto','rango':'lista',
                    'enumerar':'lista','emparejar':'lista','existe_archivo':'logico','contiene':'logico',
                    'es_nulo':'logico','es_numero':'logico','es_texto':'logico','es_lista':'logico','es_mapa':'logico',
                }
                if e.callee.nombre in ret: return ret[e.callee.nombre]
            # constructor de estructura
            if isinstance(e.callee, Identificador) and e.callee.nombre in self.structs:
                return e.callee.nombre
            return 'cualquiera'
        if isinstance(e, Obtener):
            obj_t = self._inferir_tipo(e.objeto)
            if obj_t in self.structs:
                return self.structs[obj_t].get(e.nombre, 'cualquiera')
            if e.nombre == 'longitud': return 'entero'
            return 'cualquiera'
        if isinstance(e, Indice):
            return 'cualquiera'
        if isinstance(e, Corte):
            obj_t = self._inferir_tipo(e.objeto)
            if obj_t == 'texto': return 'texto'
            return 'lista'
        if isinstance(e, PropagarExpr):
            return 'cualquiera'
        return 'cualquiera'

    def verificar(self, prog: Programa):
        # builtins
        builtins_tipos = {
            'imprimir':'funcion','mostrar':'funcion','escribir':'funcion','mostrar_linea':'funcion','leer_texto':'funcion','entrada':'funcion','longitud':'funcion','rango':'funcion','tipo_de':'funcion',
            'texto_de':'funcion','entero_de':'funcion','decimal_de':'funcion','lista_de':'funcion','mapa_de':'funcion','absoluto':'funcion','redondear':'funcion',
            'maximo':'funcion','minimo':'funcion','sumar_lista':'funcion','ordenar':'funcion','mapear':'funcion','filtrar':'funcion','reducir':'funcion','enumerar':'funcion',
            'emparejar':'funcion','algun':'funcion','todos':'funcion','cualquiera':'funcion','afirmar':'funcion','a_json':'funcion','desde_json':'funcion',
            'leer_archivo':'funcion','escribir_archivo':'funcion','existe_archivo':'funcion','dormir':'funcion','Bien':'funcion','Error':'funcion','Algo':'funcion',
            'nuevo_canal':'funcion','lanzar':'funcion','claves':'funcion','valores':'funcion','verdadero':'logico','falso':'logico','nulo':'nulo','Nada':'nulo',
            'contiene':'funcion','invertir':'funcion','concatenar':'funcion','repetir_texto':'funcion','unir':'funcion','dividir':'funcion','reemplazar':'funcion',
            'piso':'funcion','techo':'funcion','raiz':'funcion','potencia':'funcion','seno':'funcion','coseno':'funcion','tangente':'funcion',
            'sen':'funcion','cos':'funcion','tan':'funcion','log':'funcion','log10':'funcion','PI':'decimal','E':'decimal',
            'donde':'funcion','seleccionar':'funcion','tomar':'funcion','saltar':'funcion','primero':'funcion','ultimo':'funcion','plano':'funcion','unicos':'funcion','contar':'funcion',
            'afirmar_igual':'funcion','afirmar_verdadero':'funcion','afirmar_falso':'funcion','aleatorio':'funcion','mezclar':'funcion','elegir_al_azar':'funcion',
            'ahora':'funcion','pausa':'funcion','entorno':'funcion','salir':'funcion','es_nulo':'funcion','es_numero':'funcion','es_texto':'funcion','es_lista':'funcion','es_mapa':'funcion',
            'argumentos':'funcion','__args__':'lista',
            'seguro':'funcion',
            'codigo_de':'funcion','caracter_de':'funcion','es_digito':'funcion','es_letra':'funcion','es_espacio':'funcion','es_alfanumerico':'funcion',
            'contiene_texto':'funcion','empieza_con':'funcion','termina_con':'funcion','recortar':'funcion','minusculas':'funcion','mayusculas':'funcion',
        }
        for b, t in builtins_tipos.items():
            self.definir(b, t)
        # aridades de builtins comunes (min)
        aridades = {
            'longitud':1,'texto_de':1,'entero_de':1,'decimal_de':1,'lista_de':1,'mapa_de':1,
            'a_json':1,'desde_json':1,'mapear':2,'filtrar':2,'reducir':2,'sumar_lista':1,
            'claves':1,'valores':1,'tipo_de':1,'afirmar':1,'afirmar_igual':2,'contiene':2,
            'tomar':2,'saltar':2,'ordenar':1,'raiz':1,'piso':1,'techo':1,'seno':1,'coseno':1,'tangente':1,
        }
        for k,v in aridades.items():
            self.funcs[k] = (v, [], None)
        # primer paso: registrar funciones/estructuras/enums top-level
        for s in prog.sentencias:
            if isinstance(s, SentTipoAlias):
                self.type_aliases[s.nombre] = s.tipo
                self.definir(s.nombre, 'tipo')
        for s in prog.sentencias:
            if isinstance(s, SentFuncion):
                min_ar = sum(1 for p in s.params if p[2] is None)
                tipos_p = [self._norm_tipo(p[1]) for p in s.params]
                ret = self._norm_tipo(s.retorno) if s.retorno else None
                self.funcs[s.nombre] = (min_ar, tipos_p, ret)
                self.definir(s.nombre, 'funcion')
            elif isinstance(s, SentEstructura):
                campos = {}
                for n, t, _d in s.campos:
                    campos[n] = self._norm_tipo(t)
                self.structs[s.nombre] = campos
                self.definir(s.nombre, 'estructura')
            elif isinstance(s, SentEnum):
                self.enums[s.nombre] = s.variantes
                self.definir(s.nombre, 'enum')
            elif isinstance(s, SentTipoAlias):
                pass
            elif isinstance(s, SentVar):
                # tipo declarado o inferido
                t = self._norm_tipo(s.tipo_anot) if s.tipo_anot else 'desconocido'
                self.definir(s.nombre, t)
        # segundo paso
        for s in prog.sentencias:
            self._sent(s)
        return self.errores, self.advertencias

    def _sent(self, s):
        if s is None: return
        if isinstance(s, SentFuncion):
            self.push()
            for nombre, tipo_p, _d in s.params:
                self.definir(nombre, self._norm_tipo(tipo_p))
            self._ret_esperado = self._norm_tipo(s.retorno) if s.retorno else None
            for st in s.cuerpo.sentencias:
                self._sent(st)
            self._ret_esperado = None
            self.pop()
        elif isinstance(s, SentVar):
            if s.valor: self._expr(s.valor)
            t_decl = self._norm_tipo(s.tipo_anot) if s.tipo_anot else 'desconocido'
            t_real = self._inferir_tipo(s.valor) if s.valor is not None else 'nulo'
            if t_decl != 'desconocido' and t_real != 'desconocido' and not self._tipos_compatibles(t_decl, t_real):
                self.err(f"Variable '{s.nombre}': se declaró como {t_decl} pero se asigna {t_real}", s)
            final = t_decl if t_decl != 'desconocido' else t_real
            self.definir(s.nombre, final, constante=bool(getattr(s, 'constante', False)))
        elif isinstance(s, SentAsignar):
            self._expr(s.objetivo)
            self._expr(s.valor)
            # comprobar tipos en asignación simple
            if isinstance(s.objetivo, Identificador):
                if self.es_const(s.objetivo.nombre):
                    self.err(f"No se puede reasignar la constante '{s.objetivo.nombre}'", s)
                t_decl = self.tipo_de_nombre(s.objetivo.nombre)
                t_real = self._inferir_tipo(s.valor)
                if t_decl and t_decl not in ('desconocido','cualquiera') and t_real not in ('desconocido','cualquiera'):
                    if not self._tipos_compatibles(t_decl, t_real):
                        self.err(f"Asignación a '{s.objetivo.nombre}': se esperaba {t_decl} pero se asigna {t_real}", s)
        elif isinstance(s, SentExpr):
            self._expr(s.expr)
        elif isinstance(s, Bloque):
            self.push()
            for st in s.sentencias: self._sent(st)
            self.pop()
        elif isinstance(s, SentSi):
            self._expr(s.condicion)
            ct = self._inferir_tipo(s.condicion)
            if ct not in ('desconocido','cualquiera','logico','entero','nulo'):
                self.warn(f"La condición de 'si' parece {ct}; se esperaba logico", s)
            self._sent(s.entonces)
            if s.sino: self._sent(s.sino)
        elif isinstance(s, SentMientras):
            self._expr(s.condicion)
            ct = self._inferir_tipo(s.condicion)
            if ct not in ('desconocido','cualquiera','logico','entero','nulo'):
                self.warn(f"La condición de 'mientras' parece {ct}; se esperaba logico", s)
            self._sent(s.cuerpo)
        elif isinstance(s, SentPara):
            self._expr(s.iterable)
            self.push()
            it_t = self._inferir_tipo(s.iterable)
            elem_t = 'cualquiera'
            if it_t == 'texto': elem_t = 'texto'
            for n in s.nombres:
                self.definir(n, elem_t)
            for st in s.cuerpo.sentencias: self._sent(st)
            self.pop()
        elif isinstance(s, SentDevuelve):
            if s.valor: self._expr(s.valor)
            if self._ret_esperado and self._ret_esperado not in ('cualquiera','desconocido','vacio'):
                tr = self._inferir_tipo(s.valor) if s.valor is not None else 'vacio'
                if tr != 'desconocido' and not self._tipos_compatibles(self._ret_esperado, tr):
                    self.err(f"Retorno: se esperaba {self._ret_esperado} pero se devuelve {tr}", s)
            elif self._ret_esperado == 'vacio' and s.valor is not None:
                tr = self._inferir_tipo(s.valor)
                if tr not in ('vacio','desconocido','nulo'):
                    self.err(f"Retorno: la función no debe devolver valor, pero devuelve {tr}", s)
        elif isinstance(s, SentIntentar):
            self._sent(s.cuerpo)
            self.push(); self.definir(s.nombre_error)
            for st in s.atrapado.sentencias: self._sent(st)
            self.pop()
            if s.finalmente:
                for st in s.finalmente.sentencias: self._sent(st)
        elif isinstance(s, SentCoincide):
            self._expr(s.expr)
            for _pat, binding, cuerpo in s.casos:
                self.push()
                if binding: self.definir(binding)
                for st in cuerpo: self._sent(st)
                self.pop()
            if s.otro:
                self.push()
                for st in s.otro: self._sent(st)
                self.pop()
        elif isinstance(s, SentSegun):
            self._expr(s.expr)
            for _t, binding, cuerpo in s.casos:
                self.push()
                if binding: self.definir(binding)
                for st in cuerpo: self._sent(st)
                self.pop()
        elif isinstance(s, SentEstructura):
            self.definir(s.nombre, 'estructura')
            for campo_nombre, tipo_c, defv in s.campos:
                if defv: self._expr(defv)
            # métodos: verificar con 'yo' definido
            for m in s.metodos:
                self.push()
                self.definir('yo', s.nombre)
                for nombre, tipo_p, _d in m.params:
                    self.definir(nombre, self._norm_tipo(tipo_p))
                prev = self._ret_esperado
                self._ret_esperado = self._norm_tipo(m.retorno) if m.retorno else None
                for st in m.cuerpo.sentencias:
                    self._sent(st)
                self._ret_esperado = prev
                self.pop()
        elif isinstance(s, SentEnum):
            self.definir(s.nombre)
        elif isinstance(s, SentImportar):
            alias = s.alias or s.ruta.split('.')[-1]
            self.definir(alias)
        elif isinstance(s, SentDesdeImportar):
            for n in s.nombres: self.definir(n)
        elif isinstance(s, SentTipoAlias):
            self.definir(s.nombre, 'tipo')

    def _expr(self, e):
        if e is None: return
        if isinstance(e, Identificador):
            if not self.definido(e.nombre):
                self.err(f"Nombre no definido: '{e.nombre}'", e)
        elif isinstance(e, Binaria):
            self._expr(e.izq); self._expr(e.der)
            izq = self._inferir_tipo(e.izq)
            der = self._inferir_tipo(e.der)
            if e.op in ('-','*','/','%','**','<','>','<=','>='):
                for lado, t in (('izquierdo', izq), ('derecho', der)):
                    if t != 'desconocido' and not self._tipos_compatibles('decimal', t) and t not in ('cualquiera',):
                        self.warn(f"Operador '{e.op}': lado {lado} parece {t}, se esperaba número", e)
            if e.op in ('y','o'):
                for lado, t in (('izquierdo', izq), ('derecho', der)):
                    if t not in ('desconocido','cualquiera','logico'):
                        self.warn(f"Operador lógico '{e.op}': lado {lado} parece {t}", e)
        elif isinstance(e, Unaria):
            self._expr(e.der)
        elif isinstance(e, Llamada):
            # chequear aridad/tipos si es función conocida
            if isinstance(e.callee, Identificador):
                nombre = e.callee.nombre
                if nombre in self.funcs:
                    info = self.funcs[nombre]
                    min_ar = info[0] if isinstance(info, tuple) else info
                    tipos_p = info[1] if isinstance(info, tuple) and len(info) > 1 else []
                    if len(e.args) < min_ar and len(e.args) + len(e.kwargs) < min_ar:
                        self.warn(f"'{nombre}' espera al menos {min_ar} argumento(s), recibe {len(e.args)}", e.callee)
                    for i, arg in enumerate(e.args):
                        if i < len(tipos_p) and tipos_p[i] not in ('cualquiera','desconocido',''):
                            tr = self._inferir_tipo(arg)
                            if tr != 'desconocido' and not self._tipos_compatibles(tipos_p[i], tr):
                                self.warn(f"Argumento {i+1} de '{nombre}': se esperaba {tipos_p[i]}, se recibió {tr}", arg)
                # constructor de struct
                if nombre in self.structs:
                    campos = self.structs[nombre]
                    for k, v in e.kwargs:
                        if k not in campos:
                            self.err(f"Estructura '{nombre}' no tiene campo '{k}'", e.callee)
                        else:
                            tr = self._inferir_tipo(v)
                            te = campos[k]
                            if te not in ('cualquiera','desconocido') and tr not in ('desconocido','cualquiera') and not self._tipos_compatibles(te, tr):
                                self.err(f"Campo '{nombre}.{k}': se esperaba {te}, se recibió {tr}", v)
                if not self.definido(nombre):
                    self.err(f"Función o nombre no definido: '{nombre}'", e.callee)
            else:
                self._expr(e.callee)
            for a in e.args: self._expr(a)
            for _, v in e.kwargs: self._expr(v)
        elif isinstance(e, Obtener):
            self._expr(e.objeto)
        elif isinstance(e, Indice):
            self._expr(e.objeto); self._expr(e.indice)
        elif isinstance(e, Corte):
            self._expr(e.objeto)
            if e.inicio: self._expr(e.inicio)
            if e.fin: self._expr(e.fin)
            if e.paso: self._expr(e.paso)
        elif isinstance(e, ListaExpr):
            for x in e.elementos: self._expr(x)
        elif isinstance(e, ComprensionLista):
            self._expr(e.iterable)
            self.push()
            for n in e.nombres: self.definir(n)
            self._expr(e.expr)
            if e.condicion: self._expr(e.condicion)
            self.pop()
        elif isinstance(e, MapaExpr):
            for k,v in e.pares: self._expr(k); self._expr(v)
        elif isinstance(e, RangoExpr):
            self._expr(e.inicio); self._expr(e.fin)
        elif isinstance(e, LambdaExpr):
            self.push()
            for p in e.params: self.definir(p)
            if isinstance(e.cuerpo, list):
                for st in e.cuerpo: self._sent(st)
            else:
                self._expr(e.cuerpo)
            self.pop()
        elif isinstance(e, CadenaInterp):
            # intentar parsear expresiones embebidas
            for tipo, contenido in e.partes:
                if tipo == 'expr':
                    try:
                        lx = Lexer(contenido)
                        tokens = lx.tokenizar()
                        p = Parser(tokens)
                        sub = p.expresion()
                        self._expr(sub)
                    except Exception:
                        pass
        elif isinstance(e, EsperarExpr):
            self._expr(e.expr)
        elif isinstance(e, PropagarExpr):
            self._expr(e.expr)
        elif isinstance(e, (Literal,)):
            pass
# =========================
# API pública
# =========================

def parsear_codigo(codigo: str) -> Programa:
    # quitar shebang
    if codigo.startswith('#!'):
        codigo = '\n'.join(codigo.split('\n')[1:])
    lexer = Lexer(codigo)
    tokens = lexer.tokenizar()
    parser = Parser(tokens)
    return parser.parsear()


def _mostrar_error_con_fuente(codigo: str, e: ErrorGlifo, nombre: str = '<programa>'):
    lineas = codigo.splitlines()
    if e.linea and 1 <= e.linea <= len(lineas):
        linea = lineas[e.linea - 1]
        print(f"{nombre}:{e.linea}:{e.col}: {e.mensaje}", file=sys.stderr)
        print(f"  {e.linea} | {linea}", file=sys.stderr)
        print(f"    | {' ' * max(0, e.col - 1)}^", file=sys.stderr)
    else:
        print(f"{nombre}: {e.mensaje}", file=sys.stderr)


def ejecutar_codigo(codigo: str, nombre: str = '<programa>') -> Any:
    try:
        programa = parsear_codigo(codigo)
    except ErrorGlifo as e:
        _mostrar_error_con_fuente(codigo, e, nombre)
        raise
    interp = Interprete()
    interp._nombre_fuente = nombre
    interp._codigo_fuente = codigo
    try:
        resultado = interp.ejecutar(programa)
        # llamar principal si existe
        try:
            principal = interp.global_env.obtener('principal')
        except Exception:
            principal = None
        if principal is not None and (callable(principal) or isinstance(principal, FuncionGlifo)):
            args = getattr(interp, '_args_programa', [])
            try:
                return interp._llamar(principal, [args])
            except Exception:
                # compat: principal() sin argumentos
                return interp._llamar(principal, [])
        return resultado
    except ErrorGlifo as e:
        if not e.linea:
            # sin ubicación
            pass
        _mostrar_error_con_fuente(codigo, e, nombre)
        raise


# =========================
# Compilación (transpilación simple a Python) - reutiliza el evaluador para validar
# =========================

def compilar_a_python(codigo: str) -> str:
    """Compila empaquetando el fuente Glifo dentro de un ejecutor Python."""
    escaped = codigo.replace('\\', '\\\\').replace('"""', '\\"\\"\\"')
    return f"""#!/usr/bin/env python3
# Generado por Glifo {VERSION}
# Este archivo ejecuta el programa Glifo embebido.
from __future__ import annotations

FUENTE = r\"\"\"
{escaped}
\"\"\"

if __name__ == "__main__":
    import os, sys, importlib.util
    aqui = os.path.dirname(os.path.abspath(__file__))
    candidatos = [os.path.join(aqui, "glifo.py"), os.path.join(os.getcwd(), "glifo.py")]
    for c in candidatos:
        if os.path.exists(c) and os.path.abspath(c) != os.path.abspath(__file__):
            spec = importlib.util.spec_from_file_location("lumbre_rt", c)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["lumbre_rt"] = mod
            spec.loader.exec_module(mod)
            mod.ejecutar_codigo(FUENTE, __file__)
            sys.exit(0)
    print("Error: no se encontró glifo.py para ejecutar este programa.", file=sys.stderr)
    print("Ejecuta con: python3 glifo.py ejecutar programa.glf", file=sys.stderr)
    sys.exit(1)
"""


# =========================
# CLI
# =========================

BANNER = f"""Glifo {VERSION} — lenguaje de programación en español (IXTELAVAR / Zavrex Tonal)
REPL. Comandos: :salir  :ayuda  :tokens  :ast  :limpiar
"""


def uso():
    print(f"Glifo {VERSION} - lenguaje de programación en español")
    print("Empresa: IXTELAVAR S.A.S. | Rama: Zavrex Tonal / Tlaxtrelom Engine")
    print()
    print("Uso:")
    print("  glifo ejecutar <archivo.glf>      Ejecuta un programa (.glf o .lum)")
    print("  glifo verificar <archivo.glf>     Verificación estática (nombres + tipos)")
    print("  glifo probar <archivo.glf>        Ejecuta funciones prueba_* / prueba \"...\"")
    print("  glifo repl                        REPL interactivo")
    print("  glifo nuevo <archivo.glf>         Crea un archivo Glifo base")
    print("  glifo ast <archivo.glf>           Muestra el AST (depuración)")
    print("  glifo tokens <archivo.glf>        Muestra tokens (depuración)")
    print("  glifo compilar <archivo.glf>      Empaqueta a ejecutable Python (bootstrap)")
    print("  glifo version                     Muestra la versión")
    print("  glifo ayuda                       Muestra esta ayuda")


def cmd_ejecutar(ruta: str, args_programa: Optional[list[str]] = None) -> int:
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            codigo = f.read()
        try:
            programa = parsear_codigo(codigo)
        except ErrorGlifo as e:
            _mostrar_error_con_fuente(codigo, e, ruta)
            raise
        interp = Interprete()
        interp._nombre_fuente = ruta
        interp._codigo_fuente = codigo
        interp._args_programa = args_programa or []
        interp.global_env.definir('__args__', interp._args_programa)
        interp.global_env.definir('argumentos', lambda: list(interp._args_programa))
        try:
            interp.ejecutar(programa)
            try:
                principal = interp.global_env.obtener('principal')
            except Exception:
                principal = None
            if principal is not None and (callable(principal) or isinstance(principal, FuncionGlifo)):
                try:
                    interp._llamar(principal, [interp._args_programa])
                except Exception:
                    interp._llamar(principal, [])
        except ErrorGlifo as e:
            _mostrar_error_con_fuente(codigo, e, ruta)
            raise
        return 0
    except ErrorGlifo:
        return 1
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else 0
    except Exception:
        traceback.print_exc()
        return 1


def cmd_compilar(ruta: str) -> int:
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            codigo = f.read()
        # validar parseo
        parsear_codigo(codigo)
        py = compilar_a_python(codigo)
        base, _ = os.path.splitext(ruta)
        salida = base + '.py'
        with open(salida, 'w', encoding='utf-8') as f:
            f.write(py)
        print(f"Compilado: {ruta} -> {salida}")
        return 0
    except ErrorGlifo as e:
        print(e, file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 1


def cmd_probar(ruta: str) -> int:
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            codigo = f.read()
        programa = parsear_codigo(codigo)
        interp = Interprete()
        interp.ejecutar(programa)
        pruebas = [(n, v) for n, v in interp.global_env.valores.items()
                   if n.startswith('prueba_') and (callable(v) or isinstance(v, FuncionGlifo))]
        pruebas.sort(key=lambda x: x[0])
        total = ok = fallos = 0
        for nombre, fn in pruebas:
            total += 1
            try:
                interp._llamar(fn, [])
                ok += 1
                print(f"  [OK] {nombre}")
            except Exception as e:
                fallos += 1
                msg = e.mensaje if isinstance(e, ErrorGlifo) else str(e)
                print(f"  [FALLO] {nombre}: {msg}")
        print(f"\nPruebas: {ok}/{total} pasaron, {fallos} fallaron")
        return 0 if fallos == 0 else 1
    except ErrorGlifo as e:
        print(e, file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 1


def cmd_ast(ruta: str) -> int:
    with open(ruta, 'r', encoding='utf-8') as f:
        codigo = f.read()
    prog = parsear_codigo(codigo)
    _imprimir_ast(prog)
    return 0


def _imprimir_ast(nodo, indent=0):
    sp = '  ' * indent
    if isinstance(nodo, list):
        for x in nodo:
            _imprimir_ast(x, indent)
        return
    if not isinstance(nodo, Nodo):
        print(f"{sp}{nodo!r}")
        return
    nombre = type(nodo).__name__
    campos = [(k, v) for k, v in vars(nodo).items()]
    simples = [(k, v) for k, v in campos if not isinstance(v, (Nodo, list))]
    complejos = [(k, v) for k, v in campos if isinstance(v, (Nodo, list))]
    info = ' '.join(f"{k}={v!r}" for k, v in simples)
    print(f"{sp}{nombre} {info}")
    for k, v in complejos:
        print(f"{sp}  {k}:")
        _imprimir_ast(v, indent + 2)


def cmd_tokens(ruta: str) -> int:
    with open(ruta, 'r', encoding='utf-8') as f:
        codigo = f.read()
    if codigo.startswith('#!'):
        codigo = '\n'.join(codigo.split('\n')[1:])
    for t in Lexer(codigo).tokenizar():
        print(f"{t.linea:4}:{t.col:<3} {t.tipo:<16} {t.valor!r}")
    return 0


def cmd_verificar(ruta: str) -> int:
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            codigo = f.read()
        prog = parsear_codigo(codigo)
        v = Verificador()
        errores, advertencias = v.verificar(prog)
        for a in advertencias:
            print(f"advertencia: {a}")
        for e in errores:
            print(f"error: {e}")
        if errores:
            print(f"\nVerificación: {len(errores)} error(es), {len(advertencias)} advertencia(s)")
            return 1
        if advertencias:
            print(f"Verificación OK: {len(advertencias)} advertencia(s)")
        else:
            print("Verificación OK: sin errores ni advertencias de tipos/nombres")
        return 0
    except ErrorGlifo as e:
        print(e, file=sys.stderr)
        return 1


def cmd_nuevo(nombre: str) -> int:
    if not nombre.endswith('.glf') and not nombre.endswith('.lum'):
        nombre += '.glf'
    if os.path.exists(nombre):
        print(f"Ya existe: {nombre}", file=sys.stderr)
        return 1
    plantilla = r'''// {nombre}
// Creado con Glifo

función principal() {
    escribir("Hola desde Glifo")
}
'''.replace('{nombre}', os.path.basename(nombre))
    with open(nombre, 'w', encoding='utf-8') as f:
        f.write(plantilla)
    print(f"Creado: {nombre}")
    print(f"Siguiente paso: glifo ejecutar {nombre}")
    return 0


def cmd_repl() -> int:
    print(BANNER)
    interp = Interprete()
    buffer: list[str] = []
    pendientes = 0
    while True:
        try:
            prompt = '... ' if pendientes > 0 else 'glifo> '
            linea = input(prompt)
        except EOFError:
            print(); break
        except KeyboardInterrupt:
            print()
            buffer = []; pendientes = 0
            continue

        if not buffer:
            cmd = linea.strip()
            if cmd in (':salir', ':q', ':exit'): break
            if cmd in (':ayuda', ':help'):
                print("Comandos: :salir :ayuda :tokens <src> :ast <src> :limpiar")
                continue
            if cmd == ':limpiar':
                buffer = []; pendientes = 0; continue
            if cmd == '': continue

        buffer.append(linea)
        src = '\n'.join(buffer)
        pendientes = src.count('{') - src.count('}') + src.count('(') - src.count(')') + src.count('[') - src.count(']')
        if pendientes <= 0:
            buffer = []; pendientes = 0
            try:
                prog = parsear_codigo(src)
                res = None
                for s in prog.sentencias:
                    res = interp.ejecutar_sent(s, interp.global_env)
                # si era una sola expresión, mostrar valor
                if len(prog.sentencias) == 1 and isinstance(prog.sentencias[0], SentExpr) and res is not None:
                    print(repr(res))
            except ErrorGlifo as e:
                print(e)
            except Exception:
                traceback.print_exc()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        uso(); return 0
    cmd = argv[1]
    if cmd in ('ejecutar', 'run', 'correr'):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_ejecutar(argv[2], argv[3:])
    if cmd in ('compilar', 'build', 'transpilar'):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_compilar(argv[2])
    if cmd in ('probar', 'test', 'pruebas'):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_probar(argv[2])
    if cmd in ('verificar', 'check', 'revisar'):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_verificar(argv[2])
    if cmd in ('ast',):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_ast(argv[2])
    if cmd in ('tokens',):
        if len(argv) < 3: print('Falta el archivo .glf/.lum'); return 1
        return cmd_tokens(argv[2])
    if cmd in ('repl', 'interactivo', 'consola'):
        return cmd_repl()
    if cmd in ('version', '--version', '-v'):
        print(f'Glifo {VERSION}'); return 0
    if cmd in ('nuevo', 'new', 'init'):
        nombre = argv[2] if len(argv) > 2 else 'hola.glf'
        return cmd_nuevo(nombre)
    if cmd in ('ayuda', '-h', '--help', 'help'):
        uso(); return 0
    if (cmd.endswith('.glf') or cmd.endswith('.lum')) and os.path.exists(cmd):
        return cmd_ejecutar(cmd, argv[2:])
    uso(); return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
