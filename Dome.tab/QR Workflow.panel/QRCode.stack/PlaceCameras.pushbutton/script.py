# -*- coding: UTF-8 -*-
__title__ = "Place Room\nCameras"
__doc__ = """Places a 3D camera view at the center of each room,
5ft above the room's level. Far clip is disabled for panoramic rendering.
Views are named: RoomNumber - RoomName"""

from pyrevit import revit, DB, forms, script

doc = revit.doc
uidoc = revit.uidoc
output = script.get_output()

# Collect all rooms in the model
collector = DB.FilteredElementCollector(doc)\
    .OfCategory(DB.BuiltInCategory.OST_Rooms)\
    .WhereElementIsNotElementType()

rooms = [r for r in collector if r.Area > 0]  # filter out unplaced rooms

if not rooms:
    forms.alert("No placed rooms found in the model.", exitscript=True)

output.print_md("## Placing Camera Views for {} Rooms".format(len(rooms)))

# Get the default 3D view type
view_family_types = DB.FilteredElementCollector(doc)\
    .OfClass(DB.ViewFamilyType)

view_3d_type = None
for vft in view_family_types:
    if vft.ViewFamily == DB.ViewFamily.ThreeDimensional:
        view_3d_type = vft
        break

if not view_3d_type:
    forms.alert("No 3D view type found in project.", exitscript=True)

# Conversion: feet (Revit internal units are decimal feet)
EYE_HEIGHT_OFFSET = 5.0  # 5 feet above level elevation

created = []
skipped = []

with revit.Transaction("Place Room Camera Views"):
    for room in rooms:
        try:
            # Get room number and name for view naming
            room_number = room.get_Parameter(
                DB.BuiltInParameter.ROOM_NUMBER).AsString() or "?"
            room_name = room.get_Parameter(
                DB.BuiltInParameter.ROOM_NAME).AsString() or "Unnamed"
            view_name = "{} - {}".format(room_number, room_name)

            # Get room center point
            location = room.Location
            if not location:
                skipped.append(view_name + " (no location)")
                continue

            center_pt = location.Point

            # Get the level elevation for this room
            level = doc.GetElement(room.LevelId)
            level_elevation = level.Elevation if level else 0.0

            # Eye position: center XY, 5ft above level elevation
            eye_z = level_elevation + EYE_HEIGHT_OFFSET
            eye_position = DB.XYZ(center_pt.X, center_pt.Y, eye_z)

            # Camera orientation
            # Looking straight ahead (along X axis), Z is up
            forward_direction = DB.XYZ(1, 0, 0)
            up_direction = DB.XYZ(0, 0, 1)

            orientation = DB.ViewOrientation3D(
                eye_position,
                up_direction,
                forward_direction
            )

            # Create the 3D view
            new_view = DB.View3D.CreatePerspective(doc, view_3d_type.Id)

            # Set camera orientation
            new_view.SetOrientation(orientation)

            # Disable far clip for panoramic rendering
            far_clip_param = new_view.get_Parameter(
                DB.BuiltInParameter.VIEWER_BOUND_ACTIVE_FAR)
            if far_clip_param and not far_clip_param.IsReadOnly:
                far_clip_param.Set(0)  # 0 = disabled

            # Name the view
            # Check for duplicate names and append suffix if needed
            final_name = view_name
            counter = 1
            while True:
                try:
                    new_view.Name = final_name
                    break
                except Exception:
                    final_name = "{} ({})".format(view_name, counter)
                    counter += 1

            created.append(final_name)

        except Exception as e:
            skipped.append("{} - Error: {}".format(view_name, str(e)))

# Output results
output.print_md("### ✅ Created {} views:".format(len(created)))
for name in created:
    output.print_md("- {}".format(name))

if skipped:
    output.print_md("### ⚠️ Skipped {} rooms:".format(len(skipped)))
    for name in skipped:
        output.print_md("- {}".format(name))