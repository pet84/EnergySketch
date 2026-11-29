# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 ArchEnergy s.r.o.
"""Native split views pass samples to their own project's subscriptions."""
from views.multi_view import ViewGrid
from views.viewport import Viewport


def test_split_view_samples_reach_only_their_own_project():
    first = Viewport()
    second = Viewport()
    grids = [ViewGrid(first), ViewGrid(second)]
    samples = [[], []]
    first.materialSampled.connect(samples[0].append)
    second.materialSampled.connect(samples[1].append)
    try:
        for grid in grids:
            grid.set_layout("four")
        versions = [vp.scene.content_version for vp in (first, second)]
        for index, vp in enumerate(grids[0].extras()):
            vp.materialSampled.emit(f"ZR-first-{index}")
        grids[1].extras()[0].materialSampled.emit("VN-second")
        grids[0].set_layout("single")
        grids[0].set_layout("four")
        grids[0].extras()[0].materialSampled.emit("")
        assert samples == [["ZR-first-0", "ZR-first-1", "ZR-first-2", ""],
                           ["VN-second"]]
        assert [vp.scene.content_version for vp in (first, second)] == versions
        assert not first.history.undo_stack and not second.history.undo_stack
    finally:
        for grid in grids:
            grid.close()
