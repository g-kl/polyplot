import polyplot as pp
from plots import bars, hist, key, response, scatter

fig = pp.Figure("imgs/demo_basic")
fig.row([scatter, response, bars], h=1.75)
fig.row([hist, key.at(letter=False)], w=[None, 0.9], h=1.5)

if __name__ == "__main__":
    fig.build()
