# verify_glb.py — parse a GLB's JSON chunk and report what actually rode along.
# Usage: python3 verify_glb.py <file.glb>
import json, struct, sys, collections
p = sys.argv[1]
data = open(p, "rb").read()
magic, ver, length = struct.unpack("<III", data[:12])
assert magic == 0x46546C67, "not a GLB"
clen, ctype = struct.unpack("<II", data[12:20])
g = json.loads(data[20:20+clen])
print(f"file {p} bytes={len(data)} gltf_version={g['asset']['version']} generator={g['asset'].get('generator')}")
print("extensionsUsed", g.get("extensionsUsed"))
nodes = g.get("nodes", [])
tagged = [n for n in nodes if (n.get("extras") or {}).get("bf_feel")]
print(f"nodes={len(nodes)} tagged_bf_feel={len(tagged)} meshes={len(g.get('meshes',[]))} materials={len(g.get('materials',[]))} animations={len(g.get('animations',[]))}")
for n in nodes:
    ex = n.get("extras") or {}
    print(f"  node {n.get('name')} mesh={n.get('mesh')} component={ex.get('bf_component')} feel={ex.get('bf_feel')} recipe={ex.get('bf_recipe')} owner={ex.get('bf_owner')}")
attrs = collections.Counter()
lo, hi, verts, tris = [1e9]*3, [-1e9]*3, 0, 0
# node transforms here are identity (parts baked at origin); still apply translation if present
mesh_node_t = {}
for n in nodes:
    if "mesh" in n:
        mesh_node_t[n["mesh"]] = n.get("translation", [0, 0, 0])
for mi, m in enumerate(g.get("meshes", [])):
    for prim in m["primitives"]:
        for a in prim["attributes"]:
            attrs[a] += 1
        acc = g["accessors"][prim["attributes"]["POSITION"]]
        verts += acc["count"]
        if "indices" in prim:
            tris += g["accessors"][prim["indices"]]["count"] // 3
        t = mesh_node_t.get(mi, [0, 0, 0])
        for i in range(3):
            lo[i] = min(lo[i], acc["min"][i] + t[i]); hi[i] = max(hi[i], acc["max"][i] + t[i])
print("primitive attributes:", dict(attrs))
print(f"verts={verts} tris~={tris}")
print(f"bbox_gltf_yup_m min={[round(x,3) for x in lo]} max={[round(x,3) for x in hi]} size={[round(hi[i]-lo[i],3) for i in range(3)]}")
for m in g.get("materials", []):
    pbr = m.get("pbrMetallicRoughness", {})
    print(f"  material {m.get('name')} baseColorFactor={pbr.get('baseColorFactor')} emissive={m.get('emissiveFactor')} rough={pbr.get('roughnessFactor')} alpha={m.get('alphaMode')}")
feels = collections.Counter((n.get("extras") or {}).get("bf_feel") for n in tagged)
print("feels:", dict(feels))
