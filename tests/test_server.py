import json
import asyncio
import base64
import logging
import time
import struct
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree

import pytest

from matplotlib_mcp import rendering, server
from matplotlib_mcp.registry import CATALOG_ALIASES, PLOT_EXAMPLES, PLOT_METHODS, SETUP_METHODS


DATA = {"format": "columns", "values": {"x": [1, 2, 3], "y": [2, 4, 3]}}


def simple_config(method="plot", args=None, kwargs=None):
    return {
        "figure": {"figsize": [3, 2], "dpi": 80},
        "axes": [{"subplot": [1, 1, 1], "calls": [
            {"method": method, "args": args or [{"$data": "x"}, {"$data": "y"}], "kwargs": kwargs or {}},
        ]}],
    }


def test_renders_png_with_dimensions_and_metadata():
    result = rendering.create_chart(
        simple_config(),
        {"format": "columns", "values": {"x": [1, 2, 3], "y": [2, 4, 3]}},
    )
    assert result[1]["mimeType"] == "image/png"
    assert result[0].startswith(b"\x89PNG\r\n\x1a\n")
    metadata = result[1]
    assert metadata["width"] == 240
    assert metadata["height"] == 160


def test_svg_rejects_an_invalid_xml_character_in_a_label():
    config = simple_config()
    config["figure"]["suptitle"] = "label with a NUL\x00"
    with pytest.raises(ValueError, match="SVG labels and artist options must use valid XML characters"):
        rendering.create_chart(config, DATA, format="svg")


@pytest.mark.parametrize("data", [
    {"format": "columns", "values": {"x": [1, 2], "y": [2, 3]}},
    {"format": "rows", "rows": [{"x": 1, "y": 2}, {"x": 2, "y": 3}]},
    {"format": "csv", "csv": "x,y\n1,2\n2,3\n"},
])
def test_accepts_each_fresh_data_format(data):
    png, width, height = rendering._render(simple_config(), rendering._prepare_data(data)[0])
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert (width, height) == (240, 160)


def test_catalog_overview_lists_plot_and_setup_methods():
    assert rendering._catalog() == {
        "plot_methods": {name: method.summary for name, method in PLOT_METHODS.items()},
        "setup_methods": {name: list(options) for name, (_, _, options) in SETUP_METHODS.items()},
    }
    assert {"set_title", "set_xticks", "legend", "grid", "text", "annotate"} <= set(rendering._catalog()["setup_methods"])


@pytest.mark.parametrize(("alias", "method"), [*CATALOG_ALIASES.items(), ("Line", "plot"), ("PLOT", "plot")])
def test_catalog_resolves_aliases_to_the_matplotlib_method(alias, method):
    detail = rendering._catalog(alias)

    assert detail["name"] == method
    assert detail["example_payload"] == PLOT_EXAMPLES[method]


@pytest.mark.parametrize("alias", CATALOG_ALIASES)
def test_create_chart_rejects_aliases_and_suggests_the_method(alias):
    config = {"axes": [{"calls": [{"method": alias, "args": [{"$data": "x"}, {"$data": "y"}]}]}]}

    with pytest.raises(server.InputError) as error:
        rendering.create_chart(config, DATA)

    assert str(error.value) == (
        f"axes[0].calls[0] - method is not supported. Did you mean '{CATALOG_ALIASES[alias]}'? "
        "See list_chart_types for allowed methods."
    )


@pytest.mark.parametrize(("name", "suggestion"), [
    ("lien", " Did you mean 'plot'?"),
    ("histgram", " Did you mean 'hist'?"),
    ("private-marker", ""),
])
def test_unknown_catalog_name_suggests_a_registered_name_without_echoing(name, suggestion):
    with pytest.raises(server.InputError) as error:
        rendering._catalog(name)

    assert str(error.value) == (
        f"unknown chart name.{suggestion} Use a plot method name or 'subplots'; "
        "call list_chart_types without a name to list them."
    )


@pytest.mark.parametrize(("method", "suggestion"), [
    ("title", "set_title"),
    ("xlabel", "set_xlabel"),
    ("annotation", "annotate"),
])
def test_unknown_method_suggests_the_matplotlib_setup_method(method, suggestion):
    config = {"axes": [{"calls": [{"method": "plot", "args": [[1, 2], [3, 4]]}, {"method": method, "args": ["A"]}]}]}

    with pytest.raises(server.InputError, match=f"calls\\[1\\] - method is not supported. Did you mean '{suggestion}'\\?"):
        rendering.create_chart(config, DATA)


@pytest.mark.parametrize(("config", "expected"), [
    (
        {"private-marker": "Title", "axes": [{"calls": [{"method": "plot", "args": [[1, 2]]}]}]},
        'config must contain axes and optional figure and theme settings. Add titles and labels as axes calls '
        'such as {"method":"set_title","args":["Title"]}, or set figure.suptitle.',
    ),
    (
        {"axes": [{"private-marker": "Month", "calls": [{"method": "plot", "args": [[1, 2]]}]}]},
        'axes[0] - each axes entry supports subplot, projection, and calls. Add titles, labels, ticks, legend, '
        'and grid as calls such as {"method":"set_xlabel","args":["Month"]}.',
    ),
    (
        {"axes": [{"calls": [{"method": "set_title", "args": ["private-marker", "private-marker"]}]}]},
        "axes[0].calls[0] (set_title) - accepts at most 1 positional arguments; pass other options in kwargs",
    ),
])
def test_misplaced_options_point_to_axes_calls(config, expected):
    with pytest.raises(server.InputError) as error:
        rendering.create_chart(config, DATA)

    assert str(error.value) == expected


@pytest.mark.parametrize("format", ["png", "svg"])
def test_text_annotate_and_positional_grid_label_values(format):
    config = {"axes": [{"calls": [
        {"method": "plot", "args": [{"$data": "x"}, {"$data": "y"}], "kwargs": {"marker": "o"}},
        {"method": "grid", "args": [True]},
        {"method": "text", "args": [1, 2, "2"], "kwargs": {"ha": "center", "va": "bottom", "fontsize": 8}},
        {"method": "annotate", "args": ["4", [2, 4]], "kwargs": {"xytext": [0, 6], "textcoords": "offset points", "ha": "center"}},
    ]}]}

    image, metadata = rendering.create_chart(config, DATA, format=format)

    assert metadata["plotCalls"] == 4
    if format == "svg":
        # Text is drawn as glyph paths, so count the SVG text groups with and without the two labels.
        def text_groups(svg):
            return sum(element.get("id", "").startswith("text_") for element in ElementTree.fromstring(svg).iter())

        unlabelled = {"axes": [{"calls": config["axes"][0]["calls"][:2]}]}
        assert text_groups(image) == text_groups(rendering.create_chart(unlabelled, DATA, format="svg")[0]) + 2
    else:
        assert image.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.parametrize("call", [
    {"method": "text", "args": [1, 2, "x" * 501]},
    {"method": "annotate", "args": ["x" * 501, [1, 2]]},
])
def test_value_labels_respect_the_label_limit(call):
    config = {"axes": [{"calls": [call]}]}
    with pytest.raises(server.InputError, match="MAX_LABEL_CHARS"):
        rendering.create_chart(config, DATA)


@pytest.mark.parametrize("kwargs", [{"arrowprops": {"arrowstyle": "->"}}, {"usetex": True}, {"url": "https://example.com"}])
def test_annotate_rejects_unlisted_options(kwargs):
    config = {"axes": [{"calls": [{"method": "annotate", "args": ["A", [1, 2]], "kwargs": kwargs}]}]}
    with pytest.raises(server.InputError, match="unsupported option"):
        rendering.create_chart(config, DATA)


def test_create_chart_description_shows_the_registered_line_example():
    tool = server.mcp._tool_manager.get_tool("create_chart")

    assert json.dumps(PLOT_EXAMPLES["plot"], separators=(",", ":")) in tool.description


@pytest.mark.parametrize(("call", "data", "expected"), [
    (
        {"method": "private-marker"},
        DATA,
        "axes[1].calls[2] - method is not supported",
    ),
    (
        {"method": "plot", "private-marker": True},
        DATA,
        "axes[1].calls[2] (plot) - each call supports method, args, kwargs, and optional colorbar",
    ),
    (
        {"method": "plot", "kwargs": {"private-marker": True}},
        DATA,
        "axes[1].calls[2] (plot) - unsupported option",
    ),
    (
        {"method": "set_xlabel"},
        DATA,
        "axes[1].calls[2] (set_xlabel) - requires valid positional or keyword arguments",
    ),
    (
        {"method": "plot", "args": [{"$data": "private-marker"}]},
        DATA,
        "axes[1].calls[2] (plot) - a $data reference names a missing column",
    ),
    (
        {"method": "plot", "args": [[1, 2], ["private-marker"], "o-"]},
        DATA,
        "axes[1].calls[2] (plot) - x and y must have the same number of rows.",
    ),
    (
        {"method": "plot", "args": [{"$data": "x"}, {"$data": "private-marker"}]},
        {"format": "columns", "values": {"x": [1, 2], "y": [3, 4], "private-marker": [3]}},
        "axes[1].calls[2] (plot) - x and y must have the same number of rows.",
    ),
    (
        {"method": "hist", "args": [[1, 2]], "kwargs": {"bins": 1_000_000_000}},
        DATA,
        "axes[1].calls[2] (hist) - histogram bins exceeds the configured limit",
    ),
])
def test_chart_call_validation_reports_safe_location(call, data, expected, monkeypatch):
    config = simple_config()
    config["axes"][0]["subplot"] = [1, 3, 3]
    config["axes"].append({
        "subplot": [1, 3, 2],
        "calls": [{"method": "grid"}, {"method": "set_title", "args": ["private-marker"]}, call],
    })
    monkeypatch.setattr(rendering, "Figure", lambda **kwargs: pytest.fail("created a figure"))

    with pytest.raises(rendering.InputError) as error:
        rendering.create_chart(config, data)

    assert str(error.value).startswith(expected)
    assert "private-marker" not in str(error.value)


@pytest.mark.parametrize("args", [
    [[1, 2]],
    [[1, 2], "o-"],
    [[1, 2], [[3, 4], [5, 6]], "o-"],
    [[1, 2], "o-", [3, 4, 5]],
    [[1, 2], [3, 4], "o-", [1, 2, 3], [4, 5, 6]],
])
def test_valid_line_plot_argument_forms(args):
    png, _ = rendering.create_chart(simple_config(args=args), DATA)

    assert png.startswith(b"\x89PNG")


def test_png_output_error_reports_safe_stage(monkeypatch):
    def fail_to_draw(*args, **kwargs):
        raise RuntimeError("private-marker")

    monkeypatch.setattr(rendering.Figure, "savefig", fail_to_draw)
    with pytest.raises(rendering.InputError) as error:
        rendering.create_chart(simple_config(), DATA)

    assert str(error.value).startswith("PNG output - Matplotlib could not draw the figure")
    assert "axes[" not in str(error.value)
    assert "private-marker" not in str(error.value)


def test_native_memory_error_propagates_to_worker(monkeypatch):
    def fail_to_plot(*args, **kwargs):
        raise MemoryError

    monkeypatch.setattr(rendering.Axes, "plot", fail_to_plot)
    with pytest.raises(MemoryError):
        rendering.create_chart(simple_config(), DATA)


def test_unknown_method_is_rejected_before_dispatch():
    cfg = simple_config()
    cfg["axes"][0]["calls"][0]["method"] = "__import__"
    with pytest.raises(server.InputError, match="method is not supported"):
        rendering._validate_config(cfg)


def test_missing_data_reference_is_rejected():
    cfg = simple_config()
    with pytest.raises(server.InputError, match="missing column"):
        rendering._render(cfg, {"x": [1, 2]})


def test_unsupported_method_kwargs_are_rejected():
    with pytest.raises(server.InputError, match="unsupported option"):
        rendering._validate_kwargs("plot", {"exec": "print(1)"})


@pytest.mark.parametrize("csv_text", [
    "x,x\n1,2\n", "x,y\n1\n", "x,y\n1,NaN\n", "x,y\n1,2,3\n", "x,y\n1,1e9999\n",
])
def test_rejects_bad_csv(csv_text):
    with pytest.raises(server.InputError):
        rendering._prepare_data({"format": "csv", "csv": csv_text})


def test_subplot_and_polar_composition_renders():
    config = {
        "figure": {"figsize": [4, 2], "dpi": 80, "tight_layout": True},
        "axes": [
            {"subplot": [1, 2, 1], "calls": [{"method": "plot", "args": [{"$data": "theta"}, {"$data": "r"}]}]},
            {"subplot": [1, 2, 2], "projection": "polar", "calls": [{"method": "scatter", "args": [{"$data": "theta"}, {"$data": "r"}]}]},
        ],
    }
    png, _, _ = rendering._render(config, {"theta": [0.1, 0.5, 0.8], "r": [1, 2, 3]})
    assert png.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.parametrize("name", [*PLOT_METHODS, "subplots"])
def test_published_chart_examples_render_after_json_round_trip(name):
    detail = rendering._catalog(name)
    assert detail["name"] == name
    payload = json.loads(json.dumps(detail["example_payload"], allow_nan=False))
    assert set(payload) == {"config", "data"}
    axes = payload["config"]["axes"]
    if name == "subplots":
        assert [axis["subplot"] for axis in axes] == [[1, 2, 1], [1, 2, 2]]
        assert [axis["calls"][0]["method"] for axis in axes] == ["plot", "scatter"]
    else:
        assert detail["example"] == PLOT_METHODS[name].example
        assert detail["keyword_options"] == list(PLOT_METHODS[name].kwargs)
        assert axes[0]["calls"][0]["method"] == name
        if name == "imshow":
            assert axes[0]["calls"][0]["colorbar"] is True
        if name == "scatter":
            call = axes[0]["calls"][0]
            assert call["args"][0] == {"$data": "x"}
            assert call["kwargs"]["c"] == {"$data": "value"}

    png, metadata = rendering.create_chart(**payload)
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack(">II", png[16:24])
    assert (width, height) == (metadata["width"], metadata["height"])
    assert width > 0 and height > 0


def test_api_key_and_request_size_middleware():
    async def run_case(authorization, body, max_bytes):
        invoked = False
        sent = []

        async def inner(scope, receive, send):
            nonlocal invoked
            invoked = True
            message = await receive()
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": message["body"]})

        middleware = server.ApiKeyAndBodyLimit(inner, "testing-key-that-is-long-enough", max_bytes)
        messages = iter([{"type": "http.request", "body": body, "more_body": False}])

        async def receive():
            return next(messages)

        async def send(message):
            sent.append(message)

        await middleware({"type": "http", "headers": [(b"authorization", authorization)]}, receive, send)
        return invoked, sent

    invoked, sent = asyncio.run(run_case(b"Bearer wrong", b"{}", 100))
    assert not invoked and sent[0]["status"] == 401
    invoked, sent = asyncio.run(run_case(b"Bearer testing-key-that-is-long-enough", b"12345", 4))
    assert not invoked and sent[0]["status"] == 413
    invoked, sent = asyncio.run(run_case(b"Bearer testing-key-that-is-long-enough", b"{}", 0))
    assert invoked and sent[0]["status"] == 200


def test_zero_disables_configured_limits(monkeypatch):
    monkeypatch.setattr(rendering, "LIMITS", rendering.Limits(rows=0, columns=0, array_elements=0, data_bytes=0))
    columns, rows, _ = rendering._prepare_data({"format": "columns", "values": {"x": [1, 2], "y": [3, 4]}})
    assert rows == 2 and set(columns) == {"x", "y"}


def test_audit_log_contains_time_caller_and_action_without_payload():
    class Capture(logging.Handler):
        def __init__(self):
            super().__init__()
            self.records = []

        def emit(self, record):
            self.records.append(record)

    capture = Capture()
    server._audit_logger.addHandler(capture)
    try:
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "create_chart", "arguments": {"secret_label": "do not log this"}},
        }).encode()
        actions = server._audit_action(body, {})
        server._audit({"client": ("192.0.2.4", 4567), "method": "POST", "path": "/mcp", "http_version": "1.1"}, actions[0], 200, time.monotonic())
    finally:
        server._audit_logger.removeHandler(capture)

    message = server._audit_logger.handlers[0].formatter.format(capture.records[0])
    assert "INFO matplotlib_mcp.access:" in message
    assert '192.0.2.4:4567 - "POST /mcp HTTP/1.1" 200' in message
    assert "action=create_chart" in message
    assert "do not log this" not in message
    assert " UTC INFO " in message


def test_concurrent_tool_calls_return_isolated_previews():
    configs = [simple_config("bar") if index % 2 else simple_config() for index in range(4)]
    inputs = [
        (config, {"format": "columns", "values": {"x": [1, 2], "y": [index + 1, index + 2]}})
        for index, config in enumerate(configs)
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda pair: rendering.create_chart(*pair), inputs))
    assert len(results) == 4
    assert all(result[0].startswith(b"\x89PNG\r\n\x1a\n") for result in results)


def test_column_vectors_can_have_different_lengths():
    data = {"format": "columns", "values": {"values": [3, 2], "edges": [0, 1, 2]}}
    config = simple_config("stairs", [{"$data": "values"}, {"$data": "edges"}])
    result = rendering.create_chart(config, data)
    assert result[1]["rows"] == 3


def test_row_limit_checks_every_column(monkeypatch):
    monkeypatch.setattr(rendering, "LIMITS", rendering.Limits(rows=2))
    with pytest.raises(server.InputError, match="row count"):
        rendering._prepare_data({"format": "columns", "values": {"a": [1], "b": [1, 2, 3]}})


def test_reported_dimensions_match_png_for_fractional_pixels():
    config = simple_config()
    config["figure"] = {"figsize": [3.009, 2.009], "dpi": 100}
    result = rendering.create_chart(config, DATA)
    metadata = result[1]
    assert (metadata["width"], metadata["height"]) == struct.unpack(">II", result[0][16:24])


@pytest.mark.parametrize("figure", [
    {"figsize": [1e308, 1], "dpi": 100},
    {"figsize": [10 ** 400, 1]},
    {"dpi": True},
    {"figsize": [True, 1]},
])
def test_rejects_invalid_figure_dimensions(figure):
    config = simple_config()
    config["figure"] = figure
    with pytest.raises(server.InputError):
        rendering._validate_config(config)


def test_rejects_oversized_subplot_grid():
    config = simple_config()
    config["axes"][0]["subplot"] = [1_000_000, 1_000_000, 1]
    with pytest.raises(server.InputError, match="subplot grid cells"):
        rendering._validate_config(config)


@pytest.mark.parametrize("method,args,kwargs", [
    ("hist", [[1, 2], 201], {}),
    ("hist", [[1, 2]], {"bins": list(range(202))}),
    ("hist", [[1, 2]], {"bins": "auto"}),
    ("hist2d", [[1, 2], [1, 2], [201, 2]], {}),
    ("hist2d", [[1, 2], [1, 2]], {"bins": [2, list(range(202))]}),
    ("hexbin", [[1, 2], [1, 2]], {"gridsize": 100_000}),
    ("hexbin", [[1, 2], [1, 2]], {"bins": 1_000_000}),
    ("contour", [[[1, 2], [2, 3]], 201], {}),
    ("contourf", [[[1, 2], [2, 3]]], {"levels": list(range(201))}),
    ("tricontour", [[0, 1, 0], [0, 0, 1], [1, 2, 3], 201], {}),
])
def test_allocation_limits_cover_positional_and_vector_options(method, args, kwargs):
    with pytest.raises(server.InputError):
        rendering.create_chart(simple_config(method, args, kwargs), DATA)


def test_bin_limit_applies_after_resolving_data():
    config = simple_config("hist", [[1, 2]], {"bins": {"$data": "edges"}})
    with pytest.raises(server.InputError, match="histogram bins"):
        rendering.create_chart(config, {"format": "columns", "values": {"edges": list(range(202))}})


def test_zero_disables_bin_limit(monkeypatch):
    monkeypatch.setattr(rendering, "LIMITS", rendering.Limits(bins=0))
    result = rendering.create_chart(simple_config("hist", [[1, 2]], {"bins": "auto"}), DATA)
    assert result[0].startswith(b"\x89PNG")


@pytest.mark.parametrize("method,kwargs", [
    ("streamplot", {"density": 1_000_000}),
    ("violinplot", {"points": 1_000_000}),
])
def test_generated_sampling_sizes_are_bounded(method, kwargs):
    with pytest.raises(server.InputError, match="configured limit"):
        rendering.create_chart(simple_config(method, [[1, 2]], kwargs), DATA)


def test_positional_streamplot_density_is_bounded():
    config = simple_config("streamplot", [[0, 1], [0, 1], [[1, 1], [1, 1]], [[0, 0], [0, 0]], 1_000_000])
    with pytest.raises(server.InputError, match="density grid"):
        rendering.create_chart(config, DATA)


def test_inline_configuration_arrays_are_bounded(monkeypatch):
    monkeypatch.setattr(rendering, "LIMITS", rendering.Limits(array_elements=20))
    with pytest.raises(server.InputError, match="configuration element count"):
        rendering.create_chart(simple_config("plot", [list(range(21))]), DATA)


@pytest.mark.parametrize("properties", [
    {"usetex": True}, {"parse_math": True},
    {"fontproperties": {"fname": "/tmp/font.ttf"}},
    {"fontproperties": "sans:file=/tmp/font.ttf"},
])
def test_nested_text_properties_cannot_enable_tex_or_font_files(properties):
    config = simple_config("set_title", ["Private title"], {"fontdict": properties})
    with pytest.raises(server.InputError, match="not supported"):
        rendering.create_chart(config, DATA)


@pytest.mark.parametrize("method,kwargs", [
    ("set_title", {"label": "Chart"}),
    ("set_xlabel", {"xlabel": "X"}),
    ("set_xticks", {"ticks": [1, 2]}),
    ("axhspan", {"ymin": 1, "ymax": 2}),
])
def test_setup_methods_accept_required_keyword_arguments(method, kwargs):
    config = {"axes": [{"calls": [{"method": method, "kwargs": kwargs}]}]}
    assert rendering.create_chart(config, DATA)[0].startswith(b"\x89PNG")


def test_matplotlib_warnings_do_not_expose_chart_labels(capsys, caplog):
    config = simple_config("set_title", ["\U0010ffff"], {"fontdict": {"family": "private-font-family"}})
    rendering.create_chart(config, DATA)
    assert "private-font-family" not in caplog.text
    assert "Glyph" not in capsys.readouterr().err


def test_middleware_replays_body_then_waits_for_real_disconnect():
    async def run():
        delivered = []
        messages = iter([
            {"type": "http.request", "body": b"first", "more_body": True},
            {"type": "http.request", "body": b"second", "more_body": False},
            {"type": "http.request", "body": b"", "more_body": False},
            {"type": "http.disconnect"},
        ])

        async def receive():
            return next(messages)

        async def send(message):
            pass

        async def inner(scope, receive, send):
            delivered.extend([await receive(), await receive(), await receive()])

        middleware = server.ApiKeyAndBodyLimit(inner, "testing-key-that-is-long-enough", 100)
        scope = {"type": "http", "headers": [(b"authorization", b"Bearer testing-key-that-is-long-enough")]}
        await middleware(scope, receive, send)
        assert delivered[0] == {"type": "http.request", "body": b"firstsecond", "more_body": False}
        assert delivered[1]["type"] == "http.request"
        assert delivered[2]["type"] == "http.disconnect"

    asyncio.run(run())


def test_middleware_does_not_dispatch_incomplete_body():
    async def run():
        async def inner(scope, receive, send):
            pytest.fail("incomplete request must not reach MCP")

        async def receive():
            return {"type": "http.disconnect"}

        async def send(message):
            pytest.fail("cannot respond after disconnect")

        middleware = server.ApiKeyAndBodyLimit(inner, "testing-key-that-is-long-enough", 100)
        await middleware({"type": "http", "headers": [(b"authorization", b"Bearer testing-key-that-is-long-enough")]}, receive, send)

    asyncio.run(run())


def test_chart_tool_keeps_event_loop_responsive(monkeypatch):
    async def run():
        started, release = asyncio.Event(), asyncio.Event()

        class FakeRenderer:
            async def render(self, config, data, *, format):
                started.set()
                await release.wait()
                return b"png", {"width": 1, "mimeType": "image/png"}

        monkeypatch.setattr(server, "_renderer", lambda: FakeRenderer())
        task = asyncio.create_task(server._create_chart_tool({}, {}))
        await asyncio.wait_for(started.wait(), 2)
        assert not task.done()
        release.set()
        assert base64.b64decode((await task).content[0].data, validate=True) == b"png"

    asyncio.run(run())


def test_mcp_http_initialize_list_and_render(caplog):
    caplog.set_level(logging.INFO)
    import httpx

    http_app = server.mcp.streamable_http_app()
    app = server.ApiKeyAndBodyLimit(http_app, server.API_KEY, rendering.LIMITS.request_bytes)
    headers = {
        "Authorization": f"Bearer {server.API_KEY}",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-03-26",
    }
    async def run():
        async with http_app.router.lifespan_context(http_app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000", headers=headers,
        ) as client:
            async def request(method, params=None):
                response = await client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
                assert response.status_code == 200, response.text
                return response.json()["result"]

            initialized = await request("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1"},
            })
            assert initialized["serverInfo"]["name"] == "Matplotlib Charts"
            tools = {tool["name"]: tool for tool in (await request("tools/list"))["tools"]}
            assert tools.keys() == {"create_chart", "list_chart_types"}
            schema = tools["create_chart"]["inputSchema"]
            assert set(schema["required"]) == {"config", "data"}
            assert schema["properties"]["format"]["default"] == "png"
            assert set(schema["properties"]["format"]["enum"]) == {"png", "svg"}

            overview = await request("tools/call", {"name": "list_chart_types"})
            assert not overview.get("isError")
            assert "structuredContent" not in overview
            overview_content, = overview["content"]
            assert json.loads(overview_content["text"]) == rendering._catalog()

            detail = await request("tools/call", {"name": "list_chart_types", "arguments": {"name": "scatter"}})
            assert not detail.get("isError")
            assert "structuredContent" not in detail
            detail_content, = detail["content"]
            arguments = json.loads(detail_content["text"])["example_payload"]
            result = await request("tools/call", {"name": "create_chart", "arguments": arguments})
            assert not result.get("isError")
            image, text = result["content"]
            assert image["type"] == "image"
            assert image["mimeType"] == "image/png"
            png = base64.b64decode(image["data"], validate=True)
            assert png.startswith(b"\x89PNG\r\n\x1a\n")
            metadata = result["structuredContent"]
            assert (metadata["width"], metadata["height"]) == struct.unpack(">II", png[16:24])
            assert text["type"] == "text"
            assert json.loads(text["text"]) == metadata
            explicit_png = await request("tools/call", {
                "name": "create_chart", "arguments": {**arguments, "format": "png"},
            })
            assert explicit_png == result

            renderer = server._renderer()
            process = renderer.process
            assert process is not None
            try:
                svg = "{http://www.w3.org/2000/svg}"
                href = "{http://www.w3.org/1999/xlink}href"
                for chart_type in ("plot", "imshow"):
                    detail = await request("tools/call", {
                        "name": "list_chart_types", "arguments": {"name": chart_type},
                    })
                    payload = json.loads(detail["content"][0]["text"])["example_payload"]
                    result = await request("tools/call", {
                        "name": "create_chart", "arguments": {**payload, "format": "svg"},
                    })
                    assert not result.get("isError"), result
                    image, text = result["content"]
                    assert image["type"] == "image"
                    assert image["mimeType"] == "image/svg+xml"
                    metadata = result["structuredContent"]
                    assert json.loads(text["text"]) == metadata
                    assert metadata["mimeType"] == "image/svg+xml"
                    assert (metadata["width"], metadata["height"]) == (800, 500)
                    root = ElementTree.fromstring(base64.b64decode(image["data"], validate=True))
                    assert root.tag == f"{svg}svg"
                    assert (root.attrib["width"], root.attrib["height"]) == ("576pt", "360pt")
                    axes = root.find(f".//{svg}g[@id='axes_1']")
                    assert axes is not None
                    assert axes.find(f".//{svg}path") is not None
                    raster_images = root.findall(f".//{svg}image")
                    if chart_type == "plot":
                        assert any(
                            group.attrib.get("id", "").startswith("line2d_")
                            and group.find(f"{svg}path[@clip-path]") is not None
                            for group in axes.iter(f"{svg}g")
                        )
                        assert not raster_images
                    else:
                        heatmap = axes.find(f".//{svg}image")
                        assert heatmap is not None
                        for raster_image in raster_images:
                            mime_prefix, encoded = raster_image.attrib[href].split(",", 1)
                            assert mime_prefix == "data:image/png;base64"
                            assert base64.b64decode(encoded).startswith(b"\x89PNG\r\n\x1a\n")
                    assert renderer.process is process

                result = await request("tools/call", {
                    "name": "create_chart", "arguments": {**arguments, "format": "private-marker"},
                })
                assert result["isError"]
                assert "format must be 'png' or 'svg'" in result["content"][0]["text"]
                assert "private-marker" not in json.dumps(result)

                for key, option in (("url", "private-marker"), ("urls", ["private-marker"])):
                    config = simple_config()
                    config["axes"][0]["calls"].append({
                        "method": "set_title", "args": ["Title"], "kwargs": {"fontdict": {key: option}},
                    })
                    result = await request("tools/call", {
                        "name": "create_chart", "arguments": {"config": config, "data": DATA, "format": "svg"},
                    })
                    assert result["isError"]
                    assert "SVG output does not support artist hyperlinks" in result["content"][0]["text"]
                    assert "private-marker" not in json.dumps(result)

                for bad_call, expected in (
                    (
                        {"method": "plot", "args": [[1, 2], ["private-marker"]]},
                        "x and y must have the same number of rows.",
                    ),
                    (
                        {"method": "plot", "args": [[1, 2]], "kwargs": {"color": "private-marker"}},
                        "Matplotlib rejected this call.",
                    ),
                ):
                    config = simple_config()
                    config["axes"][0]["subplot"] = [1, 2, 2]
                    config["axes"].append({"subplot": [1, 2, 1], "calls": [{"method": "grid"}, bad_call]})
                    result = await request("tools/call", {
                        "name": "create_chart", "arguments": {"config": config, "data": DATA},
                    })
                    assert result["isError"]
                    assert f"axes[1].calls[1] (plot) - {expected}" in result["content"][0]["text"]
                    assert "private-marker" not in json.dumps(result)
                    assert renderer.process is process

                await request("ping")
                result = await request("tools/call", {"name": "create_chart", "arguments": {"config": simple_config(), "data": DATA}})
                assert not result.get("isError")
                assert result["content"][0]["mimeType"] == "image/png"
                assert renderer.process is process
            finally:
                await renderer.close()

        assert "private-marker" not in caplog.text

    asyncio.run(run())


@pytest.fixture
def encoding_http_app(monkeypatch):
    # MCP session managers can only enter their lifespan once.
    monkeypatch.setattr(server.mcp, "_session_manager", None)
    return server.mcp.streamable_http_app()


@pytest.mark.parametrize("encoding,bom", [
    ("utf-16-le", b""), ("utf-16-le", b"\xff\xfe"),
    ("utf-16-be", b""), ("utf-16-be", b"\xfe\xff"),
    ("utf-32-le", b""), ("utf-32-le", b"\xff\xfe\x00\x00"),
    ("utf-32-be", b""), ("utf-32-be", b"\x00\x00\xfe\xff"),
])
@pytest.mark.parametrize("kind", ["ordinary", "nested", "large_nested", "dense"])
def test_mcp_http_rejects_alternative_json_encodings(encoding, bom, kind, encoding_http_app):
    import httpx

    params = {"padding": "\u0122"}
    if kind in {"nested", "large_nested"}:
        nested = 1
        for _ in range(80):
            nested = [nested]
        params["nested"] = nested
        if kind == "large_nested":
            params["large_padding"] = "x" * 9000
    elif kind == "dense":
        params["objects"] = [{} for _ in range(130_000)]
    text = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": params}, ensure_ascii=False)
    http_app = encoding_http_app
    app = server.ApiKeyAndBodyLimit(http_app, server.API_KEY, rendering.LIMITS.request_bytes)
    headers = {
        "Authorization": f"Bearer {server.API_KEY}",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-03-26",
        "Content-Type": f"application/json; charset={encoding}",
    }

    async def run():
        async with http_app.router.lifespan_context(http_app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000", headers=headers,
        ) as client:
            response = await client.post("/mcp", content=bom + text.encode(encoding))
            assert response.status_code == 400
            assert response.json() == {"error": "request body must be UTF-8 JSON without raw NUL bytes"}
            assert app.reading == app.inflight == app.waiting == app.buffered_bytes == 0
            response = await client.post("/mcp", content=text.encode("utf-8"))
            assert response.status_code == (200 if kind == "ordinary" else 413)
            response = await client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "ping"})
            assert response.status_code == 200 and response.json()["result"] == {}

    asyncio.run(run())


@pytest.mark.parametrize("bom", [b"", b"\xef\xbb\xbf"])
@pytest.mark.parametrize("padding_size", [0, 9000])
def test_mcp_http_accepts_utf8_unicode_and_escaped_strings(bom, padding_size, encoding_http_app):
    import httpx

    text = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "ping",
        "params": {"text": '\u0122 café 日本語 😀 "quoted" \\ \x00', "padding": "x" * padding_size},
    }, ensure_ascii=False)
    body = bom + text.encode("utf-8")
    assert server._audit_action(body, {}) == ["ping"]
    http_app = encoding_http_app
    app = server.ApiKeyAndBodyLimit(http_app, server.API_KEY, rendering.LIMITS.request_bytes)

    async def run():
        async with http_app.router.lifespan_context(http_app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000",
            headers={
                "Authorization": f"Bearer {server.API_KEY}",
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "MCP-Protocol-Version": "2025-03-26",
            },
        ) as client:
            response = await client.post("/mcp", content=body)
            assert response.status_code == 200 and response.json()["result"] == {}

    asyncio.run(run())


def test_deeply_nested_audit_payload_does_not_crash():
    assert server._audit_action(b"[" * 2000 + b"]" * 2000, {}) == ["request"]


def test_unknown_paths_do_not_leak_secrets_to_access_logs():
    class Capture(logging.Handler):
        def emit(self, record):
            messages.append(record.getMessage())

    messages = []
    handler = Capture()
    server._audit_logger.addHandler(handler)
    try:
        server._audit({"path": "/private-token", "method": "GET"}, "request", 404, time.monotonic())
    finally:
        server._audit_logger.removeHandler(handler)
    assert "private-token" not in messages[0]

