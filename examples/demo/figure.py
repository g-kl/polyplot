import polyplot as pp
from panels import calibration, conditions, heldout, somites, time_map, types_map, volcano

embryo = pp.svg_file("assets/mouse_embryo.svg", h=1.8)

fig = pp.Figure("imgs/demo")
fig.row([embryo, types_map, time_map, somites], h=1.8)
fig.row([pp.box("knockdown", [conditions, volcano]),
         pp.box("benchmark", [heldout, calibration])], h=1.7)

if __name__ == "__main__":
    fig.build()
