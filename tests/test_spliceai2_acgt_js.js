'use strict';

/**
 * Standalone Node.js unit test suite for SpliceAI2-visual A/C/G/T nucleotide track
 * in MobiDetailsApp/static/javascript/md_variant.js (zero npm dependencies).
 */
var assert = require('assert');
var fs = require('fs');
var path = require('path');
var vm = require('vm');

var JS_PATH = path.resolve(__dirname, '..', 'MobiDetailsApp', 'static', 'javascript', 'md_variant.js');
var jsSource = fs.readFileSync(JS_PATH, 'utf8');

// Extract only the SpliceAI2-visual section to avoid browser/jQuery-UI top-of-file side effects,
// while also verifying strict ES5 syntax across the entire SpliceAI2 section.
var sai2Marker = '/* ==========================================================================\n   SpliceAI2-visual Sashimi SVG Renderer';
var sai2Idx = jsSource.indexOf(sai2Marker);
assert.ok(sai2Idx !== -1, 'Could not locate SpliceAI2-visual section in md_variant.js');
var sai2Code = jsSource.slice(sai2Idx);

// Guard strict ES5 inside the SpliceAI2 section (no let/const/arrow/template literals)
assert.strictEqual(/\b(let|const)\s+[A-Za-z_$]/.test(sai2Code), false, 'ES6 let/const forbidden in SpliceAI2 JS');
assert.strictEqual(/=>/.test(sai2Code), false, 'ES6 arrow functions forbidden in SpliceAI2 JS');
assert.strictEqual(/`/.test(sai2Code), false, 'ES6 template literals forbidden in SpliceAI2 JS');

var selfLines = fs.readFileSync(__filename, 'utf8').split('\n').filter(function(ln) {
  return ln.indexOf('ES6 ') === -1;
}).join('\n');
assert.strictEqual(/\b(let|const)\s+[A-Za-z_$]/.test(selfLines), false, 'ES6 let/const forbidden in test_spliceai2_acgt_js.js');
assert.strictEqual(new RegExp('=' + '>').test(selfLines), false, 'ES6 arrow functions forbidden in test_spliceai2_acgt_js.js');
assert.strictEqual(new RegExp('\\x60').test(selfLines), false, 'ES6 template literals forbidden in test_spliceai2_acgt_js.js');

function createHarness(options) {
  options = options || {};
  var elements = {};
  function makeEl(id, extra) {
    var classStore = {};
    var el = {
      id: id,
      value: extra && extra.value !== undefined ? extra.value : '',
      className: extra && extra.className !== undefined ? extra.className : '',
      disabled: Boolean(extra && extra.disabled),
      title: extra && extra.title !== undefined ? extra.title : '',
      innerHTML: '',
      textContent: '',
      style: {},
      dataset: {},
      children: [],
      firstChild: null,
      attributes: {},
      parentElement: {
        getBoundingClientRect: function() { return { left: 0, top: 0, width: 980, height: 386 }; }
      },
      getBoundingClientRect: function() { return { left: 0, top: 0, width: 980, height: 386 }; },
      contains: function(node) { return node === el || Boolean(id === 'sai2_svg' && node && typeof node.closest === 'function'); },
      classList: {
        _store: classStore,
        add: function(cls) { classStore[cls] = true; },
        remove: function(cls) { delete classStore[cls]; },
        contains: function(cls) { return Boolean(classStore[cls]); }
      },
      appendChild: function(child) {
        this.children.push(child);
        if (!this.firstChild) {
          this.firstChild = child;
        }
        return child;
      },
      removeChild: function(child) {
        var idx = this.children.indexOf(child);
        if (idx !== -1) {
          this.children.splice(idx, 1);
        }
        this.firstChild = this.children[0] || null;
      },
      insertBefore: function(child, ref) {
        var idx = ref ? this.children.indexOf(ref) : -1;
        if (idx === -1) {
          this.children.unshift(child);
        }
        else {
          this.children.splice(idx, 0, child);
        }
        this.firstChild = this.children[0] || null;
      },
      setAttribute: function(k, v) {
        this.attributes[k] = String(v);
      },
      getAttribute: function(k) {
        return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : undefined;
      },
      removeAttribute: function(k) {
        delete this.attributes[k];
      },
      _listeners: {},
      addEventListener: function(type, fn) {
        if (!this._listeners[type]) {
          this._listeners[type] = [];
        }
        this._listeners[type].push(fn);
      },
      dispatchEvent: function(ev) {
        var list = this._listeners[ev.type] || [];
        for (var i = 0; i < list.length; i++) {
          list[i](ev);
        }
      },
      cloneNode: function() {
        var copy = makeEl(this.id + '_clone');
        copy.innerHTML = this.innerHTML;
        return copy;
      },
      click: function() {}
    };
    return el;
  }

  elements.sai2_svg = makeEl('sai2_svg');
  elements.sai2_scale_select = makeEl('sai2_scale_select', { value: options.scale || 'compressed' });
  elements.sai2_strand_btn = makeEl('sai2_strand_btn');
  elements.sai2_strand_btn_lbl = makeEl('sai2_strand_btn_lbl');
  elements.sai2_outcome_select = makeEl('sai2_outcome_select');
  elements.sai2_window_info = makeEl('sai2_window_info');
  elements.sai2_readout_left = makeEl('sai2_readout_left');
  elements.sai2_hover_tip = makeEl('sai2_hover_tip');

  var cachedSvgMarkup = null;
  var cachedSvgEls = [];
  function parseRenderedSvgEls() {
    var html = elements.sai2_svg.innerHTML || '';
    if (html === cachedSvgMarkup) {
      return cachedSvgEls;
    }
    cachedSvgMarkup = html;
    cachedSvgEls = [];
    var tagRe = /<(g|rect|text)\b([^>]*)>/g;
    var attrRe = /([a-zA-Z0-9_-]+)="([^"]*)"/g;
    var m;
    while ((m = tagRe.exec(html)) !== null) {
      var attrs = {};
      var a;
      attrRe.lastIndex = 0;
      while ((a = attrRe.exec(m[2])) !== null) {
        attrs[a[1]] = a[2]
          .replace(/&amp;/g, '&')
          .replace(/&lt;/g, '<')
          .replace(/&gt;/g, '>')
          .replace(/&quot;/g, '"')
          .replace(/&#39;/g, "'");
      }
      var clsList = (attrs['class'] || '').split(/\s+/).filter(Boolean);
      if (!clsList.length && !attrs['data-skipped-by'] && !attrs['data-oids']) {
        continue;
      }
      (function(tagName, attrMap, clsArr) {
        var node = {
          tagName: tagName,
          className: attrMap['class'] || '',
          classes: clsArr,
          style: { display: attrMap.style && attrMap.style.indexOf('display:none') !== -1 ? 'none' : '' },
          attributes: Object.assign({}, attrMap),
          dataset: {},
          setAttribute: function(k, v) { this.attributes[k] = String(v); },
          getAttribute: function(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
          closest: function(sel) {
            if (sel === '.sai2-interactive' && clsArr.indexOf('sai2-interactive') !== -1) {
              return node;
            }
            return null;
          }
        };
        if (attrMap['data-oids'] !== undefined) { node.dataset.oids = attrMap['data-oids']; }
        if (attrMap['data-tip'] !== undefined) { node.dataset.tip = attrMap['data-tip']; }
        if (attrMap['data-skipped-by'] !== undefined) { node.dataset.skippedBy = attrMap['data-skipped-by']; }
        cachedSvgEls.push(node);
      })(m[1], attrs, clsList);
    }
    return cachedSvgEls;
  }

  var windowListeners = {};
  var docListeners = {};
  var ajaxCalls = [];
  var ajaxSetupCalled = false;
  var timers = [];
  var nextTimerId = 1;
  var rafQueue = [];

  function mockAjax(opts) {
    var doneCbs = [];
    var failCbs = [];
    var alwaysCbs = [];
    var deferred = {
      opts: opts,
      done: function(cb) { doneCbs.push(cb); return deferred; },
      fail: function(cb) { failCbs.push(cb); return deferred; },
      always: function(cb) { alwaysCbs.push(cb); return deferred; },
      resolve: function(resp) {
        for (var i = 0; i < doneCbs.length; i++) { doneCbs[i](resp); }
        for (var j = 0; j < alwaysCbs.length; j++) { alwaysCbs[j](); }
      },
      reject: function(xhr) {
        for (var i = 0; i < failCbs.length; i++) { failCbs[i](xhr); }
        for (var j = 0; j < alwaysCbs.length; j++) { alwaysCbs[j](); }
      }
    };
    ajaxCalls.push(deferred);
    return deferred;
  }

  var jQueryMock = function() { return { toggle: function() {}, is: function() { return false; } }; };
  jQueryMock.ajax = mockAjax;
  jQueryMock.ajaxSetup = function() { ajaxSetupCalled = true; };

  var lastExportedSvg = null;
  var ctx = {
    Math: Math,
    Date: Date,
    String: String,
    Number: Number,
    Boolean: Boolean,
    Array: Array,
    Object: Object,
    RegExp: RegExp,
    isNaN: isNaN,
    console: console,
    sai2_seq_url: options.seqUrl !== undefined ? options.seqUrl : '/spliceai2_seq',
    sai2_csrf_token: options.csrfToken !== undefined ? options.csrfToken : 'csrf_tok_123',
    $: jQueryMock,
    setTimeout: function(fn, ms) {
      var id = nextTimerId++;
      timers.push({ id: id, fn: fn, ms: ms, cleared: false });
      return id;
    },
    clearTimeout: function(id) {
      for (var i = 0; i < timers.length; i++) {
        if (timers[i].id === id) {
          timers[i].cleared = true;
        }
      }
    },
    window: {
      addEventListener: function(type, fn) {
        if (!windowListeners[type]) { windowListeners[type] = []; }
        windowListeners[type].push(fn);
      },
      dispatchEvent: function(ev) {
        var list = windowListeners[ev.type] || [];
        for (var i = 0; i < list.length; i++) { list[i](ev); }
      },
      requestAnimationFrame: function(cb) {
        rafQueue.push(cb);
        return rafQueue.length;
      }
    },
    document: {
      body: makeEl('body'),
      getElementById: function(id) { return elements[id] || null; },
      querySelectorAll: function(sel) {
        var els = parseRenderedSvgEls();
        if (sel === '#sai2_svg .sai2-arc-grp') {
          return els.filter(function(n) { return n.classes.indexOf('sai2-arc-grp') !== -1; });
        }
        if (sel === '#sai2_svg .sai2-only-active') {
          return els.filter(function(n) { return n.classes.indexOf('sai2-only-active') !== -1; });
        }
        if (sel === '#sai2_svg .sai2-canon-exon[data-skipped-by]') {
          return els.filter(function(n) {
            return n.classes.indexOf('sai2-canon-exon') !== -1 && n.dataset.skippedBy !== undefined;
          });
        }
        if (sel === '#sai2_svg .sai2-interactive') {
          return els.filter(function(n) { return n.classes.indexOf('sai2-interactive') !== -1; });
        }
        return [];
      },
      createElement: function(tag) { return makeEl(tag); },
      createElementNS: function(ns, tag) { return makeEl(tag); },
      addEventListener: function(type, fn) {
        if (!docListeners[type]) { docListeners[type] = []; }
        docListeners[type].push(fn);
      },
      dispatchEvent: function(ev) {
        var list = docListeners[ev.type] || [];
        for (var i = 0; i < list.length; i++) { list[i](ev); }
      }
    },
    XMLSerializer: function() {
      this.serializeToString = function(node) {
        lastExportedSvg = node;
        return '<svg></svg>';
      };
    },
    Blob: function(parts) { this.parts = parts; },
    URL: {
      createObjectURL: function() { return 'blob:fake'; },
      revokeObjectURL: function() {}
    }
  };

  vm.createContext(ctx);
  vm.runInContext(sai2Code, ctx, { filename: 'md_variant.js' });

  return {
    ctx: ctx,
    elements: elements,
    ajaxCalls: ajaxCalls,
    wasAjaxSetupCalled: function() { return ajaxSetupCalled; },
    getLastExportedSvg: function() { return lastExportedSvg; },
    flushTimers: function() {
      var pending = timers.splice(0, timers.length);
      for (var i = 0; i < pending.length; i++) {
        if (!pending[i].cleared) {
          pending[i].fn();
        }
      }
    },
    flushRaf: function() {
      var q = rafQueue.splice(0, rafQueue.length);
      for (var i = 0; i < q.length; i++) {
        q[i]();
      }
    }
  };
}

function extractRenderedBases(svgStr) {
  var re = /<text class="sai2-seq-base" x="([0-9.-]+)" y="366\.5"[^>]*fill="(#[0-9a-fA-F]+)"[^>]*>([ACGTN])<\/text>/g;
  var out = [];
  var m;
  while ((m = re.exec(svgStr)) !== null) {
    out.push({ x: parseFloat(m[1]), fill: m[2], base: m[3] });
  }
  out.sort(function(a, b) { return a.x - b.x; });
  return out;
}

function makeChunkSeq(start, end, overrides) {
  var arr = [];
  for (var g = start; g <= end; g++) {
    arr.push((overrides && overrides[g]) ? overrides[g] : 'A');
  }
  return arr.join('');
}

var passed = 0;
var pendingAsync = 0;
var asyncQueue = [];

process.on('exit', function(code) {
  if (code === 0 && pendingAsync !== 0) {
    throw new Error('Async test did not finish before process exit (pendingAsync=' + pendingAsync + ')');
  }
});

function runTest(name, fn) {
  if (fn.length >= 1) {
    pendingAsync++;
    asyncQueue.push({ name: name, fn: fn });
    return;
  }
  fn();
  passed++;
  console.log('  PASS:', name);
}

console.log('Running SpliceAI2 A/C/G/T Node.js unit tests...');

// 1. IGV colors, complement, and revcomp helpers
runTest('IGV colors, complement, and revcomp helpers', function() {
  var h = createHarness();
  var c = h.ctx;
  assert.strictEqual(c.sai2_base_color('A'), '#009600');
  assert.strictEqual(c.sai2_base_color('c'), '#0000cc');
  assert.strictEqual(c.sai2_base_color('G'), '#d17105');
  assert.strictEqual(c.sai2_base_color('t'), '#cc0000');
  assert.strictEqual(c.sai2_base_color('N'), '#777777');
  assert.strictEqual(c.sai2_base_color('?'), '#777777');

  assert.strictEqual(c.sai2_complement_base('A'), 'T');
  assert.strictEqual(c.sai2_complement_base('T'), 'A');
  assert.strictEqual(c.sai2_complement_base('C'), 'G');
  assert.strictEqual(c.sai2_complement_base('G'), 'C');
  assert.strictEqual(c.sai2_complement_base('X'), 'N');
  assert.strictEqual(c.sai2_revcomp_seq('CT'), 'AG');
  assert.strictEqual(c.sai2_revcomp_seq('TG'), 'CA');
  assert.strictEqual(c.sai2_revcomp_seq('GT'), 'AC');
});

// 2. Plus-strand Compressed View: canonical donor GT & acceptor AG, label GRCh38 (+)
runTest('Plus-strand Compressed View renders GT donor, AG acceptor, GRCh38 (+)', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr7', pos: 201, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+1G>A',
    autoRegion: [180, 320], fullRegion: [100, 400],
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 300, end: 400, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  var seq1 = makeChunkSeq(1, 500, { 201: 'G', 202: 'T', 298: 'A', 299: 'G' });
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: seq1 };

  // Zoom around donor (195..215, 20 bp -> > 40 px/bp)
  h.ctx.sai2_state.view_min = 195;
  h.ctx.sai2_state.view_max = 215;
  h.ctx.render_spliceai2_sashimi();
  var svgDon = h.elements.sai2_svg.innerHTML;
  assert.ok(svgDon.indexOf('>GRCh38 (+)</text>') !== -1, 'Expected GRCh38 (+) label');
  assert.ok(svgDon.indexOf('height="368"') !== -1, 'Expected clipPath height 368');
  assert.ok(svgDon.indexOf('y2="320"') !== -1, 'Expected variant dashed cursor y2=320');
  var donBases = extractRenderedBases(svgDon);
  // Find positions 201 and 202 via index (195..215 -> index 6 and 7)
  assert.strictEqual(donBases[6].base, 'G');
  assert.strictEqual(donBases[6].fill, '#d17105');
  assert.strictEqual(donBases[7].base, 'T');
  assert.strictEqual(donBases[7].fill, '#cc0000');
  assert.ok(donBases[6].x < donBases[7].x);
  assert.ok(svgDon.indexOf('>\u25b2A</text>') !== -1, 'Expected SNV ALT ▲A');

  // Zoom around acceptor (290..310)
  h.ctx.sai2_state.view_min = 290;
  h.ctx.sai2_state.view_max = 310;
  h.ctx.render_spliceai2_sashimi();
  var accBases = extractRenderedBases(h.elements.sai2_svg.innerHTML);
  assert.strictEqual(accBases[8].base, 'A');
  assert.strictEqual(accBases[8].fill, '#009600');
  assert.strictEqual(accBases[9].base, 'G');
  assert.strictEqual(accBases[9].fill, '#d17105');
});

// 3. Minus-strand Compressed View (flipped): GRCh38 (+) AC/CT -> reads GT/AG with label 5'→3' (−)
runTest('Minus-strand Compressed View (flipped) renders GT donor & AG acceptor', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr1', pos: 299, ref: 'C', alt: 'T', strand: '-', cName: 'c.100+1G>A',
    autoRegion: [180, 320], fullRegion: [100, 400],
    exons: [
      { num: 2, start: 100, end: 200, cds: true },
      { num: 1, start: 300, end: 400, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  // GRCh38 (+) has 298='A', 299='C' (minus donor) and 201='C', 202='T' (minus acceptor)
  var seq1 = makeChunkSeq(1, 500, { 201: 'C', 202: 'T', 298: 'A', 299: 'C' });
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: seq1 };

  // Donor window: 290..310 -> flipped screen order puts 310 on left, 290 on right
  h.ctx.sai2_state.view_min = 290;
  h.ctx.sai2_state.view_max = 310;
  h.ctx.render_spliceai2_sashimi();
  var svgDon = h.elements.sai2_svg.innerHTML;
  assert.ok(svgDon.indexOf("5&#39;\u21923&#39; (\u2212)") !== -1, "Expected 5'→3' (−) label");
  var donBases = extractRenderedBases(svgDon);
  // Index from left: 310 is index 0, so 299 is index 11 and 298 is index 12
  assert.strictEqual(donBases[11].base, 'G', 'g=299 C complemented -> G on left');
  assert.strictEqual(donBases[12].base, 'T', 'g=298 A complemented -> T on right');
  assert.ok(donBases[11].x < donBases[12].x);
  // SNV C>T on - flipped -> ALT is comp(T) = A
  assert.ok(svgDon.indexOf('>\u25b2A</text>') !== -1, 'Expected complemented SNV ALT ▲A');

  // Acceptor window: 195..215 -> flipped screen puts 202 (index 13) left of 201 (index 14)
  h.ctx.sai2_state.view_min = 195;
  h.ctx.sai2_state.view_max = 215;
  h.ctx.render_spliceai2_sashimi();
  var accBases = extractRenderedBases(h.elements.sai2_svg.innerHTML);
  assert.strictEqual(accBases[13].base, 'A', 'g=202 T complemented -> A on left');
  assert.strictEqual(accBases[14].base, 'G', 'g=201 C complemented -> G on right');
  assert.ok(accBases[13].x < accBases[14].x);
});

// 4. Independent Strand Switch & 2x2 matrix (Scale x Strand) on minus & plus strands
runTest('Independent Strand Switch decouples orientation from scale and preserves strand_mode across reset/zoom', function() {
  // (a) Initial state on '+' strand: button disabled & locked to 5'->3' (+); clicking toggle is no-op
  var hPlus = createHarness({ scale: 'compressed' });
  var plusData = {
    chrom: 'chr7', pos: 250, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+1G>A',
    autoRegion: [90, 410], fullRegion: [80, 420],
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 300, end: 400, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  hPlus.ctx.init_spliceai2_visual(plusData);
  assert.strictEqual(hPlus.elements.sai2_strand_btn.disabled, true, '+ strand locks Strand button');
  assert.ok(hPlus.elements.sai2_strand_btn.className.indexOf('sai2-btn-disabled') !== -1);
  assert.strictEqual(hPlus.elements.sai2_strand_btn_lbl.textContent, "5'\u21923' (+)");
  hPlus.ctx.toggle_spliceai2_strand();
  assert.strictEqual(hPlus.ctx.is_sai2_flipped(), false, '+ strand stays unflipped even after toggle attempt');

  // (b) Initial state on '-' strand in True Genomic Scale: starts in 5'->3' (-) transcript orientation
  var h = createHarness({ scale: 'genomic' });
  var data = {
    chrom: 'chr1', pos: 299, ref: 'C', alt: 'T', strand: '-', cName: 'c.100+1_veryLongVariantLabelForClampCheckG>A',
    autoRegion: [180, 320], fullRegion: [100, 400],
    exons: [
      { num: 2, start: 100, end: 200, cds: true },
      { num: 1, start: 300, end: 400, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  assert.strictEqual(h.elements.sai2_strand_btn.disabled, false, '- strand enables Strand button');
  assert.strictEqual(h.elements.sai2_strand_btn_lbl.textContent, "5'\u21923' (\u2212)");
  assert.strictEqual(h.ctx.sai2_state.strand_mode, 'transcript');

  var seq1 = makeChunkSeq(1, 500, { 201: 'C', 202: 'T', 298: 'A', 299: 'C' });
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: seq1 };

  // Combo 3: True Genomic Scale + transcript (flipped) -> renders complemented GT donor on flipped scale + clamp <= 956 - 165
  h.ctx.sai2_state.view_min = 290;
  h.ctx.sai2_state.view_max = 310;
  h.ctx.render_spliceai2_sashimi();
  var svgGenTx = h.elements.sai2_svg.innerHTML;
  assert.ok(svgGenTx.indexOf("5&#39;\u21923&#39; (\u2212)") !== -1, 'True Genomic Scale + transcript shows 5->3 (-) ACGT');
  assert.ok(svgGenTx.indexOf("5&#39; \u2192 3&#39; (\u2212 strand reversed)") !== -1);
  var donTxBases = extractRenderedBases(svgGenTx);
  assert.strictEqual(donTxBases[11].base, 'G');
  assert.strictEqual(donTxBases[12].base, 'T');

  // Check right clamp of cName label at var_x near right edge when unflipped
  h.ctx.toggle_spliceai2_strand();
  assert.strictEqual(h.ctx.sai2_state.strand_mode, 'genomic');
  assert.strictEqual(h.elements.sai2_strand_btn_lbl.textContent, 'GRCh38 (+)');
  assert.ok(h.elements.sai2_strand_btn.className.indexOf('sai2-btn-active') !== -1);

  // Combo 4: True Genomic Scale + GRCh38 (+) genomic (unflipped) -> renders raw GRCh38 (+) AC & CT
  var svgDon = h.elements.sai2_svg.innerHTML;
  assert.ok(svgDon.indexOf('>GRCh38 (+)</text>') !== -1);
  assert.ok(svgDon.indexOf('GRCh38 (+) (\u2212 strand gene)') !== -1);
  var donBases = extractRenderedBases(svgDon);
  assert.strictEqual(donBases[8].base, 'A');
  assert.strictEqual(donBases[9].base, 'C');

  // Verify truncated cName label x-coordinate stays clamped <= 956 - 165 - est_half_w
  var dispCName = data.cName.length > 36 ? (data.cName.slice(0, 35) + '...') : data.cName;
  var estHalfW = Math.max(26, dispCName.length * 3.0);
  var lblM = /<text x="([0-9.]+)" y="14" text-anchor="middle"[^>]*>(?:<title>[^<]*<\/title>)?c\.100\+1_veryLong/.exec(svgDon);
  assert.ok(lblM && parseFloat(lblM[1]) <= 956 - 165 - estHalfW + 0.11, 'cName label clamped clear of right header');

  h.ctx.sai2_state.view_min = 195;
  h.ctx.sai2_state.view_max = 215;
  h.ctx.render_spliceai2_sashimi();
  var accBases = extractRenderedBases(h.elements.sai2_svg.innerHTML);
  assert.strictEqual(accBases[6].base, 'C');
  assert.strictEqual(accBases[7].base, 'T');

  // Combo 2: Compressed View + GRCh38 (+) genomic (unflipped) -> scale change & reset preserve strand_mode
  h.elements.sai2_scale_select.value = 'compressed';
  h.elements.sai2_scale_select.dispatchEvent({ type: 'change' });
  assert.strictEqual(h.ctx.sai2_state.strand_mode, 'genomic', 'sai2_scale_select change preserves strand_mode');
  assert.strictEqual(h.ctx.is_sai2_flipped(), false, 'scale change keeps GRCh38 (+) unflipped');
  h.ctx.reset_spliceai2_zoom();
  assert.strictEqual(h.ctx.sai2_state.strand_mode, 'genomic', 'reset_spliceai2_zoom preserves strand_mode');
  assert.strictEqual(h.ctx.is_sai2_flipped(), false, 'Compressed + genomic remains unflipped');
  assert.strictEqual(h.elements.sai2_strand_btn_lbl.textContent, 'GRCh38 (+)');

  // Drag sign test: unflipped drag right (clientX +100) shifts view left (view_min decreases); flipped shifts right (view_min increases)
  h.ctx.sai2_state.view_min = 200;
  h.ctx.sai2_state.view_max = 300;
  h.elements.sai2_svg.dispatchEvent({ type: 'mousedown', button: 0, clientX: 200, clientY: 100, target: h.elements.sai2_svg, preventDefault: function() {} });
  h.ctx.window.dispatchEvent({ type: 'mousemove', clientX: 300, clientY: 100, buttons: 1 });
  var unflippedMinAfterDrag = h.ctx.sai2_state.view_min;
  h.ctx.window.dispatchEvent({ type: 'mouseup', target: h.elements.sai2_svg });
  assert.ok(unflippedMinAfterDrag < 200, 'Unflipped drag right pans genomic coordinates left (sign = -1)');

  h.ctx.toggle_spliceai2_strand();
  assert.strictEqual(h.ctx.is_sai2_flipped(), true, 'Toggling back to transcript flips view again');
  h.ctx.sai2_state.view_min = 200;
  h.ctx.sai2_state.view_max = 300;
  h.elements.sai2_svg.dispatchEvent({ type: 'mousedown', button: 0, clientX: 200, clientY: 100, target: h.elements.sai2_svg, preventDefault: function() {} });
  h.ctx.window.dispatchEvent({ type: 'mousemove', clientX: 300, clientY: 100, buttons: 1 });
  var flippedMinAfterDrag = h.ctx.sai2_state.view_min;
  h.ctx.window.dispatchEvent({ type: 'mouseup', target: h.elements.sai2_svg });
  assert.ok(flippedMinAfterDrag > 200, 'Flipped drag right pans genomic coordinates right (sign = +1)');

  // Flipped Ctrl+wheel focal-point invariance near right edge keeps right edge (view_min) anchored while pulling view_max inward more
  h.ctx.sai2_state.view_min = 200;
  h.ctx.sai2_state.view_max = 300;
  h.elements.sai2_scale_select.value = 'genomic';
  h.ctx.render_spliceai2_sashimi();
  h.elements.sai2_svg.dispatchEvent({ type: 'wheel', ctrlKey: true, deltaY: -100, deltaMode: 0, clientX: 900, preventDefault: function() {} });
  assert.ok(h.ctx.sai2_state.view_min > 200 && (300 - h.ctx.sai2_state.view_max) > (h.ctx.sai2_state.view_min - 200), 'Flipped Ctrl+wheel near right edge zooms around low-genomic cursor anchor');

  // Wheel anchor test: unflipped anchor near right moves view_min more than view_max left edge stays anchored
  h.ctx.sai2_state.view_min = 200;
  h.ctx.sai2_state.view_max = 300;
  h.ctx.toggle_spliceai2_strand(); // unflipped GRCh38 (+)
  h.elements.sai2_svg.dispatchEvent({ type: 'wheel', ctrlKey: true, deltaY: -100, deltaMode: 0, clientX: 900, preventDefault: function() {} });
  assert.ok(h.ctx.sai2_state.view_max < 300 && (h.ctx.sai2_state.view_min - 200) > (300 - h.ctx.sai2_state.view_max));
});

// 5. Per-segment >= 7.5 px/bp gating across uncomp / intron_comp boundary & zoomed-out hint
runTest('Per-segment >= 7.5 px/bp gating renders only uncomp bases and muted compressed band', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr7', pos: 201, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+1G>A',
    autoRegion: [100, 12200], fullRegion: [50, 12500],
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 12000, end: 12150, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  // Zoomed out -> quiet hint, 0 bases, 0 AJAX requests
  h.flushTimers();
  assert.strictEqual(h.ajaxCalls.length, 0);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('Zoom in (\u00b145 bp) to view GRCh38 nucleotide sequence') !== -1);

  // Cache chunk 0 for exon 1 edge
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 201: 'G' }) };
  // Window spanning exon 1 edge (uncomp ends at 256) into the 11 kb compressed intron
  // u_span ~ 100 -> px_per_u ~ 8.92 >= 7.5 on uncomp, while intron_comp slope << 0.1 -> < 1 px/bp
  var cm = h.ctx.sai2_state.coord_map;
  var u_lo = cm.g_to_u(185);
  var u_hi = u_lo + 100;
  var g_hi = cm.u_to_g(u_hi);
  var layout = h.ctx.sai2_compute_seq_segments(h.ctx.sai2_state, 185, g_hi, true);
  assert.strictEqual(layout.eligible.length, 1);
  assert.ok(layout.eligible[0].e <= 256, 'Eligible segment stops at uncomp boundary');
  assert.strictEqual(layout.compressed.length, 1, 'Compressed intron classified separately');

  // Needed chunks must NOT include deep intron chunks (> chunk 0)
  h.ctx.sai2_state.view_min = 185;
  h.ctx.sai2_state.view_max = g_hi;
  h.ctx.render_spliceai2_sashimi();
  h.flushTimers();
  assert.strictEqual(h.ajaxCalls.length, 0, 'Compressed intron chunks must not be fetched');
  var svgMixed = h.elements.sai2_svg.innerHTML;
  assert.ok(svgMixed.indexOf('fill="#f1f5f9"') !== -1, 'Expected quiet compressed-gap band');
  var rendered = extractRenderedBases(svgMixed);
  assert.strictEqual(rendered.length, layout.eligible[0].e - layout.eligible[0].s + 1);
});

// 6. ±45 bp zoom on deep-intronic variant & multi-base deletion stays 100% 1:1 uncomp
runTest('zoom_spliceai2_base keeps ±45 bp 100% uncomp for deep intronic SNV & 30 bp deletion', function() {
  var h = createHarness({ scale: 'compressed' });
  // Deep intronic SNV 4 kb away from exons
  var deepData = {
    chrom: 'chr7', pos: 5000, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+4000G>A',
    autoRegion: [100, 10000], fullRegion: [100, 10000],
    exons: [
      { num: 1, start: 100, end: 250, cds: true },
      { num: 2, start: 9800, end: 9950, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(deepData);
  h.ctx.zoom_spliceai2_base();
  assert.strictEqual(h.ctx.sai2_state.view_min, 4955);
  assert.strictEqual(h.ctx.sai2_state.view_max, 5045);
  var lay1 = h.ctx.sai2_compute_seq_segments(h.ctx.sai2_state, 4955, 5045, true);
  assert.strictEqual(lay1.eligible.length, 1);
  assert.strictEqual(lay1.compressed.length, 0);
  assert.ok(lay1.eligible[0].pxPerBp > 9.9 && lay1.eligible[0].pxPerBp < 9.92);
  assert.ok(h.elements.sai2_window_info.textContent.indexOf('90 bp') !== -1, 'Window info shows bp under 1000 bp');

  // 30 bp deletion deep in intron
  var delRef = 'A' + 'CGTACGTACGTACGTACGTACGTACGTAC'; // len 30 -> var_end = 5029
  var delData = {
    chrom: 'chr7', pos: 5000, ref: delRef, alt: 'A', strand: '+', cName: 'c.100+4001_100+4029del',
    autoRegion: [100, 10000], fullRegion: [100, 10000],
    exons: deepData.exons, outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(delData);
  h.ctx.zoom_spliceai2_base();
  var lay2 = h.ctx.sai2_compute_seq_segments(
    h.ctx.sai2_state, h.ctx.sai2_state.view_min, h.ctx.sai2_state.view_max, true
  );
  assert.strictEqual(lay2.eligible.length, 1);
  assert.strictEqual(lay2.compressed.length, 0);
  assert.ok(lay2.eligible[0].pxPerBp > 9.9, '30 bp deletion ±45 bp remains 100% 1:1 uncomp');
});

// 7. REF sanity check across 500 bp chunk boundary, mismatch blocking ALL bases, and empty ref guard
runTest('REF verification across 500 bp boundary, mismatch total block, and invalid_ref guard', function() {
  var h = createHarness({ scale: 'genomic' });
  // Variant at pos=499 with ref='ACGT' spans chunk 0 (499,500) and chunk 1 (501,502)
  var data = {
    chrom: 'chr2', pos: 499, ref: 'ACGT', alt: 'A', strand: '+', cName: 'c.500_502del',
    autoRegion: [470, 530], fullRegion: [400, 600],
    exons: [{ num: 1, start: 400, end: 600, cds: true }],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  assert.deepStrictEqual(Array.from(h.ctx.sai2_required_ref_chunks(499, 'ACGT')), [0, 1]);

  // Only chunk 0 cached -> pending, NO bases drawn
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 499: 'A', 500: 'C' }) };
  assert.strictEqual(h.ctx.sai2_verify_ref_against_cache(499, 'ACGT', h.ctx.sai2_state.seq_cache), 'pending');
  h.ctx.render_spliceai2_sashimi();
  assert.strictEqual(extractRenderedBases(h.elements.sai2_svg.innerHTML).length, 0);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('Loading GRCh38 sequence') !== -1);

  // Add chunk 1 with matching G, T -> ok!
  h.ctx.sai2_state.seq_cache[1] = { start: 501, end: 1000, seq: makeChunkSeq(501, 1000, { 501: 'G', 502: 'T' }) };
  assert.strictEqual(h.ctx.sai2_verify_ref_against_cache(499, 'ACGT', h.ctx.sai2_state.seq_cache), 'ok');
  h.ctx.render_spliceai2_sashimi();
  assert.strictEqual(h.ctx.sai2_state.seq_ref_verified, true);
  assert.ok(extractRenderedBases(h.elements.sai2_svg.innerHTML).length > 40);

  // Mismatch on chunk 1 blocks ALL bases
  var hBad = createHarness({ scale: 'genomic' });
  hBad.ctx.init_spliceai2_visual(data);
  hBad.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 499: 'A', 500: 'C' }) };
  hBad.ctx.sai2_state.seq_cache[1] = { start: 501, end: 1000, seq: makeChunkSeq(501, 1000, { 501: 'G', 502: 'A' }) }; // T vs A!
  hBad.ctx.render_spliceai2_sashimi();
  assert.strictEqual(hBad.ctx.sai2_state.seq_ref_verified, false);
  assert.strictEqual(extractRenderedBases(hBad.elements.sai2_svg.innerHTML).length, 0);
  assert.ok(hBad.elements.sai2_svg.innerHTML.indexOf('Reference sequence mismatch at variant position') !== -1);

  // Empty/missing ref -> invalid_ref, hard refuse
  var hNoRef = createHarness({ scale: 'genomic' });
  var noRefData = Object.assign({}, data, { ref: '' });
  hNoRef.ctx.init_spliceai2_visual(noRefData);
  hNoRef.ctx.render_spliceai2_sashimi();
  assert.strictEqual(hNoRef.ctx.sai2_state.seq_ref_verified, false);
  assert.strictEqual(extractRenderedBases(hNoRef.elements.sai2_svg.innerHTML).length, 0);
  assert.ok(hNoRef.elements.sai2_svg.innerHTML.indexOf('Reference allele unavailable') !== -1);
});

// 8. Asymmetric flipped deletion (ACT>A -> del AG), insertion (A>ATG -> +CA at pos+0.5), complex indel (ACT>GT -> ALT: AC)
runTest('Oriented ALT formatting & rendering for flipped deletion, insertion, and complex indel', function() {
  var h = createHarness({ scale: 'compressed' });

  // Pure helper checks
  var delFlip = h.ctx.sai2_format_variant_alt('ACT', 'A', true);
  assert.strictEqual(delFlip.kind, 'del');
  assert.strictEqual(delFlip.label, 'del AG');
  var delFwd = h.ctx.sai2_format_variant_alt('ACT', 'A', false);
  assert.strictEqual(delFwd.label, 'del CT');

  var insFlip = h.ctx.sai2_format_variant_alt('A', 'ATG', true);
  assert.strictEqual(insFlip.kind, 'ins');
  assert.strictEqual(insFlip.label, '+CA');
  var insFwd = h.ctx.sai2_format_variant_alt('A', 'ATG', false);
  assert.strictEqual(insFwd.label, '+TG');

  var cplxFlip = h.ctx.sai2_format_variant_alt('ACT', 'GT', true);
  assert.strictEqual(cplxFlip.kind, 'complex');
  assert.strictEqual(cplxFlip.label, 'ALT: AC');
  var cplxFwd = h.ctx.sai2_format_variant_alt('ACT', 'GT', false);
  assert.strictEqual(cplxFwd.label, 'ALT: GT');

  // Render flipped simple deletion ACT>A on - strand
  var delData = {
    chrom: 'chr1', pos: 200, ref: 'ACT', alt: 'A', strand: '-', cName: 'c.10_11del',
    autoRegion: [180, 220], fullRegion: [100, 300],
    exons: [{ num: 1, start: 100, end: 300, cds: true }],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(delData);
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 200: 'A', 201: 'C', 202: 'T' }) };
  h.ctx.render_spliceai2_sashimi();
  var svgDel = h.elements.sai2_svg.innerHTML;
  assert.ok(svgDel.indexOf('>del AG</text>') !== -1, 'Flipped deletion renders del AG');
  assert.ok(svgDel.indexOf('y1="363"') !== -1 && svgDel.indexOf('y2="363"') !== -1, 'Deletion renders strikethrough at y=363');

  // Render flipped simple insertion A>ATG on - strand and verify caret at x_of(pos+0.5) < x_of(pos)
  var insData = Object.assign({}, delData, { ref: 'A', alt: 'ATG', cName: 'c.10_11insCA' });
  h.ctx.init_spliceai2_visual(insData);
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 200: 'A' }) };
  h.ctx.render_spliceai2_sashimi();
  var svgIns = h.elements.sai2_svg.innerHTML;
  var xOf = h.ctx.build_spliceai2_scale(h.ctx.sai2_state, 180, 220, 64, 956, true);
  var expectedInsX = xOf(200.5).toFixed(1);
  assert.ok(xOf(200.5) < xOf(200), 'On flipped - strand, pos+0.5 is left of pos');
  assert.ok(svgIns.indexOf('x1="' + expectedInsX + '" y1="354.5"') !== -1, 'Insertion caret placed at x_of(pos+0.5)');
  assert.ok(svgIns.indexOf('>+CA</text>') !== -1, 'Flipped insertion renders +CA');

  // Render flipped complex indel ACT>GT on - strand
  var cplxData = Object.assign({}, delData, { ref: 'ACT', alt: 'GT', cName: 'c.10_12delinsAC' });
  h.ctx.init_spliceai2_visual(cplxData);
  h.ctx.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 200: 'A', 201: 'C', 202: 'T' }) };
  h.ctx.render_spliceai2_sashimi();
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('>ALT: AC</text>') !== -1, 'Flipped complex indel renders ALT: AC');
});

// 9. Async chunk cache dedup, out-of-order responses, X-CSRFToken header, epoch guard, transient failure, and 503 latch
runTest('Chunk cache dedup, out-of-order responses, CSRF header, transient fail, and 503 latch', function() {
  var h = createHarness({ scale: 'genomic', csrfToken: 'secret_csrf_42' });
  var data = {
    chrom: 'chrMT', pos: 499, ref: 'ACGT', alt: 'A', strand: '+', cName: 'c.499_502del',
    autoRegion: [470, 530], fullRegion: [400, 600],
    exons: [{ num: 1, start: 400, end: 600, cds: true }],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  assert.strictEqual(h.ctx.sai2_state.seq_chrom, 'M', 'chrMT normalized to M');

  // Initial render schedules debounced fetch for chunks 0 and 1
  h.flushTimers();
  assert.strictEqual(h.ajaxCalls.length, 2);
  assert.strictEqual(h.wasAjaxSetupCalled(), false, 'Must never mutate $.ajaxSetup');
  assert.strictEqual(h.ajaxCalls[0].opts.headers['X-CSRFToken'], 'secret_csrf_42');
  assert.strictEqual(h.ajaxCalls[0].opts.data.chrom, 'M');
  assert.strictEqual(h.ajaxCalls[0].opts.data.start, 1);
  assert.strictEqual(h.ajaxCalls[0].opts.data.end, 500);
  assert.strictEqual(h.ajaxCalls[1].opts.data.start, 501);
  assert.strictEqual(h.ajaxCalls[1].opts.data.end, 1000);

  // Re-rendering while inflight must NOT duplicate POSTs
  h.ctx.render_spliceai2_sashimi();
  h.flushTimers();
  assert.strictEqual(h.ajaxCalls.length, 2, 'seq_inflight prevents duplicate concurrent requests');

  // Deliver chunk 1 BEFORE chunk 0 (out-of-order)
  h.ajaxCalls[1].resolve({
    chrom: 'M', start: 501, end: 1000,
    seq: makeChunkSeq(501, 1000, { 501: 'G', 502: 'T' })
  });
  h.flushRaf();
  assert.strictEqual(h.ctx.sai2_state.seq_ref_verified, null, 'Still waiting for chunk 0');

  // Now deliver chunk 0
  h.ajaxCalls[0].resolve({
    chrom: 'M', start: 1, end: 500,
    seq: makeChunkSeq(1, 500, { 499: 'A', 500: 'C' })
  });
  h.flushRaf();
  assert.strictEqual(h.ctx.sai2_state.seq_ref_verified, true);
  assert.ok(extractRenderedBases(h.elements.sai2_svg.innerHTML).length >= 60);

  // Cache hit -> 0 additional requests on re-render
  h.ctx.render_spliceai2_sashimi();
  h.flushTimers();
  assert.strictEqual(h.ajaxCalls.length, 2, 'Cache hit issues 0 new POSTs');

  // Transient 500 failure on REF chunk shows clean temporary unavailability notice
  var hFail = createHarness({ scale: 'genomic' });
  hFail.ctx.init_spliceai2_visual(data);
  hFail.flushTimers();
  hFail.ajaxCalls[0].reject({ status: 500 });
  hFail.ajaxCalls[1].reject({ status: 500 });
  hFail.flushRaf();
  assert.ok(
    hFail.elements.sai2_svg.innerHTML.indexOf('GRCh38 sequence temporarily unavailable') !== -1,
    'Transient failure shows temporary unavailability message'
  );

  // HTTP 503 latches seq_unavailable = true and prevents further fetches
  var h503 = createHarness({ scale: 'genomic' });
  h503.ctx.init_spliceai2_visual(data);
  h503.flushTimers();
  assert.strictEqual(h503.ajaxCalls.length, 2);
  h503.ajaxCalls[0].reject({ status: 503 });
  h503.flushRaf();
  assert.strictEqual(h503.ctx.sai2_state.seq_unavailable, true);
  assert.ok(h503.elements.sai2_svg.innerHTML.indexOf('GRCh38 reference sequence unavailable') !== -1);
  h503.ctx.render_spliceai2_sashimi();
  h503.flushTimers();
  assert.strictEqual(h503.ajaxCalls.length, 2, '503 latch stops any future requests');

  // Stale response after seq_epoch change is ignored
  var hEpoch = createHarness({ scale: 'genomic' });
  hEpoch.ctx.init_spliceai2_visual(data);
  hEpoch.flushTimers();
  var staleCall = hEpoch.ajaxCalls[0];
  hEpoch.ctx.sai2_state.seq_epoch += 1;
  staleCall.resolve({ chrom: 'M', start: 1, end: 500, seq: makeChunkSeq(1, 500) });
  assert.strictEqual(hEpoch.ctx.sai2_state.seq_cache[0], undefined, 'Stale epoch response ignored');
});

// 10. SVG Export height 400 and watermark y=393
runTest('download_spliceai2_svg exports 980x400 with watermark at y=393', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr7', pos: 201, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+1G>A',
    autoRegion: [150, 250], fullRegion: [100, 300],
    exons: [{ num: 1, start: 100, end: 200, cds: true }],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  h.ctx.download_spliceai2_svg();
  var exported = h.getLastExportedSvg();
  assert.ok(exported, 'Expected exported SVG clone');
  assert.strictEqual(exported.getAttribute('viewBox'), '0 0 980 400');
  assert.strictEqual(exported.getAttribute('height'), '400');
  assert.strictEqual(exported.children[0].getAttribute('height'), '400');
  var wm = exported.children[exported.children.length - 1];
  assert.strictEqual(wm.getAttribute('y'), '393');
  assert.strictEqual(wm.textContent, 'MobiDetails - SpliceAI2 Visual');
});

// 11. Scale-aware auto/Reset viewport framing on MET:c.-15+3300A>G pseudo-exon & clean Arial 9.5px variant label
runTest('init_spliceai2_visual & reset_spliceai2_zoom frame Exon 1..2 in both scales with clean Arial 9.5px variant label', function() {
  var h = createHarness({ scale: 'compressed' });
  var metPeData = {
    chrom: 'chr7', pos: 116675800, ref: 'A', alt: 'G', strand: '+', cName: 'c.-15+3300A>G',
    coreRegion: [116672196, 116700150],
    autoRegion: [116670519, 116701827],
    fullRegion: [116670519, 116710750],
    exons: [
      { num: 1, start: 116672196, end: 116672500, cds: false },
      { num: 'PE', start: 116675700, end: 116675800, cds: false, pseudo: true, oid: 'o1', col: '#c53030', wt: 0.0, alt: 0.22 },
      { num: 2, start: 116700000, end: 116700150, cds: true },
      { num: 3, start: 116710000, end: 116710150, cds: true }
    ],
    outcomes: [
      { id: 'o1', feat: 'Cryptic exon (Exon 1-Exon 2):', optLabel: 'Pseudo-exon Exon 1-2 (+101 bp, frameshift)', jDelta: '+0.22', sDelta: '+0.22', jSub: '(PE->Ex2 +0.22 from 0.00 to 0.22; Ex1->PE +0.09 from 0.00 to 0.09)', desc: 'chr7:116675700-116675800' }
    ],
    altJxns: [
      { d: 116672501, a: 116675699, score: 0.09, ref: 0.0, delta: 0.09, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Cryptic exon junction' },
      { d: 116675801, a: 116699999, score: 0.22, ref: 0.0, delta: 0.22, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Cryptic exon junction' },
      { d: 116672501, a: 116699999, score: null, oid: '', unmeasured: true, desc: 'Annotated RefSeq junction' }
    ],
    refJxns: [],
    sites1D: []
  };

  // Initial Compressed View
  h.ctx.init_spliceai2_visual(metPeData);
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, true);
  assert.ok(h.ctx.sai2_state.view_min < 116672196, 'Compressed init frames left edge of Exon 1');
  assert.ok(h.ctx.sai2_state.view_max > 116700150, 'Compressed init frames right edge of Exon 2');
  assert.ok(h.ctx.sai2_state.view_min > metPeData.autoRegion[0], 'Compressed init avoids wasteful outer genomic pad');
  var svgComp = h.elements.sai2_svg.innerHTML;
  assert.ok(svgComp.indexOf('>Exon 1</text>') !== -1, 'Compressed view shows Exon 1 label');
  assert.ok(svgComp.indexOf('>Pseudo-exon</text>') !== -1, 'Compressed view shows Pseudo-exon label');
  assert.ok(svgComp.indexOf('>Exon 2</text>') !== -1, 'Compressed view shows Exon 2 label');
  assert.ok(h.elements.sai2_window_info.textContent.indexOf('Exons 1\u20132') === 0, 'Window info frames Exons 1-2');

  // Variant SVG label typography & color check
  var varLabelMatch = svgComp.match(/<text [^>]*>c\.-15\+3300A&gt;G<\/text>/);
  assert.ok(varLabelMatch, 'Expected variant cName SVG label');
  assert.ok(varLabelMatch[0].indexOf('font-family="Arial,sans-serif"') !== -1, 'Variant label uses Arial,sans-serif');
  assert.ok(varLabelMatch[0].indexOf('font-size="9.5"') !== -1, 'Variant label uses font-size 9.5');
  assert.ok(varLabelMatch[0].indexOf('fill="#991b1b"') !== -1, 'Variant label uses #991b1b');
  assert.strictEqual(varLabelMatch[0].indexOf('font-weight="700"'), -1, 'Variant label must not be bold');

  // Switching to True Genomic Scale while in auto view updates range to autoRegion
  h.elements.sai2_scale_select.value = 'genomic';
  h.elements.sai2_scale_select.dispatchEvent({ type: 'change' });
  assert.strictEqual(h.ctx.sai2_state.view_min, metPeData.autoRegion[0]);
  assert.strictEqual(h.ctx.sai2_state.view_max, metPeData.autoRegion[1]);
  var svgGen = h.elements.sai2_svg.innerHTML;
  assert.ok(svgGen.indexOf('>Exon 1</text>') !== -1, 'Genomic view shows Exon 1 label');
  assert.ok(svgGen.indexOf('>Exon 2</text>') !== -1, 'Genomic view shows Exon 2 label');

  // Manual zoom clears is_auto_view so scale changes preserve user zoom
  h.ctx.zoom_spliceai2_base();
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, false);
  var zMin = h.ctx.sai2_state.view_min;
  var zMax = h.ctx.sai2_state.view_max;
  h.elements.sai2_scale_select.value = 'compressed';
  h.elements.sai2_scale_select.dispatchEvent({ type: 'change' });
  assert.strictEqual(h.ctx.sai2_state.view_min, zMin);
  assert.strictEqual(h.ctx.sai2_state.view_max, zMax);

  // reset_spliceai2_zoom() restores is_auto_view and frames Exon 1..2 in both scales
  h.ctx.reset_spliceai2_zoom();
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, true);
  assert.ok(h.ctx.sai2_state.view_min < 116672196 && h.ctx.sai2_state.view_max > 116700150);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('>Exon 1</text>') !== -1);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('>Exon 2</text>') !== -1);

  h.elements.sai2_scale_select.value = 'genomic';
  h.ctx.reset_spliceai2_zoom();
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, true);
  assert.strictEqual(h.ctx.sai2_state.view_min, metPeData.autoRegion[0]);
  assert.strictEqual(h.ctx.sai2_state.view_max, metPeData.autoRegion[1]);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('>Exon 1</text>') !== -1);
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('>Exon 2</text>') !== -1);
});

// 12. Merged comma-joined ext.oid = 'o1,o2' corner snapping for both o1 and o2
runTest('resolve_corner_anchor snaps both o1 and o2 arcs to comma-joined ext.oid', function() {
  var h = createHarness({ scale: 'genomic' });
  // Exon 2 has two nearby extensions:
  //   - wider o3 (16 bp, 984..999, score 0.90 -> higher top edge y = 95.0)
  //   - merged o1,o2 (15 bp, 985..999, score 0.30 -> lower top edge y = 113.0)
  // Both o1 and o2 terminate at g=984 (within 1 bp of both 984 and 985) and MUST snap to o1,o2 at y=113.00,
  // whereas o3 MUST snap to its own box at y=95.00.
  var extData = {
    chrom: 'chr7', pos: 983, ref: 'T', alt: 'A', strand: '+', cName: 'c.-14-17T>A',
    coreRegion: [100, 1150],
    autoRegion: [50, 1200],
    fullRegion: [50, 1200],
    exons: [
      { num: 1, start: 100, end: 200, cds: false },
      {
        num: 2, start: 1000, end: 1150, cds: true,
        exts: [
          { start: 984, end: 999, oid: 'o3', bp: 16, score: 0.90 },
          { start: 985, end: 999, oid: 'o1,o2', bp: 15, score: 0.30 }
        ]
      }
    ],
    outcomes: [
      { id: 'o1', feat: "Cryptic 3'ss (Exon 2, +15 bp):", jDelta: '+0.65', sDelta: '+0.60', jSub: '(from 0.01 to 0.66)', desc: 'o1' },
      { id: 'o2', feat: "Dual cryptic 5'ss/3'ss (Exon 1->Exon 2):", jDelta: '+0.22', sDelta: '+0.60', jSub: '(from 0.00 to 0.22)', desc: 'o2' },
      { id: 'o3', feat: "Cryptic 3'ss (Exon 2, +16 bp):", jDelta: '+0.15', sDelta: '-', jSub: '(from 0.00 to 0.15)', desc: 'o3' }
    ],
    altJxns: [
      { d: 201, a: 984, score: 0.66, ref: 0.01, delta: 0.65, oid: 'o1', col: '#c53030', tPref: 0.36, desc: "Cryptic 3'ss" },
      { d: 221, a: 984, score: 0.22, ref: 0.00, delta: 0.22, oid: 'o2', col: '#0f766e', tPref: 0.50, desc: "Dual cryptic" },
      { d: 201, a: 983, score: 0.90, ref: 0.00, delta: 0.90, oid: 'o3', col: '#0f766e', tPref: 0.50, desc: "Alt +16 bp" }
    ],
    refJxns: [],
    sites1D: []
  };
  h.ctx.init_spliceai2_visual(extData);
  var svg = h.elements.sai2_svg.innerHTML;

  function getArcGroupEndY(oid) {
    var re = new RegExp('<g class="sai2-arc-grp sai2-interactive" data-oids="' + oid + '"[^>]*><path d="M [^"]*,([0-9.-]+) C [^"]* [0-9.-]+,([0-9.-]+)"');
    var m = svg.match(re);
    assert.ok(m, 'Expected arc SVG path for ' + oid);
    return parseFloat(m[2]);
  }

  // SAI2_MUT_Y_BASE for Mutant (ALT) track is 227; SAI2_EXON_H = 30:
  // o1,o2 box: ext_h = 0.30 * 30 = 9 -> yTop = 227 - 9 = 218.00
  // o3 box: ext_h = 0.90 * 30 = 27 -> yTop = 227 - 27 = 200.00
  assert.strictEqual(h.ctx.SAI2_MUT_Y_BASE, 227, 'Expected SAI2_MUT_Y_BASE = 227');
  assert.strictEqual(getArcGroupEndY('o1'), h.ctx.SAI2_MUT_Y_BASE - 9, 'o1 snaps to merged o1,o2 extension box top');
  assert.strictEqual(getArcGroupEndY('o2'), h.ctx.SAI2_MUT_Y_BASE - 9, 'o2 snaps to merged o1,o2 extension box top');
  assert.strictEqual(getArcGroupEndY('o3'), h.ctx.SAI2_MUT_Y_BASE - 27, 'o3 snaps to its own extension box top');
  assert.ok(svg.indexOf('data-oids="o1,o2"') !== -1, 'Merged extension box exposes comma-joined data-oids');
});

// 13. SVG header label uses harmonized "Predicted junction usage (0-1)" (no "Cube-root scale")
runTest('Sashimi SVG header renders "Predicted junction usage (0-1)" without "Cube-root scale"', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr7', pos: 201, ref: 'G', alt: 'A', strand: '+', cName: 'c.100+1G>A',
    autoRegion: [150, 250], fullRegion: [100, 300],
    exons: [{ num: 1, start: 100, end: 200, cds: true }],
    outcomes: [], altJxns: [], refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(data);
  var svgComp = h.elements.sai2_svg.innerHTML;
  assert.ok(
    svgComp.indexOf('>Predicted junction usage (0-1)</text>') !== -1,
    'Compressed SVG must contain harmonized header label'
  );
  assert.strictEqual(
    svgComp.indexOf('Cube-root scale'), -1,
    'Compressed SVG must not contain legacy Cube-root scale header'
  );

  h.elements.sai2_scale_select.value = 'genomic';
  h.elements.sai2_scale_select.dispatchEvent({ type: 'change' });
  var svgGen = h.elements.sai2_svg.innerHTML;
  assert.ok(
    svgGen.indexOf('>Predicted junction usage (0-1)</text>') !== -1,
    'Genomic SVG must contain harmonized header label'
  );
  assert.strictEqual(
    svgGen.indexOf('Cube-root scale'), -1,
    'Genomic SVG must not contain legacy Cube-root scale header'
  );

  h.ctx.download_spliceai2_svg();
  var exported = h.getLastExportedSvg();
  assert.ok(
    exported.innerHTML.indexOf('>Predicted junction usage (0-1)</text>') !== -1,
    'Exported SVG must retain harmonized header label'
  );
  assert.strictEqual(
    exported.innerHTML.indexOf('Cube-root scale'), -1,
    'Exported SVG must not contain legacy Cube-root scale header'
  );
});

// 14. convert_dt multi-line .sai2-cell-line extraction, whitespace normalization, and max-score coloring
runTest('convert_dt preserves stacked .sai2-cell-line cells and colors by line-1 max |delta|', function() {
  var fnStart = jsSource.indexOf('function convert_dt(');
  var fnEnd = jsSource.indexOf('\n  function addZero(', fnStart);
  assert.ok(fnStart !== -1 && fnEnd > fnStart, 'Could not extract convert_dt from md_variant.js');
  var convertDtSrc = jsSource.slice(fnStart, fnEnd);

  // Verify zero ES6 syntax or em/en dashes in our modified convert_dt header/SpliceAI2 branch
  var sai2BranchEnd = convertDtSrc.indexOf("else if (table_title === 'Positions')");
  assert.ok(sai2BranchEnd !== -1, 'Expected Positions branch after SpliceAI2 branch');
  var sai2ConvertSlice = convertDtSrc.slice(0, sai2BranchEnd);
  assert.strictEqual(/\b(let|const)\s+[A-Za-z_$]/.test(sai2ConvertSlice), false, 'ES6 let/const forbidden in convert_dt SpliceAI2 code');
  assert.strictEqual(/=>/.test(sai2ConvertSlice), false, 'ES6 arrow functions forbidden in convert_dt SpliceAI2 code');
  assert.strictEqual(/`/.test(sai2ConvertSlice), false, 'ES6 template literals forbidden in convert_dt SpliceAI2 code');

  function makeLineEl(txt) {
    return { _text: txt, _class: 'sai2-cell-line' };
  }
  function makeCellNode(lineTexts, rawStripped, metaTexts) {
    return {
      _lines: lineTexts.map(makeLineEl),
      _raw: rawStripped,
      _metas: (metaTexts || []).map(makeLineEl)
    };
  }

  var tables = {
    '#spliceai2_outcomes_table': {
      header: ['Predicted outcome', 'Predicted consequence', '2D Junction \u0394', '1D Site \u0394'],
      rows: [
        [
          makeCellNode([], 'Cryptic exon (Exon 10-Exon 11): frameshift'),
          makeCellNode(
            ['+101 bp intronic inclusion', 'chrX:100-200'],
            '+101 bp intronic inclusion chrX:100-200'
          ),
          makeCellNode(
            ['+0.34 (from 0.21 to 0.54, PE->Ex11)', '+0.23 (from 0.22 to 0.45, Ex10->PE)'],
            '+0.34 (from 0.21 to 0.54, PE->Ex11) +0.23 (from 0.22 to 0.45, Ex10->PE)'
          ),
          makeCellNode(
            ['+0.34 (DG, +3 bp)', '+0.20 (AG, +120 bp)'],
            '+0.34 (DG, +3 bp) +0.20 (AG, +120 bp)'
          )
        ],
        [
          makeCellNode([], 'Exon 14 skipping: frameshift'),
          makeCellNode(
            ['-141 bp deletion of Exon 14', 'chr7:116771655->116774880'],
            '-141 bp deletion of Exon 14 chr7:116771655->116774880'
          ),
          makeCellNode(
            ['  +0.56  \t (from 0.08 to 0.64)  '],
            '+0.56 (from 0.08 to 0.64)'
          ),
          makeCellNode(
            ['-0.90 (DL, 0 bp)', '-0.12 (AL, -142 bp)'],
            '-0.90 (DL, 0 bp) -0.12 (AL, -142 bp)'
          )
        ],
        [
          {
            _lines: [],
            _raw: '<strong>Canonical loss (Exon 3-&gt;Exon 4):</strong>',
            _text: 'Canonical loss (Exon 3->Exon 4):',
            _metas: []
          },
          makeCellNode(
            [],
            '+3 bp shift at Exon 4',
            ['chr1:100->500']
          ),
          makeCellNode(
            ['-0.40 (from 0.80 to 0.40)'],
            '-0.40 (from 0.80 to 0.40)'
          ),
          makeCellNode(
            ['-0.40 (AL, -11 bp)', '-0.35 (DL, -95 bp)'],
            '-0.40 (AL, -11 bp) -0.35 (DL, -95 bp)'
          )
        ],
        [
          makeCellNode([], '1D Donor gain:'),
          makeCellNode(['from 0.03 to 0.21', 'chr4:151014762'], 'from 0.03 to 0.21 chr4:151014762'),
          makeCellNode([], '-'),
          makeCellNode(['+0.18\n(DG, +5 bp)'], '+0.18 (DG, +5 bp)')
        ],
        [
          makeCellNode([], 'Minor outcome:'),
          makeCellNode([], 'weak delta green color check'),
          makeCellNode(['+0.08 (from 0.01 to 0.09)'], '+0.08 (from 0.01 to 0.09)'),
          makeCellNode([], '-')
        ]
      ]
    },
    '#spliceai2_full_table': {
      header: ['Effect category', 'Rank 1 (strongest)', 'Rank 2', 'Rank 3'],
      rows: [
        [
          makeCellNode([], 'spliceAI2 Acceptor Gain:'),
          makeCellNode([], '+0.68 (from 0.02 to 0.70, 1 bp)'),
          makeCellNode([], '-0.35 (from 0.80 to 0.45, -10 bp)'),
          makeCellNode([], '+0.08 (from 0.01 to 0.09, +40 bp)')
        ]
      ]
    },
    '#splicing_table': {
      header: ['Features', 'Values', 'Descriptions'],
      rows: [
        [
          makeCellNode([], 'AbSplice Max Score:'),
          makeCellNode([], '0.2500 (Brain)'),
          makeCellNode([], 'AbSplice max tissue score')
        ],
        [
          makeCellNode([], 'spliceAI DG:'),
          makeCellNode([], '0.54 (17)'),
          makeCellNode([], 'SpliceAI1 donor gain')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.8 (DL, +1)'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.50 (DG, +2)'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.25 (AG, -2)'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.10 (AL, -1)'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.00'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2:'),
          makeCellNode([], 'Variant not scored by SpliceAI2'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ]
      ]
    }
  };

  var capturedExportOpts = {};
  function deepExtend(target) {
    for (var i = 1; i < arguments.length; i++) {
      var src = arguments[i];
      if (!src || typeof src !== 'object') { continue; }
      Object.keys(src).forEach(function(k) {
        if (k === '__proto__' || k === 'constructor' || k === 'prototype') {
          return;
        }
        if (!Object.prototype.hasOwnProperty.call(src, k)) {
          return;
        }
        if (src[k] && typeof src[k] === 'object' && !Array.isArray(src[k])) {
          var existing = Object.prototype.hasOwnProperty.call(target, k) ? target[k] : null;
          target[k] = deepExtend(
            existing && typeof existing === 'object' && !Array.isArray(existing) ? existing : {},
            src[k]
          );
        }
        else {
          target[k] = src[k];
        }
      });
    }
    return target;
  }

  function mockJQuery(arg) {
    if (typeof arg === 'string' && tables[arg]) {
      var tbl = tables[arg];
      return {
        DataTable: function() {
          return {
            buttons: {
              exportData: function(opts) {
                capturedExportOpts[arg] = opts;
                var bodyFormatter = opts && opts.format && opts.format.body;
                var body = tbl.rows.map(function(rowNodes, rIdx) {
                  return rowNodes.map(function(cellNode, cIdx) {
                    var val = cellNode._raw;
                    if (bodyFormatter) {
                      return bodyFormatter(val, rIdx, cIdx, cellNode);
                    }
                    return val;
                  });
                });
                return { header: tbl.header.slice(), body: body };
              }
            }
          };
        }
      };
    }
    function makeNodeWrapper(nodeObj) {
      return {
        _node: nodeObj,
        find: function(sel) {
          if (sel === '.sai2-cell-line' && nodeObj && nodeObj._lines) {
            return nodeObj._lines;
          }
          if (sel === '.sai2-raw-meta' && nodeObj && nodeObj._metas) {
            var metaArr = nodeObj._metas.slice();
            metaArr.remove = function() {
              var removed = nodeObj._metas.slice();
              nodeObj._strippedMeta = true;
              return removed;
            };
            return metaArr;
          }
          var empty = [];
          empty.remove = function() { return []; };
          return empty;
        },
        clone: function() {
          return makeNodeWrapper({
            _lines: (nodeObj._lines || []).slice(),
            _raw: nodeObj._raw,
            _metas: (nodeObj._metas || []).slice()
          });
        },
        text: function() {
          if (!nodeObj) { return ''; }
          if (nodeObj._text !== undefined) { return nodeObj._text; }
          if (nodeObj._strippedMeta) {
            return nodeObj._raw || '';
          }
          var metaTxt = (nodeObj._metas || []).map(function(m) { return m._text; }).join(' ');
          return metaTxt ? (String(nodeObj._raw || '') + ' ' + metaTxt) : String(nodeObj._raw || '');
        }
      };
    }
    return makeNodeWrapper(arg);
  }
  mockJQuery.extend = function() {
    var args = Array.prototype.slice.call(arguments);
    if (typeof args[0] === 'boolean') { args.shift(); }
    return deepExtend.apply(null, args);
  };
  mockJQuery.map = function(arr, fn) {
    var out = [];
    for (var i = 0; i < arr.length; i++) {
      var res = fn(arr[i], i);
      if (res !== null && res !== undefined) { out.push(res); }
    }
    return out;
  };
  assert.strictEqual(jsSource.indexOf('$.trim'), -1, 'md_variant.js must never call $.trim (removed in jQuery 4.0.0)');

  var sandbox = { $: mockJQuery, Math: Math, String: String, parseFloat: parseFloat, isNaN: isNaN, RegExp: RegExp };
  vm.runInNewContext(convertDtSrc, sandbox);

  var cfg = { header: true, footer: false, exportOptions: {} };
  var doc = { content: [] };
  sandbox.convert_dt(cfg, 'spliceai2_outcomes_table', 'SpliceAI2 predicted outcomes', 'table_subtitle', doc);
  assert.deepStrictEqual(cfg.exportOptions, {}, 'convert_dt must not mutate caller config.exportOptions');

  var outTable = doc.content[3].table.body;
  // Row 1: Rule 1 PE (col 1 = consequence, col 2 = 2D, col 3 = 1D)
  assert.strictEqual(outTable[1][1].text, '+101 bp intronic inclusion\nchrX:100-200');
  assert.strictEqual(outTable[1][1].color, '#000000', 'Predicted consequence +101 bp must NOT be colored');
  assert.strictEqual(
    outTable[1][2].text,
    '+0.34 (from 0.21 to 0.54, PE->Ex11)\n+0.23 (from 0.22 to 0.45, Ex10->PE)',
    'Rule 1 2D cell stacks both junctions with newline'
  );
  assert.strictEqual(outTable[1][2].color, '#FF6020', 'Rule 1 2D colored by max line-1 score (+0.34 -> orange)');
  assert.strictEqual(
    outTable[1][3].text,
    '+0.34 (DG, +3 bp)\n+0.20 (AG, +120 bp)',
    'Rule 1 1D cell stacks both sites with newline'
  );
  assert.strictEqual(outTable[1][3].color, '#FF6020', 'Rule 1 1D colored by max line-1 score (+0.34 -> orange)');

  // Row 2: Rule 2f Exon 14 skipping (-141 bp consequence stays black; 2D col 2 + 1D col 3 colored)
  assert.strictEqual(outTable[2][1].color, '#000000', 'Predicted consequence -141 bp must NOT fall through to AbSplice red');
  assert.strictEqual(outTable[2][2].text, '+0.56 (from 0.08 to 0.64)', '1-line cell whitespace normalized');
  assert.strictEqual(outTable[2][2].color, '#FF0000', '+0.56 -> red');
  assert.strictEqual(outTable[2][3].text, '-0.90 (DL, 0 bp)\n-0.12 (AL, -142 bp)', '2-line negative 1D stacked');
  assert.strictEqual(outTable[2][3].color, '#FF0000', '-0.90 -> red');

  // Row 3: HTML fallback strips <strong>/&gt; tags in col 0 and .sai2-raw-meta clone puts coord on line 2
  assert.strictEqual(outTable[3][0].text, 'Canonical loss (Exon 3->Exon 4):', 'Plain cells in outcomes table must strip HTML tags via $(node).text()');
  assert.strictEqual(outTable[3][0].color, '#000000');
  assert.strictEqual(outTable[3][1].text, '+3 bp shift at Exon 4\nchr1:100->500');
  assert.strictEqual(outTable[3][1].color, '#000000');
  assert.strictEqual(outTable[3][3].text, '-0.40 (AL, -11 bp)\n-0.35 (DL, -95 bp)');
  assert.strictEqual(outTable[3][3].color, '#FF6020', '-0.40 -> orange');

  // Row 4: Rule 4 1D-only (empty '-' 2D cell + 1-line amber 1D cell with embedded newline normalized)
  assert.strictEqual(outTable[4][2].text, '-');
  assert.strictEqual(outTable[4][2].color, '#000000', 'Empty dash cell stays black');
  assert.strictEqual(outTable[4][3].text, '+0.18 (DG, +5 bp)');
  assert.strictEqual(outTable[4][3].color, '#FFA020', '+0.18 -> amber');

  // Row 5: Weak <=0.10 green cell + empty '-' 1D cell
  assert.strictEqual(outTable[5][2].color, '#00A020', '+0.08 -> green');
  assert.strictEqual(outTable[5][3].text, '-');
  assert.strictEqual(outTable[5][3].color, '#000000');

  assert.strictEqual(
    convertDtSrc.indexOf('spliceai2_summary_table'),
    -1,
    'convert_dt must not reference removed spliceai2_summary_table'
  );

  // Full Top-3 table colors cIdx >= 1 while leaving effect category cIdx === 0 black
  var docFull = { content: [] };
  sandbox.convert_dt(cfg, 'spliceai2_full_table', 'SpliceAI2 full predictions', 'table_subtitle', docFull);
  var fullBody = docFull.content[3].table.body;
  assert.strictEqual(fullBody[1][0].color, '#000000');
  assert.strictEqual(fullBody[1][1].color, '#FF0000', 'Full Top-3 +0.68 -> red');
  assert.strictEqual(fullBody[1][2].color, '#FF6020', 'Full Top-3 -0.35 -> orange');
  assert.strictEqual(fullBody[1][3].color, '#00A020', 'Full Top-3 +0.08 -> green');

  // Exact >= threshold boundaries & dynamic sai2_thresholds propagation
  var origFull = tables['#spliceai2_full_table'];
  tables['#spliceai2_full_table'] = {
    header: ['Effect category', 'R1', 'R2', 'R3'],
    rows: [
      [{ _raw: 'Exact bounds:' }, { _raw: '+0.09 (low)' }, { _raw: '+0.10 (min)' }, { _raw: '+0.25 (mid)' }],
      [{ _raw: 'Exact max:' }, { _raw: '+0.50 (max)' }, { _raw: '-0.25 (neg mid)' }, { _raw: '+0.09' }]
    ]
  };
  var docExact = { content: [] };
  sandbox.convert_dt(cfg, 'spliceai2_full_table', 'SpliceAI2 full predictions', 'table_subtitle', docExact);
  var exBody = docExact.content[3].table.body;
  assert.strictEqual(exBody[1][1].color, '#00A020', '0.09 < 0.10 stays green');
  assert.strictEqual(exBody[1][2].color, '#FFA020', '0.10 >= 0.10 turns amber');
  assert.strictEqual(exBody[1][3].color, '#FF6020', '0.25 >= 0.25 turns orange');
  assert.strictEqual(exBody[2][1].color, '#FF0000', '0.50 >= 0.50 turns red');
  sandbox.sai2_thresholds = { min: 0.20, mid: 0.40, max: 0.70 };
  var docCustom = { content: [] };
  sandbox.convert_dt(cfg, 'spliceai2_full_table', 'SpliceAI2 full predictions', 'table_subtitle', docCustom);
  var cuBody = docCustom.content[3].table.body;
  assert.strictEqual(cuBody[1][2].color, '#00A020', '0.10 < custom min 0.20 turns green');
  assert.strictEqual(cuBody[1][3].color, '#FFA020', '0.25 >= custom min 0.20 turns amber');
  assert.strictEqual(cuBody[2][1].color, '#FF6020', '0.50 >= custom mid 0.40 turns orange');
  delete sandbox.sai2_thresholds;
  tables['#spliceai2_full_table'] = origFull;

  // Unified #splicing_table colors AbSplice, SpliceAI1, and SpliceAI2 (>= boundaries, 0.00 green, noMatch black)
  var doc2 = { content: [] };
  sandbox.convert_dt(cfg, 'splicing_table', 'dbscSNV, SpliceAI, AbSplice and SpliceAI2', 'table_subtitle', doc2);
  assert.strictEqual(capturedExportOpts['#splicing_table'], cfg.exportOptions, 'Other tables keep original exportOptions');
  var splBody = doc2.content[3].table.body;
  assert.strictEqual(splBody[1][1].color, '#FF0000', 'splicing_table AbSplice 0.2500 -> red');
  assert.strictEqual(splBody[2][1].color, '#FF6020', 'splicing_table SpliceAI1 0.54 -> orange');
  assert.strictEqual(splBody[3][0].color, '#000000', 'splicing_table SpliceAI2 feature col 0 stays black');
  assert.strictEqual(splBody[3][1].color, '#FF0000', 'splicing_table SpliceAI2 0.8 (DL, +1) -> red');
  assert.strictEqual(splBody[3][2].color, '#000000', 'splicing_table SpliceAI2 description col 2 stays black');
  assert.strictEqual(splBody[4][1].color, '#FF0000', 'splicing_table SpliceAI2 0.50 >= 0.50 -> red');
  assert.strictEqual(splBody[5][1].color, '#FF6020', 'splicing_table SpliceAI2 0.25 >= 0.25 -> orange');
  assert.strictEqual(splBody[6][1].color, '#FFA020', 'splicing_table SpliceAI2 0.10 >= 0.10 -> amber');
  assert.strictEqual(splBody[7][1].color, '#00A020', 'splicing_table SpliceAI2 0.00 -> green');
  assert.strictEqual(splBody[8][1].color, '#000000', 'splicing_table SpliceAI2 noMatch -> black');

  // Verify deepExtend blocks prototype-pollution keys and does not mutate target arrays
  var maliciousProtoPayload = JSON.parse('{"__proto__":{"pollutedSai2":true},"constructor":{"prototype":{"pollutedSai2":true}},"safe":1}');
  var extendOut = deepExtend({ items: ['keep'] }, maliciousProtoPayload, { items: { nested: 2 } });
  assert.strictEqual(({}).pollutedSai2, undefined, 'deepExtend must block __proto__/constructor prototype pollution');
  assert.strictEqual(extendOut.safe, 1);
  assert.strictEqual(Array.isArray(extendOut.items), false, 'existing array replaced cleanly rather than mutated in place');
  assert.strictEqual(extendOut.items.nested, 2);
});

// 15. annotate_spliceai2_alt_tx: ES5 strictness, valid 1-click navigation, security allowlists, XSS escaping, double-click guard & fallbacks
runTest('annotate_spliceai2_alt_tx handles 1-click navigation, allowlists, XSS escaping, double-click guard, and errors', function() {
  var fnStart = jsSource.indexOf('function annotate_spliceai2_alt_tx(');
  assert.ok(fnStart !== -1, 'Could not locate annotate_spliceai2_alt_tx in md_variant.js');
  var fnSrc = jsSource.slice(fnStart);

  // Strict ES5 + zero em/en dash check on annotate_spliceai2_alt_tx
  assert.strictEqual(/\b(let|const)\s+[A-Za-z_$]/.test(fnSrc), false, 'ES6 let/const forbidden in annotate_spliceai2_alt_tx');
  assert.strictEqual(/=>/.test(fnSrc), false, 'ES6 arrow functions forbidden in annotate_spliceai2_alt_tx');
  assert.strictEqual(/`/.test(fnSrc), false, 'ES6 template literals forbidden in annotate_spliceai2_alt_tx');
  assert.strictEqual(/[\u2013\u2014]/.test(fnSrc), false, 'Em/en dashes forbidden in annotate_spliceai2_alt_tx');
  assert.strictEqual(/\.innerHTML\b/.test(fnSrc), false, 'innerHTML forbidden in annotate_spliceai2_alt_tx');

  function makeNode(tag) {
    var node = {
      tagName: tag,
      nodeType: tag === '#text' ? 3 : 1,
      className: '',
      value: '',
      attrs: {},
      style: {},
      children: [],
      _text: '',
      disabled: false,
      parentNode: null,
      nextSibling: null,
      get textContent() {
        if (this.children.length) {
          return this.children.map(function(c) { return c.textContent; }).join('');
        }
        return this._text;
      },
      set textContent(v) {
        this.children = [];
        this._text = String(v);
      },
      get firstChild() { return this.children.length ? this.children[0] : null; },
      setAttribute: function(k, v) { this.attrs[k] = String(v); },
      getAttribute: function(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
      appendChild: function(child) {
        child.parentNode = this;
        if (this.children.length) {
          this.children[this.children.length - 1].nextSibling = child;
        }
        this.children.push(child);
        return child;
      },
      removeChild: function(child) {
        var idx = this.children.indexOf(child);
        if (idx !== -1) {
          this.children.splice(idx, 1);
          child.parentNode = null;
          child.nextSibling = null;
        }
        return child;
      },
      querySelector: function(sel) {
        if (sel === '.sai2-alt-status') {
          for (var i = 0; i < this.children.length; i++) {
            if (this.children[i].className && this.children[i].className.indexOf('sai2-alt-status') !== -1) {
              return this.children[i];
            }
          }
        }
        return null;
      }
    };
    return node;
  }

  function createAltTxEnv(opts) {
    opts = opts || {};
    var li = makeNode('li');
    var btn = makeNode('button');
    btn.className = 'w3-button sai2-alt-annotate-btn';
    btn.setAttribute('data-refseq', opts.refseq !== undefined ? opts.refseq : 'NM_001127500.3');
    btn.setAttribute('data-url', opts.endpointUrl !== undefined ? opts.endpointUrl : '/spliceai2_create_alt_tx');
    btn.setAttribute('data-csrf', opts.csrf !== undefined ? opts.csrf : 'csrf_tok_123');
    btn.setAttribute('data-gene-url', opts.geneUrl !== undefined ? opts.geneUrl : '/gene/MET');
    var statusSpan = makeNode('span');
    statusSpan.className = 'sai2-alt-status w3-small';
    li.appendChild(btn);
    li.appendChild(statusSpan);

    var domById = {};
    if (opts.variantId !== null) {
      var varIdEl = makeNode('input');
      varIdEl.value = opts.variantId !== undefined ? String(opts.variantId) : '101';
      domById.variant_id = varIdEl;
    }

    var ajaxCalls = [];
    var assignedUrls = [];
    var loaderCalls = 0;
    var pendingHandlers = [];

    function mockJq(sel) {
      return { length: 0, text: function() { return ''; }, val: function() { return ''; } };
    }
    mockJq.ajax = function(reqOpts) {
      ajaxCalls.push(reqOpts);
      var entry = { doneCb: null, failCb: null };
      pendingHandlers.push(entry);
      var deferred = {
        done: function(cb) { entry.doneCb = cb; return deferred; },
        fail: function(cb) { entry.failCb = cb; return deferred; }
      };
      return deferred;
    };

    var sandbox = {
      $: mockJq,
      JSON: JSON,
      String: String,
      document: {
        getElementById: function(id) { return domById[id] || null; },
        createElement: function(tag) { return makeNode(tag); },
        createTextNode: function(txt) {
          var t = makeNode('#text');
          t.textContent = String(txt);
          return t;
        }
      },
      window: {
        location: {
          assign: function(url) { assignedUrls.push(url); }
        }
      },
      show_loader: function() { loaderCalls += 1; }
    };
    vm.runInNewContext(fnSrc, sandbox);
    return {
      btn: btn,
      statusSpan: statusSpan,
      ajaxCalls: ajaxCalls,
      assignedUrls: assignedUrls,
      pendingHandlers: pendingHandlers,
      getLoaderCalls: function() { return loaderCalls; },
      invoke: function() { sandbox.annotate_spliceai2_alt_tx(btn); }
    };
  }

  // Case A: Valid navigation + inline spinner + double-click guard + variant_id whitespace trimming
  var envA = createAltTxEnv({ variantId: '  101 \n ' });
  envA.invoke();
  assert.strictEqual(envA.btn.disabled, true, 'Button disabled immediately on click');
  assert.strictEqual(envA.ajaxCalls.length, 1, 'One AJAX POST fired');
  assert.strictEqual(envA.ajaxCalls[0].type, 'POST');
  assert.strictEqual(envA.ajaxCalls[0].url, '/spliceai2_create_alt_tx');
  assert.strictEqual(envA.ajaxCalls[0].headers['X-CSRFToken'], 'csrf_tok_123');
  assert.deepStrictEqual(JSON.parse(JSON.stringify(envA.ajaxCalls[0].data)), {
    variant_id: '101',
    refseq: 'NM_001127500.3'
  });
  assert.strictEqual(envA.statusSpan.children[0].tagName, 'i', 'Inline spinner icon added');
  assert.ok(envA.statusSpan.children[0].className.indexOf('fa-spinner') !== -1);
  // Double-click while in-flight must be ignored
  envA.invoke();
  assert.strictEqual(envA.ajaxCalls.length, 1, 'Double-click ignored while disabled');
  // Resolve with valid URL
  envA.pendingHandlers[0].doneCb({
    mobidetails_id: 9001,
    url: '/api/variant/9001/browser/',
    label: 'NM_001127500.3(MET):c.2265T>A',
    already_exists: false
  });
  assert.strictEqual(envA.btn.style.display, 'none', 'Button hidden after valid redirect');
  assert.strictEqual(envA.statusSpan.children.length, 1);
  assert.strictEqual(envA.statusSpan.children[0].tagName, 'a');
  assert.strictEqual(envA.statusSpan.children[0].getAttribute('href'), '/api/variant/9001/browser/');
  assert.strictEqual(envA.statusSpan.children[0].textContent, 'NM_001127500.3(MET):c.2265T>A');
  assert.strictEqual(envA.getLoaderCalls(), 1, 'show_loader called once before navigation');
  assert.deepStrictEqual(envA.assignedUrls, ['/api/variant/9001/browser/']);

  // Case B: Open-redirect / javascript: / non-positive variant ID URL rejection
  var badUrls = [
    'javascript:alert(1)',
    '//evil.com/api/variant/9001/browser/',
    'https://evil.com/api/variant/9001/browser/',
    '/api/variant/9001/browser/?next=evil',
    '/api/variant/9001/cli/',
    '/api/variant/0/browser/',
    '/api/variant/00/browser/',
    '/api/variant/-1/browser/'
  ];
  badUrls.forEach(function(badUrl) {
    var envB = createAltTxEnv();
    envB.invoke();
    envB.pendingHandlers[0].doneCb({ mobidetails_id: 9001, url: badUrl, label: 'evil' });
    assert.deepStrictEqual(envB.assignedUrls, [], 'Blocked navigation to unsafe URL: ' + badUrl);
    assert.strictEqual(envB.btn.disabled, false, 'Button re-enabled after unsafe URL rejection');
    var links = envB.statusSpan.children.filter(function(c) { return c.tagName === 'a'; });
    assert.strictEqual(links.length, 1, 'Only safe fallback gene link rendered');
    assert.strictEqual(links[0].getAttribute('href'), '/gene/MET');
  });

  // Case C: XSS payload in mobidetails_error escaped strictly via textContent (.done and .fail)
  var xssPayload = '<img src=x onerror=alert(1)>';
  var envC1 = createAltTxEnv({ geneUrl: 'javascript:alert(2)' });
  envC1.invoke();
  envC1.pendingHandlers[0].doneCb({ mobidetails_error: xssPayload });
  assert.strictEqual(envC1.btn.disabled, false);
  assert.strictEqual(envC1.statusSpan.children.length, 1, 'Unsafe data-gene-url rejected');
  assert.strictEqual(envC1.statusSpan.children[0].tagName, 'span');
  assert.strictEqual(envC1.statusSpan.children[0].textContent, xssPayload);

  var envC2 = createAltTxEnv();
  envC2.invoke();
  envC2.pendingHandlers[0].failCb({ responseJSON: { mobidetails_error: xssPayload } });
  assert.strictEqual(envC2.btn.disabled, false, 'Button re-enabled on .fail responseJSON');
  assert.strictEqual(envC2.statusSpan.children[0].textContent, xssPayload);
  assert.strictEqual(envC2.statusSpan.children[2].getAttribute('href'), '/gene/MET');

  // Case D: .fail with JSON responseText and malformed non-JSON responseText
  var envD1 = createAltTxEnv();
  envD1.invoke();
  envD1.pendingHandlers[0].failCb({ responseText: JSON.stringify({ mobidetails_error: 'VV offline' }) });
  assert.strictEqual(envD1.btn.disabled, false);
  assert.strictEqual(envD1.statusSpan.children[0].textContent, 'VV offline');

  var envD2 = createAltTxEnv();
  envD2.invoke();
  envD2.pendingHandlers[0].failCb({ responseText: '<html>502</html>' });
  assert.strictEqual(envD2.btn.disabled, false);
  assert.ok(envD2.statusSpan.children[0].textContent.indexOf('Annotation failed on NM_001127500.3') !== -1);

  // Case E: Missing or invalid #variant_id fallback & unsafe data-url endpoint rejection
  ['__MISSING__', '0', '101;DROP'].forEach(function(badVid) {
    var envE1 = createAltTxEnv({ variantId: badVid === '__MISSING__' ? null : badVid });
    envE1.invoke();
    assert.strictEqual(envE1.ajaxCalls.length, 0, 'No AJAX sent when #variant_id is ' + badVid);
    assert.strictEqual(envE1.btn.disabled, false);
    assert.ok(envE1.statusSpan.children[0].textContent.indexOf('missing variant parameters') !== -1);
    assert.strictEqual(envE1.statusSpan.children[2].getAttribute('href'), '/gene/MET');
  });

  var envE2 = createAltTxEnv({ endpointUrl: '//evil.com/steal' });
  envE2.invoke();
  assert.strictEqual(envE2.ajaxCalls.length, 0, 'Protocol-relative data-url rejected');
  assert.strictEqual(envE2.btn.disabled, false);
});

// 16. 1D Sites (ALT) hollow abolition-circle rule (Rule A), wt_x alignment, raw tooltip, colocalized gain+loss, and SVG export
runTest('1D Sites (ALT) abolition-circle rule handles strong-site collapse, boundaries, noise, colocalized gain+loss, and SVG export', function() {
  function extractSiteGroups(svgStr) {
    var re = /<g class="sai2-arc-grp sai2-interactive" data-oids="([^"]*)" data-tip="([^"]*)">([\s\S]*?)<\/g>/g;
    var groups = [];
    var m;
    while ((m = re.exec(svgStr)) !== null) {
      if (m[2].indexOf('1D ') === 0) {
        groups.push({ oids: m[1], tip: m[2], body: m[3] });
      }
    }
    return groups;
  }

  function findGroupByPos(groups, pos) {
    var needle = ':' + pos.toLocaleString() + ')';
    return groups.filter(function(g) { return g.tip.indexOf(needle) !== -1; });
  }

  function parseWtLineX(body) {
    var m = body.match(/<line x1="([0-9.-]+)" y1="292" x2="([0-9.-]+)" y2="[0-9.-]+" stroke="[^"]+" stroke-opacity="0\.65" stroke-width="1\.6" stroke-dasharray="2\.5,2"\/>/);
    if (!m) {
      return null;
    }
    assert.strictEqual(m[1], m[2], 'WT dashed line must be vertical');
    return parseFloat(m[1]);
  }

  function parseAltBarX(body) {
    var m = body.match(/<line x1="([0-9.-]+)" y1="292" x2="([0-9.-]+)" y2="[0-9.-]+" stroke="[^"]+" stroke-width="2\.2"\/>/);
    if (!m) {
      return null;
    }
    assert.strictEqual(m[1], m[2], 'ALT solid bar must be vertical');
    return parseFloat(m[1]);
  }

  function parseCircle(body) {
    var m = body.match(/<circle cx="([0-9.-]+)" cy="([0-9.-]+)" r="2\.6" fill="#ffffff" stroke="(#[0-9a-fA-F]+)" stroke-width="1\.6"\/>/);
    if (!m) {
      return null;
    }
    return { cx: parseFloat(m[1]), cy: parseFloat(m[2]), stroke: m[3] };
  }

  var h = createHarness({ scale: 'genomic' });
  var sites = [
    // Group 1: Strong-site abolition (ref >= 0.50 -> alt <= 0.05)
    { pos: 110, type: 'acc', ref: 0.83, alt: 0.03, oids: ['o1'] },   // MET AL
    { pos: 120, type: 'acc', ref: 0.70, alt: 0.04, oids: ['o2'] },   // SMCHD1 AL
    { pos: 130, type: 'don', ref: 0.50, alt: 0.05, oids: ['o3'] },   // exact boundary
    // Group 2: Boundary exclusions (MUST draw solid ALT bar, wt_x = sx - 2.5, NO circle)
    { pos: 140, type: 'don', ref: 0.50, alt: 0.051, oids: ['o4'] },  // alt > 0.05
    { pos: 150, type: 'don', ref: 0.49, alt: 0.05, oids: ['o5'] },   // ref < 0.50
    { pos: 160, type: 'acc', ref: 0.15, alt: 0.04, oids: ['o6'] },   // weak site drop
    { pos: 170, type: 'acc', ref: 0.10, alt: 0.03, oids: ['o7'] },   // exact 0.03, ref < 0.50
    { pos: 180, type: 'don', ref: 0.92, alt: 0.07, oids: ['o8'] },   // strong residual donor
    // Group 3: Legacy < 0.03 abolition boundary
    { pos: 190, type: 'acc', ref: 0.10, alt: 0.029, oids: ['o9'] },  // delta = -0.071 <= -0.05
    { pos: 195, type: 'don', ref: 0.08, alt: 0.00, oids: ['o10'] },  // complete 0.00 loss
    // Group 4: Gains and silent sub-0.03 noise (MUST NEVER draw circle)
    { pos: 210, type: 'acc', ref: 0.00, alt: 0.04, oids: ['o11'] },  // weak gain (delta +0.04 < 0.05)
    { pos: 220, type: 'don', ref: 0.00, alt: 0.05, oids: ['o12'] },  // gain at 0.05 (delta +0.05)
    { pos: 230, type: 'acc', ref: 0.02, alt: 0.02, oids: ['o13'] },  // silent noise delta=0
    { pos: 240, type: 'acc', ref: 0.02, alt: 0.01, oids: ['o14'] },  // silent noise delta=-0.01
    // Group 5: Colocalized gain + abolished loss at identical pos=200
    { pos: 200, type: 'don', ref: 0.00, alt: 0.45, oids: ['o15'] },
    { pos: 200, type: 'don', ref: 0.83, alt: 0.03, oids: ['l1', 'o15'] }
  ];

  var data = {
    chrom: 'chr7', pos: 200, ref: 'G', alt: 'A', strand: '+', cName: 'c.2364G>A',
    autoRegion: [100, 260], fullRegion: [100, 260],
    exons: [
      { num: 10, start: 105, end: 250, cds: true }
    ],
    outcomes: [], altJxns: [], refJxns: [],
    sites1D: sites
  };
  h.ctx.init_spliceai2_visual(data);
  var svgStr = h.elements.sai2_svg.innerHTML;
  var groups = extractSiteGroups(svgStr);
  assert.strictEqual(groups.length, sites.length, 'Expected one SVG <g> per 1D site');

  // Helper to compute exact sx for a genomic position using renderer scale
  var xOf = h.ctx.build_spliceai2_scale(
    h.ctx.sai2_state, h.ctx.sai2_state.view_min, h.ctx.sai2_state.view_max,
    h.ctx.SAI2_X_LEFT, h.ctx.SAI2_X_RIGHT, false
  );
  function expectedSx(pos) {
    return parseFloat(xOf(pos).toFixed(1));
  }

  // Group 1 assertions: hollow circle, zero ALT bar, centered wt_x === sx, raw tooltip untouched
  [
    { pos: 110, col: '#b91c1c', tipFrag: 'from 0.83 to 0.03 (\u0394 -0.80)' },
    { pos: 120, col: '#b91c1c', tipFrag: 'from 0.70 to 0.04 (\u0394 -0.66)' },
    { pos: 130, col: '#15803d', tipFrag: 'from 0.50 to 0.05 (\u0394 -0.45)' }
  ].forEach(function(tc) {
    var gs = findGroupByPos(groups, tc.pos);
    assert.strictEqual(gs.length, 1);
    var g = gs[0];
    var sx = expectedSx(tc.pos);
    var circ = parseCircle(g.body);
    assert.ok(circ !== null, 'Expected hollow circle at pos ' + tc.pos);
    assert.strictEqual(circ.cx, sx, 'Circle cx must align with sx at pos ' + tc.pos);
    assert.strictEqual(circ.cy, 290.0, 'Circle cy must be s_base - 2 = 290.0');
    assert.strictEqual(circ.stroke, tc.col, 'Circle stroke must match site color');
    assert.strictEqual(parseAltBarX(g.body), null, 'Abolished site must NOT draw ALT bar at pos ' + tc.pos);
    assert.strictEqual(parseWtLineX(g.body), sx, 'WT dashed bar must center on hollow circle at pos ' + tc.pos);
    assert.ok(g.tip.indexOf(tc.tipFrag) !== -1, 'Raw tooltip must preserve exact scores: ' + tc.tipFrag);
    assert.strictEqual(g.tip.indexOf('to 0.00'), -1, 'Tooltip must never forge 0.00');
  });

  // Group 2 assertions: boundary exclusions keep solid ALT bar at sx, wt_x = sx - 2.5, NO circle
  [140, 150, 160, 170, 180].forEach(function(pos) {
    var gs = findGroupByPos(groups, pos);
    assert.strictEqual(gs.length, 1);
    var g = gs[0];
    var sx = expectedSx(pos);
    var expWtX = parseFloat((xOf(pos) - 2.5).toFixed(1));
    assert.strictEqual(parseCircle(g.body), null, 'Boundary exclusion must NOT draw circle at pos ' + pos);
    assert.strictEqual(parseAltBarX(g.body), sx, 'Boundary exclusion must draw solid ALT bar at sx for pos ' + pos);
    assert.strictEqual(parseWtLineX(g.body), expWtX, 'WT dashed bar must shift to sx - 2.5 at pos ' + pos);
  });

  // Group 3 assertions: legacy < 0.03 abolition
  [190, 195].forEach(function(pos) {
    var gs = findGroupByPos(groups, pos);
    assert.strictEqual(gs.length, 1);
    var g = gs[0];
    var sx = expectedSx(pos);
    var circ = parseCircle(g.body);
    assert.ok(circ !== null, 'Legacy <0.03 loss must draw hollow circle at pos ' + pos);
    assert.strictEqual(circ.cx, sx);
    assert.strictEqual(parseAltBarX(g.body), null, 'Legacy <0.03 loss must NOT draw ALT bar at pos ' + pos);
    assert.strictEqual(parseWtLineX(g.body), sx, 'Legacy <0.03 loss WT bar must center at sx for pos ' + pos);
  });

  // Group 4 assertions: gains and silent sub-0.03 noise
  // 0.00 -> 0.04: solid ALT bar at sx, NO WT bar, NO circle
  var g210 = findGroupByPos(groups, 210)[0];
  assert.strictEqual(parseCircle(g210.body), null, 'Gain 0.00->0.04 must never draw circle');
  assert.strictEqual(parseAltBarX(g210.body), expectedSx(210));
  assert.strictEqual(parseWtLineX(g210.body), null, 'Gain delta +0.04 < 0.05 must not draw WT bar');

  // 0.00 -> 0.05: solid ALT bar at sx, WT bar at sx - 2.5, NO circle
  var g220 = findGroupByPos(groups, 220)[0];
  assert.strictEqual(parseCircle(g220.body), null, 'Gain 0.00->0.05 must never draw circle');
  assert.strictEqual(parseAltBarX(g220.body), expectedSx(220));
  assert.strictEqual(parseWtLineX(g220.body), parseFloat((xOf(220) - 2.5).toFixed(1)));

  // 0.02 -> 0.02 and 0.02 -> 0.01: silent sub-0.03 noise -> NO bar, NO WT, NO circle
  [230, 240].forEach(function(pos) {
    var gNoise = findGroupByPos(groups, pos)[0];
    assert.strictEqual(parseCircle(gNoise.body), null, 'Silent sub-0.03 noise must NOT draw circle at pos ' + pos);
    assert.strictEqual(parseAltBarX(gNoise.body), null, 'Silent sub-0.03 noise must NOT draw ALT bar at pos ' + pos);
    assert.strictEqual(parseWtLineX(gNoise.body), null, 'Silent sub-0.03 noise must NOT draw WT bar at pos ' + pos);
  });

  // Group 5 assertions: colocalized gain (0.00 -> 0.45) + abolished loss (0.83 -> 0.03) at pos=200
  var g200 = findGroupByPos(groups, 200);
  assert.strictEqual(g200.length, 2, 'Expected two distinct <g> nodes for colocalized gain + loss');
  var sx200 = expectedSx(200);
  var gainGrp = g200[0];
  var lossGrp = g200[1];
  assert.strictEqual(gainGrp.oids, 'o15');
  assert.strictEqual(parseCircle(gainGrp.body), null, 'Colocalized gain must NOT draw circle');
  assert.strictEqual(parseAltBarX(gainGrp.body), sx200, 'Colocalized gain draws solid ALT bar at sx');
  assert.strictEqual(parseWtLineX(gainGrp.body), parseFloat((xOf(200) - 2.5).toFixed(1)));

  assert.strictEqual(lossGrp.oids, 'l1,o15');
  var lossCirc = parseCircle(lossGrp.body);
  assert.ok(lossCirc !== null, 'Colocalized abolished loss draws hollow circle');
  assert.strictEqual(lossCirc.cx, sx200);
  assert.strictEqual(lossCirc.cy, 290.0);
  assert.strictEqual(parseAltBarX(lossGrp.body), null, 'Colocalized abolished loss must NOT draw ALT bar');
  assert.strictEqual(parseWtLineX(lossGrp.body), sx200, 'Colocalized abolished loss centers WT bar on circle');
  assert.ok(lossGrp.tip.indexOf('from 0.83 to 0.03 (\u0394 -0.80)') !== -1);

  // Group 6 assertions: SVG export preserves hollow circle and raw tooltip
  h.ctx.download_spliceai2_svg();
  var exported = h.getLastExportedSvg();
  assert.ok(exported !== null, 'download_spliceai2_svg should serialize cloned SVG');
  var expSx110 = expectedSx(110).toFixed(1);
  assert.ok(
    exported.innerHTML.indexOf('<circle cx="' + expSx110 + '" cy="290.0" r="2.6" fill="#ffffff" stroke="#b91c1c" stroke-width="1.6"/>') !== -1,
    'Exported SVG must retain MET hollow abolition circle'
  );
  assert.ok(
    exported.innerHTML.indexOf('from 0.83 to 0.03 (\u0394 -0.80)') !== -1,
    'Exported SVG must retain exact raw 0.83 -> 0.03 tooltip'
  );

  // Group 7 assertions: exact TSV site.delta (-0.12 for 0.87->0.74, -0.05 for 0.54->0.50) & indel-adjusted PE exon.bp
  var hExact = createHarness({ scale: 'genomic' });
  hExact.ctx.init_spliceai2_visual({
    chrom: 'chr7', pos: 150, ref: 'A', alt: 'ACGTG', strand: '+', cName: 'c.100_101insCGTG',
    autoRegion: [50, 450], fullRegion: [50, 450], minDelta: 0.10,
    exons: [
      { num: 1, start: 80, end: 110, cds: true },
      { num: 'PE', start: 201, end: 296, bp: 100, cds: false, pseudo: true, oid: 'o1', col: '#c53030', wt: 0.05, alt: 0.60 },
      { num: 2, start: 380, end: 420, cds: true }
    ],
    outcomes: [{ id: 'o1', feat: 'Cryptic exon:', optLabel: 'PE', jDelta: '+0.55', sDelta: '-0.12', jSub: '', desc: 'PE' }],
    altJxns: [], refJxns: [],
    sites1D: [
      { pos: 111, type: 'acc', ref: 0.87, alt: 0.74, delta: -0.12, oids: ['o1'] },
      { pos: 130, type: 'don', ref: 0.54, alt: 0.50, delta: -0.05, oids: ['o1'] }
    ]
  });
  var exactSvg = hExact.elements.sai2_svg.innerHTML;
  assert.ok(exactSvg.indexOf('from 0.87 to 0.74 (\u0394 -0.12)') !== -1, '1D tooltip must use exact TSV delta -0.12 rather than 0.74-0.87=-0.13');
  assert.strictEqual(exactSvg.indexOf('\u0394 -0.13'), -1, '1D tooltip must never drift to -0.13');
  var exactGroups = extractSiteGroups(exactSvg);
  var g130 = findGroupByPos(exactGroups, 130)[0];
  assert.ok(g130 && parseWtLineX(g130.body) !== null, 'TSV delta -0.05 draws WT bar even when 0.50-0.54=-0.04');
  assert.ok(exactSvg.indexOf('(+100 bp, from 0.05 to 0.60)') !== -1, 'Pseudo-exon tooltip must use indel-adjusted exon.bp (+100 bp) instead of genomic span (+96 bp)');
});

// 17. Greyed-out lost 2D junctions in Mutant (ALT): complete loss dashed slate, partial dual pill, unscored contrast, 2-pass pills & pan sweep
runTest('Mutant (ALT) renders greyed-out complete losses, dual partial-loss pills, lighter unscored contrast, and bounded pills', function() {
  var h = createHarness({ scale: 'genomic' });
  var data = {
    chrom: 'chr7', pos: 500, ref: 'G', alt: 'A', strand: '+', cName: 'c.100G>A',
    autoRegion: [50, 1250], fullRegion: [50, 1250],
    minDelta: 0.10,
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 400, end: 520, cds: true, skippedBy: ['o1'], altScale: 0.35 },
      { num: 3, start: 700, end: 800, cds: true },
      { num: 4, start: 1000, end: 1100, cds: true }
    ],
    outcomes: [
      { id: 'o1', feat: 'Exon 2 skipping:', optLabel: 'Exon 2 skipping', jDelta: '+0.62', sDelta: '-0.84', jSub: '', desc: 'Exon 2 skipped' },
      { id: 'l1', feat: 'Canonical loss (Exon 1->Exon 2):', optLabel: 'Ex1->Ex2 loss', jDelta: '-0.84', sDelta: '-0.84', jSub: '', desc: 'Complete loss' },
      { id: 'l2', feat: 'Canonical loss (Exon 2->Exon 3):', optLabel: 'Ex2->Ex3 loss', jDelta: '-0.81', sDelta: '-0.81', jSub: '', desc: 'Abolished strong site' },
      { id: 'l3', feat: 'Canonical loss (Exon 3->Exon 4):', optLabel: 'Ex3->Ex4 partial', jDelta: '-0.50', sDelta: '-0.20', jSub: '', desc: 'Partial canonical loss' },
      { id: 'l4', feat: 'Non-canonical loss:', optLabel: 'Non-canonical loss', jDelta: '-0.30', sDelta: '-', jSub: '', desc: 'Partial non-canonical' }
    ],
    altJxns: [
      // 1. Complete loss ghost (alt=0.01 < 0.02)
      { d: 201, a: 399, score: 0.01, ref: 0.85, delta: -0.84, oid: 'l1', col: '#94a3b8', lostGhost: true, tPref: 0.65, desc: 'Canonical Exon 1->Exon 2' },
      // 2. Non-ghost strong-site collapse (alt=0.04 <= 0.05 && ref=0.85 >= 0.50)
      { d: 521, a: 699, score: 0.04, ref: 0.85, delta: -0.81, oid: 'l2', col: '#2b6cb0', tPref: 0.65, desc: 'Canonical Exon 2->Exon 3' },
      // 3. Partial canonical loss (0.85 -> 0.35, delta -0.50)
      { d: 801, a: 999, score: 0.35, ref: 0.85, delta: -0.50, oid: 'l3', col: '#2b6cb0', tPref: 0.65, desc: 'Canonical Exon 3->Exon 4' },
      // 4. Partial non-canonical loss (#64748b, 0.55 -> 0.25, delta -0.30)
      { d: 801, a: 980, score: 0.25, ref: 0.55, delta: -0.30, oid: 'l4', col: '#64748b', tPref: 0.35, desc: 'Non-canonical loss' },
      // 5. Gained exon-skipping arc (Pass 1 priority over loss pills)
      { d: 201, a: 699, score: 0.70, ref: 0.08, delta: 0.62, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Exon 2 skipping' },
      // 6. Unscored RefSeq context arc
      { d: 1101, a: 1220, score: null, oid: '', unmeasured: true, desc: 'Annotated RefSeq junction' }
    ],
    refJxns: [
      { d: 201, a: 399, score: 0.85, oid: 'l1', tPref: 0.65, desc: 'WT Canonical Exon 1->Exon 2' },
      { d: 1101, a: 1220, score: null, oid: '', unmeasured: true, desc: 'Annotated RefSeq junction' }
    ],
    sites1D: []
  };

  h.ctx.init_spliceai2_visual(data);
  var svgStr = h.elements.sai2_svg.innerHTML;

  // Complete losses are always visible in greyed-out slate (#64748b, dashed 5,3), never display:none
  assert.strictEqual(svgStr.indexOf('style="display:none;"'), -1, 'No 2D lost arcs hidden with display:none');
  assert.ok(svgStr.indexOf('stroke="#64748b" stroke-width="1.80" stroke-dasharray="5,3" stroke-opacity="0.82"') !== -1, 'Greyed-out dashed complete-loss stroke emitted');
  assert.ok(svgStr.indexOf('fill="#f8fafc" fill-opacity="0.96" stroke="#64748b" stroke-width="0.7" stroke-opacity="0.7" shape-rendering="crispEdges"') !== -1, 'Slate-tinted pill border on complete loss');
  assert.ok(svgStr.indexOf('fill="#475569">0.01 (-0.84)</text>') !== -1, 'Complete loss pill displays final (delta) 0.01 (-0.84)');
  assert.strictEqual(svgStr.indexOf('>-0.84</text>'), -1, 'Complete loss pill must not omit final score');
  assert.ok(svgStr.indexOf('fill="#475569">0.04 (-0.81)</text>') !== -1, 'Strong-site non-ghost collapse renders 0.04 (-0.81)');
  assert.strictEqual(svgStr.indexOf('>-0.81</text>'), -1, 'Strong-site collapse pill must not omit final score');
  assert.ok(svgStr.indexOf('Lost, \u0394 -0.84, from 0.85 to 0.01') !== -1, 'Tooltip preserves exact 0.85 -> 0.01 score');

  // Gained and partial-loss arcs emit dual-colored final (delta) pills when wide enough
  assert.ok(svgStr.indexOf('<tspan fill="#c53030">0.70</tspan><tspan fill="#475569"> (+0.62)</tspan>') !== -1, 'Gained exon-skipping arc renders dual 0.70 (+0.62) pill');
  assert.ok(svgStr.indexOf('stroke="#2b6cb0"') !== -1);
  assert.ok(svgStr.indexOf('<tspan fill="#2b6cb0">0.35</tspan><tspan fill="#475569"> (-0.50)</tspan>') !== -1, 'Canonical partial loss renders dual pill');
  assert.ok(svgStr.indexOf('<tspan fill="#64748b">0.25</tspan><tspan fill="#475569"> (-0.30)</tspan>') !== -1, 'Non-canonical partial loss preserves #64748b');

  // Unscored RefSeq arcs use distinct lighter #cbd5e1 dashed stroke and zero numeric pill
  assert.ok(svgStr.indexOf('stroke="#cbd5e1" stroke-width="1.15" stroke-dasharray="3,3" stroke-opacity="0.72"') !== -1, 'Unscored RefSeq arcs stay visually lighter (#cbd5e1)');

  // Inline ALT legend uses #64748b for Lost and #cbd5e1 for Unscored
  assert.ok(svgStr.indexOf('>Lost</text>') !== -1, 'Mutant legend renders Lost');
  assert.strictEqual(svgStr.indexOf('>Lost \u0394</text>'), -1, 'Obsolete Lost delta-only legend label removed');
  assert.ok(svgStr.indexOf('>Unscored</text>') !== -1);

  // Wild-Type (REF) track stays untouched with WT 0.85 (#718096) and never emits ALT Lost label
  assert.ok(svgStr.indexOf('WT Canonical Exon 1-&gt;Exon 2') !== -1);
  assert.ok(svgStr.indexOf('(WT 0.85)') !== -1);

  // Pan sweep: verify every emitted pill rect fits cleanly inside [x_left + 3, x_right - 3]
  var pillRe = /<rect x="([0-9.-]+)" y="[0-9.-]+" width="([0-9.-]+)" height="12" rx="0" fill="#(?:ffffff|f8fafc)"/g;
  [50, 120, 260, 420].forEach(function(shift) {
    h.ctx.sai2_state.view_min = 50 + shift;
    h.ctx.sai2_state.view_max = 1250 + shift;
    h.ctx.render_spliceai2_sashimi();
    var pSvg = h.elements.sai2_svg.innerHTML;
    pillRe.lastIndex = 0;
    var pm;
    while ((pm = pillRe.exec(pSvg)) !== null) {
      var rx = parseFloat(pm[1]);
      var rw = parseFloat(pm[2]);
      assert.ok(rx >= 64 + 3 - 0.11, 'Pill left edge >= x_left + 3 during pan (' + rx + ')');
      assert.ok(rx + rw <= 956 - 3 + 0.11, 'Pill right edge <= x_right - 3 during pan (' + (rx + rw) + ')');
    }
  });

  // Narrow span fallback (36 <= vis_w < 84): hides (-0.50) delta suffix AND renders plain >0.35</text>
  h.ctx.sai2_state.view_min = -400;
  h.ctx.sai2_state.view_max = 2600;
  h.ctx.render_spliceai2_sashimi();
  var narrowSvg = h.elements.sai2_svg.innerHTML;
  assert.strictEqual(narrowSvg.indexOf('<tspan fill="#2b6cb0">0.35</tspan>'), -1, 'Narrow partial-loss arc hides wide dual pill');
  assert.ok(narrowSvg.indexOf('>0.35</text>') !== -1, 'Narrow partial-loss arc in 36..83 px range renders plain 0.35 pill');

  // lostGhost without numeric delta uses ref-derived signed pill / (Lost, ...) tooltip (never WT), and 65-char cName truncates cleanly
  var noDeltaData = {
    chrom: 'chr7', pos: 500, ref: 'G', alt: 'A', strand: '+',
    cName: 'c.12345+1234_12345+1299delinsACGTACGTACGTACGTACGTACGTACGTACGTACGTACGT',
    autoRegion: [50, 900], fullRegion: [50, 900], minDelta: 0.10,
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 600, end: 700, cds: true }
    ],
    outcomes: [{ id: 'l1', feat: 'Canonical loss:', optLabel: 'Ex1->Ex2 loss', jDelta: '-0.84', sDelta: '-', jSub: '', desc: 'Loss' }],
    altJxns: [{ d: 201, a: 599, score: 0.01, ref: 0.85, oid: 'l1', col: '#94a3b8', lostGhost: true, tPref: 0.65, desc: 'Canonical Exon 1->Exon 2' }],
    refJxns: [], sites1D: []
  };
  h.ctx.init_spliceai2_visual(noDeltaData);
  var noDeltaSvg = h.elements.sai2_svg.innerHTML;
  assert.strictEqual(noDeltaSvg.indexOf('(WT 0.01)'), -1, 'Mutant track must never show (WT 0.01) on lostGhost without delta');
  assert.ok(noDeltaSvg.indexOf('Lost, from 0.85 to 0.01') !== -1, 'lostGhost tooltip derives from ref->alt cleanly');
  assert.ok(noDeltaSvg.indexOf('>0.01 (-0.84)</text>') !== -1, 'lostGhost pill derives final (signed delta) when ref present');
  var truncMatch = /<text x="([0-9.]+)" y="14" text-anchor="middle"[^>]*><title>([^<]+)<\/title>([^<]+)<\/text>/.exec(noDeltaSvg);
  assert.ok(truncMatch, 'Long 65+ char cName renders <title> + truncated label');
  assert.strictEqual(truncMatch[2].indexOf('c.12345+1234'), 0);
  assert.strictEqual(truncMatch[3], noDeltaData.cName.slice(0, 35) + '...');
  assert.ok(parseFloat(truncMatch[1]) + truncMatch[3].length * 3.0 <= 956 - 165 + 0.11, 'Truncated cName clears right orientation text');
});

// 18. Interactive click-to-filter in #sai2_svg vs >4 px drag-to-pan
runTest('Click-to-filter toggles outcomes from arcs, exons, pseudo-exons, and 1D sites while preserving auto-view and drag-to-pan', function() {
  var h = createHarness({ scale: 'compressed' });
  var data = {
    chrom: 'chr7', pos: 2500, ref: 'G', alt: 'A', strand: '+', cName: 'c.300G>A',
    autoRegion: [950, 5150], fullRegion: [950, 5150],
    exons: [
      { num: 1, start: 1000, end: 1100, cds: true },
      { num: 2, start: 2000, end: 2100, cds: true, skippedBy: ['o1'], altScale: 0.35 },
      { num: 'PE', start: 2450, end: 2550, cds: false, pseudo: true, oid: 'o2', col: '#0f766e', wt: 0.0, alt: 0.40 },
      { num: 3, start: 5000, end: 5100, cds: true, lostBy: ['l1'], altScale: 0.40, exts: [{ start: 4980, end: 4999, oid: 'o1,o2', bp: 20, score: 0.55 }] }
    ],
    outcomes: [
      { id: 'o1', feat: 'Exon 2 skipping:', optLabel: 'Exon 2 skipping', jDelta: '+0.65', sDelta: '-0.80', jSub: '', desc: 'chr7:1101->4999' },
      { id: 'o2', feat: 'Cryptic exon (Exon 2-Exon 3):', optLabel: 'Pseudo-exon', jDelta: '+0.40', sDelta: '+0.40', jSub: '', desc: 'chr7:2450-2550' },
      { id: 'l1', feat: 'Canonical loss (Exon 2->Exon 3):', optLabel: 'Ex2->Ex3 loss', jDelta: '-0.70', sDelta: '-', jSub: '', desc: 'chr7:2101->4999' }
    ],
    altJxns: [
      { d: 1101, a: 4999, score: 0.70, ref: 0.05, delta: 0.65, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Exon 2 skipping' },
      { d: 2101, a: 2449, score: 0.40, ref: 0.00, delta: 0.40, oid: 'o2', col: '#0f766e', tPref: 0.50, desc: 'PE leg' },
      { d: 1101, a: 1999, score: null, oid: '', unmeasured: true, desc: 'Unscored RefSeq' }
    ],
    refJxns: [],
    sites1D: [
      { pos: 2101, type: 'don', ref: 0.90, alt: 0.10, oids: ['o1'] }
    ]
  };

  h.ctx.init_spliceai2_visual(data);
  var interactiveEls = h.ctx.document.querySelectorAll('#sai2_svg .sai2-interactive');
  assert.ok(interactiveEls.length > 0);

  function simClick(target) {
    h.elements.sai2_svg.dispatchEvent({ type: 'mousedown', button: 0, clientX: 200, clientY: 120, target: target, preventDefault: function() {} });
    h.ctx.window.dispatchEvent({ type: 'mouseup', target: target });
  }

  function findEl(pred) {
    for (var i = 0; i < interactiveEls.length; i++) {
      if (pred(interactiveEls[i])) { return interactiveEls[i]; }
    }
    return null;
  }

  var arcO1 = findEl(function(n) { return n.tagName === 'g' && n.classes.indexOf('sai2-arc-grp') !== -1 && n.dataset.oids === 'o1' && n.dataset.tip.indexOf('Exon 2 skipping:') === 0; });
  var skippedCanonEx2 = findEl(function(n) { return n.tagName === 'rect' && n.classes.indexOf('sai2-canon-exon') !== -1 && n.dataset.oids === 'o1'; });
  var lostByCanonEx3 = findEl(function(n) { return n.tagName === 'rect' && n.classes.indexOf('sai2-canon-exon') !== -1 && n.dataset.oids && n.dataset.oids.indexOf('l1') !== -1; });
  var neutralCanonEx1 = findEl(function(n) { return n.tagName === 'rect' && n.classes.indexOf('sai2-canon-exon') !== -1 && !n.dataset.oids; });
  var pseudoBottom = findEl(function(n) { return n.tagName === 'g' && n.dataset.oids === 'o2' && n.dataset.tip.indexOf('Cryptic exon:') === 0; });
  var extMulti = findEl(function(n) { return n.tagName === 'g' && n.dataset.oids === 'o1,o2'; });
  var site1D = findEl(function(n) { return n.tagName === 'g' && n.dataset.tip && n.dataset.tip.indexOf('1D ') === 0; });
  var unscoredArc = findEl(function(n) { return n.tagName === 'g' && n.classes.indexOf('sai2-arc-grp') !== -1 && n.dataset.oids === ''; });

  assert.ok(arcO1 && skippedCanonEx2 && lostByCanonEx3 && neutralCanonEx1 && pseudoBottom && extMulti && site1D && unscoredArc);
  assert.strictEqual(neutralCanonEx1.classes.indexOf('sai2-arc-grp'), -1, 'Canonical exons must never use sai2-arc-grp dimming');

  // 1. Click a nested child whose closest('.sai2-interactive') resolves to arcO1 -> filters o1 & preserves is_auto_view
  var nestedArcChild = { closest: function(sel) { return arcO1.closest(sel); } };
  simClick(nestedArcChild);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o1');
  assert.strictEqual(h.elements.sai2_outcome_select.value, 'o1');
  assert.strictEqual(h.elements.sai2_outcome_select.classList.contains('sai2-select-active'), true);
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, true, 'Click-to-filter preserves is_auto_view');
  var arcGrps = h.ctx.document.querySelectorAll('#sai2_svg .sai2-arc-grp');
  var o2Arc = arcGrps.filter(function(n) { return n.dataset.oids === 'o2'; })[0];
  assert.strictEqual(o2Arc.style.opacity, '0.15', 'Unselected outcome dims to 0.15');

  // 2. Click background resets back to 'all'
  simClick(h.elements.sai2_svg);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');
  assert.strictEqual(h.elements.sai2_outcome_select.value, 'all');
  assert.strictEqual(h.elements.sai2_outcome_select.classList.contains('sai2-select-active'), false);
  assert.strictEqual(o2Arc.style.opacity, '1');

  // 3. Click affected canonical exon Exon 2 -> selects o1; click neutral Exon 1 -> resets to 'all'; click lostBy exon -> selects l1
  simClick(skippedCanonEx2);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o1');
  simClick(neutralCanonEx1);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');
  simClick(lostByCanonEx3);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'l1');
  simClick(neutralCanonEx1);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');

  // 4. Click bottom pseudo-exon -> selects o2; click unscored arc -> resets to 'all'
  simClick(pseudoBottom);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o2');
  simClick(unscoredArc);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');

  // 5. Click 1D site -> selects o1; click distinct outcome o2 switches directly to 'o2' (consistent with hover affordance)
  simClick(site1D);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o1');
  simClick(pseudoBottom);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o2');
  simClick(pseudoBottom);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');

  // 6. Multi-oid element cycles o1 -> o2 -> o1; clicking matching single-oid element toggles off to 'all'
  simClick(extMulti);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o1');
  simClick(extMulti);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o2');
  simClick(extMulti);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'o1');
  simClick(arcO1);
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all');

  // 7. Drag > 4 px pans viewport, clears is_auto_view, and does NOT trigger click-to-filter
  var initViewMin = h.ctx.sai2_state.view_min;
  h.elements.sai2_svg.dispatchEvent({ type: 'mousedown', button: 0, clientX: 200, clientY: 120, target: arcO1, preventDefault: function() {} });
  h.ctx.window.dispatchEvent({ type: 'mousemove', clientX: 230, clientY: 120, buttons: 1 });
  h.ctx.window.dispatchEvent({ type: 'mouseup', target: arcO1 });
  assert.strictEqual(h.ctx.sai2_state.filter_oid, 'all', 'Drag > 4 px must NOT trigger click-to-filter');
  assert.strictEqual(h.ctx.sai2_state.is_auto_view, false, 'Drag > 4 px clears is_auto_view');
  assert.ok(h.ctx.sai2_state.view_min < initViewMin, 'Drag > 4 px pans view');
});

// 19. Consolidation of SpliceAI2 back inside #splicing & #splicing_table across templates, CSS, and JS
runTest('SpliceAI2 consolidates inside #splicing & #splicing_table with indel guards, &#39; onclicks, and cache-busters', function() {
  var baseHtmlPath = path.resolve(__dirname, '..', 'MobiDetailsApp', 'templates', 'base.html');
  var variantHtmlPath = path.resolve(__dirname, '..', 'MobiDetailsApp', 'templates', 'md', 'variant.html');
  var mdCssPath = path.resolve(__dirname, '..', 'MobiDetailsApp', 'static', 'styles', 'md.css');
  var baseHtml = fs.readFileSync(baseHtmlPath, 'utf8');
  var variantHtml = fs.readFileSync(variantHtmlPath, 'utf8');
  var mdCss = fs.readFileSync(mdCssPath, 'utf8');

  // Cache-busters ?20261220
  assert.ok(baseHtml.indexOf("filename='styles/md.css') }}?20261220\"") !== -1, 'base.html must load md.css?20261220');
  assert.ok(variantHtml.indexOf("filename='javascript/md_variant.js') }}?20261220\"") !== -1, 'variant.html must load md_variant.js?20261220');

  // Zero standalone #spliceai2 section, has_spliceai2, or removed summary table selectors/IDs
  var forbiddenTokens = [
    "section_title('spliceai2'",
    'href="#spliceai2"',
    'has_spliceai2',
    'spliceai2_summary_table',
    'spliceai2_summary_val',
    'spliceai2_top1d_val',
    'spliceai2_nomatch'
  ];
  for (var f = 0; f < forbiddenTokens.length; f++) {
    var tok = forbiddenTokens[f];
    assert.strictEqual(variantHtml.indexOf(tok), -1, 'variant.html must not contain ' + tok);
    assert.strictEqual(mdCss.indexOf(tok), -1, 'md.css must not contain ' + tok);
    assert.strictEqual(jsSource.indexOf(tok), -1, 'md_variant.js must not contain ' + tok);
  }

  // Updated #splicing_table subtitle & multi-bp indel outer guard
  assert.ok(
    variantHtml.indexOf("section_subtitle('spliceai_subtitle', 'SpliceAI / AbSplice / SpliceAI2 Max Scores')") !== -1,
    'variant.html must render SpliceAI / AbSplice / SpliceAI2 Max Scores subtitle'
  );
  var guardRe = /\{%\s*if\s+external_data\.positions\.DNAType\s*!=\s*'indel'\s+or\s+\(internal_data\.positions\.insSize\s+is\s+not\s+none\s+and\s+internal_data\.positions\.insSize\s*<\s*2\)\s+or\s+external_data\.splicingPredictions\.spliceai2Summary\s+is\s+not\s+none\s+or\s+internal_data\.noMatch\.spliceai2\s+is\s+not\s+none\s*%\}/;
  assert.ok(guardRe.test(variantHtml), 'variant.html must include spliceai2Summary/noMatch.spliceai2 in #splicing_table multi-bp indel guard');

  // Verify #spliceai2_summary_tr and #no_spliceai2_tr sit inside #splicing_table and academic gate with defensive thresholds.get
  var tblStart = variantHtml.indexOf('id="splicing_table"');
  var tblEnd = variantHtml.indexOf('</table>', tblStart);
  assert.ok(tblStart !== -1 && tblEnd > tblStart, 'Expected #splicing_table in variant.html');
  var tblHtml = variantHtml.slice(tblStart, tblEnd);
  assert.ok(tblHtml.indexOf('id="spliceai2_summary_tr"') !== -1, '#spliceai2_summary_tr must sit inside #splicing_table');
  assert.ok(tblHtml.indexOf('id="no_spliceai2_tr"') !== -1, '#no_spliceai2_tr must sit inside #splicing_table');
  assert.ok(tblHtml.indexOf("thresholds.get('spliceai2_min', 0.1)") !== -1, 'SpliceAI2 row must use defensive thresholds.get');
  var sai2TrPos = tblHtml.indexOf('id="spliceai2_summary_tr"');
  var acadBeforeSai2 = tblHtml.lastIndexOf("{% if g.user['academic'] or not g.user %}", sai2TrPos);
  var endIfBetween = tblHtml.slice(acadBeforeSai2, sai2TrPos).split('{% endif %}').length - 1;
  var ifBetween = tblHtml.slice(acadBeforeSai2, sai2TrPos).split('{% if ').length - 1;
  assert.ok(acadBeforeSai2 !== -1 && ifBetween > endIfBetween, '#spliceai2_summary_tr must be gated by academic user check');

  // Verify SpliceAI2 blocks sit inside #splicing after #absplice_detailed and before #igv_div / #dbmts
  var idxSplicing = variantHtml.indexOf("section_title('splicing'");
  var idxAbspliceDet = variantHtml.indexOf('id="absplice_detailed"');
  var idxAntiAlert = variantHtml.indexOf('id="spliceai2_antisense_alert"');
  var idxAltAlert = variantHtml.indexOf('id="spliceai2_alt_tx_alert"');
  var idxOutcomesTbl = variantHtml.indexOf('id="spliceai2_outcomes_table"');
  var idxSai2Svg = variantHtml.indexOf('id="sai2_svg"');
  var idxFullTbl = variantHtml.indexOf('id="spliceai2_full_table"');
  var idxThresholdsJs = variantHtml.indexOf('var sai2_thresholds =');
  var idxIgvDiv = variantHtml.indexOf('id="igv_div"');
  var idxDbmts = variantHtml.indexOf("section_title('dbmts'");
  assert.ok(idxSplicing !== -1 && idxAbspliceDet > idxSplicing, 'Expected #splicing and #absplice_detailed');
  assert.ok(idxAntiAlert > idxAbspliceDet, '#spliceai2_antisense_alert must follow #absplice_detailed');
  assert.ok(idxAltAlert > idxAntiAlert, '#spliceai2_alt_tx_alert must follow #spliceai2_antisense_alert');
  assert.ok(idxOutcomesTbl > idxAltAlert, '#spliceai2_outcomes_table must follow alerts');
  assert.ok(idxSai2Svg > idxOutcomesTbl, '#sai2_svg must follow #spliceai2_outcomes_table');
  assert.ok(idxFullTbl > idxSai2Svg, '#spliceai2_full_table must follow #sai2_svg');
  assert.ok(idxThresholdsJs > idxFullTbl, 'sai2_thresholds script must follow #spliceai2_full_table');
  assert.ok(idxIgvDiv > idxThresholdsJs, '#igv_div must follow SpliceAI2 blocks inside #splicing');
  assert.ok(idxDbmts > idxIgvDiv, '#dbmts section must follow #splicing');

  // Verify CodeQL &#39; escaping (zero \' in spliceai_show and sai2_visual_show onclicks) and updated Show More prose
  var spliceaiShowLine = variantHtml.match(/id="spliceai_show"[^>]*>/);
  var sai2ShowLine = variantHtml.match(/id="sai2_visual_show"[^>]*>/);
  assert.ok(spliceaiShowLine && spliceaiShowLine[0].indexOf("\\'") === -1 && spliceaiShowLine[0].indexOf('&#39;') !== -1);
  assert.ok(sai2ShowLine && sai2ShowLine[0].indexOf("\\'") === -1 && sai2ShowLine[0].indexOf('&#39;') !== -1);
  assert.ok(
    variantHtml.indexOf('<li><strong>Wild-Type (REF)</strong> and <strong>Mutant (ALT)</strong>') !== -1,
    'Show More prose must reflect Wild-Type (REF) then Mutant (ALT) track order'
  );
  assert.ok(
    variantHtml.indexOf('0.00 (-&Delta;)') !== -1,
    'Show More prose must document 0.00 (-Delta) on dashed lost junctions'
  );

  // Verify md_variant.js #splicing_table empty-destroy guard includes #spliceai2_summary_tr and #no_spliceai2_tr
  var guardStart = jsSource.indexOf('// deal with dbscSNV/spliceai table which can be empty');
  var guardEnd = jsSource.indexOf('}\n', guardStart);
  assert.ok(guardStart !== -1 && guardEnd > guardStart, 'Could not locate #splicing_table empty-destroy guard');
  var guardCode = jsSource.slice(guardStart, guardEnd + 2);
  assert.ok(guardCode.indexOf("!$('#spliceai2_summary_tr').length") !== -1, 'Guard must check #spliceai2_summary_tr');
  assert.ok(guardCode.indexOf("!$('#no_spliceai2_tr').length") !== -1, 'Guard must check #no_spliceai2_tr');

  function runEmptyGuard(presentIds) {
    var hidden = false;
    var destroyed = false;
    var jqGuard = function(sel) {
      if (sel === '#splicing_table') {
        return {
          hide: function() { hidden = true; },
          DataTable: function() { return { destroy: function() { destroyed = true; } }; }
        };
      }
      return { length: presentIds.indexOf(sel) !== -1 ? 1 : 0 };
    };
    vm.runInNewContext(guardCode, { $: jqGuard });
    return { hidden: hidden, destroyed: destroyed };
  }
  assert.deepStrictEqual(runEmptyGuard([]), { hidden: true, destroyed: true }, 'Truly empty #splicing_table is destroyed');
  assert.deepStrictEqual(runEmptyGuard(['#spliceai2_summary_tr']), { hidden: false, destroyed: false }, 'Large indel with only #spliceai2_summary_tr keeps #splicing_table');
  assert.deepStrictEqual(runEmptyGuard(['#no_spliceai2_tr']), { hidden: false, destroyed: false }, 'Large indel with only #no_spliceai2_tr keeps #splicing_table');
});

// 20. Track Ordering WT -> MUT -> 1D Sites (ALT) & Derived SAI2_* Named Layout Constants
runTest('Sashimi orders Wild-Type (REF) -> Mutant (ALT) -> 1D Sites (ALT) using derived monotonic SAI2_* constants', function() {
  var h = createHarness({ scale: 'genomic' });
  var c = h.ctx;

  // Derived numeric constant invariants
  assert.strictEqual(c.SAI2_VB_W, 980);
  assert.strictEqual(c.SAI2_X_LEFT, 64);
  assert.strictEqual(c.SAI2_X_RIGHT, 956);
  assert.strictEqual(c.SAI2_PLOT_W, 892);
  assert.strictEqual(c.SAI2_HEADER_Y, 14);
  assert.strictEqual(c.SAI2_CLIP_Y, 18);
  assert.strictEqual(c.SAI2_VAR_LINE_Y1, 20);
  assert.strictEqual(c.SAI2_WT_Y_TOP, 34);
  assert.strictEqual(c.SAI2_WT_LANE_H, 84);
  assert.strictEqual(c.SAI2_WT_Y_BASE, 118);
  assert.strictEqual(c.SAI2_TRACK_GAP, 21);
  assert.strictEqual(c.SAI2_MUT_Y_TOP, 139);
  assert.strictEqual(c.SAI2_MUT_LANE_H, 88);
  assert.strictEqual(c.SAI2_MUT_Y_BASE, 227);
  assert.strictEqual(c.SAI2_EXON_H, 30);
  assert.strictEqual(c.SAI2_1D_GAP, 23);
  assert.strictEqual(c.SAI2_1D_HDR_Y, 244);
  assert.strictEqual(c.SAI2_1D_Y_TOP, 250);
  assert.strictEqual(c.SAI2_1D_H, 42);
  assert.strictEqual(c.SAI2_1D_Y_BASE, 292);
  assert.strictEqual(c.SAI2_VAR_LINE_Y2, 320);
  assert.strictEqual(c.SAI2_GENE_Y, 322);
  assert.strictEqual(c.SAI2_GENE_LBL_Y, 343);
  assert.strictEqual(c.SAI2_SEQ_Y_TOP, 354);
  assert.strictEqual(c.SAI2_SEQ_MID_Y, 363);
  assert.strictEqual(c.SAI2_SEQ_TEXT_Y, 366.5);
  assert.strictEqual(c.SAI2_SEQ_Y_BOT, 372);
  assert.strictEqual(c.SAI2_SEQ_ALT_Y, 383);
  assert.strictEqual(c.SAI2_VB_H, 386);
  assert.strictEqual(c.SAI2_CLIP_H, 368);
  assert.strictEqual(c.SAI2_EXPORT_WM_Y, 393);
  assert.strictEqual(c.SAI2_EXPORT_H, 400);

  var orderedConsts = [
    ['SAI2_HEADER_Y', c.SAI2_HEADER_Y],
    ['SAI2_CLIP_Y', c.SAI2_CLIP_Y],
    ['SAI2_VAR_LINE_Y1', c.SAI2_VAR_LINE_Y1],
    ['SAI2_WT_Y_TOP', c.SAI2_WT_Y_TOP],
    ['SAI2_WT_Y_BASE', c.SAI2_WT_Y_BASE],
    ['SAI2_MUT_Y_TOP', c.SAI2_MUT_Y_TOP],
    ['SAI2_MUT_Y_BASE', c.SAI2_MUT_Y_BASE],
    ['SAI2_1D_HDR_Y', c.SAI2_1D_HDR_Y],
    ['SAI2_1D_Y_TOP', c.SAI2_1D_Y_TOP],
    ['SAI2_1D_Y_BASE', c.SAI2_1D_Y_BASE],
    ['SAI2_VAR_LINE_Y2', c.SAI2_VAR_LINE_Y2],
    ['SAI2_GENE_Y', c.SAI2_GENE_Y],
    ['SAI2_GENE_LBL_Y', c.SAI2_GENE_LBL_Y],
    ['SAI2_SEQ_Y_TOP', c.SAI2_SEQ_Y_TOP],
    ['SAI2_SEQ_MID_Y', c.SAI2_SEQ_MID_Y],
    ['SAI2_SEQ_TEXT_Y', c.SAI2_SEQ_TEXT_Y],
    ['SAI2_SEQ_Y_BOT', c.SAI2_SEQ_Y_BOT],
    ['SAI2_SEQ_ALT_Y', c.SAI2_SEQ_ALT_Y],
    ['SAI2_VB_H', c.SAI2_VB_H],
    ['SAI2_EXPORT_WM_Y', c.SAI2_EXPORT_WM_Y],
    ['SAI2_EXPORT_H', c.SAI2_EXPORT_H]
  ];
  for (var i = 0; i < orderedConsts.length - 1; i++) {
    assert.ok(
      typeof orderedConsts[i][1] === 'number' && orderedConsts[i][1] < orderedConsts[i + 1][1],
      'Expected monotonic hierarchy: ' + orderedConsts[i][0] + ' (' + orderedConsts[i][1] + ') < ' + orderedConsts[i + 1][0] + ' (' + orderedConsts[i + 1][1] + ')'
    );
  }

  var data = {
    chrom: 'chr7', pos: 450, ref: 'G', alt: 'A', strand: '+', cName: 'c.1527+1G>A',
    autoRegion: [50, 950], fullRegion: [50, 950],
    exons: [
      { num: 1, start: 100, end: 200, cds: true },
      { num: 2, start: 400, end: 500, cds: true, skippedBy: ['o1'], altScale: 0.40 },
      { num: 3, start: 750, end: 850, cds: true }
    ],
    outcomes: [{ id: 'o1', feat: 'Exon 2 skipping:', optLabel: 'Exon 2 skipping', jDelta: '+0.76', sDelta: '-0.85', jSub: '', desc: 'skip' }],
    altJxns: [{ d: 201, a: 749, score: 0.76, ref: 0.00, delta: 0.76, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Skip' }],
    refJxns: [{ d: 201, a: 399, score: 0.82, oid: '', tPref: 0.50, desc: 'WT Ex1->Ex2' }],
    sites1D: [{ pos: 501, type: 'don', ref: 0.85, alt: 0.00, delta: -0.85, oids: ['o1'] }]
  };
  c.init_spliceai2_visual(data);
  assert.strictEqual(h.elements.sai2_svg.getAttribute('viewBox'), '0 0 980 386');
  var svg = h.elements.sai2_svg.innerHTML;

  // Verify DOM order AND exact Y coordinates of track headers
  var wtHdr = '<text x="64" y="29" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#718096">Wild-Type (REF)</text>';
  var scaleHdr = '<text x="956" y="29" text-anchor="end" font-family="Arial,sans-serif" font-size="9" fill="#64748b">Predicted junction usage (0-1)</text>';
  var mutHdr = '<text x="64" y="134" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#2b6cb0">Mutant (ALT)</text>';
  var s1dHdr = '<text x="64" y="244" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#333333">1D Sites (ALT)</text>';

  var iWt = svg.indexOf(wtHdr);
  var iScale = svg.indexOf(scaleHdr);
  var iMut = svg.indexOf(mutHdr);
  var i1d = svg.indexOf(s1dHdr);
  assert.ok(iWt !== -1, 'Wild-Type (REF) header rendered at y=29');
  assert.ok(iScale > iWt, 'Top-right Predicted junction usage (0-1) rendered on Row 1 at y=29');
  assert.ok(iMut > iScale, 'Mutant (ALT) header rendered second at y=134');
  assert.ok(i1d > iMut, '1D Sites (ALT) header rendered third at y=244');
  assert.strictEqual(svg.split('Predicted junction usage (0-1)').length - 1, 1, 'Scale cue emitted exactly once on Row 1');

  // Verify horizontal track baselines at 118 (WT), 227 (MUT), and 292 (1D)
  assert.ok(svg.indexOf('<line x1="64" y1="118" x2="956" y2="118"') !== -1, 'WT baseline at y=118');
  assert.ok(svg.indexOf('<line x1="64" y1="227" x2="956" y2="227"') !== -1, 'MUT baseline at y=227');
  assert.ok(svg.indexOf('<line x1="64" y1="292" x2="956" y2="292"') !== -1, '1D baseline at y=292');

  // Verify canonical exon top Ys: WT full height -> 118 - 30 = 88.00; MUT unskipped -> 227 - 30 = 197.00; MUT skipped (altScale=0.40) -> 227 - 12 = 215.00
  assert.ok(svg.indexOf('class="sai2-canon-exon sai2-interactive" x="') !== -1);
  assert.ok(/<rect class="sai2-canon-exon sai2-interactive" x="[^"]+" y="88\.00" width="[^"]+" height="30\.00" fill="#718096"/.test(svg), 'WT canonical exons sit at y=88.00 (118 - 30)');
  assert.ok(/<rect class="sai2-canon-exon sai2-interactive" x="[^"]+" y="197\.00" width="[^"]+" height="30\.00" fill="#2b6cb0"/.test(svg), 'MUT full canonical exons sit at y=197.00 (227 - 30)');
  assert.ok(/<rect class="sai2-canon-exon sai2-interactive" x="[^"]+" y="215\.00" width="[^"]+" height="12\.00" fill="#2b6cb0"/.test(svg), 'MUT skipped Exon 2 (altScale=0.40) sits at y=215.00 (227 - 12)');
});

// 21. Unified Mutant final (delta) Arc Pills (build_sai2_arc_pill) & Full 6-Arc c.1527+1G>A Non-Overlap Regression
runTest('build_sai2_arc_pill formats unified final (delta) Mutant pills and places all 6 c.1527+1G>A pills without overlap', function() {
  var h = createHarness({ scale: 'compressed' });
  var c = h.ctx;
  assert.strictEqual(typeof c.build_sai2_arc_pill, 'function', 'Expected build_sai2_arc_pill helper');
  assert.strictEqual(typeof c.sai2_pill_metrics, 'function', 'Expected sai2_pill_metrics helper');
  assert.strictEqual(typeof c.sai2_format_signed_delta, 'function', 'Expected sai2_format_signed_delta helper');

  // 1. Complete-loss dashed arc: 0.00 (-0.85)
  var pLost = c.build_sai2_arc_pill(0.00, -0.85, true, true, '#64748b', 150);
  assert.ok(pLost);
  assert.strictEqual(pLost.rectW, 70);
  assert.strictEqual(pLost.halfW, 36);
  assert.strictEqual(pLost.pillBg, '#f8fafc');
  assert.strictEqual(pLost.col, '#475569');
  assert.ok(pLost.borderAttr.indexOf('stroke="#64748b"') !== -1);
  assert.strictEqual(pLost.pillHtml, '0.00 (-0.85)');

  // 2. Gained zero-WT 0.76 (+0.76) & basal-WT 0.44 (+0.38)
  var pGain0 = c.build_sai2_arc_pill(0.76, 0.76, true, false, '#c53030', 150);
  assert.strictEqual(pGain0.rectW, 70);
  assert.strictEqual(pGain0.pillBg, '#ffffff');
  assert.strictEqual(pGain0.borderAttr, '');
  assert.strictEqual(pGain0.pillHtml, '<tspan fill="#c53030">0.76</tspan><tspan fill="#475569"> (+0.76)</tspan>');

  var pGainBasal = c.build_sai2_arc_pill(0.44, 0.38, true, false, '#0f766e', 150);
  assert.strictEqual(pGainBasal.rectW, 70);
  assert.strictEqual(pGainBasal.pillHtml, '<tspan fill="#0f766e">0.44</tspan><tspan fill="#475569"> (+0.38)</tspan>');

  // 3. Partial-loss 0.07 (-0.75) & sub-threshold canonical drop 0.78 (-0.07)
  var pPartial = c.build_sai2_arc_pill(0.07, -0.75, true, false, '#2b6cb0', 150);
  assert.strictEqual(pPartial.rectW, 70);
  assert.strictEqual(pPartial.pillHtml, '<tspan fill="#2b6cb0">0.07</tspan><tspan fill="#475569"> (-0.75)</tspan>');

  var pSubDrop = c.build_sai2_arc_pill(0.78, -0.07, true, false, '#2b6cb0', 150);
  assert.strictEqual(pSubDrop.rectW, 70);
  assert.strictEqual(pSubDrop.pillHtml, '<tspan fill="#2b6cb0">0.78</tspan><tspan fill="#475569"> (-0.07)</tspan>');

  // 4. Narrow-span < 84 px fallback to final (rectW === 24), exact 84 px dual boundary, and ultra-narrow < 36 px -> null
  var pNarrowLost = c.build_sai2_arc_pill(0.00, -0.85, true, true, '#64748b', 60);
  assert.strictEqual(pNarrowLost.pillHtml, '0.00');
  assert.strictEqual(pNarrowLost.rectW, 24);
  assert.strictEqual(pNarrowLost.pillBg, '#f8fafc');
  assert.ok(pNarrowLost.borderAttr.indexOf('stroke="#64748b"') !== -1);

  var pNarrowPartial = c.build_sai2_arc_pill(0.07, -0.75, true, false, '#2b6cb0', 83);
  assert.strictEqual(pNarrowPartial.pillHtml, '0.07');
  assert.strictEqual(pNarrowPartial.rectW, 24);

  var pExact84 = c.build_sai2_arc_pill(0.76, 0.76, true, false, '#c53030', 84);
  assert.strictEqual(pExact84.rectW, 70);
  assert.ok(pExact84.pillHtml.indexOf('(+0.76)') !== -1);

  assert.strictEqual(c.build_sai2_arc_pill(0.76, 0.76, true, false, '#c53030', 35), null);
  assert.strictEqual(c.build_sai2_arc_pill(0.00, -0.85, true, true, '#64748b', 20), null);

  // 5. Missing-delta + missing-ref fallback & rounded-zero guard (never -0.00)
  var pNoDeltaNoRef = c.build_sai2_arc_pill(0.00, null, true, true, '#64748b', 150);
  assert.strictEqual(pNoDeltaNoRef.pillHtml, '0.00');
  assert.strictEqual(pNoDeltaNoRef.rectW, 24);
  assert.strictEqual(pNoDeltaNoRef.pillBg, '#f8fafc');

  assert.strictEqual(c.sai2_format_signed_delta(-0.001), '0.00', 'Must never format -0.00');
  assert.strictEqual(c.sai2_format_signed_delta(-0.004), '0.00', 'Must never format -0.00');
  assert.strictEqual(c.sai2_format_signed_delta(0.004), '0.00');
  var pTinyNegSolid = c.build_sai2_arc_pill(0.50, -0.001, true, false, '#2b6cb0', 150);
  assert.strictEqual(pTinyNegSolid.pillHtml, '0.50');
  var pTinyNegLost = c.build_sai2_arc_pill(0.00, -0.001, true, true, '#64748b', 150);
  assert.strictEqual(pTinyNegLost.pillHtml, '0.00 (0.00)');

  // 6. Wild-Type (is_alt = false) always renders plain final score and enforces 44 px minimum chord
  var pWt = c.build_sai2_arc_pill(0.85, -0.85, false, false, '#718096', 150);
  assert.strictEqual(pWt.pillHtml, '0.85');
  assert.strictEqual(pWt.rectW, 24);
  assert.strictEqual(c.build_sai2_arc_pill(0.85, null, false, false, '#718096', 40), null);

  // 7. Full 6-arc MET c.1527+1G>A render check (minus-strand test variant to verify strand toggle + click-to-filter + export too)
  var met1527 = {
    chrom: 'chr7', pos: 116739949, ref: 'G', alt: 'A', strand: '-', cName: 'c.1527+1G>A',
    coreRegion: [116735000, 116750000],
    autoRegion: [116734000, 116751000],
    fullRegion: [116734000, 116751000],
    minDelta: 0.10,
    exons: [
      { num: 6, start: 116735000, end: 116735180, cds: true },
      { num: 5, start: 116739790, end: 116739948, cds: true, skippedBy: ['o1', 'o2'], altScale: 0.01 },
      { num: 4, start: 116744800, end: 116744960, cds: true, skippedBy: ['o2'], altScale: 0.55 },
      { num: 3, start: 116749800, end: 116749980, cds: true }
    ],
    outcomes: [
      { id: 'o1', feat: 'Exon 5 skipping:', optLabel: 'Exon 5 skipping', jDelta: '+0.76', sDelta: '-0.85', jSub: '', desc: 'skip5' },
      { id: 'o2', feat: 'Exons 4-5 skipping:', optLabel: 'Exons 4-5 skipping', jDelta: '+0.38', sDelta: '-0.85', jSub: '', desc: 'skip45' },
      { id: 'o3', feat: 'Alt cryptic junction:', optLabel: 'Alt junction', jDelta: '+0.14', sDelta: '-', jSub: '', desc: 'alt' },
      { id: 'l1', feat: 'Canonical loss (Exon 5->Exon 6):', optLabel: 'Ex5->Ex6 loss', jDelta: '-0.85', sDelta: '-0.85', jSub: '', desc: 'lost' },
      { id: 'l2', feat: 'Canonical loss (Exon 4->Exon 5):', optLabel: 'Ex4->Ex5 partial', jDelta: '-0.75', sDelta: '-', jSub: '', desc: 'part1' },
      { id: 'l3', feat: 'Canonical loss (Exon 3->Exon 4):', optLabel: 'Ex3->Ex4 partial', jDelta: '-0.14', sDelta: '-', jSub: '', desc: 'part2' }
    ],
    altJxns: [
      { d: 116744799, a: 116735181, score: 0.76, ref: 0.00, delta: 0.76, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Exon 5 skipping' },
      { d: 116749799, a: 116735181, score: 0.44, ref: 0.06, delta: 0.38, oid: 'o2', col: '#0f766e', tPref: 0.50, desc: 'Exons 4-5 skipping' },
      { d: 116749799, a: 116739949, score: 0.14, ref: 0.00, delta: 0.14, oid: 'o3', col: '#0f766e', tPref: 0.36, desc: 'Alt gain' },
      { d: 116744799, a: 116739949, score: 0.07, ref: 0.82, delta: -0.75, oid: 'l2', col: '#2b6cb0', tPref: 0.65, desc: 'Canonical Ex4->Ex5' },
      { d: 116739789, a: 116735181, score: 0.00, ref: 0.85, delta: -0.85, oid: 'l1', col: '#94a3b8', lostGhost: true, tPref: 0.65, desc: 'Canonical Ex5->Ex6' },
      { d: 116749799, a: 116744961, score: 0.66, ref: 0.80, delta: -0.14, oid: 'l3', col: '#2b6cb0', tPref: 0.65, desc: 'Canonical Ex3->Ex4' }
    ],
    refJxns: [
      { d: 116744799, a: 116739949, score: 0.82, oid: 'l2', tPref: 0.65, desc: 'WT Ex4->Ex5' },
      { d: 116739789, a: 116735181, score: 0.85, oid: 'l1', tPref: 0.65, desc: 'WT Ex5->Ex6' },
      { d: 116749799, a: 116744961, score: 0.80, oid: 'l3', tPref: 0.65, desc: 'WT Ex3->Ex4' },
      { d: 116749799, a: 116735181, score: 0.06, oid: 'o2', tPref: 0.50, desc: 'WT basal skip' }
    ],
    sites1D: [
      { pos: 116739789, type: 'don', ref: 0.85, alt: 0.00, delta: -0.85, oids: ['l1', 'o1'] }
    ]
  };
  c.init_spliceai2_visual(met1527);
  var svg = h.elements.sai2_svg.innerHTML;

  // Verify all 6 Mutant pills and all 4 WT pills appear with rx="0" and zero pairwise overlap
  assert.ok(svg.indexOf('<tspan fill="#c53030">0.76</tspan><tspan fill="#475569"> (+0.76)</tspan>') !== -1);
  assert.ok(svg.indexOf('<tspan fill="#0f766e">0.44</tspan><tspan fill="#475569"> (+0.38)</tspan>') !== -1);
  assert.ok(svg.indexOf('<tspan fill="#0f766e">0.14</tspan><tspan fill="#475569"> (+0.14)</tspan>') !== -1);
  assert.ok(svg.indexOf('<tspan fill="#2b6cb0">0.07</tspan><tspan fill="#475569"> (-0.75)</tspan>') !== -1);
  assert.ok(svg.indexOf('fill="#475569">0.00 (-0.85)</text>') !== -1);
  assert.ok(svg.indexOf('<tspan fill="#2b6cb0">0.66</tspan><tspan fill="#475569"> (-0.14)</tspan>') !== -1);
  assert.ok(svg.indexOf('fill="#718096">0.82</text>') !== -1);
  assert.ok(svg.indexOf('fill="#718096">0.85</text>') !== -1);
  assert.ok(svg.indexOf('fill="#718096">0.80</text>') !== -1);
  assert.ok(svg.indexOf('fill="#718096">0.06</text>') !== -1);

  var rectRe = /<rect x="([0-9.-]+)" y="([0-9.-]+)" width="([0-9.-]+)" height="12" rx="0" fill="#(?:ffffff|f8fafc)"/g;
  var boxes = [];
  var rm;
  while ((rm = rectRe.exec(svg)) !== null) {
    var rx = parseFloat(rm[1]);
    var ry = parseFloat(rm[2]);
    var rw = parseFloat(rm[3]);
    boxes.push({ x1: rx, y1: ry, x2: rx + rw, y2: ry + 12 });
  }
  assert.strictEqual(boxes.length, 10, 'Expected all 6 Mutant + 4 WT pills placed simultaneously');
  for (var a = 0; a < boxes.length; a++) {
    for (var b = a + 1; b < boxes.length; b++) {
      var overlapX = boxes[a].x1 < boxes[b].x2 && boxes[a].x2 > boxes[b].x1;
      var overlapY = boxes[a].y1 < boxes[b].y2 && boxes[a].y2 > boxes[b].y1;
      assert.strictEqual(overlapX && overlapY, false, 'Pill boxes ' + a + ' and ' + b + ' must not overlap');
    }
  }

  // Verify click-to-filter, strand flip, and download_spliceai2_svg preserve all 6 Mutant pills
  c.set_sai2_filter_oid('l1');
  assert.strictEqual(c.sai2_state.filter_oid, 'l1');
  c.toggle_spliceai2_strand();
  assert.strictEqual(c.sai2_state.strand_mode, 'genomic');
  assert.ok(h.elements.sai2_svg.innerHTML.indexOf('fill="#475569">0.00 (-0.85)</text>') !== -1);
  c.download_spliceai2_svg();
  var expNode = h.getLastExportedSvg();
  assert.ok(expNode && expNode.innerHTML.indexOf('fill="#475569">0.00 (-0.85)</text>') !== -1);
});

// 22. PDF Export (get_spliceai2_pdf_svg, build_spliceai2_export_svg, #ExportPdf ordering, & real pdfMake 0.2.5 execution)
runTest('get_spliceai2_pdf_svg, #ExportPdf consolidation, and real pdfMake 0.2.5 render valid %PDF- with zero warnings', function(done) {
  var h = createHarness({ scale: 'compressed' });
  var c = h.ctx;
  assert.strictEqual(typeof c.build_spliceai2_export_svg, 'function', 'Expected build_spliceai2_export_svg');
  assert.strictEqual(typeof c.get_spliceai2_pdf_svg, 'function', 'Expected get_spliceai2_pdf_svg');
  assert.strictEqual(typeof c.sanitize_sai2_pdf_svg_markup, 'function', 'Expected sanitize_sai2_pdf_svg_markup');
  assert.strictEqual(typeof c.sanitize_sai2_pdf_dom_node, 'function', 'Expected sanitize_sai2_pdf_dom_node');

  // Null returns when sai2_state is uninitialized, #sai2_svg is empty, or #sai2_svg is absent
  assert.strictEqual(c.get_spliceai2_pdf_svg(), null, 'Returns null before init_spliceai2_visual');

  var pdfData = {
    chrom: 'chr7', pos: 299, ref: 'C', alt: 'T', strand: '-',
    cName: 'c.1527+1_1527+45delinsACGTACGTACGTACGTACGTACGTACGTACGTACGT',
    coreRegion: [100, 750],
    autoRegion: [80, 780],
    fullRegion: [80, 780],
    minDelta: 0.10,
    exons: [
      { num: 3, start: 100, end: 190, cds: true },
      { num: 'PE', start: 230, end: 260, bp: 31, cds: false, pseudo: true, oid: 'o2', col: '#0f766e', wt: 0.00, alt: 0.44 },
      {
        num: 2, start: 300, end: 400, cds: true, skippedBy: ['o1'], altScale: 0.05,
        exts: [{ start: 285, end: 299, oid: 'o2', bp: 15, score: 0.44 }],
        truncs: [{ start: 300, end: 325, oid: 'o1', bp: -26 }]
      },
      { num: 1, start: 650, end: 750, cds: true }
    ],
    outcomes: [
      { id: 'o1', feat: 'Exon 2 skipping:', optLabel: 'Exon 2 skipping', jDelta: '+0.76', sDelta: '-0.85', jSub: '', desc: 'skip' },
      { id: 'o2', feat: 'Cryptic exon:', optLabel: 'Cryptic exon', jDelta: '+0.44', sDelta: '+0.44', jSub: '', desc: 'pe' },
      { id: 'l1', feat: 'Canonical loss:', optLabel: 'Ex1->Ex2 loss', jDelta: '-0.85', sDelta: '-0.85', jSub: '', desc: 'lost' }
    ],
    altJxns: [
      { d: 649, a: 191, score: 0.76, ref: 0.00, delta: 0.76, oid: 'o1', col: '#c53030', tPref: 0.50, desc: 'Exon 2 skipping' },
      { d: 649, a: 284, score: 0.44, ref: 0.06, delta: 0.38, oid: 'o2', col: '#0f766e', tPref: 0.50, desc: 'Cryptic ext' },
      { d: 649, a: 401, score: 0.07, ref: 0.82, delta: -0.75, oid: 'l2', col: '#2b6cb0', tPref: 0.65, desc: 'Partial loss' },
      { d: 299, a: 191, score: 0.00, ref: 0.85, delta: -0.85, oid: 'l1', col: '#94a3b8', lostGhost: true, tPref: 0.65, desc: 'Lost junction' },
      { d: 191, a: 110, score: null, oid: '', unmeasured: true, desc: 'Annotated RefSeq junction' }
    ],
    refJxns: [
      { d: 299, a: 191, score: 0.85, oid: 'l1', tPref: 0.65, desc: 'WT Ex2->Ex3' },
      { d: 649, a: 401, score: 0.82, oid: 'l2', tPref: 0.65, desc: 'WT Ex1->Ex2' }
    ],
    sites1D: [
      { pos: 299, type: 'don', ref: 0.85, alt: 0.00, delta: -0.85, oids: ['l1', 'o1'] },
      { pos: 284, type: 'acc', ref: 0.02, alt: 0.46, delta: 0.44, oids: ['o2'] },
      { pos: 649, type: 'don', unmeasured: true, exon: 1, oids: [] }
    ]
  };
  c.init_spliceai2_visual(pdfData);

  // Activate filter o1 + simulate transient hover on o2
  c.set_sai2_filter_oid('o1');
  c.sai2_state.hover_oid = 'o2';
  h.elements.sai2_hover_tip.style.display = 'block';
  var liveBefore = h.elements.sai2_svg.innerHTML;
  assert.ok(liveBefore.indexOf('<title>') !== -1, 'Live SVG contains <title> for >36-char cName');
  assert.ok(liveBefore.indexOf('\u2192') !== -1, 'Live SVG contains Unicode right arrow');

  var pdfSvgOverview = c.get_spliceai2_pdf_svg();
  assert.ok(pdfSvgOverview && pdfSvgOverview.indexOf('<svg ') === 0, 'PDF SVG starts directly with <svg');
  assert.strictEqual(pdfSvgOverview.indexOf('<?xml'), -1, 'PDF SVG omits XML prolog');
  assert.ok(pdfSvgOverview.indexOf('xmlns="http://www.w3.org/2000/svg"') !== -1);
  assert.ok(pdfSvgOverview.indexOf('viewBox="0 0 980 386"') !== -1, 'PDF SVG uses 980x386 viewBox');
  assert.ok(pdfSvgOverview.indexOf('width="980"') !== -1 && pdfSvgOverview.indexOf('height="386"') !== -1);
  assert.ok(pdfSvgOverview.indexOf('<rect x="0" y="0" width="980" height="386" fill="#ffffff"') !== -1, 'PDF SVG prepends white 980x386 background');
  assert.strictEqual(pdfSvgOverview.indexOf('MobiDetails - SpliceAI2 Visual'), -1, 'PDF SVG omits standalone watermark');
  assert.strictEqual(pdfSvgOverview.indexOf('<title>'), -1, 'PDF SVG strips <title> nodes');
  assert.strictEqual(pdfSvgOverview.indexOf('\u2192'), -1, 'PDF SVG normalizes Unicode arrow for Roboto vfs_fonts');
  assert.strictEqual(pdfSvgOverview.indexOf('\u25b2'), -1, 'PDF SVG normalizes Unicode triangle for Roboto vfs_fonts');
  assert.ok(pdfSvgOverview.indexOf('5&#39; -&gt; 3&#39;') !== -1, 'PDF SVG renders ASCII arrow in minus-strand header');
  assert.strictEqual(c.sai2_state.hover_oid, null, 'get_spliceai2_pdf_svg clears transient hover via clear_sai2_hover()');
  assert.strictEqual(c.sai2_state.filter_oid, 'o1', 'get_spliceai2_pdf_svg preserves active filter_oid');
  assert.strictEqual(h.elements.sai2_hover_tip.style.display, 'none', 'Hover tooltip hidden');
  assert.strictEqual(h.elements.sai2_svg.innerHTML, liveBefore, 'Live #sai2_svg.innerHTML remains completely unmutated');

  // Compare against standalone download_spliceai2_svg()
  var standaloneSvg = c.build_spliceai2_export_svg({ forPdf: false });
  assert.ok(standaloneSvg.indexOf('<?xml version="1.0" encoding="UTF-8"?>\n<svg ') === 0);
  assert.ok(standaloneSvg.indexOf('viewBox="0 0 980 400"') !== -1 && standaloneSvg.indexOf('height="400"') !== -1);
  assert.ok(standaloneSvg.indexOf('MobiDetails - SpliceAI2 Visual') !== -1);
  assert.ok(standaloneSvg.indexOf('<title>') !== -1 && standaloneSvg.indexOf('\u2192') !== -1, 'Standalone .svg keeps <title> and Unicode arrow');

  // Zoom to +/- 45 bp with cached GRCh38 sequence so ACGT bases + \u25b2 (^ALT) SNV indicator render
  c.sai2_state.seq_cache[0] = { start: 1, end: 500, seq: makeChunkSeq(1, 500, { 298: 'A', 299: 'C' }) };
  c.zoom_spliceai2_base();
  var liveZoomed = h.elements.sai2_svg.innerHTML;
  assert.ok(liveZoomed.indexOf('\u25b2A') !== -1, 'Live zoomed SVG contains Unicode triangle ALT marker');
  var pdfSvgZoomed = c.get_spliceai2_pdf_svg();
  assert.strictEqual(pdfSvgZoomed.indexOf('\u25b2'), -1, 'Zoomed PDF SVG replaces Unicode triangle');
  assert.strictEqual(pdfSvgZoomed.indexOf('\u2192'), -1, 'Zoomed PDF SVG replaces Unicode arrow in 5->3 strip label');
  assert.ok(pdfSvgZoomed.indexOf('>^A</text>') !== -1, 'Zoomed PDF SVG emits ^A ALT marker');
  assert.strictEqual(h.elements.sai2_svg.innerHTML, liveZoomed, 'Live zoomed #sai2_svg.innerHTML unmutated');

  // Direct DOM-tree sanitize_sai2_pdf_dom_node test (simulating real browser XMLSerializer with DOM childNodes)
  var titleRemoved = false;
  var textNodeArrow = { nodeType: 3, nodeValue: "5' \u2192 3' & \u25b2A", childNodes: [] };
  var fakeTitle = { tagName: 'title', parentNode: null };
  var fakeRoot = {
    nodeType: 1,
    childNodes: [fakeTitle, { nodeType: 1, childNodes: [textNodeArrow] }],
    removeChild: function(ch) { if (ch === fakeTitle) { titleRemoved = true; } },
    querySelectorAll: function(sel) { return sel === 'title' ? [fakeTitle] : []; }
  };
  fakeTitle.parentNode = fakeRoot;
  c.sanitize_sai2_pdf_dom_node(fakeRoot);
  assert.strictEqual(titleRemoved, true, 'sanitize_sai2_pdf_dom_node removes <title> DOM elements');
  assert.strictEqual(textNodeArrow.nodeValue, "5' -> 3' & ^A", 'sanitize_sai2_pdf_dom_node normalizes text node values');

  // Empty / missing #sai2_svg returns null
  var savedHtml = h.elements.sai2_svg.innerHTML;
  h.elements.sai2_svg.innerHTML = '   ';
  assert.strictEqual(c.get_spliceai2_pdf_svg(), null, 'Empty #sai2_svg returns null');
  var savedSvgEl = h.elements.sai2_svg;
  delete h.elements.sai2_svg;
  assert.strictEqual(c.get_spliceai2_pdf_svg(), null, 'Absent #sai2_svg returns null');
  h.elements.sai2_svg = savedSvgEl;
  h.elements.sai2_svg.innerHTML = savedHtml;

  // Verify strict ES5 on our #ExportPdf splicing block and execute the actual #ExportPdf click handler from md_variant.js
  var exportClickIdx = jsSource.indexOf("$('#ExportPdf').on(\"click\"");
  var exportEndIdx = jsSource.indexOf('\n  if (typeof sai2_visual_data', exportClickIdx);
  assert.ok(exportClickIdx !== -1 && exportEndIdx > exportClickIdx, 'Could not locate #ExportPdf handler in md_variant.js');
  var splicingPdfStart = jsSource.indexOf("if ($.fn.DataTable.isDataTable('#splicing_table'))", exportClickIdx);
  var missensePdfStart = jsSource.indexOf("if ($('#missense_table').length)", splicingPdfStart);
  assert.ok(splicingPdfStart !== -1 && missensePdfStart > splicingPdfStart);
  var sai2ExportSlice = jsSource.slice(splicingPdfStart, missensePdfStart);
  assert.strictEqual(/\b(let|const)\s+[A-Za-z_$]/.test(sai2ExportSlice), false, 'ES6 let/const forbidden in #ExportPdf splicing slice');
  assert.strictEqual(/=>/.test(sai2ExportSlice), false, 'ES6 arrow forbidden in #ExportPdf splicing slice');
  assert.strictEqual(/`/.test(sai2ExportSlice), false, 'ES6 template literals forbidden in #ExportPdf splicing slice');
  assert.strictEqual(sai2ExportSlice.indexOf('SpliceAI2 predictions'), -1, 'Standalone SpliceAI2 predictions title must be removed from #ExportPdf');
  assert.strictEqual(sai2ExportSlice.indexOf('SpliceAI2 summary'), -1, 'Standalone SpliceAI2 summary table must be removed from #ExportPdf');

  var fnConvertStart = jsSource.indexOf('function convert_dt(');
  var exportBundleSrc = jsSource.slice(fnConvertStart, exportEndIdx) + '\n' + sai2Code;

  function runActualExportPdf(hasSashimi, hasAbspliceBar, hasIgv) {
    var clickHandler = null;
    var capturedDoc = null;
    var downloadedName = null;
    var dtTables = {
      '#nomenclature_table': {
        header: ['Feature', 'Value'],
        body: [['HGVS', 'NM_000245.4:c.1527+1G>A']]
      },
      '#splicing_table': {
        header: ['Features', 'Values', 'Descriptions'],
        body: [
          ['spliceAI DL:', '0.89 (1)', 'Donor Loss'],
          ['AbSplice Max Score:', '0.36 (Adipose)', 'AbSplice max'],
          ['spliceAI2 Summary Score:', hasSashimi ? '0.85 (DL, +0)' : '0.00', 'Max 1D delta']
        ]
      },
      '#spliceai2_outcomes_table': {
        header: ['Predicted outcome', 'Predicted consequence', '2D Junction \u0394', '1D Site \u0394'],
        body: [
          ['Exon 2 skipping:', '-101 bp deletion (frameshift if coding)\nchr7:191->649', '+0.76 (from 0.00 to 0.76)', '-0.85 (DL, 0 bp)']
        ]
      },
      '#spliceai2_full_table': {
        header: ['Effect category', 'Rank 1 (strongest)', 'Rank 2', 'Rank 3'],
        body: [
          ['spliceAI2 Junction Gain:', '+0.76 (from 0.00 to 0.76)', '+0.38 (from 0.06 to 0.44)', '-'],
          ['spliceAI2 Junction Loss:', '-0.85 (from 0.85 to 0.00)', '-0.75 (from 0.82 to 0.07)', '-']
        ]
      }
    };
    if (!hasSashimi) {
      delete dtTables['#spliceai2_outcomes_table'];
      delete dtTables['#spliceai2_full_table'];
    }

    var png1x1 = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==';
    var svgMockEl = {
      id: 'sai2_svg',
      innerHTML: hasSashimi ? pdfSvgOverview.replace(/^<svg[^>]*><rect[^>]*\/>/, '').replace(/<\/svg>$/, '') : '',
      children: [],
      firstChild: null,
      attributes: {},
      classList: { add: function() {}, remove: function() {} },
      setAttribute: function(k, v) { this.attributes[k] = String(v); },
      removeAttribute: function(k) { delete this.attributes[k]; },
      insertBefore: function(ch) { this.children.unshift(ch); this.firstChild = ch; },
      appendChild: function(ch) { this.children.push(ch); },
      cloneNode: function() {
        var cp = Object.assign({}, svgMockEl, { attributes: {}, children: [] });
        return cp;
      }
    };

    function jqExport(sel) {
      if (sel === '#ExportPdf') {
        return { on: function(ev, fn) { if (ev === 'click') { clickHandler = fn; } } };
      }
      if (sel === '#hgvs_nm_nom') {
        return { length: 1, text: function() { return 'NM_000245.4_c.1527+1G_A'; } };
      }
      if (sel === '#segment_drawing') {
        return { length: 1 };
      }
      if (sel === '#absplice_bar') {
        return { length: hasAbspliceBar ? 1 : 0, width: function() { return hasAbspliceBar ? 500 : 0; } };
      }
      if (sel === '#igv_div') {
        return { length: hasIgv ? 1 : 0 };
      }
      if (typeof sel === 'string' && dtTables[sel]) {
        return {
          length: 1,
          DataTable: function() {
            return {
              buttons: {
                exportInfo: function() { return { title: 'NM_000245.4:c.1527+1G>A', messageTop: '', messageBottom: '' }; },
                exportData: function() {
                  return { header: dtTables[sel].header.slice(), body: dtTables[sel].body.map(function(r) { return r.slice(); }) };
                }
              }
            };
          }
        };
      }
      return {
        length: 0,
        width: function() { return 0; },
        text: function() { return ''; },
        find: function() { return []; }
      };
    }
    jqExport.fn = {
      DataTable: {
        isDataTable: function(sel) { return Boolean(dtTables[sel]); }
      }
    };
    jqExport.extend = function() {
      var target = arguments[1] || {};
      for (var i = 2; i < arguments.length; i++) {
        var src = arguments[i] || {};
        Object.keys(src).forEach(function(k) { target[k] = src[k]; });
      }
      return target;
    };
    jqExport.map = function(arr, fn) {
      var out = [];
      for (var i = 0; i < arr.length; i++) {
        var v = fn(arr[i], i);
        if (v !== null && v !== undefined) { out.push(v); }
      }
      return out;
    };

    var exportSandbox = {
      $: jqExport,
      Math: Math,
      Date: Date,
      String: String,
      Number: Number,
      Boolean: Boolean,
      Array: Array,
      Object: Object,
      RegExp: RegExp,
      parseFloat: parseFloat,
      isNaN: isNaN,
      console: { log: function() {}, warn: console.warn },
      igv: {
        browser: hasIgv ? {
          toSVG: function() {
            return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 80" width="500" height="80"><rect x="0" y="0" width="500" height="80" fill="#ffffff"/></svg>';
          }
        } : null
      },
      document: {
        getElementById: function(id) {
          if (id === 'sai2_svg') { return hasSashimi ? svgMockEl : null; }
          return null;
        },
        querySelector: function() {
          return { toDataURL: function() { return png1x1; } };
        },
        querySelectorAll: function() { return []; },
        createElementNS: function() {
          return { attributes: {}, setAttribute: function(k, v) { this.attributes[k] = String(v); } };
        }
      },
      pdfMake: {
        createPdf: function(docObj) {
          capturedDoc = docObj;
          return { download: function(fname) { downloadedName = fname; } };
        }
      }
    };
    vm.createContext(exportSandbox);
    vm.runInContext(exportBundleSrc, exportSandbox);
    if (hasSashimi) {
      exportSandbox.sai2_state = { data: pdfData, filter_oid: 'o1', hover_oid: null, hover_el: null };
    }
    assert.strictEqual(typeof clickHandler, 'function', 'Expected #ExportPdf click handler');
    clickHandler();
    assert.ok(capturedDoc, 'Expected pdfMake.createPdf(doc) to be invoked');
    assert.strictEqual(downloadedName, 'NM_000245.4_c.1527+1G_A.pdf');
    return capturedDoc;
  }

  // Scenario A: Full splicing export ordering inside #splicing
  var fullDoc = runActualExportPdf(true, true, true);
  var labels = [];
  var sashimiBlock = null;
  for (var idx = 0; idx < fullDoc.content.length; idx++) {
    var item = fullDoc.content[idx];
    if (item && typeof item === 'object') {
      if (typeof item.text === 'string') {
        labels.push(item.text);
      }
      else if (item.unbreakable === true && Array.isArray(item.stack)) {
        for (var st = 0; st < item.stack.length; st++) {
          if (item.stack[st] && item.stack[st].text === c.SAI2_PDF_VISUAL_SUBTITLE) {
            labels.push(item.stack[st].text);
            sashimiBlock = item;
          }
        }
      }
    }
  }
  assert.strictEqual(labels.indexOf('SpliceAI2 predictions'), -1, 'Zero standalone SpliceAI2 predictions title in doc.content');
  assert.strictEqual(labels.indexOf('SpliceAI2 summary'), -1, 'Zero standalone SpliceAI2 summary subtitle in doc.content');

  var posSplicingTitle = labels.indexOf('Splicing context and predictions');
  var posSplicingTbl = labels.indexOf(c.SAI2_PDF_SPLICING_SUBTITLE);
  var posAbspliceBar = labels.indexOf('AbSplice tissue prediction');
  var posOutcomes = labels.indexOf('SpliceAI2 predicted outcomes');
  var posSashimi = labels.indexOf(c.SAI2_PDF_VISUAL_SUBTITLE);
  var posFullTop3 = labels.indexOf('SpliceAI2 full predictions');
  var posIgv = labels.indexOf('SpliceAI-visual IGV view');

  assert.ok(posSplicingTitle !== -1 && posSplicingTbl > posSplicingTitle, 'splicing_table follows Splicing context title');
  assert.ok(posAbspliceBar > posSplicingTbl, 'absplice_bar follows splicing_table');
  assert.ok(posOutcomes > posAbspliceBar, 'spliceai2_outcomes_table follows absplice_bar');
  assert.ok(posSashimi > posOutcomes, 'Sashimi unbreakable stack follows spliceai2_outcomes_table');
  assert.ok(posFullTop3 > posSashimi, 'spliceai2_full_table follows Sashimi unbreakable stack');
  assert.ok(posIgv > posFullTop3, 'igv_div follows spliceai2_full_table');

  assert.ok(sashimiBlock && sashimiBlock.unbreakable === true);
  assert.strictEqual(sashimiBlock.stack[0].text, 'SpliceAI2-visual Sashimi view');
  assert.strictEqual(sashimiBlock.stack[0].style, 'table_subtitle');
  assert.strictEqual(sashimiBlock.stack[0].tocItem, true);
  assert.strictEqual(sashimiBlock.stack[1], ' ');
  assert.strictEqual(sashimiBlock.stack[2].width, 500);
  assert.strictEqual(sashimiBlock.stack[2].alignment, 'center');
  assert.ok(sashimiBlock.stack[2].svg.indexOf('viewBox="0 0 980 386"') !== -1);

  // Scenario B: summary score = 0.00 (no Sashimi SVG) -> skips Sashimi block cleanly while coloring 0.00 green in #splicing_table
  var zeroDoc = runActualExportPdf(false, false, false);
  var zeroHasSashimi = JSON.stringify(zeroDoc.content).indexOf('SpliceAI2-visual Sashimi view') !== -1;
  assert.strictEqual(zeroHasSashimi, false, '0.00 variant without #sai2_svg skips Sashimi PDF block cleanly');

  // Real pdfmake.min.js 0.2.5 binary %PDF- integration check (auto-probing static/ vendor path + NODE_PATH)
  var staticDir = path.resolve(__dirname, '..', 'MobiDetailsApp', 'static', 'javascript', 'pdfmake', '0.2.5');
  var pdfmakePath = null;
  var vfsPath = null;
  var staticPdfmake = path.join(staticDir, 'pdfmake.min.js');
  if (fs.existsSync(staticPdfmake)) {
    pdfmakePath = staticPdfmake;
    if (fs.existsSync(path.join(staticDir, 'vfs_fonts.min.js'))) {
      vfsPath = path.join(staticDir, 'vfs_fonts.min.js');
    }
    else if (fs.existsSync(path.join(staticDir, 'vfs_fonts.js'))) {
      vfsPath = path.join(staticDir, 'vfs_fonts.js');
    }
  }
  else {
    try {
      pdfmakePath = require.resolve('pdfmake/build/pdfmake.min.js');
      var buildDir = path.dirname(pdfmakePath);
      if (fs.existsSync(path.join(buildDir, 'vfs_fonts.min.js'))) {
        vfsPath = path.join(buildDir, 'vfs_fonts.min.js');
      }
      else if (fs.existsSync(path.join(buildDir, 'vfs_fonts.js'))) {
        vfsPath = path.join(buildDir, 'vfs_fonts.js');
      }
    }
    catch (resolveErr) {
      pdfmakePath = null;
    }
  }

  if (!pdfmakePath || !vfsPath) {
    console.log('    [NOTE] pdfmake 0.2.5 not found in static/ or NODE_PATH; skipping real binary %PDF- buffer step');
    done();
    return;
  }

  var realPdfMake = require(pdfmakePath);
  var realVfsMod = require(vfsPath);
  if (realVfsMod && realVfsMod.pdfMake && realVfsMod.pdfMake.vfs) {
    realPdfMake.vfs = realVfsMod.pdfMake.vfs;
  }
  else if (realVfsMod && realVfsMod.vfs) {
    realPdfMake.vfs = realVfsMod.vfs;
  }
  if (!realPdfMake.vfs) {
    var vfsSandbox = { pdfMake: {}, window: {} };
    vfsSandbox.self = vfsSandbox;
    vm.runInNewContext(fs.readFileSync(vfsPath, 'utf8'), vfsSandbox);
    realPdfMake.vfs = (vfsSandbox.pdfMake && vfsSandbox.pdfMake.vfs) || (vfsSandbox.window.pdfMake && vfsSandbox.window.pdfMake.vfs);
  }
  assert.ok(realPdfMake && typeof realPdfMake.createPdf === 'function' && realPdfMake.vfs, 'Loaded pdfmake 0.2.5 + vfs_fonts');

  // Also append the zoomed +/- 45 bp ACGT + ^ALT + active-filter inline opacity/display SVG so BOTH SVGs render through SVGMeasure + SVGtoPDF!
  var filteredZoomSvg = pdfSvgZoomed
    .replace('class="sai2-arc-grp sai2-interactive"', 'class="sai2-arc-grp sai2-interactive" style="opacity: 0.15;"')
    .replace('style="display:none;"', 'style="display: inline;"')
    .replace('stroke-opacity="0"', 'stroke-opacity="0.90" stroke-dasharray=""');
  fullDoc.content.push(
    ' ',
    {
      unbreakable: true,
      stack: [
        { text: 'SpliceAI2-visual Sashimi view (zoomed ACGT)', style: 'table_subtitle', tocItem: true },
        ' ',
        { svg: filteredZoomSvg, width: 500, alignment: 'center' }
      ]
    }
  );

  var warnings = [];
  var origWarn = console.warn;
  console.warn = function() {
    warnings.push(Array.prototype.slice.call(arguments).join(' '));
  };
  try {
    realPdfMake.createPdf(fullDoc).getBuffer(function(buf) {
      console.warn = origWarn;
      try {
        var pdfBuf = Buffer.isBuffer(buf) ? buf : Buffer.from(buf);
        assert.strictEqual(pdfBuf.slice(0, 5).toString('ascii'), '%PDF-', 'Generated buffer must start with %PDF-');
        assert.ok(pdfBuf.length > 15000, 'Expected non-trivial vector PDF size (>15 KB), got ' + pdfBuf.length);
        assert.deepStrictEqual(warnings, [], 'Expected zero SVGtoPDF / pdfMake warnings, got: ' + warnings.join('; '));
        console.log('    [VERIFIED] Real pdfmake 0.2.5 rendered ' + pdfBuf.length + '-byte %PDF- buffer with 0 warnings');
        done();
      }
      catch (assertErr) {
        done(assertErr);
      }
    });
  }
  catch (syncErr) {
    console.warn = origWarn;
    done(syncErr);
  }
});

function runNextAsync(idx) {
  if (idx >= asyncQueue.length) {
    console.log('All ' + passed + ' SpliceAI2 A/C/G/T Node.js tests passed!');
    return;
  }
  var item = asyncQueue[idx];
  var finished = false;
  item.fn(function(err) {
    if (finished) {
      return;
    }
    finished = true;
    pendingAsync--;
    if (err) {
      throw err;
    }
    passed++;
    console.log('  PASS:', item.name);
    runNextAsync(idx + 1);
  });
}
runNextAsync(0);
