"""Consulta Ollama o registra respuestas manuales con una caché reproducible."""

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter
from typing import Optional
from urllib.error import URLError
from urllib.request import Request, urlopen

DIRECTORIO_CACHE = Path(__file__).resolve().parents[1] / ".llm_cache"


@dataclass(frozen=True)
class ConfiguracionLLM:
    proveedor: str = "ollama"
    modelo: str = "qwen2.5:3b"
    temperatura: float = 0.0
    semilla: int = 0
    limite_tokens: Optional[int] = None


@dataclass(frozen=True)
class Consulta:
    respuesta: Optional[str]
    segundos_originales: Optional[float]
    desde_cache: bool
    error: Optional[str] = None


def consultar(
    instruccion: str,
    configuracion: ConfiguracionLLM,
    directorio: Path = DIRECTORIO_CACHE,
) -> Consulta:
    datos = {**asdict(configuracion), "instruccion": instruccion}
    if configuracion.limite_tokens is None:
        datos.pop("limite_tokens")
    clave = sha256(json.dumps(datos, sort_keys=True).encode("utf-8")).hexdigest()
    ruta = directorio / f"{clave}.json"
    if ruta.is_file():
        registro = json.loads(ruta.read_text(encoding="utf-8"))
        return Consulta(registro["respuesta"], registro["segundos_originales"], True)

    segundos = None
    if configuracion.proveedor == "manual":
        print(instruccion, file=sys.stderr)
        try:
            print("Pega la respuesta del modelo en una línea: ", end="", file=sys.stderr)
            respuesta = input()
        except EOFError:
            return Consulta(None, None, False, "No se recibió una respuesta manual.")
    elif configuracion.proveedor == "ollama":
        opciones = {"temperature": configuracion.temperatura, "seed": configuracion.semilla}
        if configuracion.limite_tokens is not None:
            opciones["num_predict"] = configuracion.limite_tokens
        peticion = Request(
            "http://127.0.0.1:11434/api/generate",
            data=json.dumps({
                "model": configuracion.modelo,
                "prompt": instruccion,
                "stream": False,
                "format": "json",
                "options": opciones,
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        inicio = perf_counter()
        try:
            with urlopen(peticion, timeout=120) as conexion:
                respuesta = json.load(conexion)["response"]
            if not isinstance(respuesta, str):
                raise ValueError("Ollama no devolvió texto.")
        except (URLError, OSError, ValueError, KeyError, TypeError) as error:
            return Consulta(None, perf_counter() - inicio, False, str(error))
        segundos = perf_counter() - inicio
    else:
        raise ValueError("Proveedor desconocido.")

    datos.update(respuesta=respuesta, segundos_originales=segundos)
    directorio.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=directorio, delete=False
    ) as archivo:
        temporal = Path(archivo.name)
        try:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
            archivo.close()
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)
    return Consulta(respuesta, segundos, False)
