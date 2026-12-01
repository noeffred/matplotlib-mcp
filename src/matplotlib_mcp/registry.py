"""The explicit Matplotlib call surface exposed by the server."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Method:
    summary: str
    args: str
    kwargs: tuple[str, ...]
    example: str


# These are native Axes methods. Calls are dispatched only through this table.
PLOT_METHODS: dict[str, Method] = {
    "plot": Method("Plot lines and markers.", "x, y[, fmt]", ("drawstyle", "markersize", "marker", "markerfacecolor", "markeredgecolor", "color", "label", "linewidth", "linestyle", "alpha", "zorder", "rasterized"), 'plot(x, y, "o-")'),
    "scatter": Method("Draw a scatter or bubble plot.", "x, y", ("s", "c", "cmap", "norm", "vmin", "vmax", "marker", "edgecolors", "linewidths", "color", "label", "alpha", "zorder", "rasterized"), "scatter(x, y, s=size, c=value, cmap='viridis')"),
    "bar": Method("Draw vertical bars.", "x, height", ("width", "bottom", "align", "tick_label", "error_kw", "capsize", "color", "edgecolor", "linewidth", "label", "alpha", "zorder", "rasterized"), "bar(x, height, width=0.8)"),
    "barh": Method("Draw horizontal bars.", "y, width", ("height", "left", "align", "tick_label", "error_kw", "capsize", "color", "edgecolor", "linewidth", "label", "alpha", "zorder", "rasterized"), "barh(y, width)") ,
    "step": Method("Draw a step plot.", "x, y", ("where", "color", "label", "linewidth", "linestyle", "alpha"), "step(x, y, where='mid')"),
    "stem": Method("Draw a stem plot.", "[x,] y", ("linefmt", "markerfmt", "basefmt", "bottom", "orientation"), "stem(x, y)"),
    "stairs": Method("Draw a stepwise constant function.", "values[, edges]", ("orientation", "baseline", "fill", "color", "label", "linewidth", "linestyle", "alpha"), "stairs(values, edges)"),
    "fill": Method("Fill a polygon.", "x, y", ("closed", "color", "alpha", "label"), "fill(x, y, alpha=0.3)"),
    "fill_between": Method("Fill the area between two curves.", "x, y1, y2", ("where", "interpolate", "step", "color", "facecolor", "edgecolor", "alpha", "label"), "fill_between(x, low, high, alpha=0.2)"),
    "fill_betweenx": Method("Fill between curves along the y axis.", "y, x1, x2", ("where", "interpolate", "step", "color", "facecolor", "edgecolor", "alpha", "label"), "fill_betweenx(y, left, right)") ,
    "stackplot": Method("Draw a stacked area plot.", "x, y1, y2, ...", ("baseline", "labels", "colors", "alpha"), "stackplot(x, a, b, labels=['A', 'B'])"),
    "hist": Method("Draw a histogram.", "x", ("bins", "range", "density", "weights", "cumulative", "histtype", "align", "orientation", "rwidth", "log", "stacked", "color", "label", "edgecolor", "linewidth", "alpha", "zorder", "rasterized"), "hist(values, bins=20)"),
    "boxplot": Method("Draw a box-and-whisker plot.", "x", ("notch", "sym", "vert", "orientation", "whis", "positions", "widths", "patch_artist", "showmeans", "showcaps", "showbox", "showfliers", "manage_ticks", "tick_labels"), "boxplot([group_a, group_b])"),
    "violinplot": Method("Draw a violin plot.", "dataset", ("positions", "vert", "orientation", "widths", "showmeans", "showextrema", "showmedians", "quantiles", "points", "bw_method", "side"), "violinplot([group_a, group_b])"),
    "eventplot": Method("Draw positions of discrete events.", "positions", ("orientation", "lineoffsets", "linelengths", "linewidths", "colors", "linestyles"), "eventplot([times_a, times_b])"),
    "ecdf": Method("Draw an empirical cumulative distribution function.", "x", ("weights", "complementary", "compress", "color"), "ecdf(values, color='#003B71')"),
    "errorbar": Method("Plot y values with x/y error ranges.", "x, y", ("color", "xerr", "yerr", "fmt", "ecolor", "elinewidth", "capsize", "barsabove", "lolims", "uplims", "xlolims", "xuplims"), "errorbar(x, y, yerr=error, fmt='o', color='#003B71')"),
    "hist2d": Method("Draw a bivariate histogram.", "x, y", ("bins", "range", "density", "weights", "cmin", "cmax", "cmap", "norm", "vmin", "vmax"), "hist2d(x, y, bins=30)"),
    "hexbin": Method("Draw a hexagonal binning plot.", "x, y", ("C", "gridsize", "bins", "xscale", "yscale", "extent", "mincnt", "marginals", "cmap", "norm", "vmin", "vmax"), "hexbin(x, y, gridsize=30)"),
    "pie": Method("Draw a pie chart (use wedgeprops={'width': ...} for a donut).", "x", ("explode", "labels", "colors", "autopct", "pctdistance", "shadow", "labeldistance", "startangle", "radius", "counterclock", "wedgeprops", "textprops", "center", "frame", "rotatelabels", "normalize", "hatch"), "pie(values, labels=labels, autopct='%1.1f%%')"),
    "imshow": Method("Display a 2D array as an image or heatmap.", "X", ("cmap", "norm", "aspect", "interpolation", "alpha", "vmin", "vmax", "origin", "extent", "filternorm", "filterrad", "resample"), "imshow(matrix, cmap='viridis')"),
    "pcolormesh": Method("Draw a pseudocolor mesh.", "C or X, Y, C", ("cmap", "norm", "vmin", "vmax", "shading", "edgecolors", "alpha", "antialiased", "snap"), "pcolormesh(x_grid, y_grid, matrix, shading='auto')"),
    "contour": Method("Draw contour lines.", "Z or X, Y, Z", ("levels", "colors", "cmap", "norm", "vmin", "vmax", "origin", "extent", "extend", "corner_mask", "algorithm", "nchunk", "linewidths", "linestyles"), "contour(x_grid, y_grid, matrix, levels=10)"),
    "contourf": Method("Draw filled contours.", "Z or X, Y, Z", ("levels", "colors", "cmap", "norm", "vmin", "vmax", "origin", "extent", "extend", "corner_mask", "algorithm", "nchunk", "antialiased"), "contourf(x_grid, y_grid, matrix, levels=10, cmap='viridis')"),
    "quiver": Method("Draw a vector field with arrows.", "X, Y, U, V[, C]", ("color", "units", "angles", "scale_units", "scale", "width", "headwidth", "headlength", "headaxislength", "minshaft", "minlength", "pivot", "cmap", "norm", "vmin", "vmax"), "quiver(x, y, u, v, color='#003B71')") ,
    "barbs": Method("Draw a vector field with barbs.", "X, Y, U, V[, C]", ("length", "pivot", "barbcolor", "flagcolor", "sizes", "fill_empty", "rounding", "barb_increments", "flip_barb", "cmap", "norm", "vmin", "vmax"), "barbs(x, y, u, v)"),
    "streamplot": Method("Draw streamlines for a vector field.", "x, y, u, v", ("density", "linewidth", "color", "cmap", "norm", "arrowsize", "arrowstyle", "minlength", "start_points", "maxlength", "integration_direction", "broken_streamlines"), "streamplot(x, y, u, v, density=1.2)"),
    "triplot": Method("Draw a triangulation mesh.", "x, y[, triangles]", ("mask", "color", "marker", "markersize", "linewidth", "linestyle"), "triplot(x, y)"),
    "tripcolor": Method("Draw a pseudocolor plot on a triangulation.", "x, y, c", ("triangles", "mask", "shading", "facecolors", "cmap", "norm", "vmin", "vmax", "alpha", "edgecolors", "linewidth", "antialiased"), "tripcolor(x, y, values, shading='gouraud')"),
    "tricontour": Method("Draw contour lines on an unstructured triangular grid.", "x, y, z", ("triangles", "mask", "levels", "colors", "cmap", "norm", "vmin", "vmax", "extend", "linewidths", "linestyles"), "tricontour(x, y, z, levels=10)"),
    "tricontourf": Method("Draw filled contours on a triangular grid.", "x, y, z", ("triangles", "mask", "levels", "colors", "cmap", "norm", "vmin", "vmax", "extend", "antialiased"), "tricontourf(x, y, z, levels=10)"),
}

def _chart_example(
    method: str,
    values: dict[str, list[Any]],
    args: list[Any],
    *,
    colorbar: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    call: dict[str, Any] = {"method": method, "args": args}
    if kwargs:
        call["kwargs"] = kwargs
    if colorbar:
        call["colorbar"] = True
    return {
        "config": {"axes": [{"calls": [call]}]},
        "data": {"format": "columns", "values": values},
    }


_X = [0, 1, 2, 3]
_Y = [1, 3, 2, 4]
_CATEGORIES = ["North", "South", "East", "West"]
_GRID_COORDS = [0, 1, 2]
_GRID_X = [[0, 1, 2], [0, 1, 2], [0, 1, 2]]
_GRID_Y = [[0, 0, 0], [1, 1, 1], [2, 2, 2]]
_MATRIX = [[1, 2, 3], [2, 4, 6], [3, 6, 9]]
_U = [[1, 1, 1], [1, 1, 1], [1, 1, 1]]
_V = [[0, 0, 0], [1, 1, 1], [0, 0, 0]]
_TRI_X = [0, 1, 0, 1]
_TRI_Y = [0, 0, 1, 1]

PLOT_EXAMPLES = {
    # A complete line chart: also the example in the create_chart tool description.
    "plot": {
        "config": {"axes": [{"calls": [
            {"method": "plot", "args": [{"$data": "month"}, {"$data": "orders"}], "kwargs": {"marker": "o", "label": "Orders"}},
            {"method": "plot", "args": [{"$data": "month"}, {"$data": "returns"}], "kwargs": {"marker": "o", "label": "Returns"}},
            {"method": "annotate", "args": ["15", [2, 15]], "kwargs": {"xytext": [0, 6], "textcoords": "offset points", "ha": "center"}},
            {"method": "set_title", "args": ["Orders and returns"]},
            {"method": "set_xlabel", "args": ["Month"]},
            {"method": "set_ylabel", "args": ["Count"]},
            {"method": "set_xticks", "args": [{"$data": "month"}, {"$data": "month_label"}]},
            {"method": "legend"},
            {"method": "grid", "args": [True]},
        ]}]},
        "data": {"format": "columns", "values": {
            "month": [1, 2, 3], "month_label": ["Jan", "Feb", "Mar"], "orders": [12, 15, 11], "returns": [3, 5, 4],
        }},
    },
    "scatter": _chart_example(
        "scatter", {"x": _X, "y": _Y, "size": [30, 80, 50, 120], "value": [4, 7, 3, 8]},
        [{"$data": "x"}, {"$data": "y"}], s={"$data": "size"}, c={"$data": "value"}, cmap="viridis",
    ),
    "bar": _chart_example(
        "bar", {"category": _CATEGORIES, "height": _Y}, [{"$data": "category"}, {"$data": "height"}], width=0.8,
    ),
    "barh": _chart_example(
        "barh", {"category": _CATEGORIES, "width": _Y}, [{"$data": "category"}, {"$data": "width"}],
    ),
    "step": _chart_example("step", {"x": _X, "y": _Y}, [{"$data": "x"}, {"$data": "y"}], where="mid"),
    "stem": _chart_example("stem", {"x": _X, "y": _Y}, [{"$data": "x"}, {"$data": "y"}]),
    "stairs": _chart_example(
        "stairs", {"values": _Y, "edges": [0, 1, 2, 3, 4]}, [{"$data": "values"}, {"$data": "edges"}],
    ),
    "fill": _chart_example(
        "fill", {"x": [0, 2, 2, 0], "y": [0, 0, 1, 2]}, [{"$data": "x"}, {"$data": "y"}], alpha=0.3,
    ),
    "fill_between": _chart_example(
        "fill_between", {"x": _X, "low": _Y, "high": [2, 5, 4, 6]},
        [{"$data": "x"}, {"$data": "low"}, {"$data": "high"}], alpha=0.2,
    ),
    "fill_betweenx": _chart_example(
        "fill_betweenx", {"y": _X, "left": _Y, "right": [2, 5, 4, 6]},
        [{"$data": "y"}, {"$data": "left"}, {"$data": "right"}],
    ),
    "stackplot": _chart_example(
        "stackplot", {"x": _X, "a": _Y, "b": [2, 4, 3, 5]},
        [{"$data": "x"}, {"$data": "a"}, {"$data": "b"}], labels=["A", "B"],
    ),
    "hist": _chart_example(
        "hist", {"values": [1, 1, 2, 3, 3, 3, 4, 5]}, [{"$data": "values"}], bins=5,
    ),
    "boxplot": _chart_example(
        "boxplot", {"group_a": _Y, "group_b": [2, 4, 5, 7]}, [[{"$data": "group_a"}, {"$data": "group_b"}]],
    ),
    "violinplot": _chart_example(
        "violinplot", {"group_a": _Y, "group_b": [2, 4, 5, 7]}, [[{"$data": "group_a"}, {"$data": "group_b"}]],
    ),
    "eventplot": _chart_example(
        "eventplot", {"times_a": [1, 3, 5], "times_b": [2, 4, 7]}, [[{"$data": "times_a"}, {"$data": "times_b"}]],
    ),
    "ecdf": _chart_example("ecdf", {"values": [1, 2, 2, 3, 5]}, [{"$data": "values"}], color="#003B71"),
    "errorbar": _chart_example(
        "errorbar", {"x": _X, "y": _Y, "error": [0.2, 0.5, 0.3, 0.4]}, [{"$data": "x"}, {"$data": "y"}],
        yerr={"$data": "error"}, fmt="o", color="#003B71",
    ),
    "hist2d": _chart_example("hist2d", {"x": _X, "y": _Y}, [{"$data": "x"}, {"$data": "y"}], bins=4),
    "hexbin": _chart_example("hexbin", {"x": _X, "y": _Y}, [{"$data": "x"}, {"$data": "y"}], gridsize=5),
    "pie": _chart_example(
        "pie", {"values": _Y, "labels": _CATEGORIES}, [{"$data": "values"}],
        labels={"$data": "labels"}, autopct="%1.1f%%",
    ),
    "imshow": _chart_example("imshow", {"matrix": _MATRIX}, [{"$data": "matrix"}], cmap="viridis", colorbar=True),
    "pcolormesh": _chart_example(
        "pcolormesh", {"x_grid": _GRID_X, "y_grid": _GRID_Y, "matrix": _MATRIX},
        [{"$data": "x_grid"}, {"$data": "y_grid"}, {"$data": "matrix"}], shading="auto",
    ),
    "contour": _chart_example(
        "contour", {"x_grid": _GRID_X, "y_grid": _GRID_Y, "matrix": _MATRIX},
        [{"$data": "x_grid"}, {"$data": "y_grid"}, {"$data": "matrix"}], levels=5,
    ),
    "contourf": _chart_example(
        "contourf", {"x_grid": _GRID_X, "y_grid": _GRID_Y, "matrix": _MATRIX},
        [{"$data": "x_grid"}, {"$data": "y_grid"}, {"$data": "matrix"}], levels=5, cmap="viridis",
    ),
    "quiver": _chart_example(
        "quiver", {"x": _GRID_X, "y": _GRID_Y, "u": _U, "v": _V},
        [{"$data": "x"}, {"$data": "y"}, {"$data": "u"}, {"$data": "v"}], color="#003B71",
    ),
    "barbs": _chart_example(
        "barbs", {"x": _GRID_X, "y": _GRID_Y, "u": [[5, 10, 15], [10, 15, 20], [5, 10, 15]], "v": _V},
        [{"$data": "x"}, {"$data": "y"}, {"$data": "u"}, {"$data": "v"}],
    ),
    "streamplot": _chart_example(
        "streamplot", {"x": _GRID_COORDS, "y": _GRID_COORDS, "u": _U, "v": _V},
        [{"$data": "x"}, {"$data": "y"}, {"$data": "u"}, {"$data": "v"}], density=1.2,
    ),
    "triplot": _chart_example("triplot", {"x": _TRI_X, "y": _TRI_Y}, [{"$data": "x"}, {"$data": "y"}]),
    "tripcolor": _chart_example(
        "tripcolor", {"x": _TRI_X, "y": _TRI_Y, "values": _Y},
        [{"$data": "x"}, {"$data": "y"}, {"$data": "values"}], shading="gouraud",
    ),
    "tricontour": _chart_example(
        "tricontour", {"x": _TRI_X, "y": _TRI_Y, "z": _Y}, [{"$data": "x"}, {"$data": "y"}, {"$data": "z"}], levels=5,
    ),
    "tricontourf": _chart_example(
        "tricontourf", {"x": _TRI_X, "y": _TRI_Y, "z": _Y}, [{"$data": "x"}, {"$data": "y"}, {"$data": "z"}], levels=5,
    ),
}

SUBPLOTS_EXAMPLE = {
    "config": {
        "axes": [
            {"subplot": [1, 2, 1], "calls": [{"method": "plot", "args": [{"$data": "x"}, {"$data": "y"}]}]},
            {"subplot": [1, 2, 2], "calls": [{"method": "scatter", "args": [{"$data": "x"}, {"$data": "y"}]}]},
        ],
    },
    "data": {"format": "columns", "values": {"x": _X, "y": _Y}},
}


SETUP_METHODS: dict[str, tuple[int, int, tuple[str, ...]]] = {
    "set_title": (1, 1, ("label", "fontdict", "loc", "pad", "y", "color")),
    "set_xlabel": (1, 1, ("xlabel", "fontdict", "labelpad", "loc", "color")),
    "set_ylabel": (1, 1, ("ylabel", "fontdict", "labelpad", "loc", "color")),
    "set_xlim": (0, 2, ("left", "right", "emit", "auto", "xmin", "xmax")),
    "set_ylim": (0, 2, ("bottom", "top", "emit", "auto", "ymin", "ymax")),
    "set_xscale": (1, 1, ("value", "base", "subs", "nonpositive")),
    "set_yscale": (1, 1, ("value", "base", "subs", "nonpositive")),
    "set_xticks": (1, 2, ("ticks", "labels", "minor")),
    "set_yticks": (1, 2, ("ticks", "labels", "minor")),
    "set_xticklabels": (1, 1, ("labels", "fontdict", "minor", "fontfamily", "fontsize", "color", "rotation")),
    "set_yticklabels": (1, 1, ("labels", "fontdict", "minor", "fontfamily", "fontsize", "color", "rotation")),
    "grid": (0, 1, ("visible", "which", "axis", "color", "linestyle", "linewidth", "alpha")),
    "legend": (0, 2, ("labels", "loc", "ncols", "fontsize", "frameon", "title", "alignment", "borderpad", "labelspacing", "handlelength", "handletextpad", "columnspacing", "markerscale", "markerfirst", "framealpha", "facecolor", "edgecolor", "mode", "bbox_to_anchor")),
    "axhline": (0, 1, ("y", "xmin", "xmax", "color")),
    "axvline": (0, 1, ("x", "ymin", "ymax", "color")),
    "axhspan": (2, 2, ("xmin", "xmax", "ymin", "ymax", "color")),
    "axvspan": (2, 2, ("ymin", "ymax", "xmin", "xmax", "color")),
    # Value labels: text(x, y, s) and annotate(text, xy) take one point per call.
    "text": (3, 3, ("x", "y", "s", "fontdict", "color", "fontsize", "fontweight", "ha", "va", "rotation", "alpha", "zorder", "clip_on")),
    "annotate": (2, 2, ("text", "xy", "xytext", "xycoords", "textcoords", "color", "fontsize", "fontweight", "ha", "va", "rotation", "alpha", "zorder", "annotation_clip")),
}

# Common chart names that clients ask for. Only list_chart_types resolves them;
# create_chart accepts Matplotlib method names alone.
CATALOG_ALIASES = {
    "line": "plot",
    "area": "fill_between",
    "column": "bar",
    "histogram": "hist",
    "heatmap": "imshow",
    "donut": "pie",
    "box": "boxplot",
    "violin": "violinplot",
    "bubble": "scatter",
}
