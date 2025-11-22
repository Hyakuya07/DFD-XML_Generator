# dfd_xml_generator.py
import re
from xml.sax.saxutils import escape

def make_drawio_xml(external_entities, processes, data_stores, data_flows):
    cell_id = 2
    cells = []
    id_map = {}

    x_entity = 20
    x_process = 320
    x_store = 620
    gap_y = 100

    # ---------- Legend Box Generation ----------
    legend_lines = ["Legend — Data Flows"]
    legend_lines += [f"{i+1}. {df}" for i, df in enumerate(data_flows)]

    legend_text = "<div>" + "<br/>".join(escape(l) for l in legend_lines) + "</div>"

    legend_id = str(cell_id)
    cell_id += 1

    legend_style = "whiteSpace=wrap;html=1;shape=rectangle;rounded=1;fillColor=#f7f7f7;strokeWidth=1;"

    # Auto-size height based on ~22px per line
    legend_height = 30 + len(legend_lines) * 22

    cells.append((
        legend_id,
        legend_text,
        legend_style,
        900,   # x position (right side)
        40,    # y position
        260,   # width
        legend_height
    ))

    # ----- External Entities -----
    for i, e in enumerate(external_entities):
        cid = str(cell_id)
        id_map[e] = cid
        style = "rounded=0;whiteSpace=wrap;html=1;"
        cells.append((cid, e, style, x_entity, 40 + i * gap_y, 140, 60))
        cell_id += 1

    # ----- Processes -----
    for i, p in enumerate(processes):
        cid = str(cell_id)
        id_map[p] = cid
        style = "ellipse;whiteSpace=wrap;html=1;"
        cells.append((cid, p, style, x_process, 40 + i * gap_y, 140, 80))
        cell_id += 1

    # ----- Data Stores -----
    for i, s in enumerate(data_stores):
        cid = str(cell_id)
        id_map[s] = cid
        style = "shape=datastore;whiteSpace=wrap;html=1;"
        cells.append((cid, s, style, x_store, 40 + i * gap_y, 140, 60))
        cell_id += 1

    # ================================================
    # NEW: automatically number DFs (1,2,3...)
    # AND group edges by (source, target)
    # ================================================
    edge_groups = {}
    df_counter = 1

    for f in data_flows:
        # Extract pure flow "A → B → C"
        txt = f.strip()

        # If Gemini accidentally numbers it, strip it
        m = re.match(r"(\d+)\.\s*(.*)", txt)
        if m:
            txt = m.group(2)

        parts = [p.strip() for p in txt.split("→")]
        if len(parts) != 3:
            continue

        src, proc, tgt = parts
        df_num = str(df_counter)
        df_counter += 1

        # Ensure nodes exist
        for name in (src, proc, tgt):
            if name not in id_map:
                cid = str(cell_id)
                id_map[name] = cid
                cells.append((cid, name, "rounded=1;whiteSpace=wrap;html=1;", 50, 500, 120, 60))
                cell_id += 1

        # Two edges: src→proc and proc→tgt
        for a, b in [(src, proc), (proc, tgt)]:
            key = (a, b)
            if key not in edge_groups:
                edge_groups[key] = []
            edge_groups[key].append(df_num)

    # ================================================
    # Build XML edges with aggregated DF numbers
    # ================================================
    edges = []
    edge_id = 1000

    for (src, tgt), nums in edge_groups.items():
        label = ",".join(nums)
        edges.append((str(edge_id), id_map[src], id_map[tgt], label))
        edge_id += 1

    # ----- XML Build -----
    xml = []
    xml.append('<?xml version="1.0" encoding="UTF-8"?>')
    xml.append('<mxfile host="app.diagrams.net">')
    xml.append('  <diagram id="diagram1" name="DFD">')
    xml.append('    <mxGraphModel grid="1" gridSize="10" arrows="1" connect="1">')
    xml.append('      <root>')
    xml.append('        <mxCell id="0"/>')
    xml.append('        <mxCell id="1" parent="0"/>')

    # Nodes
    for cid, label, style, x, y, w, h in cells:
        xml.append(
            f'        <mxCell id="{escape(cid)}" value="{escape(label)}" '
            f'style="{escape(style)}" vertex="1" parent="1">'
        )
        xml.append(
            f'          <mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        )
        xml.append('        </mxCell>')

    # Edges with numeric labels
    for eid, src, tgt, lbl in edges:
        xml.append(
            f'        <mxCell id="{escape(eid)}" value="{escape(lbl)}" '
            f'style="endArrow=classic;html=1;" edge="1" parent="1" '
            f'source="{escape(src)}" target="{escape(tgt)}">'
        )
        xml.append('          <mxGeometry relative="1" as="geometry"/>')
        xml.append('        </mxCell>')

    xml.append('      </root>')
    xml.append('    </mxGraphModel>')
    xml.append('  </diagram>')
    xml.append('</mxfile>')

    return "\n".join(xml)
