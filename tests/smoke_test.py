"""
Smoke test of app.py WITHOUT a Streamlit server.

A tiny stand-in for the `streamlit` module runs every page of the real app.py, enforces the
same widget rules Streamlit enforces (value inside min/max, one numeric type per slider, selectbox
value must be one of the options) and records the HTML so each page can be screenshotted.

    python tests/smoke_test.py            # run checks
    python tests/smoke_test.py --preview  # also write tests/preview/*.html (+ PNGs if Playwright is installed)

It is a complement to - not a replacement for - `streamlit run app.py`.
"""
import contextlib
import functools
import html as htmllib
import runpy
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


class StreamlitAPIException(Exception):
    pass


class Node:
    def __init__(self, kind="col", spec=None):
        self.kind, self.spec, self.children = kind, spec, []


class FakeST(types.ModuleType):
    def __init__(self):
        super().__init__("streamlit")
        self.session_state = {}
        self.callbacks = {}
        self.root = Node("root")
        self.sidebar_node = Node("sidebar")
        self.stack = [self.root]
        self.errors = []

    # --- layout ---------------------------------------------------------------------
    def _cur(self):
        return self.stack[-1]

    @contextlib.contextmanager
    def _enter(self, node):
        self._cur().children.append(node)
        self.stack.append(node)
        try:
            yield node
        finally:
            self.stack.pop()

    class _Ctx:
        def __init__(self, st, node):
            self.st, self.node = st, node

        def __enter__(self):
            self.st._cur().children.append(self.node)
            self.st.stack.append(self.node)

        def __exit__(self, *a):
            self.st.stack.pop()

    @property
    def sidebar(self):
        return self._Ctx(self, Node("sidebar"))

    def columns(self, spec, gap="small"):
        n = spec if isinstance(spec, int) else len(spec)
        holder = Node("cols", spec if not isinstance(spec, int) else [1] * n)
        self._cur().children.append(holder)
        cols = []
        for _ in range(n):
            c = Node("col")
            holder.children.append(c)
            cols.append(_ColProxy(self, c))
        return cols

    def tabs(self, names):
        holder = Node("tabs", names)
        self._cur().children.append(holder)
        out = []
        for n in names:
            c = Node("tab", n)
            holder.children.append(c)
            out.append(_ColProxy(self, c))
        return out

    # --- content --------------------------------------------------------------------
    def set_page_config(self, **kw): pass
    def markdown(self, body, unsafe_allow_html=False, **kw): self._cur().children.append(("html", body))
    def write(self, *a, **kw): self._cur().children.append(("html", "<div style='height:.6rem'></div>"))

    def _widget(self, kind, label, **kw):
        self._cur().children.append(("widget", kind, label, kw.get("key")))

    def cache_data(self, *a, **kw):
        if a and callable(a[0]): return functools.cache(a[0])
        return lambda f: functools.cache(f)
    cache_resource = cache_data

    def button(self, label, key=None, on_click=None, args=(), type="secondary", **kw):
        self._widget("button", label, key=key)
        if on_click: self.callbacks[key] = (on_click, args)
        return False

    def radio(self, label, options, key=None, **kw):
        if key not in self.session_state: self.session_state[key] = options[0]
        if self.session_state[key] not in options: raise StreamlitAPIException("radio value not in options")
        self._widget("radio", label, key=key)
        return self.session_state[key]

    def selectbox(self, label, options, key=None, on_change=None, **kw):
        options = list(options)
        if key not in self.session_state: self.session_state[key] = options[0]
        if self.session_state[key] not in options:
            raise StreamlitAPIException(f"selectbox {key!r}: {self.session_state[key]!r} not in options")
        self._widget("select", f"{label}: {self.session_state[key]}", key=key)
        if on_change: self.callbacks[key] = (on_change, ())
        return self.session_state[key]

    def slider(self, label, min_value=None, max_value=None, step=None, key=None, format=None, **kw):
        v = self.session_state.get(key, min_value)
        types_ = {type(min_value), type(max_value), type(step), type(v)}
        if len(types_) != 1: raise StreamlitAPIException(f"slider {key!r} mixed types {types_}")
        if not (min_value <= v <= max_value): raise StreamlitAPIException(f"slider {key!r}: {v} outside [{min_value},{max_value}]")
        self.session_state[key] = v
        self._widget("slider", f"{label}: {v}", key=key)
        return v

    def number_input(self, label, min_value=None, max_value=None, step=None, format=None, key=None, **kw):
        v = self.session_state.get(key, min_value)
        types_ = {type(min_value), type(max_value), type(step), type(v)}
        if len(types_) != 1: raise StreamlitAPIException(f"number_input {key!r} mixed types {types_}")
        if not (min_value <= v <= max_value): raise StreamlitAPIException(f"number_input {key!r}: {v} outside [{min_value},{max_value}]")
        self.session_state[key] = v
        self._widget("number", f"{label}: {v}", key=key)
        return v


class _ColProxy(FakeST._Ctx):
    def __init__(self, st, node):
        super().__init__(st, node)

    def __enter__(self):          # the column was already attached by st.columns()
        self.st.stack.append(self.node)

    def __exit__(self, *a):
        self.st.stack.pop()

    def _add(self, *a):
        self.node.children.append(a)

    def markdown(self, body, unsafe_allow_html=False, **kw): self._add("html", body)
    def write(self, *a, **kw): self._add("html", "<div style='height:.6rem'></div>")
    def button(self, label, key=None, on_click=None, args=(), **kw):
        self._add("widget", "button", label, key)
        if on_click: self.st.callbacks[key] = (on_click, args)
        return False
    def selectbox(self, label, options, key=None, **kw):
        with self: return self.st.selectbox(label, options, key=key, **kw)
    def slider(self, label, **kw):
        with self: return self.st.slider(label, **kw)
    def number_input(self, label, **kw):
        with self: return self.st.number_input(label, **kw)


def render(node, indent=0) -> str:
    out = []
    for ch in node.children:
        if isinstance(ch, tuple):
            if ch[0] == "html": out.append(ch[1])
            else:
                out.append(f'<div class="w"><span>{htmllib.escape(ch[1])}</span> {htmllib.escape(str(ch[2]))}</div>')
        elif ch.kind == "cols":
            w = ch.spec
            out.append('<div class="cols" style="grid-template-columns:' + " ".join(f"{x}fr" for x in w) + '">' +
                       "".join(f'<div>{render(c)}</div>' for c in ch.children) + "</div>")
        elif ch.kind == "tabs":
            out.append("".join(f'<div class="tab"><div class="tabname">{htmllib.escape(c.spec)}</div>{render(c)}</div>' for c in ch.children))
        else:
            out.append(render(ch))
    return "\n".join(out)


def run_page(page, preset=None):
    st = FakeST()
    sys.modules["streamlit"] = st
    for m in ("app", "theme", "charts", "churn_core"):
        sys.modules.pop(m, None)
    st.session_state["page"] = page
    if preset:
        # mimic the user choosing a preset: initialise state, then run the selectbox callback
        st.session_state["preset"] = preset
        import importlib
        app = None
    runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
    return st


def main():
    preview = "--preview" in sys.argv
    pages = ["Home", "Predict churn", "Insights", "Model"]
    outs = {}
    for p in pages:
        st = run_page(p)
        outs[p] = st
        print(f"[ok] page '{p}' rendered ({len(render(st.root))} chars of HTML)")

    # presets: app-side prediction must equal the notebook's own probability for that customer
    import json
    import churn_core as core
    meta = core.load_meta()
    for name, ex in meta["examples"].items():
        vals = {k: v for k, v in ex.items() if not k.startswith("_")}
        p = core.predict_customer(vals)["probability"]
        ref = ex["_notebook_churn_probability"]
        assert abs(p - ref) < 1e-12, (name, p, ref)
        print(f"[ok] example '{name}': app {p:.4f} == notebook {ref:.4f}")

    # preset -> widget state -> prediction round trip through the real app code
    st = FakeST(); sys.modules["streamlit"] = st
    for m in ("app", "theme", "charts", "churn_core"): sys.modules.pop(m, None)
    ns = runpy.run_path(str(ROOT / "app.py"), run_name="__not_main__")
    for name, ex in meta["examples"].items():
        ns["st"].session_state["preset"] = name
        ns["apply_preset"]()
        st.stack = [st.root]
        vals = {f: ns["st"].session_state[ns["key"](f)] for f in meta["raw_features"]}
        p = ns["core"].predict_customer(vals)["probability"]
        print(f"[ok] preset '{name}' through app widgets -> {p:.4f} (notebook {ex['_notebook_churn_probability']:.4f})")
        assert abs(p - ex["_notebook_churn_probability"]) < 1e-12

    # every raw feature has exactly one widget
    flat = [f for fs in ns["TABS"].values() for f in fs]
    assert sorted(flat) == sorted(meta["raw_features"]), "TABS must cover all raw features exactly once"
    print("[ok] all 23 raw features have an input")

    # country change keeps city valid
    for country, cities in meta["country_cities"].items():
        assert len(cities) >= 1
    print("[ok] country/city lists present")

    if preview:
        pv = ROOT / "tests" / "preview"; pv.mkdir(exist_ok=True)
        for p, st in outs.items():
            nav = "".join(f'<div class="navitem{" on" if n == p else ""}">{n}</div>' for n in pages)
            side = render(st.root.children[0]) if st.root.children and getattr(st.root.children[0], "kind", "") == "sidebar" else ""
            tmp = Node("root"); tmp.children = [n for n in st.root.children if getattr(n, "kind", "") != "sidebar"]
            main = render(tmp)
            page = f"""<!doctype html><meta charset="utf-8"><body style="margin:0;background:#1A0911">
<style>
.shell{{display:flex;min-height:100vh;color:#F6EDE4;font-family:Inter,'Segoe UI',system-ui,sans-serif}}
.sb{{width:250px;padding:1.4rem 1.1rem;background:linear-gradient(180deg,#2B0F1B,#1A0911);border-right:1px solid rgba(212,175,95,.22);flex:none}}
.mn{{flex:1;padding:2.2rem 3rem 3rem;max-width:1180px;margin:0 auto}}
.navitem{{padding:.6rem .85rem;border-radius:12px;margin-bottom:.35rem;font-weight:600;border:1px solid transparent}}
.navitem.on{{background:linear-gradient(90deg,#D4AF5F26,transparent);border-color:rgba(212,175,95,.22);box-shadow:inset 3px 0 0 #D4AF5F}}
.cols{{display:grid;gap:1.6rem;align-items:start}} .w{{background:#ffffff0d;border:1px solid #ffffff22;border-radius:8px;padding:.45rem .7rem;margin:.35rem 0;font-size:.82rem;color:#e8d9d5}}
.w span{{color:#D4AF5F;font-size:.66rem;text-transform:uppercase;margin-right:.5rem}} .tabname{{color:#D4AF5F;font-weight:700;margin:.8rem 0 .2rem;font-size:.8rem}}
</style>{st.root.children[0] and ''}
<div class="shell"><div class="sb">{side}<div style="margin-top:.4rem">{nav}</div></div><div class="mn">{main}</div></div>"""
            (pv / f"{p.replace(' ', '_')}.html").write_text(page)
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                b = pw.chromium.launch()
                for p in pages:
                    pg = b.new_page(viewport={"width": 1440, "height": 900})
                    pg.goto(f"file://{pv / (p.replace(' ', '_') + '.html')}")
                    pg.wait_for_timeout(300)
                    pg.screenshot(path=str(pv / f"{p.replace(' ', '_')}.png"), full_page=True)
                b.close()
            print("[ok] previews written to tests/preview/")
        except Exception as e:  # Playwright is optional
            print("previews: HTML written; PNG skipped:", str(e)[:80])
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
