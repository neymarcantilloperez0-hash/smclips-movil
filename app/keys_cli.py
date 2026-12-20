#!/usr/bin/env python3
"""Keys de SmClips desde Termux (sin abrir la app).

    python keys_cli.py crear "Nombre" [dias]     crea una key (dias vacío o 0 = sin vencimiento)
    python keys_cli.py listar                    muestra todas
    python keys_cli.py revocar <nombre|id>       le cierra el acceso
    python keys_cli.py activar <nombre|id>       lo contrario
    python keys_cli.py renovar <nombre|id> [dias]  vence en N días desde hoy (30 por defecto)
    python keys_cli.py borrar <nombre|id>
    python keys_cli.py contar                    imprime cuántas keys hay

Escribe en el mismo archivo que usa el panel Admin (data/admin_keys.json); el servidor lo lee en cada petición,
así que no hace falta reiniciarlo.
"""
import json
import os
import secrets
import sys
import time
import uuid
from pathlib import Path

DATA = Path(os.environ.get("CH_DATA") or (Path(__file__).resolve().parent / "data"))
FILE = DATA / "admin_keys.json"


def load():
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            d.setdefault("keys", {})
            return d
    except Exception:
        pass
    return {"keys": {}, "message": None, "apk": None}


def save(d):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, FILE)


def gen_key():
    al = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # igual que el panel: sin O/0/I/1
    g = lambda: "".join(secrets.choice(al) for _ in range(4))
    return f"SM-{g()}-{g()}-{g()}"


def find(d, ref):
    ref = (ref or "").strip()
    keys = d["keys"]
    if ref in keys:
        return ref
    hits = [k for k, r in keys.items() if (r.get("name") or "").strip().lower() == ref.lower() or r.get("key") == ref]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        sys.exit("Hay varias keys con ese nombre; usa el id (mira con: listar).")
    sys.exit("No encontré esa key. Mira los nombres con: listar")


def fecha(ts):
    return time.strftime("%d/%m/%Y", time.localtime(ts)) if ts else "sin vencimiento"


def days_arg(v):
    try:
        return max(0.0, float(v))
    except Exception:
        sys.exit("Los días deben ser un número (ej. 30).")


def main(a):
    if not a:
        sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    d = load()
    if cmd == "contar":
        print(len(d["keys"]))
    elif cmd == "crear":
        if not rest or not rest[0].strip():
            sys.exit('Falta el nombre. Ejemplo: smclipsm key "Streamer Uno" 30')
        name = rest[0].strip()[:60]
        days = days_arg(rest[1]) if len(rest) > 1 else 0
        kid, key = uuid.uuid4().hex[:10], gen_key()
        d["keys"][kid] = {"key": key, "name": name, "created": time.time(),
                          "expires": (time.time() + days * 86400) if days > 0 else None,
                          "revoked": False, "clips": 0, "analyses": 0}
        save(d)
        print(f"Key de {name}:  {key}")
        print(f"Vence: {fecha(d['keys'][kid]['expires'])}")
    elif cmd == "listar":
        if not d["keys"]:
            print("Todavía no hay keys. Crea una con: smclipsm key \"Nombre\" 30")
        now = time.time()
        for kid, r in d["keys"].items():
            est = "REVOCADA" if r.get("revoked") else ("VENCIDA" if r.get("expires") and now > r["expires"] else "activa")
            print(f"{r.get('name','(sin nombre)')}  [{est}]\n   {r.get('key')}   vence: {fecha(r.get('expires'))}   clips: {r.get('clips',0)}   id: {kid}")
    elif cmd in ("revocar", "activar", "borrar", "renovar"):
        if not rest:
            sys.exit("Falta el nombre o el id de la key.")
        kid = find(d, rest[0])
        name = d["keys"][kid].get("name")
        if cmd == "revocar":
            d["keys"][kid]["revoked"] = True
            print(f"Revocada: {name}. Ya no puede entrar.")
        elif cmd == "activar":
            d["keys"][kid]["revoked"] = False
            print(f"Activada: {name}.")
        elif cmd == "renovar":
            days = days_arg(rest[1]) if len(rest) > 1 else 30
            d["keys"][kid]["expires"] = (time.time() + days * 86400) if days > 0 else None
            d["keys"][kid]["revoked"] = False
            print(f"Renovada: {name}. Vence: {fecha(d['keys'][kid]['expires'])}")
        else:
            del d["keys"][kid]
            print(f"Borrada: {name}.")
        save(d)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
