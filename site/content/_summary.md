polyplot is a tool to build multipanel figures. it should allow you to make paper-ready "fancy" figures without needing to use illustrator at all.

to make a figure, you first write matplotlib functions for each panel independently without worrying about size or layout. 

then using polyplot, you specify a layout, and polyplot will determine sizing, then draw and assemble. polyplot will take care of things like outline boxes, subtitles, and figure lettering.

you can easily add in preexisting images for "cartoon" panels, tweak letter placements, etc. polyplot also makes it easy to specify a "house style" and recurring palettes. my stylistic preferences are the default :)

below, we'll go through a demo which should make the workflow clear.
