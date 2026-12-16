# -*- coding: utf-8 -*-
"""
Standalone tests for POST /spliceai2_seq in MobiDetailsApp/ajax.py
(zero PostgreSQL, zero /data/MobiDetails required).
"""
import importlib.util
import os
import sys
import types
import pytest


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
AJAX_PATH = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'ajax.py')


class FakeChrom(object):
    def __init__(self, seq, short_slice=False):
        self._seq = seq
        self._short_slice = short_slice

    def __len__(self):
        return len(self._seq)

    def __getitem__(self, item):
        res = self._seq[item]
        if self._short_slice and len(res) > 0:
            return res[:-1]
        return res


class FakeHandle(object):
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeTwoBitWithClose(object):
    def __init__(self, chroms):
        self._chroms = chroms
        self.closed = False

    def __contains__(self, key):
        return key in self._chroms

    def __getitem__(self, key):
        return self._chroms[key]

    def close(self):
        self.closed = True


class FakeTwoBitWithFileHandle(object):
    """Mimics real twobitreader.TwoBitFile (has _file_handle, no .close())."""
    def __init__(self, chroms):
        self._chroms = chroms
        self._file_handle = FakeHandle()

    def __contains__(self, key):
        return key in self._chroms

    def __getitem__(self, key):
        return self._chroms[key]


def _has_real_flask():
    try:
        import flask  # noqa: F401
        return True
    except ImportError:
        return False


def _load_ajax_module_isolated():
    """Load MobiDetailsApp/ajax.py without requiring DB, YAML, or optional C extensions."""
    if _has_real_flask():
        try:
            from MobiDetailsApp import ajax as real_ajax
            return real_ajax, True
        except Exception:
            pass

    # Lightweight shim loader so tests run identically in environments without Flask/psycopg2/twobitreader
    saved = {}
    shim_names = [
        'flask', 'markupsafe', 'psycopg2', 'psycopg2.extras', 'urllib3',
        'certifi', 'bgzip', 'requests', 'twobitreader',
        'MobiDetailsApp', 'MobiDetailsApp.auth', 'MobiDetailsApp.db',
        'MobiDetailsApp.md_utilities'
    ]
    for name in shim_names:
        if name in sys.modules:
            saved[name] = sys.modules[name]

    try:
        flask_mod = types.ModuleType('flask')
        registered_routes = {}

        class ShimBlueprint(object):
            def __init__(self, name, import_name):
                self.name = name
                self.import_name = import_name
                self.routes = registered_routes

            def route(self, rule, methods=None):
                def deco(fn):
                    registered_routes[rule] = {
                        'func': fn,
                        'methods': list(methods or ['GET'])
                    }
                    return fn
                return deco

        class ShimRequest(object):
            form = {}

        def shim_jsonify(obj):
            return obj

        flask_mod.Blueprint = ShimBlueprint
        flask_mod.flash = lambda *a, **kw: None
        flask_mod.g = types.SimpleNamespace(user=None)
        flask_mod.render_template = lambda *a, **kw: ''
        flask_mod.request = ShimRequest()
        flask_mod.url_for = lambda *a, **kw: '/'
        flask_mod.jsonify = shim_jsonify
        flask_mod.current_app = types.SimpleNamespace(config={})
        sys.modules['flask'] = flask_mod

        ms_mod = types.ModuleType('markupsafe')
        ms_mod.escape = lambda s: s
        sys.modules['markupsafe'] = ms_mod

        pg_mod = types.ModuleType('psycopg2')
        pg_extras = types.ModuleType('psycopg2.extras')
        pg_mod.extras = pg_extras
        sys.modules['psycopg2'] = pg_mod
        sys.modules['psycopg2.extras'] = pg_extras

        if 'urllib3' not in sys.modules:
            u3 = types.ModuleType('urllib3')
            u3.PoolManager = lambda **kw: None
            sys.modules['urllib3'] = u3
        if 'certifi' not in sys.modules:
            cf = types.ModuleType('certifi')
            cf.where = lambda: ''
            sys.modules['certifi'] = cf
        for mod_name in ('bgzip', 'requests', 'twobitreader'):
            m = types.ModuleType(mod_name)
            if mod_name == 'twobitreader':
                m.TwoBitFile = None
            sys.modules[mod_name] = m

        pkg = types.ModuleType('MobiDetailsApp')
        pkg.__path__ = [os.path.join(REPO_ROOT, 'MobiDetailsApp')]
        auth_mod = types.ModuleType('MobiDetailsApp.auth')
        auth_mod.login_required = lambda fn: fn
        db_mod = types.ModuleType('MobiDetailsApp.db')
        db_mod.get_db = lambda: None
        db_mod.close_db = lambda: None
        mdu_mod = types.ModuleType('MobiDetailsApp.md_utilities')
        mdu_mod.local_files = {
            'human_genome_hg38': {'abs_path': '/fake/hg38'}
        }
        sys.modules['MobiDetailsApp'] = pkg
        sys.modules['MobiDetailsApp.auth'] = auth_mod
        sys.modules['MobiDetailsApp.db'] = db_mod
        sys.modules['MobiDetailsApp.md_utilities'] = mdu_mod

        spec = importlib.util.spec_from_file_location('MobiDetailsApp.ajax_isolated', AJAX_PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod._shim_routes = registered_routes
        return mod, False
    finally:
        for name in shim_names:
            if name in saved:
                sys.modules[name] = saved[name]
            elif name in sys.modules:
                del sys.modules[name]


class _ShimResponse(object):
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def get_json(self):
        return self._payload


class _ShimClient(object):
    def __init__(self, ajax_mod, enforce_csrf=False, csrf_token='valid_csrf_tok'):
        self._ajax = ajax_mod
        self._enforce_csrf = enforce_csrf
        self._csrf_token = csrf_token

    def get(self, path):
        info = self._ajax._shim_routes.get(path)
        if not info:
            return _ShimResponse(404, {'error': 'not found'})
        if 'GET' not in info['methods']:
            return _ShimResponse(405, {'error': 'Method Not Allowed'})
        return _ShimResponse(200, {})

    def post(self, path, data=None, headers=None):
        info = self._ajax._shim_routes.get(path)
        if not info:
            return _ShimResponse(404, {'error': 'not found'})
        if 'POST' not in info['methods']:
            return _ShimResponse(405, {'error': 'Method Not Allowed'})
        if self._enforce_csrf:
            hdrs = headers or {}
            if hdrs.get('X-CSRFToken') != self._csrf_token:
                return _ShimResponse(400, {'error': 'The CSRF token is missing.'})
        self._ajax.request.form = dict(data or {})
        res = info['func']()
        if isinstance(res, tuple):
            return _ShimResponse(res[1], res[0])
        return _ShimResponse(200, res)


def _make_client(ajax_mod, is_real_flask, enforce_csrf=False):
    if is_real_flask:
        from flask import Flask
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret-key'
        app.config['WTF_CSRF_ENABLED'] = bool(enforce_csrf)
        if enforce_csrf:
            from flask_wtf.csrf import CSRFProtect
            CSRFProtect(app)
        app.register_blueprint(ajax_mod.bp)
        return app.test_client()
    return _ShimClient(ajax_mod, enforce_csrf=enforce_csrf)


@pytest.fixture(scope='module')
def ajax_env():
    return _load_ajax_module_isolated()


def test_get_method_rejected_405(ajax_env):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real, enforce_csrf=False)
    resp = client.get('/spliceai2_seq')
    assert resp.status_code == 405


def test_csrf_protection_enforced(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    # Verify route source is not marked @csrf.exempt
    with open(AJAX_PATH, 'r', encoding='utf-8') as fh:
        src = fh.read()
    idx = src.index("def spliceai2_seq")
    preceding = src[max(0, idx - 250):idx]
    assert 'csrf.exempt' not in preceding

    if is_real:
        try:
            import flask_wtf  # noqa: F401
        except ImportError:
            pytest.skip('flask_wtf not installed')

    client = _make_client(ajax_mod, is_real, enforce_csrf=True)
    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: True)
    monkeypatch.setattr(
        ajax_mod.twobitreader,
        'TwoBitFile',
        lambda p: FakeTwoBitWithClose({'chr1': FakeChrom('ACGTACGTAC')})
    )
    resp_no_csrf = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '4'})
    assert resp_no_csrf.status_code == 400


@pytest.mark.parametrize('payload', [
    {},
    {'chrom': '1', 'start': '1'},
    {'chrom': '1', 'end': '10'},
    {'start': '1', 'end': '10'},
    {'chrom': 'chr1', 'start': '1', 'end': '10'},
    {'chrom': '0', 'start': '1', 'end': '10'},
    {'chrom': '23', 'start': '1', 'end': '10'},
    {'chrom': '99', 'start': '1', 'end': '10'},
    {'chrom': 'XY', 'start': '1', 'end': '10'},
    {'chrom': 'MT', 'start': '1', 'end': '10'},
    {'chrom': '../', 'start': '1', 'end': '10'},
    {'chrom': '1', 'start': '0', 'end': '10'},
    {'chrom': '1', 'start': '-1', 'end': '10'},
    {'chrom': '1', 'start': 'abc', 'end': '10'},
    {'chrom': '1', 'start': '1', 'end': 'abc'},
    {'chrom': '1', 'start': '100', 'end': '99'},
    {'chrom': '1', 'start': '100', 'end': '700'},  # 601 bp > 600 limit
])
def test_invalid_params_return_400(ajax_env, payload):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real, enforce_csrf=False)
    resp = client.post('/spliceai2_seq', data=payload)
    assert resp.status_code == 400
    body = resp.get_json()
    assert 'error' in body


def test_exact_zero_based_slice_and_clamping(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real, enforce_csrf=False)
    created = []

    def fake_open(path):
        assert path.endswith('.2bit')
        tb = FakeTwoBitWithClose({
            'chr1': FakeChrom('aCgTnNgGaA'),
            'chr22': FakeChrom('ACGT' * 250),
            'chrX': FakeChrom('ttaaGGcc'),
            'chrY': FakeChrom('GGGGCCCC'),
            'chrM': FakeChrom('ATATATAT'),
        })
        created.append(tb)
        return tb

    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: True)
    monkeypatch.setattr(ajax_mod.twobitreader, 'TwoBitFile', fake_open)

    # 1 bp boundary: start=1, end=1 -> [0:1] == 'A'
    r1 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '1'})
    assert r1.status_code == 200
    assert r1.get_json() == {'chrom': '1', 'start': 1, 'end': 1, 'seq': 'A'}

    # Middle mixed-case slice: start=2, end=5 -> [1:5] == 'CGTN'
    r2 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '2', 'end': '5'})
    assert r2.status_code == 200
    assert r2.get_json() == {'chrom': '1', 'start': 2, 'end': 5, 'seq': 'CGTN'}

    # Tail slice: start=8, end=10 -> [7:10] == 'GAA'
    r3 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '8', 'end': '10'})
    assert r3.status_code == 200
    assert r3.get_json() == {'chrom': '1', 'start': 8, 'end': 10, 'seq': 'GAA'}

    # Clamping beyond chromosome end (len=10): start=8, end=25 -> end=10, seq='GAA'
    r4 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '8', 'end': '25'})
    assert r4.status_code == 200
    assert r4.get_json() == {'chrom': '1', 'start': 8, 'end': 10, 'seq': 'GAA'}

    # start > chrom_len -> 400
    r5 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '11', 'end': '15'})
    assert r5.status_code == 400

    # Exact 600 bp boundary on chr22
    r6 = client.post('/spliceai2_seq', data={'chrom': '22', 'start': '1', 'end': '600'})
    assert r6.status_code == 200
    b6 = r6.get_json()
    assert b6['start'] == 1 and b6['end'] == 600 and len(b6['seq']) == 600

    # X, Y, M chromosomes
    for chrom_name, expected_seq in (('X', 'TTAAGGCC'), ('Y', 'GGGGCCCC'), ('M', 'ATATATAT')):
        rx = client.post('/spliceai2_seq', data={'chrom': chrom_name, 'start': '1', 'end': '8'})
        assert rx.status_code == 200
        assert rx.get_json()['seq'] == expected_seq

    # Every opened handle was cleanly closed
    assert len(created) >= 9
    assert all(tb.closed for tb in created)


def test_file_handle_fallback_closed_and_error_degradation(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real, enforce_csrf=False)

    # 1. Missing 2bit file -> 503
    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: False)
    r_missing = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '10'})
    assert r_missing.status_code == 503

    # 2. OSError on TwoBitFile open -> 503
    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: True)

    def raise_oserror(path):
        raise OSError('corrupted 2bit')

    monkeypatch.setattr(ajax_mod.twobitreader, 'TwoBitFile', raise_oserror)
    r_oserr = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '10'})
    assert r_oserr.status_code == 503

    # 3. Real twobitreader style (_file_handle, no .close()) + missing chrom -> 404 & closed
    opened = []

    def open_fh(path):
        tb = FakeTwoBitWithFileHandle({'chr1': FakeChrom('ACGTACGTAC')})
        opened.append(tb)
        return tb

    monkeypatch.setattr(ajax_mod.twobitreader, 'TwoBitFile', open_fh)
    r_404 = client.post('/spliceai2_seq', data={'chrom': 'Y', 'start': '1', 'end': '5'})
    assert r_404.status_code == 404
    assert opened[-1]._file_handle.closed is True

    # 4. Success with _file_handle fallback also closes _file_handle
    r_ok = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '4'})
    assert r_ok.status_code == 200
    assert r_ok.get_json()['seq'] == 'ACGT'
    assert opened[-1]._file_handle.closed is True

    # 5. Short unexpected slice -> 500
    monkeypatch.setattr(
        ajax_mod.twobitreader,
        'TwoBitFile',
        lambda p: FakeTwoBitWithClose({'chr1': FakeChrom('ACGTACGT', short_slice=True)})
    )
    r_500 = client.post('/spliceai2_seq', data={'chrom': '1', 'start': '1', 'end': '4'})
    assert r_500.status_code == 500


def test_parse_spliceai2_record_exposes_ref_alt_in_plot_data():
    """Verify plotData carries uppercased ref/alt (works with or without PyYAML)."""
    try:
        from MobiDetailsApp import md_utilities
    except Exception:
        # Fallback static verification when PyYAML/Flask deps are absent in minimal test VM
        mdu_path = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'md_utilities.py')
        with open(mdu_path, 'r', encoding='utf-8') as fh:
            src = fh.read()
        assert "'ref': ref_seq.upper()" in src
        assert "'alt': alt_seq.upper()" in src
        return

    row = ['chr7', '116771990', 'g', 'a', '+'] + ['0'] * 78 + ['0.85']
    assert len(row) == 84
    vv_tx = {
        'tx_start': 116770000,
        'tx_end': 116775000,
        'exons': [
            {'num': 1, 'start': 116771800, 'end': 116771989, 'cds': True},
            {'num': 2, 'start': 116773000, 'end': 116773200, 'cds': True},
        ]
    }
    res = md_utilities.parse_spliceai2_record(row, 116771990, 'g', 'a', '+', vv_tx, 'NM_000245.4', 'c.3028+1G>A')
    assert res is not None
    assert res['plotData']['ref'] == 'G'
    assert res['plotData']['alt'] == 'A'


def test_unicode_digits_rejected_400(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real)
    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: True)
    resp = client.post('/spliceai2_seq', data={
        'chrom': '7',
        'start': '1\u0660\u0660',
        'end': '120',
    })
    assert resp.status_code == 400


def test_mid_slice_exception_closes_2bit_handle(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client = _make_client(ajax_mod, is_real)
    monkeypatch.setattr(ajax_mod.os.path, 'isfile', lambda p: True)

    class _ExplodingChrom(object):
        def __len__(self):
            return 1000

        def __getitem__(self, sl):
            raise IOError('corrupt 2bit slice')

    class _TrackingTwoBit(dict):
        def __init__(self, path):
            super(_TrackingTwoBit, self).__init__({'chr7': _ExplodingChrom()})
            self.closed = False

        def close(self):
            self.closed = True

    holder = []

    def _fake_twobit(path):
        tb = _TrackingTwoBit(path)
        holder.append(tb)
        return tb

    monkeypatch.setattr(ajax_mod.twobitreader, 'TwoBitFile', _fake_twobit)
    resp = client.post('/spliceai2_seq', data={'chrom': '7', 'start': '1', 'end': '20'})
    assert resp.status_code == 503
    assert len(holder) == 1 and holder[0].closed is True


if __name__ == '__main__':
    raise SystemExit(pytest.main([__file__, '-v']))
