import polyplot as pp
from data import CONDITIONS, METHODS, TYPES

TYPE = pp.palette("cell type", dict(zip(TYPES, ["#40ADA6", "#1C6F68", "#9C74B4", "#E3A600",
                                                "#D6543A", "#A39D92"])))
METHOD = pp.palette("method", dict(zip(METHODS, ["#0f6b6e", "#c47a3d", "#7a3d8c", "#4a6fa5"])))
CONDITION = pp.palette("condition", dict(zip(CONDITIONS, ["#3b6fb6", "#c0392b", "#8a9a3d"])))
