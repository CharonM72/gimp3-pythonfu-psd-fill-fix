#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# PSD Fill Fix for GIMP 3.x
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Switches imported Photoshop Dodge layers to GIMP's legacy Dodge modes (which
# match Photoshop better), and applies the "Fill" value GIMP's importer ignores.
# Run it on a freshly imported PSD, before renaming layers or editing them.

import re
import struct
import sys

import gi

gi.require_version('Gimp', '3.0')
gi.require_version('GimpUi', '3.0')
from gi.repository import Gimp, GimpUi, GObject, GLib, Gio

PARASITE = "psd-fill-fix-done"

# Modes where Photoshop's Fill differs from Opacity: it fades the layer's COLOR
# toward the mode's neutral value instead of fading its alpha.
NEUTRAL = {
    "div ": 0.0,   # Color Dodge
    "lddg": 0.0,   # Linear Dodge (Add)
    "diff": 0.0,   # Difference
    "idiv": 1.0,   # Color Burn
    "lbrn": 1.0,   # Linear Burn
    "vLit": 0.5,   # Vivid Light (close approximation)
    "lLit": 0.5,   # Linear Light (close approximation)
}
DODGE = ("div ", "lddg")

# GIMP's default Dodge modes don't clip the result at white before applying
# transparency, unlike Photoshop. The legacy modes do.
CLAMPED = {
    "div ": Gimp.LayerMode.DODGE_LEGACY,
    "lddg": Gimp.LayerMode.ADDITION_LEGACY,
}

# Extra-data blocks that use 8-byte lengths in .psb files
BIG_KEYS = {b"LMsk", b"Lr16", b"Lr32", b"Layr", b"Mt16", b"Mt32", b"Mtrn",
            b"Alph", b"FMsk", b"lnk2", b"FEid", b"FXid", b"PxSD"}


## PSD reading ##
def read_psd_layers(path):
    """Return layer records, top to bottom, as dicts."""
    with open(path, "rb") as f:
        data = f.read()

    if data[:4] != b"8BPS":
        raise ValueError("Not a PSD/PSB file: " + path)
    psb = struct.unpack_from(">H", data, 4)[0] == 2
    wide = 8 if psb else 4

    def num(pos, size):
        return int.from_bytes(data[pos:pos + size], "big")

    def blocks(pos, end):
        """Yield (key, start, length) for tagged blocks."""
        while pos + 12 <= end:
            if data[pos:pos + 4] not in (b"8BIM", b"8B64"):
                pos += 1          # skip padding bytes
                continue
            key = data[pos + 4:pos + 8]
            size = 8 if psb and key in BIG_KEYS else 4
            length = num(pos + 8, size)
            yield key, pos + 8 + size, length
            pos += 8 + size + length

    pos = 26
    pos += 4 + num(pos, 4)        # color mode data
    pos += 4 + num(pos, 4)        # image resources
    section_end = pos + wide + num(pos, wide)
    pos += wide
    info_len = num(pos, wide)
    pos += wide

    if info_len == 0:             # 16/32-bit files keep layers elsewhere
        pos += 4 + num(pos, 4)    # global layer mask info
        for key, start, _length in blocks(pos, section_end):
            if key in (b"Lr16", b"Lr32", b"Layr"):
                pos = start
                break
        else:
            raise ValueError("No layer data found in the PSD")

    count = abs(struct.unpack_from(">h", data, pos)[0])
    pos += 2
    records = []

    for _i in range(count):
        pos += 16                                  # bounding box
        channels = num(pos, 2)
        pos += 2 + channels * (2 + wide)
        mode = data[pos + 4:pos + 8].decode("latin-1")
        pos += 12                                  # signature .. filler
        extra_end = pos + 4 + num(pos, 4)
        pos += 4
        pos += 4 + num(pos, 4)                     # mask data
        pos += 4 + num(pos, 4)                     # blending ranges
        name_len = data[pos]
        name = data[pos + 1:pos + 1 + name_len].decode("mac_roman", "replace")
        pos += (name_len + 4) // 4 * 4

        fill, section = 255, 0
        for key, start, length in blocks(pos, extra_end):
            if key == b"iOpa":
                fill = data[start]
            elif key == b"luni":
                chars = num(start, 4)
                name = data[start + 4:start + 4 + chars * 2].decode(
                    "utf-16-be", "replace").rstrip("\0")
            elif key in (b"lsct", b"lsdk"):
                section = num(start, 4)
                if length >= 12:
                    mode = data[start + 8:start + 12].decode("latin-1")
        pos = extra_end

        if section != 3:                           # 3 = end-of-group marker
            records.append({"name": name, "mode": mode, "fill": fill,
                            "group": section in (1, 2)})

    records.reverse()                              # file order is bottom-up
    return records


## GIMP side ##
def walk(layers):
    """All layers and groups, top to bottom."""
    for layer in layers:
        yield layer
        if layer.is_group():
            yield from walk(layer.get_children())


def match_layers(image, records):
    """Pair PSD records with GIMP layers by name, in stacking order.

    GIMP adds extra groups for clipping masks, so those are skipped over.
    """
    layers = list(walk(image.get_layers()))
    pairs, missing, start = [], [], 0
    for rec in records:
        for i in range(start, len(layers)):
            name = layers[i].get_name()
            if (layers[i].is_group() == rec["group"] and
                    rec["name"] in (name, re.sub(r" #\d+$", "", name))):
                pairs.append((rec, layers[i]))
                start = i + 1
                break
        else:
            missing.append(rec)
    return pairs, missing


def fade_colors(image, layer, fill, neutral):
    """Move the layer's RGB toward `neutral`, leaving alpha alone."""
    saved = None
    if not Gimp.Selection.is_empty(image):         # levels obeys selections
        saved = Gimp.Selection.save(image)
        Gimp.Selection.none(image)

    locked = layer.get_lock_content()
    layer.set_lock_content(False)
    low = neutral * (1.0 - fill)
    ok = layer.levels(Gimp.HistogramChannel.VALUE,
                      0.0, 1.0, True, 1.0,
                      low, low + fill, True)
    layer.set_lock_content(locked)

    if saved:
        image.select_item(Gimp.ChannelOps.REPLACE, saved)
        image.remove_channel(saved)
    if not ok:
        raise RuntimeError("Levels failed on layer: " + layer.get_name())


def apply_fixes(image, pairs, all_modes, overlay_only):
    log = []
    for rec, layer in pairs:
        mode, name = rec["mode"], rec["name"]
        fill = rec["fill"] / 255.0
        dodge = mode in DODGE

        if overlay_only:
            if dodge:
                layer.set_mode(Gimp.LayerMode.OVERLAY)
                log.append(f"{name}: switched to Overlay")
            continue

        if not dodge and not all_modes:
            continue
        if dodge:
            layer.set_mode(CLAMPED[mode])
            kind = "Color Dodge" if mode == "div " else "Linear Dodge"
            log.append(f"{name}: {kind} set to legacy mode, Fill {fill:.0%}")
        if rec["fill"] == 255 or layer.get_parasite(PARASITE):
            continue

        # Only plain raster layers can have their pixels changed safely
        raster = layer.__gtype__.name == "GimpLayer"
        if mode in NEUTRAL and raster:
            fade_colors(image, layer, fill, NEUTRAL[mode])
            log.append(f"{name}: applied Fill {fill:.0%} to the colors")
        else:
            layer.set_opacity(layer.get_opacity() * fill)
            note = " (APPROXIMATE: group/text/etc.)" if mode in NEUTRAL else ""
            log.append(f"{name}: multiplied opacity by Fill {fill:.0%}{note}")

        layer.attach_parasite(Gimp.Parasite.new(PARASITE, 1, b"1"))
    return log


class PsdFillFix(Gimp.PlugIn):
    def do_set_i18n(self, procname):
        return False

    def do_query_procedures(self):
        return ["psd-fill-fix"]

    def do_create_procedure(self, name):
        procedure = Gimp.ImageProcedure.new(self, name,
                                            Gimp.PDBProcType.PLUGIN,
                                            self.run, None)
        procedure.set_image_types("RGB*, GRAY*")
        procedure.set_sensitivity_mask(
            Gimp.ProcedureSensitivityMask.DRAWABLE |
            Gimp.ProcedureSensitivityMask.DRAWABLES |
            Gimp.ProcedureSensitivityMask.NO_DRAWABLES)
        procedure.set_menu_label("Fix PSD Fill / Dodge Layers...")
        procedure.add_menu_path('<Image>/Filters/')
        procedure.set_documentation(
            "Fix PSD Fill / Dodge Layers",
            "Fix imported Dodge layers and apply ignored Fill values",
            name)
        procedure.set_attribution("CharonM72", "GPL 3", "2026")

        procedure.add_file_argument(
            "psd-file", "Original PSD (blank = the imported file)",
            "The .psd/.psb this image came from",
            Gimp.FileChooserAction.OPEN, True, None,
            GObject.ParamFlags.READWRITE)
        procedure.add_boolean_argument(
            "all-modes", "Also fix Fill on non-Dodge layers",
            "Apply Fill to every layer that has it",
            True, GObject.ParamFlags.READWRITE)
        procedure.add_boolean_argument(
            "overlay-only", "Fallback: just switch Dodge layers to Overlay",
            "Ignore Fill and change Dodge layers to Overlay",
            False, GObject.ParamFlags.READWRITE)
        return procedure

    def run(self, procedure, run_mode, image, drawables, config, data):
        if run_mode == Gimp.RunMode.INTERACTIVE:
            GimpUi.init("psd-fill-fix")
            dialog = GimpUi.ProcedureDialog.new(procedure, config,
                                                "Fix PSD Fill / Dodge Layers")
            dialog.fill(None)
            accepted = dialog.run()
            dialog.destroy()
            if not accepted:
                return procedure.new_return_values(Gimp.PDBStatusType.CANCEL,
                                                   GLib.Error())

        undo_started = False
        try:
            gfile = (config.get_property("psd-file") or
                     image.get_imported_file())
            if not gfile or not gfile.get_path():
                raise ValueError("Choose the original PSD file in the dialog.")

            records = read_psd_layers(gfile.get_path())
            pairs, missing = match_layers(image, records)

            image.undo_group_start()
            undo_started = True
            log = apply_fixes(image, pairs,
                              config.get_property("all-modes"),
                              config.get_property("overlay-only"))
            image.undo_group_end()
            Gimp.displays_flush()

            for rec in missing:
                if rec["fill"] != 255 or rec["mode"] in DODGE:
                    log.append(f"{rec['name']}: NOT FOUND in GIMP, skipped")
            Gimp.message("\n".join(log) or
                         "No Dodge layers or reduced Fill values found.")
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS,
                                               GLib.Error())
        except Exception as e:
            if undo_started:
                image.undo_group_end()
            return procedure.new_return_values(
                Gimp.PDBStatusType.EXECUTION_ERROR, GLib.Error(str(e)))


Gimp.main(PsdFillFix.__gtype__, sys.argv)