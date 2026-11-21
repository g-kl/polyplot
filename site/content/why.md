{{figure demo --wide | This is what we're going to build. Panel a is a premade svg, b–h are matplotlib}}

### why do we need this?

In the past I've made figures in two ways:

- Make the entire thing in matplotlib using gridspec. This was horrifying, especially pre LLM. It's hard to make complicated placements. But more prohibitively, it's pretty much impossible once one of the panels is a premade image, like a cartoon you draw elsewhere. 
- Save each plot separately and arrange them in illustrator/inkscape. I think this is more common. This is annoying when you end up replotting things frequently, and it's also annoying to keep the font sizes consistent (e.g., axes labels when plots get resized). I also hate using illustrator/inkscape. 

This package tries to solve this by giving us a nice layout/plot arrangement strategy, and takes care of other figure ornaments like panel letters and boxes.