# -*- coding: UTF-8 -*-
__title__ = "Swap \nMaterials"
__doc__ = """Changes ALL material layers on all Wall and Ceiling types
to 'Material X' for panoramic rendering at closeout."""

from pyrevit import revit, DB, forms, script

doc = revit.doc
output = script.get_output()

def get_name(element):
    """Safe name getter for IronPython compatibility."""
    try:
        return element.Name
    except Exception:
        try:
            return DB.Element.Name.GetValue(element)
        except Exception:
            return "ID:{}".format(element.Id.IntegerValue)

# -----------------------------------------------------------------------
# !!CONFIG — change this string to match your exact material name in Revit!!


TARGET_MATERIAL_NAME = "Material X"



# -----------------------------------------------------------------------

# Find the target material by name
material_collector = DB.FilteredElementCollector(doc)\
    .OfClass(DB.Material)

target_material = None
for mat in material_collector:
    if get_name(mat) == TARGET_MATERIAL_NAME:
        target_material = mat
        break

if not target_material:
    forms.alert(
        "Material '{}' not found in project.\n"
        "Check the material name in the script config matches exactly.".format(
            TARGET_MATERIAL_NAME),
        exitscript=True
    )

output.print_md("## Swapping all Wall and Ceiling layers to '{}'".format(
    TARGET_MATERIAL_NAME))
output.print_md("Target Material ID: {}".format(target_material.Id))

# -----------------------------------------------------------------------
# Collect all Wall Types
# -----------------------------------------------------------------------
wall_types = DB.FilteredElementCollector(doc)\
    .OfClass(DB.WallType)\
    .ToElements()

# Collect all Ceiling Types
ceiling_types = DB.FilteredElementCollector(doc)\
    .OfClass(DB.CeilingType)\
    .ToElements()

walls_updated = []
walls_skipped = []
ceilings_updated = []
ceilings_skipped = []

with revit.Transaction("Swap All Layers to Transparent Material"):

    # --- WALLS ---
    for wall_type in wall_types:
        try:
            compound = wall_type.GetCompoundStructure()
            if not compound:
                walls_skipped.append("{} (no compound structure)".format(
                    get_name(wall_type)))
                continue

            layers = compound.GetLayers()
            if not layers:
                walls_skipped.append("{} (no layers)".format(get_name(wall_type)))
                continue

            changed = False
            for i, layer in enumerate(layers):
                # Skip layers with no material assigned
                if layer.MaterialId == DB.ElementId.InvalidElementId:
                    continue
                compound.SetMaterialId(i, target_material.Id)
                changed = True

            if changed:
                wall_type.SetCompoundStructure(compound)
                walls_updated.append(get_name(wall_type))
            else:
                walls_skipped.append("{} (no material layers to update)".format(
                    get_name(wall_type)))

        except Exception as e:
            walls_skipped.append("{} - Error: {}".format(get_name(wall_type), str(e)))

    # --- CEILINGS ---
    for ceiling_type in ceiling_types:
        try:
            compound = ceiling_type.GetCompoundStructure()
            if not compound:
                ceilings_skipped.append("{} (no compound structure)".format(
                    get_name(ceiling_type)))
                continue

            layers = compound.GetLayers()
            if not layers:
                ceilings_skipped.append("{} (no layers)".format(
                    get_name(ceiling_type)))
                continue

            changed = False
            for i, layer in enumerate(layers):
                if layer.MaterialId == DB.ElementId.InvalidElementId:
                    continue
                compound.SetMaterialId(i, target_material.Id)
                changed = True

            if changed:
                ceiling_type.SetCompoundStructure(compound)
                ceilings_updated.append(get_name(ceiling_type))
            else:
                ceilings_skipped.append(
                    "{} (no material layers to update)".format(
                        get_name(ceiling_type)))

        except Exception as e:
            ceilings_skipped.append("{} - Error: {}".format(
                get_name(ceiling_type), str(e)))

# -----------------------------------------------------------------------
# Output Results
# -----------------------------------------------------------------------
output.print_md("---")
output.print_md("### ✅ Walls Updated ({})".format(len(walls_updated)))
for name in walls_updated:
    output.print_md("- {}".format(name))

if walls_skipped:
    output.print_md("### ⚠️ Walls Skipped ({})".format(len(walls_skipped)))
    for name in walls_skipped:
        output.print_md("- {}".format(name))

output.print_md("---")
output.print_md("### ✅ Ceilings Updated ({})".format(len(ceilings_updated)))
for name in ceilings_updated:
    output.print_md("- {}".format(name))

if ceilings_skipped:
    output.print_md("### ⚠️ Ceilings Skipped ({})".format(
        len(ceilings_skipped)))
    for name in ceilings_skipped:
        output.print_md("- {}".format(name))

output.print_md("---")
output.print_md("### Summary")
output.print_md("- **Walls updated:** {}".format(len(walls_updated)))
output.print_md("- **Ceilings updated:** {}".format(len(ceilings_updated)))
output.print_md("- **Total skipped:** {}".format(
    len(walls_skipped) + len(ceilings_skipped)))