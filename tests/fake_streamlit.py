"""A tiny stand-in for the streamlit module so main.py can be exercised without a server.

It mimics the parts of Streamlit that OSLab uses, including a few of its strictness rules
(for example a slider whose min is not below its max raises an exception).
It is a development aid for the smoke test only; the real app runs on real Streamlit.
"""
import types


class StreamlitAPIException(Exception):
    pass


class RerunException(Exception):
    pass


class SS(dict):
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


class Ctx:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __getattr__(self, name):
        return getattr(ST, name)


ST = types.ModuleType("streamlit")
ST.StreamlitAPIException = StreamlitAPIException
ST.session_state = SS()
ST.HTML = []
ST.TOASTS = []
ST.PRESSED = set()
ST.OVERRIDES = {}
ST.balloons_count = 0
ST.keys_seen = []


def _key_check(key):
    if key is not None:
        if key in ST.keys_seen:
            raise StreamlitAPIException(f"DuplicateWidgetID: {key}")
        ST.keys_seen.append(key)


def _widget(key, default):
    if key in ST.OVERRIDES:
        ST.session_state[key] = ST.OVERRIDES[key]
    if key is None:
        return default
    if key not in ST.session_state:
        ST.session_state[key] = default
    return ST.session_state[key]


def markdown(body, unsafe_allow_html=False, **kw):
    ST.HTML.append(str(body))


def button(label, key=None, on_click=None, args=(), kwargs=None, disabled=False, type="secondary", **kw):
    _key_check(key)
    pressed = (key in ST.PRESSED) and not disabled
    if pressed and on_click:
        on_click(*args, **(kwargs or {}))
    return pressed


def text_area(label, value="", height=None, key=None, **kw):
    _key_check(key)
    if height is not None and height < 68:
        raise StreamlitAPIException("height must be >= 68")
    return _widget(key, value)


text_input = text_area


def number_input(label, min_value=None, max_value=None, value=None, step=None, key=None, disabled=False, **kw):
    _key_check(key)
    v = _widget(key, value)
    if min_value is not None and v < min_value or max_value is not None and v > max_value:
        raise StreamlitAPIException(f"number_input value {v} outside [{min_value}, {max_value}]")
    return v


def radio(label, options, index=0, key=None, horizontal=False, disabled=False, label_visibility="visible", **kw):
    _key_check(key)
    options = list(options)
    return _widget(key, None if index is None else options[index])


def selectbox(label, options, index=0, key=None, on_change=None, **kw):
    _key_check(key)
    options = list(options)
    before = ST.session_state.get(key)
    v = _widget(key, options[index])
    if on_change and key in ST.OVERRIDES and before != v:
        on_change()
    return v


def slider(label, min_value=None, max_value=None, value=None, key=None, disabled=False, **kw):
    _key_check(key)
    if min_value >= max_value:
        raise StreamlitAPIException("Slider min_value must be less than the max_value")
    v = _widget(key, value)
    if not (min_value <= v <= max_value):
        raise StreamlitAPIException(f"Slider value {v} outside [{min_value}, {max_value}]")
    return v


def select_slider(label, options=(), value=None, key=None, **kw):
    _key_check(key)
    return _widget(key, value if value is not None else list(options)[0])


def checkbox(label, value=False, key=None, **kw):
    _key_check(key)
    return _widget(key, value)


def columns(spec, **kw):
    n = spec if isinstance(spec, int) else len(spec)
    return [Ctx() for _ in range(n)]


def tabs(labels):
    return [Ctx() for _ in labels]


def pyplot(fig, **kw):
    assert fig.axes, "empty figure"


def toast(msg, **kw):
    ST.TOASTS.append(msg)


def balloons():
    ST.balloons_count += 1


def rerun():
    raise RerunException()


for _n in ("caption", "write", "progress", "set_page_config", "subheader", "title", "header"):
    setattr(ST, _n, lambda *a, **k: None)
ST.markdown, ST.button, ST.text_area, ST.text_input, ST.number_input = markdown, button, text_area, text_input, number_input
ST.radio, ST.selectbox, ST.slider, ST.select_slider, ST.checkbox = radio, selectbox, slider, select_slider, checkbox
ST.columns, ST.tabs, ST.pyplot, ST.toast, ST.balloons, ST.rerun = columns, tabs, pyplot, toast, balloons, rerun
ST.sidebar = Ctx()
ST.expander = lambda *a, **k: Ctx()
ST.container = lambda *a, **k: Ctx()
ST.empty = lambda *a, **k: Ctx()
ST.RerunException = RerunException
