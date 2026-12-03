"""Pydantic: validación de entradas de la API de ingeniería."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator


class DatosSumidero(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    abscisa_m: float = Field(ge=0)
    costado: Literal['IZQ', 'DER']
    cota_rejilla_m: float
    desplazamiento_m: float | None = Field(default=None, ge=0)
    cota_rasante_reportada_m: float | None = None
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class DatosVia(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    paso_m: float | None = Field(default=None, gt=0)
    ancho_izq_m: float = Field(gt=0, le=50)
    ancho_der_m: float = Field(gt=0, le=50)
    bombeo_pct: float = Field(default=2.0, ge=0, le=30)
    tipo_pendiente: Literal['dos_aguas', 'derecha', 'izquierda'] = 'dos_aguas'
    asfalto_m: float = Field(default=0.08, ge=0, le=2)
    base_m: float = Field(default=0.80, ge=0, le=3)
    subbase_m: float = Field(default=0, ge=0, le=3)
    rajon_m: float = Field(default=0, ge=0, le=3)
    incremento_suministro_pct: float = Field(default=0, ge=0, le=100)
    pendiente_minima_pct: float = Field(default=0, ge=0, le=30)
    sumideros: list[DatosSumidero] = Field(default_factory=list, max_length=100)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class PozoEntrada(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    abscisa_m: float = Field(ge=0, le=1000000)
    cota_rasante_m: float
    cota_lomo_exterior_m: float
    cota_batea_exterior_m: float
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class TramoEntrada(BaseModel):
    inicio: PozoEntrada
    fin: PozoEntrada
    material: Literal['PVC', 'CONCRETO'] = 'PVC'
    red: Literal['PLUVIAL', 'RESIDUAL'] = 'PLUVIAL'
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class CruceEntrada(BaseModel):
    tramo: int = Field(ge=1, le=200)
    abscisa_m: float
    servicio: str = Field(min_length=1, max_length=80)
    cota_superior_m: float
    cota_inferior_m: float
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    @model_validator(mode='before')
    @classmethod
    def desde_diametro(cls, valores):
        if not isinstance(valores, dict) or 'diametro_exterior_pulg' not in valores:
            return valores
        from app.formularios import crear_interferencias_desde_filas
        from dataclasses import asdict
        if 'cota_inferior_m' in valores:
            raise ValueError('Introduce diámetro o cota inferior, no ambos.')
        fila = {'tramo': valores.get('tramo'), 'abscisa': valores.get('abscisa_m'),
                'servicio': valores.get('servicio'), 'otro': valores.get('otro'),
                'superior': valores.get('cota_superior_m'), 'diametro': valores.get('diametro_exterior_pulg')}
        return asdict(crear_interferencias_desde_filas([fila])[0])


class ParametrosZanjaEntrada(BaseModel):
    sobreancho_total_m: float = Field(default=0.60, ge=0, le=10)
    cama_triturado_m: float = Field(default=0.10, ge=0, le=3)
    longitud_efectiva_tubo_m: float = Field(default=5.85, gt=0, le=50)
    base_m: float = Field(default=0.80, ge=0, le=3)
    asfalto_m: float = Field(default=0.08, ge=0, le=2)
    subbase_m: float = Field(default=0, ge=0, le=3)
    rajon_m: float = Field(default=0, ge=0, le=3)
    incremento_suministro_pct: float = Field(default=0, ge=0, le=100)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class DatosRed(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    tramos: list[TramoEntrada] = Field(min_length=1, max_length=200)
    parametros: ParametrosZanjaEntrada = Field(default_factory=ParametrosZanjaEntrada)
    interferencias: list[CruceEntrada] = Field(default_factory=list, max_length=100)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


    @model_validator(mode='after')
    def validar_continuidad(self):
        # Compatibilidad con V11/V12: identidad, abscisa y rasante comunes.
        vistos = {self.tramos[0].inicio.nombre.strip().casefold()}
        for i, t in enumerate(self.tramos):
            if not t.inicio.nombre.strip() or not t.fin.nombre.strip():
                raise ValueError('Cada pozo necesita nombre.')
            if t.fin.abscisa_m <= t.inicio.abscisa_m:
                raise ValueError(f'Tramo {i+1}: abscisas estrictamente crecientes.')
            nombre = t.fin.nombre.strip().casefold()
            if nombre in vistos:
                raise ValueError(f'Pozo repetido: {t.fin.nombre}. Usa una ficha por pozo.')
            vistos.add(nombre)
            if i:
                anterior = self.tramos[i-1].fin
                if (anterior.nombre.strip().casefold() != t.inicio.nombre.strip().casefold()
                    or anterior.abscisa_m != t.inicio.abscisa_m
                    or anterior.cota_rasante_m != t.inicio.cota_rasante_m):
                    raise ValueError(f'Tramos {i} y {i+1}: el pozo compartido debe tener el mismo nombre, abscisa y rasante; sus conexiones pueden ser distintas.')
        return self


class FichaPozo(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    abscisa: float = Field(ge=0, le=1000000)
    rasante: float
    lomo_entrada: float | None = None
    lomo_salida: float | None = None
    batea_entrada: float | None = None
    batea_salida: float | None = None
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class FichaTramo(BaseModel):
    material: Literal['PVC', 'CONCRETO'] = 'PVC'
    red: Literal['PLUVIAL', 'RESIDUAL'] = 'PLUVIAL'
    # Sin diámetro solo se admiten las dos bateas explícitas (historial anterior).
    diametro_exterior_pulg: float | None = Field(default=None, gt=0)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class RedPorPozos(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    pozos: list[FichaPozo] = Field(min_length=2, max_length=201)
    conexiones: list[FichaTramo] = Field(min_length=1, max_length=200)
    parametros: ParametrosZanjaEntrada = Field(default_factory=ParametrosZanjaEntrada)
    interferencias: list[CruceEntrada] = Field(default_factory=list, max_length=100)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    def a_tramos(self) -> DatosRed:
        # Reutiliza EXACTAMENTE el conversor del formulario Flet V10.9.
        from app.formularios import crear_tramos_desde_pozos
        from dataclasses import asdict
        if len(self.conexiones) != len(self.pozos)-1:
            raise ValueError('Debe existir un tramo por cada par de pozos consecutivos.')
        for i, p in enumerate(self.pozos):
            if i == 0 and (p.lomo_entrada is not None or p.batea_entrada is not None):
                raise ValueError('El pozo inicial solo tiene conexión de salida.')
            if i == len(self.pozos)-1 and (p.lomo_salida is not None or p.batea_salida is not None):
                raise ValueError('El último pozo solo tiene conexión de entrada.')
        for i, c in enumerate(self.conexiones):
            a, b = self.pozos[i:i+2]
            if c.diametro_exterior_pulg is not None and (a.batea_salida is not None or b.batea_entrada is not None):
                raise ValueError(f'Tramo {i+1}: usa diámetro exterior o bateas medidas, no ambos.')
        tramos = crear_tramos_desde_pozos([p.model_dump(exclude_none=True) for p in self.pozos],
                                         [c.model_dump(exclude_none=True) for c in self.conexiones])
        salida = []
        for t in tramos:
            d = asdict(t)
            d['inicio'].pop('conexion'); d['fin'].pop('conexion')
            salida.append(d)
        return DatosRed(nombre=self.nombre, tramos=salida, parametros=self.parametros,
                        interferencias=self.interferencias)


class EditarCalculo(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    datos: dict = Field(default_factory=dict)
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class SeleccionLaminas(BaseModel):
    archivos: list[str] = Field(default_factory=list, max_length=400)
    estaciones: list[int] = Field(default_factory=list, max_length=400)
    formato: Literal['pdf','zip'] = 'pdf'
    model_config = ConfigDict(extra='forbid')
