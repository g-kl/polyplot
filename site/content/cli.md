```
polyplot build figure.py                  # run the script, re-rendering every panel
polyplot build figure.py --cache          # reuse panels whose code, size, theme and files are unchanged
polyplot build figure.py --panel volcano  # re-render this panel, reuse the rest (repeatable)
polyplot build figure.py --force          # re-render everything, ignoring the cache
polyplot build figure.py --overlay        # also write <name>.overlay.png
polyplot build figure.py --no-strict      # report check errors without failing

polyplot watch figure.py                  # rebuild whenever a source or data file changes
polyplot watch figure.py --overlay --serve 8765   # and serve a page that reloads itself

polyplot check some.svg                   # page width, tab colors and <text> in any svg
polyplot check some.svg --page-w 7.0
```

`build` runs the script as `__main__`, and builds any `Figure` the script defines but never builds itself. The flags apply to every figure the script builds. `watch` follows the script, the local modules it imports, and any file a panel declared with `c.depends_on`. VS Code's preview of the png also refreshes on its own as `watch` rewrites it.
