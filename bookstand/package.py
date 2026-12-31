import zipfile
import json
import numpy as np


# Print bed of the target printer, in mm, and the usual corner of the stand on it.
BED = 256
CORNER = 45, 30


def place(v):
    """Keep the usual position, or centre a stand that would leave the bed."""
    low, high = v[:, :2].min(axis=0), v[:, :2].max(axis=0)
    if max(high + CORNER) <= BED - 5:
        return CORNER
    return np.round((BED - low - high) / 2, 2)


def package(path, body, accent):
    """Write the body and, when there is a logo, its inlay as a second part."""
    v, f = body
    parts = [(1, "Stand", v, f)]
    if accent:
        parts.append((2, "Monogram", *accent))
    components = "".join(f'<component objectid="{i}"/>' for i, *_ in parts)
    x, y = place(v)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        z.writestr(
            "[Content_Types].xml",
            """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/octet-stream"/></Types>""",
        )
        z.writestr(
            "_rels/.rels",
            """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>""",
        )
        settings = '<config><object id="3"><metadata key="name" value="Officina Falesiana"/><metadata key="extruder" value="1"/>'
        with z.open("3D/3dmodel.model", "w") as stream:

            def emit(s):
                stream.write(s.encode())

            emit("""<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
    <metadata name="Application">BookStand</metadata>
    <metadata name="BambuStudio:3mfVersion">1</metadata>
    <resources><basematerials id="4"><base name="Blue" displaycolor="#5188AD"/><base name="Warm ivory" displaycolor="#FFDFA0"/></basematerials>""")
            for i, name, xyz, faces in parts:
                settings += f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{name}"/><metadata key="extruder" value="{i}"/></part>'
                emit(
                    f'<object id="{i}" type="model" name="{name}" pid="4" pindex="{i - 1}"><mesh><vertices>\n'
                )
                for j in range(0, len(xyz), 20000):
                    emit(
                        "".join(
                            '<vertex x="%.9g" y="%.9g" z="%.9g"/>\n' % tuple(r)
                            for r in xyz[j : j + 20000].tolist()
                        )
                    )
                emit("</vertices><triangles>\n")
                for j in range(0, len(faces), 20000):
                    emit(
                        "".join(
                            '<triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(r)
                            for r in faces[j : j + 20000].tolist()
                        )
                    )
                emit("</triangles></mesh></object>")
            emit(
                f"""<object id="3" type="model" name="Falesiana"><components>{components}</components></object></resources><build><item objectid="3" transform="1 0 0 0 1 0 0 0 1 {x:g} {y:g} 0"/></build></model>"""
            )
        z.writestr(
            "Metadata/model_settings.config",
            settings
            + '</object><plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="3"/><metadata key="instance_id" value="0"/></model_instance></plate></config>',
        )
        z.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                dict(
                    filament_colour=["#5188AD", "#FFDFA0"],
                    filament_type=["PLA", "PLA"],
                    filament_settings_id=["Generic PLA", "Generic PLA"],
                    layer_height="0.2",
                    enable_prime_tower="1",
                )
            ),
        )
