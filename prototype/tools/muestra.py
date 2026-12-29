"""Copies the finished models to the test map (muestra.html) and lists them.

Run it whenever a model is new or has changed:  python3 tools/muestra.py
"""
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "..", "art", "models")
OUT = os.path.join(HERE, "..", "public", "muestra")

# Section, then its models: file, label and options. A file that does not exist yet is skipped.
# split: every piece goes on a table. floor: the pieces stand on the floor instead.
# clips: movements that several people share. wear: worn by the father. home: a building one should be able to enter; its open
# version, casa_x_abierta, takes its place as soon as it exists.
NEIGHBOUR = {"clips": "vecinos_clips"}
INFECTED = {"clips": "infectados_clips"}
CATALOG = [
    ("Objetos", [("armas", "", {"split": True}), ("tienda_parodias", "", {"split": True}), ("objetos", "", {"split": True}), ("colombianos", "", {"split": True}), ("comida", "", {"split": True})]),
    ("Gente", [("ropa", "El papá con la ropa", {"wear": True}), ("padre", "El papá", {}), ("lucia", "Lucía", {}),
               ("dona_rosa", "Doña Rosa", NEIGHBOUR), ("don_hernando", "Don Hernando", NEIGHBOUR), ("don_alvaro", "Don Álvaro", NEIGHBOUR),
               ("vecino_camiseta", "El de la camiseta", NEIGHBOUR), ("vecina_cartera", "La señora de la cartera", NEIGHBOUR),
               ("domiciliario", "Domiciliario", NEIGHBOUR), ("peaton_a", "Peatón", NEIGHBOUR), ("peaton_b", "Peatona", NEIGHBOUR),
               ("peaton_c", "Peatón", NEIGHBOUR), ("perro", "El perro", {}), ("infectado_ruana", "Señor de las arepas", INFECTED),
               ("infectado_hincha", "Infectado de amarillo", INFECTED), ("infectado_senora", "Infectada", INFECTED)]),
    ("Vehículos", [("taxi", "Taxi", {}), ("moto_ns", "Pulsera 200", {}), ("moto", "Moto", {}), ("moto_negra", "Moto negra", {}), ("moto_domicilios", "Moto de domicilios", {}), ("casco", "Casco", {}),
                   ("bicicleta", "Bicicleta", {}), ("sedan", "Sedán", {}), ("compacto", "Compacto", {}),
                   ("camioneta", "Camioneta", {}), ("buseta_azul", "Buseta azul, Día 23", {}), ("buseta_azul_centro", "Buseta azul, Día 0", {}), ("bus_azul", "Bus azul, Día 23", {}), ("bus_azul_centro", "Bus azul, Día 0", {}),
                   ("bus_articulado", "Bus rojo", {})]),
    ("Calle y negocios", [("carrito_arepas", "Carrito de arepas", {}), ("carrito_dulces", "", {"split": True, "floor": True}),
                          ("paradero", "Paradero", {}), ("telefono", "Teléfono público", {}), ("poste", "Poste", {}),
                          ("tienda_barrio", "Tienda de barrio", {}), ("callejero", "", {"split": True, "floor": True}),
                          ("tienda", "", {"split": True, "floor": True}), ("calle", "", {"split": True, "floor": True})]),
    ("Casas", [("casa_candelaria", "Casa azul", {"home": True}), ("casa_terracota", "Tienda", {"home": True}),
               ("casa_blanca", "Casa blanca", {"home": True}), ("casa_verde", "Panadería", {"home": True}),
               ("casa_ocre", "Casa ocre", {"home": True}), ("casa_candelaria_b", "Casa azul, la otra", {"home": True})]),
    ("La torre", [("torre_fachada", "Fachada", {"tower": True}), ("torre", "Interior", {"tower": True}),
                  ("apartamento", "Apartamento 502", {"tower": True}), ("apto_501", "Apartamento 501", {"tower": True}), ("apto_503", "Apartamento 503", {"tower": True}), ("monserrate", "Monserrate", {"far": True})]),
]
# Kept only for comparison or for rendering.
OLD = {"taxi_v1", "zombie_ruana_rest", "zombie_ruana", "zombie_hincha", "zombie_senora", "vecinos_clips", "infectados_clips"}


def bring(name):
    """Copies a model if it has changed; returns when it was made."""
    source, target = os.path.join(MODELS, name + ".glb"), os.path.join(OUT, name + ".glb")
    stamp = int(os.path.getmtime(source))
    if not os.path.exists(target) or int(os.path.getmtime(target)) != stamp:
        shutil.copy2(source, target)
    return stamp


def main():
    os.makedirs(OUT, exist_ok=True)
    sections, listed = [], set()
    for title, models in CATALOG:
        rows = []
        for name, label, options in models:
            if options.get("home") and os.path.exists(os.path.join(MODELS, name + "_abierta.glb")):
                name, options = name + "_abierta", {**options, "rooms": True}
            if not os.path.exists(os.path.join(MODELS, name + ".glb")):
                continue
            stamp = bring(name)
            if "clips" in options:
                options = {**options, "clips": f"{options['clips']}.glb?{bring(options['clips'])}"}
            listed.add(name + ".glb")
            rows.append({"file": f"{name}.glb?{stamp}", "label": label, **options})
        if rows:
            sections.append({"title": title, "models": rows})
    with open(os.path.join(OUT, "list.json"), "w") as out:
        json.dump(sections, out, ensure_ascii=False, indent=1)
    known = {name + end + ".glb" for _, models in CATALOG for name, _, _ in models for end in ("", "_abierta")}
    others = sorted(f for f in os.listdir(MODELS) if f.endswith(".glb") and f not in known and f[:-4] not in OLD)
    print(len(listed), "models listed; not in the catalog:", ", ".join(others) or "none")


main()
