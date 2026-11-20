import polyplot as pp
from maps import time_map, types_map
from schematic import pipeline
from stats import (calibration, composition, conditions, curves, heat, heldout_error,
                   heldout_rank, method_key, methods, mini_blood, mini_neural, timeline, volcano)

fig = pp.Figure("imgs/demo_full")
fig.row([pipeline, types_map, time_map, pp.svg_file("assets/pathway.svg")],
        w=[2.15, None, None, None], h=1.75)
fig.grid([[curves, conditions, methods, heat],
          [composition, volcano, calibration, pp.group(pp.col([mini_neural, mini_blood]))]],
         w=[1.6, None, None, 1.5], h=[1.65, 1.6])
fig.row([pp.box("held-out cells", pp.row([heldout_error, heldout_rank, method_key.at(letter=False)],
                                          w=[None, None, 0.85])),
         timeline], w=[4.1, None], h=1.6)
fig.nudge("volcano", dx=-0.02).nudge("k", dy=0.02)

if __name__ == "__main__":
    fig.build()
