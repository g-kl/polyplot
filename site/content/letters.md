The layout never mentions letters. They're assigned automatically in reading order: left to right along each row, top to bottom, and into boxes as they come.

Each letter sits just inside its panel's top-left corner, and the letters in a row share a baseline, so `a` and `b` line up. Since letters sit inside the panel, adding them never changes the layout; the panel just has to leave that corner free. The default margins mostly do, and the embeddings leave 0.24 in on the left for theirs.

### skipping, changing letters, tweaking position

```python
legend.at(letter=False)              # no letter for this panel
volcano.at(letter="x")               # use this letter -- override
fig.nudge("f", dx=-0.02, dy=0.01)    # reposition one letter, by letter
fig.nudge("volcano", dx=-0.02)       # or by panel name
```

:::aside capitals, brackets, another font
Letter case, format (`(a)`, `a.`), size, weight and font are all theme settings. See [changing it](#changing).
:::
