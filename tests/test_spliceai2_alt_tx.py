# -*- coding: utf-8 -*-
"""
Standalone tests for POST /spliceai2_create_alt_tx in MobiDetailsApp/ajax.py
(zero PostgreSQL, zero live VariantValidator required).
Python 3.6.8 strict (no f-strings, no walrus, no PEP604 unions).
"""
import importlib.util
import json
import os
import re
import sys
import types
import pytest


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
AJAX_PATH = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'ajax.py')
API_PATH = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'api.py')
MD_PATH = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'md.py')
JS_PATH = os.path.join(REPO_ROOT, 'MobiDetailsApp', 'static', 'javascript', 'md_variant.js')

# Exact regex definitions from MobiDetailsApp/sql/md_resources.yaml
MD_REGEXPS = {
    'variant': r'[\dACGTdienulpsv_>\+\*=-]+',
    'gene_symbol': r'[\w\d-]+',
    'ncbi_chrom': r'NC_0{4}\d{1,2}\.\d{1,2}',
    'ncbi_transcript': r'N[MR]_\d+\.\d{1,2}',
}

SRC_VAR_ROW = {
    'gene_symbol': 'MET',
    'chr': '7',
    'g_name': '116759337T>A',
    'ncbi_name': 'NC_000007.14',
}
VALID_FORM = {
    'variant_id': '101',
    'refseq': 'NM_001127500.3',
}


class FakeHttpResponse(object):
    def __init__(self, payload_bytes, status=200):
        self.data = payload_bytes
        self.status = status


class FakeCursor(object):
    def __init__(self, fetchone_seq, execute_error=None):
        self._fetchone_seq = list(fetchone_seq)
        self._execute_error = execute_error
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql, params))
        if self._execute_error is not None:
            raise self._execute_error

    def fetchone(self):
        if self._fetchone_seq:
            return self._fetchone_seq.pop(0)
        return None


class FakeDB(object):
    def __init__(self, fetchone_seq, execute_error=None, rollback_error=None):
        self.cursor_obj = FakeCursor(fetchone_seq, execute_error=execute_error)
        self._rollback_error = rollback_error
        self.rolled_back = False
        self.rollback_count = 0
        self.committed = False

    def cursor(self, cursor_factory=None):
        return self.cursor_obj

    def rollback(self):
        self.rolled_back = True
        self.rollback_count += 1
        if self._rollback_error is not None:
            raise self._rollback_error

    def commit(self):
        self.committed = True


def _extract_api_variant_route_rule():
    with open(API_PATH, 'r', encoding='utf-8') as fh:
        src = fh.read()
    match_obj = re.search(
        r"@bp\.route\('(/api/variant/<int:variant_id>/<string:caller>/)',\s*methods=\['GET'\]\)\s*"
        r"@bp\.route\('[^']+',\s*methods=\['GET'\]\)\s*"
        r"def variant\(",
        src
    )
    assert match_obj is not None, 'Could not locate api.variant route in MobiDetailsApp/api.py'
    return match_obj.group(1)


def _extract_md_gene_route_rule():
    with open(MD_PATH, 'r', encoding='utf-8') as fh:
        src = fh.read()
    match_obj = re.search(
        r"@bp\.route\('(/gene/<string:gene_symbol>)',\s*methods=\['GET',\s*'POST'\]\)\s*"
        r"def gene\(",
        src
    )
    assert match_obj is not None, 'Could not locate md.gene route in MobiDetailsApp/md.py'
    return match_obj.group(1)


def _has_real_flask():
    try:
        import flask  # noqa: F401
        return True
    except ImportError:
        return False


def _load_ajax_module_isolated():
    """Load MobiDetailsApp/ajax.py without requiring PostgreSQL or optional C extensions."""
    if _has_real_flask():
        try:
            from MobiDetailsApp import ajax as real_ajax
            return real_ajax, True
        except Exception:
            pass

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

    api_variant_rule = _extract_api_variant_route_rule()
    md_gene_rule = _extract_md_gene_route_rule()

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

        def shim_jsonify(obj=None, **kwargs):
            if obj is not None:
                return obj
            return kwargs

        def shim_url_for(endpoint, **values):
            if endpoint == 'api.variant':
                vid = int(values['variant_id'])
                if vid < 0:
                    raise ValueError(
                        'Werkzeug IntegerConverter(signed=False) rejects negative variant_id: {0}'.format(vid)
                    )
                return api_variant_rule.replace(
                    '<int:variant_id>', str(vid)
                ).replace(
                    '<string:caller>', str(values['caller'])
                )
            if endpoint == 'md.gene':
                return md_gene_rule.replace('<string:gene_symbol>', str(values['gene_symbol']))
            if endpoint == 'ajax.spliceai2_create_alt_tx':
                return '/spliceai2_create_alt_tx'
            return '/'

        flask_mod.Blueprint = ShimBlueprint
        flask_mod.flash = lambda *a, **kw: None
        flask_mod.g = types.SimpleNamespace(user=None)
        flask_mod.render_template = lambda *a, **kw: ''
        flask_mod.request = ShimRequest()
        flask_mod.url_for = shim_url_for
        flask_mod.jsonify = shim_jsonify
        flask_mod.current_app = types.SimpleNamespace(config={})
        sys.modules['flask'] = flask_mod

        ms_mod = types.ModuleType('markupsafe')
        ms_mod.escape = lambda s: s
        sys.modules['markupsafe'] = ms_mod

        pg_mod = types.ModuleType('psycopg2')
        pg_extras = types.ModuleType('psycopg2.extras')
        pg_extras.DictCursor = object
        pg_mod.extras = pg_extras
        sys.modules['psycopg2'] = pg_mod
        sys.modules['psycopg2.extras'] = pg_extras

        if 'urllib3' not in sys.modules:
            u3 = types.ModuleType('urllib3')
            u3.PoolManager = lambda **kw: None
            u3.Timeout = lambda **kw: kw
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
        mdu_mod.regexp = dict(MD_REGEXPS)
        mdu_mod.urls = {'rest_vv_browser': {'1': 'https://vv.example.org/'}}
        mdu_mod.api_agent = {'Accept': 'application/json', 'User-Agent': 'MobiDetails-Test'}
        mdu_mod.get_running_mode = lambda: 'normal'
        mdu_mod.get_var_beginning = lambda refseq: 'c' if refseq.startswith('NM_') else ('n' if refseq.startswith('NR_') else False)
        mdu_mod.get_vv_api_url = lambda caller='browser': 'https://vv.example.org/'
        mdu_mod.get_vv_token = lambda: 'test_vv_token'
        mdu_mod.vv_internal_server_error = lambda caller, vv_data, key: (
            {'mobidetails_error': 'VariantValidator returned an Internal Server Error for {0}'.format(key)}
            if isinstance(vv_data, dict) and vv_data.get('message') == 'Internal Server Error'
            else 'vv_ok'
        )
        mdu_mod.get_api_key = lambda curs, api_key=None, mode='key_only': {'id': 1, 'username': 'mobidetails'}
        mdu_mod.create_var_vv = lambda *a, **kw: 9001
        sys.modules['MobiDetailsApp'] = pkg
        sys.modules['MobiDetailsApp.auth'] = auth_mod
        sys.modules['MobiDetailsApp.db'] = db_mod
        sys.modules['MobiDetailsApp.md_utilities'] = mdu_mod

        spec = importlib.util.spec_from_file_location('MobiDetailsApp.ajax_alt_tx_isolated', AJAX_PATH)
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
    def __init__(self, ajax_mod, user_holder, enforce_csrf=False, csrf_token='valid_csrf_tok'):
        self._ajax = ajax_mod
        self._user_holder = user_holder
        self._enforce_csrf = enforce_csrf
        self._csrf_token = csrf_token

    def get(self, path):
        info = self._ajax._shim_routes.get(path)
        if not info:
            return _ShimResponse(404, {'mobidetails_error': 'not found'})
        if 'GET' not in info['methods']:
            return _ShimResponse(405, {'mobidetails_error': 'Method Not Allowed'})
        return _ShimResponse(200, {})

    def post(self, path, data=None, headers=None):
        info = self._ajax._shim_routes.get(path)
        if not info:
            return _ShimResponse(404, {'mobidetails_error': 'not found'})
        if 'POST' not in info['methods']:
            return _ShimResponse(405, {'mobidetails_error': 'Method Not Allowed'})
        if self._enforce_csrf:
            hdrs = headers or {}
            if hdrs.get('X-CSRFToken') != self._csrf_token:
                return _ShimResponse(400, {'mobidetails_error': 'The CSRF token is missing.'})
        self._ajax.g.user = self._user_holder['user']
        self._ajax.request.form = dict(data or {})
        res = info['func']()
        self._user_holder['after_user'] = self._ajax.g.user
        if isinstance(res, tuple):
            return _ShimResponse(res[1], res[0])
        return _ShimResponse(200, res)


def _make_client(ajax_mod, is_real_flask, user=None, enforce_csrf=False):
    user_holder = {'user': user, 'after_user': None}
    if is_real_flask:
        from flask import Blueprint, Flask, g as flask_g
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret-key'
        app.config['WTF_CSRF_ENABLED'] = bool(enforce_csrf)
        if enforce_csrf:
            from flask_wtf.csrf import CSRFProtect
            CSRFProtect(app)
        api_rule = _extract_api_variant_route_rule()
        api_bp = Blueprint('api', __name__)

        @api_bp.route(api_rule, methods=['GET'])
        def variant(variant_id=None, caller='browser'):
            return 'ok'

        @app.before_request
        def _inject_user():
            flask_g.user = user_holder['user']

        @app.after_request
        def _capture_user(resp):
            user_holder['after_user'] = getattr(flask_g, 'user', None)
            return resp

        app.register_blueprint(api_bp)
        app.register_blueprint(ajax_mod.bp)
        return app.test_client(), user_holder
    return _ShimClient(ajax_mod, user_holder, enforce_csrf=enforce_csrf), user_holder


@pytest.fixture(scope='module')
def ajax_env():
    return _load_ajax_module_isolated()


def _patch_common(monkeypatch, ajax_mod, db_obj, close_counter, http_fn=None,
                  running_mode='normal', vv_base_url='https://vv.example.org/',
                  vv_token='secret_tok', create_fn=None, get_api_key_fn=None,
                  allowed_vv_urls=None):
    monkeypatch.setattr(ajax_mod, 'get_db', lambda: db_obj)

    def _close_db():
        close_counter.append(1)

    monkeypatch.setattr(ajax_mod, 'close_db', _close_db)
    monkeypatch.setattr(ajax_mod.md_utilities, 'regexp', dict(MD_REGEXPS))
    monkeypatch.setattr(
        ajax_mod.md_utilities,
        'urls',
        {'rest_vv_browser': dict(allowed_vv_urls or {'1': 'https://vv.example.org/'})}
    )
    monkeypatch.setattr(
        ajax_mod.md_utilities,
        'api_agent',
        {'Accept': 'application/json', 'User-Agent': 'MobiDetails-Test'}
    )
    monkeypatch.setattr(ajax_mod.md_utilities, 'get_running_mode', lambda: running_mode)
    monkeypatch.setattr(ajax_mod.md_utilities, 'get_vv_api_url', lambda caller='browser': vv_base_url)
    monkeypatch.setattr(ajax_mod.md_utilities, 'get_vv_token', lambda: vv_token)
    monkeypatch.setattr(
        ajax_mod.md_utilities,
        'get_var_beginning',
        lambda refseq: 'c' if refseq.startswith('NM_') else ('n' if refseq.startswith('NR_') else False)
    )
    monkeypatch.setattr(
        ajax_mod.md_utilities,
        'vv_internal_server_error',
        lambda caller, vv_data, key: (
            {'mobidetails_error': 'VariantValidator returned an Internal Server Error for {0}'.format(key)}
            if isinstance(vv_data, dict) and vv_data.get('message') == 'Internal Server Error'
            else 'vv_ok'
        )
    )
    if get_api_key_fn is not None:
        monkeypatch.setattr(ajax_mod.md_utilities, 'get_api_key', get_api_key_fn)
    else:
        monkeypatch.setattr(
            ajax_mod.md_utilities,
            'get_api_key',
            lambda curs, api_key=None, mode='key_only': {'id': 1, 'username': 'mobidetails'}
        )
    if create_fn is not None:
        monkeypatch.setattr(ajax_mod.md_utilities, 'create_var_vv', create_fn)
    else:
        monkeypatch.setattr(ajax_mod.md_utilities, 'create_var_vv', lambda *a, **kw: 9001)
    if http_fn is not None:
        monkeypatch.setattr(ajax_mod, 'http', types.SimpleNamespace(request=http_fn))


def test_get_method_rejected_405(ajax_env):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real, enforce_csrf=False)
    resp = client.get('/spliceai2_create_alt_tx')
    assert resp.status_code == 405


def test_csrf_missing_rejected_400(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    with open(AJAX_PATH, 'r', encoding='utf-8') as fh:
        src = fh.read()
    idx = src.index("def spliceai2_create_alt_tx")
    preceding = src[max(0, idx - 250):idx]
    assert 'csrf.exempt' not in preceding

    close_counter = []
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        {'feature_id': 777, 'c_name': '2265T>A'},
    ])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)
    client, _ = _make_client(ajax_mod, is_real, enforce_csrf=True)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 400
    assert close_counter == []


def test_maintenance_mode_returns_503(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    db_called = []
    monkeypatch.setattr(ajax_mod.md_utilities, 'get_running_mode', lambda: 'maintenance')
    monkeypatch.setattr(ajax_mod, 'get_db', lambda: db_called.append(1))
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 503
    assert 'maintenance' in resp.get_json()['mobidetails_error'].lower()
    assert db_called == []


@pytest.mark.parametrize('payload', [
    {},
    {'variant_id': '', 'refseq': 'NM_001127500.3'},
    {'variant_id': '0', 'refseq': 'NM_001127500.3'},
    {'variant_id': '-1', 'refseq': 'NM_001127500.3'},
    {'variant_id': '0101', 'refseq': 'NM_001127500.3'},
    {'variant_id': '101\n', 'refseq': 'NM_001127500.3'},
    {'variant_id': '\n101', 'refseq': 'NM_001127500.3'},
    {'variant_id': '2147483648', 'refseq': 'NM_001127500.3'},
    {'variant_id': '99999999999', 'refseq': 'NM_001127500.3'},
    {'variant_id': '101; DROP TABLE variant', 'refseq': 'NM_001127500.3'},
    {'variant_id': '\u0661\u0660\u0661', 'refseq': 'NM_001127500.3'},
    {'variant_id': '101', 'refseq': 'NM_001127500.3\n'},
    {'variant_id': '101', 'refseq': 'NR_001234.1'},
    {'variant_id': '101', 'refseq': 'ENST00000318493'},
    {'variant_id': '101', 'refseq': 'NM_\u0660\u06601127500.3'},
])
def test_invalid_and_malicious_inputs_return_400(ajax_env, monkeypatch, payload):
    ajax_mod, is_real = ajax_env
    db_called = []
    vv_called = []
    monkeypatch.setattr(ajax_mod.md_utilities, 'regexp', dict(MD_REGEXPS))
    monkeypatch.setattr(ajax_mod.md_utilities, 'get_running_mode', lambda: 'normal')
    monkeypatch.setattr(ajax_mod, 'get_db', lambda: db_called.append(1))
    monkeypatch.setattr(ajax_mod, 'http', types.SimpleNamespace(request=lambda *a, **kw: vv_called.append(1)))
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=payload)
    assert resp.status_code == 400
    assert 'mobidetails_error' in resp.get_json()
    assert db_called == []
    assert vv_called == []


def test_unknown_hg38_variant_returns_400_and_closes_db(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    db_obj = FakeDB([None])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data={'variant_id': '999999', 'refseq': 'NM_001127500.3'})
    assert resp.status_code == 400
    assert 'unknown hg38 variant' in resp.get_json()['mobidetails_error'].lower()
    assert len(close_counter) == 1


@pytest.mark.parametrize('bad_src_row', [
    {'gene_symbol': 'MET', 'chr': '7', 'g_name': '116759337T>A', 'ncbi_name': 'NC_00001.1'},
    {'gene_symbol': 'MET', 'chr': 'M', 'g_name': '116759337T>A', 'ncbi_name': 'NC_012920.1'},
    {'gene_symbol': 'MET', 'chr': '7', 'g_name': '116759337T>A/../evil', 'ncbi_name': 'NC_000007.14'},
    {'gene_symbol': 'MET', 'chr': '7', 'g_name': '116759337del' + 'A' * 2000, 'ncbi_name': 'NC_000007.14'},
    {'gene_symbol': 'MET', 'chr': '7', 'g_name': None, 'ncbi_name': 'NC_000007.14'},
])
def test_invalid_stored_db_coordinates_rejected_400(ajax_env, monkeypatch, bad_src_row):
    ajax_mod, is_real = ajax_env
    close_counter = []
    vv_calls = []
    db_obj = FakeDB([bad_src_row])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: vv_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 400
    assert 'coordinates' in resp.get_json()['mobidetails_error'].lower()
    assert vv_calls == []
    assert len(close_counter) == 1


def test_unknown_or_disabled_transcript_returns_400_and_closes_db(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        None,
    ])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 400
    assert 'NM_001127500.3' in resp.get_json()['mobidetails_error']
    assert len(close_counter) == 1


def test_db_short_circuit_existing_variant_skips_vv(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    vv_calls = []
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        {'feature_id': 777, 'c_name': '2265T>A'},
    ])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: vv_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['mobidetails_id'] == 777
    assert body['url'] == '/api/variant/777/browser/'
    assert body['label'] == 'NM_001127500.3(MET):c.2265T>A'
    assert body['already_exists'] is True
    assert vv_calls == []
    assert len(close_counter) == 1


def test_create_new_met_alt_tx_logged_in_user(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    http_calls = []
    create_calls = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_000245.4:c.2265-54T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }

    def fake_http(method, url, headers=None, timeout=None):
        http_calls.append((method, url, dict(headers or {})))
        return FakeHttpResponse(json.dumps(vv_payload).encode('utf-8'), status=200)

    def fake_create(vv_key, gene, refseq, new_var, orig_var, vv_data, caller, db, g_ctx):
        create_calls.append({
            'vv_key': vv_key,
            'gene': gene,
            'refseq': refseq,
            'new_var': new_var,
            'orig_var': orig_var,
            'caller': caller,
            'user_id': g_ctx.user['id'],
        })
        return 9001

    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        None,
        {'c_name': '2265T>A'},
    ])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=fake_http, create_fn=fake_create, vv_token='vv_tok_123'
    )
    client, _ = _make_client(ajax_mod, is_real, user={'id': 42, 'username': 'hakim'})
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['mobidetails_id'] == 9001
    assert body['url'] == '/api/variant/9001/browser/'
    assert body['label'] == 'NM_001127500.3(MET):c.2265T>A'
    assert body['already_exists'] is False

    # Verify DB lookup param and VV call URL/headers/api_agent immutability
    assert db_obj.cursor_obj.executed[0][1] == (101,)
    assert len(http_calls) == 1
    assert http_calls[0][0] == 'GET'
    assert http_calls[0][1] == (
        'https://vv.example.org/VariantValidator/variantvalidator/GRCh38/'
        'NC_000007.14:g.116759337T>A/auth_all?content-type=application/json'
    )
    assert http_calls[0][2]['Authorization'] == 'Bearer vv_tok_123'
    assert 'Authorization' not in ajax_mod.md_utilities.api_agent

    # Verify create_var_vv arguments
    assert len(create_calls) == 1
    assert create_calls[0] == {
        'vv_key': 'NM_001127500.3:c.2265T>A',
        'gene': 'MET',
        'refseq': 'NM_001127500.3',
        'new_var': 'c.2265T>A',
        'orig_var': 'c.2265T>A',
        'caller': 'cli',
        'user_id': 42,
    }
    assert len(close_counter) == 2


def test_create_new_met_alt_tx_anonymous_user_does_not_mutate_g_user(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    create_user_ids = []
    api_key_calls = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }

    def fake_get_api_key(curs, api_key=None, mode='key_only'):
        api_key_calls.append(mode)
        return {'id': 1, 'username': 'mobidetails', 'api_key': 'hidden_key'}

    def fake_create(vv_key, gene, refseq, new_var, orig_var, vv_data, caller, db, g_ctx):
        create_user_ids.append(g_ctx.user['id'])
        return 9002

    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        None,
        {'c_name': '2265T>A'},
    ])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=fake_create,
        get_api_key_fn=fake_get_api_key
    )
    client, user_holder = _make_client(ajax_mod, is_real, user=None)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 200
    assert resp.get_json()['mobidetails_id'] == 9002
    assert api_key_calls == ['user_object']
    assert create_user_ids == [1]
    assert user_holder['after_user'] is None
    assert len(close_counter) == 2


def test_anonymous_user_missing_default_user_returns_500(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        None,
    ])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        get_api_key_fn=lambda curs, api_key=None, mode='key_only': None
    )
    client, _ = _make_client(ajax_mod, is_real, user=None)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    assert 'default' in resp.get_json()['mobidetails_error'].lower()
    assert len(close_counter) == 2


def test_vv_url_outside_rest_vv_browser_allowlist_returns_502(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    vv_calls = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        vv_base_url='https://evil.example.org/',
        allowed_vv_urls={'1': 'https://vv.example.org/'},
        http_fn=lambda *a, **kw: vv_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'unavailable' in resp.get_json()['mobidetails_error'].lower()
    assert vv_calls == []
    assert len(close_counter) == 1


def test_vv_unavailable_or_network_or_bad_json_returns_502(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real)

    # Case 1: get_vv_api_url returns None
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter, vv_base_url=None)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert len(close_counter) == 1

    # Case 2: http.request raises network exception
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])

    def _raise_timeout(*a, **kw):
        raise RuntimeError('VV timeout')

    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter, http_fn=_raise_timeout)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert len(close_counter) == 1

    # Case 3: non-JSON response
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(b'<html>502 Bad Gateway</html>', status=502)
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert len(close_counter) == 1

    # Case 4: JSON list instead of dict
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(b'["not_a_dict"]', status=200)
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert len(close_counter) == 1


def test_vv_internal_server_error_returns_502(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(
            json.dumps({'message': 'Internal Server Error'}).encode('utf-8'), status=500
        )
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'Internal Server Error' in resp.get_json()['mobidetails_error']
    assert len(close_counter) == 1


def test_vv_version_mismatch_no_silent_substitution_returns_422(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    create_calls = []
    # VV returns version .4 while target is .3 -> must NOT silently substitute .4
    vv_payload = {
        'flag': 'gene_variant',
        'NM_000245.4:c.2265-54T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
        'NM_001127500.4:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: create_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 422
    assert 'NM_001127500.3' in resp.get_json()['mobidetails_error']
    assert create_calls == []
    assert len(close_counter) == 1


def test_create_var_vv_error_dict_exception_and_bool_rollback_and_close_db(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real, user={'id': 5, 'username': 'tester'})
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }

    # Case 1: create_var_vv returns error dict with multiline whitespace
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: {'mobidetails_error': '  Impossible to insert\n  variant_features  '}
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 422
    assert resp.get_json()['mobidetails_error'] == 'Impossible to insert variant_features'
    assert db_obj.rolled_back is True
    assert db_obj.rollback_count >= 2
    assert len(close_counter) == 2

    # Case 2: create_var_vv raises unexpected exception
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])

    def _raise_create(*a, **kw):
        raise RuntimeError('db write error')

    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=_raise_create
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    assert db_obj.rolled_back is True
    assert db_obj.rollback_count >= 2
    assert len(close_counter) == 2

    # Case 3: create_var_vv returns bool True (must NOT be accepted as int variant_id!)
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: True
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    assert db_obj.rolled_back is True
    assert db_obj.rollback_count >= 2
    assert len(close_counter) == 2


def test_non_positive_variant_ids_rejected_and_rolled_back(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real, user={'id': 5, 'username': 'tester'})
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }

    for bad_id in (0, -1):
        close_counter = []
        db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
        _patch_common(
            monkeypatch, ajax_mod, db_obj, close_counter,
            http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
            create_fn=lambda *a, **kw: bad_id
        )
        resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
        assert resp.status_code == 500
        assert 'mobidetails_error' in resp.get_json()
        assert db_obj.rolled_back is True
        assert db_obj.rollback_count >= 2
        assert len(close_counter) == 2

    # DB short-circuit with non-positive feature_id (0) must NOT return /api/variant/0/browser/
    close_counter = []
    vv_calls = []
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'},
        {'feature_id': 0, 'c_name': '2265T>A'},
        {'c_name': '2265T>A'},
    ])

    def _vv_after_zero(*a, **kw):
        vv_calls.append(a)
        return FakeHttpResponse(json.dumps(vv_payload).encode('utf-8'))

    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=_vv_after_zero,
        create_fn=lambda *a, **kw: 9010
    )
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 200
    assert resp.get_json()['mobidetails_id'] == 9010
    assert resp.get_json()['already_exists'] is False
    assert len(vv_calls) == 1
    assert len(close_counter) == 2


@pytest.mark.parametrize('status_code,msg', [
    (401, 'Unauthorized'),
    (403, 'Forbidden'),
    (404, 'Not Found'),
    (429, 'Too Many Requests'),
])
def test_vv_4xx_json_responses_return_502(ajax_env, monkeypatch, status_code, msg):
    ajax_mod, is_real = ajax_env
    close_counter = []
    create_calls = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(
            json.dumps({'message': msg}).encode('utf-8'), status=status_code
        ),
        create_fn=lambda *a, **kw: create_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'HTTP {0}'.format(status_code) in resp.get_json()['mobidetails_error']
    assert create_calls == []
    assert len(close_counter) == 1


def test_vv_token_exception_returns_502(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)

    def _raise_token():
        raise KeyError('VV_TOKEN')

    monkeypatch.setattr(ajax_mod.md_utilities, 'get_vv_token', _raise_token)
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'mobidetails_error' in resp.get_json()
    assert len(close_counter) == 1


@pytest.mark.parametrize('bad_entry', [None, [], 'broken', 42])
def test_vv_non_dict_entry_returns_502_without_calling_create(ajax_env, monkeypatch, bad_entry):
    ajax_mod, is_real = ajax_env
    close_counter = []
    create_calls = []
    api_key_calls = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': bad_entry,
    }
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: create_calls.append(a),
        get_api_key_fn=lambda *a, **kw: api_key_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real, user=None)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'unexpected response' in resp.get_json()['mobidetails_error'].lower()
    assert create_calls == []
    assert api_key_calls == []
    assert len(close_counter) == 1


def test_vv_non_ascii_key_rejected_by_target_key_re(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    create_calls = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.\u0662\u0662\u0666\u0665T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: create_calls.append(a)
    )
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 422
    assert create_calls == []
    assert len(close_counter) == 1


@pytest.mark.parametrize('empty_err', ['', '   \n\t  ', None])
def test_empty_whitespace_or_none_mobidetails_error_returns_500(ajax_env, monkeypatch, empty_err):
    ajax_mod, is_real = ajax_env
    close_counter = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: {'mobidetails_error': empty_err}
    )
    client, _ = _make_client(ajax_mod, is_real, user={'id': 5, 'username': 'tester'})
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    err_msg = resp.get_json()['mobidetails_error']
    assert err_msg and err_msg != 'None'
    assert 'Unable to annotate' in err_msg
    assert db_obj.rolled_back is True
    assert db_obj.rollback_count >= 2
    assert len(close_counter) == 2


def test_db_query_operational_error_rolls_back_and_returns_json_500(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real)

    # Case 1: DB query raises OperationalError -> rollback + JSON 500 + close_db
    close_counter = []
    db_obj = FakeDB([], execute_error=RuntimeError('OperationalError: PG lost connection'))
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    assert 'database error' in resp.get_json()['mobidetails_error'].lower()
    assert 'variant 101' in resp.get_json()['mobidetails_error'].lower()
    assert db_obj.rolled_back is True
    assert len(close_counter) == 1

    # Case 2: DB query fails AND rollback also raises -> still clean JSON 500 + close_db
    close_counter = []
    db_obj = FakeDB(
        [],
        execute_error=RuntimeError('OperationalError: PG lost connection'),
        rollback_error=RuntimeError('connection already closed')
    )
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 500
    assert 'database error' in resp.get_json()['mobidetails_error'].lower()
    assert db_obj.rolled_back is True
    assert len(close_counter) == 1


def test_db_none_returns_503_and_closes_db(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    _patch_common(monkeypatch, ajax_mod, None, close_counter)
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 503
    assert 'unavailable' in resp.get_json()['mobidetails_error'].lower()
    assert len(close_counter) == 1


def test_api_variant_route_matches_js_url_allowlist():
    api_rule = _extract_api_variant_route_rule()
    gene_rule = _extract_md_gene_route_rule()
    sample_variant_url = api_rule.replace('<int:variant_id>', '12345').replace('<string:caller>', 'browser')
    sample_gene_url = gene_rule.replace('<string:gene_symbol>', 'MET')
    assert sample_variant_url == '/api/variant/12345/browser/'
    assert sample_gene_url == '/gene/MET'

    with open(JS_PATH, 'r', encoding='utf-8') as fh:
        js_src = fh.read()
    m_var = re.search(r'var validVariantUrlRe = /(.+?)/;', js_src)
    m_gene = re.search(r'var validGeneUrlRe = /(.+?)/;', js_src)
    assert m_var is not None, 'validVariantUrlRe not found in md_variant.js'
    assert m_gene is not None, 'validGeneUrlRe not found in md_variant.js'

    py_var_re = re.compile(m_var.group(1).replace(r'\/', '/'))
    py_gene_re = re.compile(m_gene.group(1).replace(r'\/', '/'))

    assert py_var_re.match(sample_variant_url) is not None
    assert py_gene_re.match(sample_gene_url) is not None
    assert py_var_re.match('javascript:alert(1)') is None
    assert py_var_re.match('//evil.com/api/variant/12345/browser/') is None
    assert py_var_re.match('https://evil.com/api/variant/12345/browser/') is None
    assert py_var_re.match('/api/variant/12345/browser/?next=evil') is None
    assert py_var_re.match('/api/variant/12345/cli/') is None
    assert py_var_re.match('/api/variant/0/browser/') is None
    assert py_var_re.match('/api/variant/00/browser/') is None
    assert py_var_re.match('/api/variant/-1/browser/') is None
    assert py_gene_re.match('javascript:alert(1)') is None
    assert py_gene_re.match('//evil.com/gene/MET') is None


def test_db_released_before_vv_http_call_and_db_refseq_passed(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    close_count_at_http = []
    create_calls = []
    vv_payload = {
        'flag': 'gene_variant',
        'NM_001127500.3:c.2265T>A': {'submitted_variant': 'NC_000007.14:g.116759337T>A'},
    }

    class _TrackedRefseq(str):
        pass

    db_refseq = _TrackedRefseq('NM_001127500.3')
    db_obj = FakeDB([
        dict(SRC_VAR_ROW),
        {'gene_symbol': 'MET', 'refseq': db_refseq},
        None,
        {'c_name': '2265T>A'},
    ])

    def _http_check_closed(*a, **kw):
        close_count_at_http.append(len(close_counter))
        return FakeHttpResponse(json.dumps(vv_payload).encode('utf-8'))

    def _capture_create(vv_key, gene, refseq, new_var, orig_var, vv_data, caller, db, g_ctx):
        create_calls.append(refseq)
        return 9099

    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=_http_check_closed,
        create_fn=_capture_create
    )
    client, _ = _make_client(ajax_mod, is_real, user={'id': 5, 'username': 'tester'})
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 200
    assert close_count_at_http == [1], 'DB connection must be released before VV HTTP call'
    assert len(close_counter) == 2
    assert len(create_calls) == 1 and type(create_calls[0]) is _TrackedRefseq


def test_get_vv_api_url_exception_returns_502(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    close_counter = []
    db_obj = FakeDB([dict(SRC_VAR_ROW), {'gene_symbol': 'MET', 'refseq': 'NM_001127500.3'}, None])
    _patch_common(monkeypatch, ajax_mod, db_obj, close_counter)

    def _boom(caller='browser'):
        raise KeyError('VV_API_URL')

    monkeypatch.setattr(ajax_mod.md_utilities, 'get_vv_api_url', _boom)
    client, _ = _make_client(ajax_mod, is_real)
    resp = client.post('/spliceai2_create_alt_tx', data=dict(VALID_FORM))
    assert resp.status_code == 502
    assert 'unavailable' in resp.get_json()['mobidetails_error'].lower()
    assert len(close_counter) == 1


def test_create_var_vv_str_error_and_non_snv_chrx_gname(ajax_env, monkeypatch):
    ajax_mod, is_real = ajax_env
    client, _ = _make_client(ajax_mod, is_real, user={'id': 5, 'username': 'tester'})
    chrx_row = {
        'gene_symbol': 'DMD',
        'chr': 'X',
        'g_name': '33211285_33211290delinsAA',
        'ncbi_name': 'NC_000023.11',
    }
    vv_payload = {
        'flag': 'gene_variant',
        'NM_004006.3:c.100_105delinsTT': {'submitted_variant': 'NC_000023.11:g.33211285_33211290delinsAA'},
    }
    close_counter = []
    db_obj = FakeDB([dict(chrx_row), {'gene_symbol': 'DMD', 'refseq': 'NM_004006.3'}, None])
    _patch_common(
        monkeypatch, ajax_mod, db_obj, close_counter,
        http_fn=lambda *a, **kw: FakeHttpResponse(json.dumps(vv_payload).encode('utf-8')),
        create_fn=lambda *a, **kw: '  Duplicate variant insertion  '
    )
    resp = client.post('/spliceai2_create_alt_tx', data={'variant_id': '202', 'refseq': 'NM_004006.3'})
    assert resp.status_code == 422
    assert resp.get_json()['mobidetails_error'] == 'Duplicate variant insertion'
    assert db_obj.rollback_count >= 2
    assert len(close_counter) == 2

