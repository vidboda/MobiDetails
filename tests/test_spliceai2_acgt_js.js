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
function runTest(name, fn) {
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

  // y_base for Mutant (ALT) track is 122; EXON_H = 30:
  // o1,o2 box: ext_h = 0.30 * 30 = 9 -> yTop = 122 - 9 = 113.00
  // o3 box: ext_h = 0.90 * 30 = 27 -> yTop = 122 - 27 = 95.00
  assert.strictEqual(getArcGroupEndY('o1'), 113.0, 'o1 snaps to merged o1,o2 extension box top');
  assert.strictEqual(getArcGroupEndY('o2'), 113.0, 'o2 snaps to merged o1,o2 extension box top');
  assert.strictEqual(getArcGroupEndY('o3'), 95.0, 'o3 snaps to its own extension box top');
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
    '#spliceai2_summary_table': {
      header: ['Features', 'Values', 'Descriptions'],
      rows: [
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.8 (DL, +1)'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2 Summary Score:'),
          makeCellNode([], '0.0'),
          makeCellNode([], 'Max 1D delta score 0-1')
        ],
        [
          makeCellNode([], 'spliceAI2:'),
          makeCellNode([], 'Variant not scored by SpliceAI2'),
          makeCellNode([], 'Max 1D delta score 0-1')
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
      header: ['Predictor', 'Score', 'Description'],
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

  // Summary table colors col 1 (0.8 red, 0.0 green, not scored black)
  var docSum = { content: [] };
  sandbox.convert_dt(cfg, 'spliceai2_summary_table', 'SpliceAI2 summary', 'table_subtitle', docSum);
  var sumBody = docSum.content[3].table.body;
  assert.strictEqual(sumBody[1][0].color, '#000000');
  assert.strictEqual(sumBody[1][1].color, '#FF0000', 'Summary 0.8 (DL, +1) -> red');
  assert.strictEqual(sumBody[2][1].color, '#00A020', 'Summary 0.0 -> green');
  assert.strictEqual(sumBody[3][1].color, '#000000', 'Summary Variant not scored -> black');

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

  // Verify non-spliceai2_outcomes_table does not attach custom format.body and preserves AbSplice/SpliceAI1 coloring
  var doc2 = { content: [] };
  sandbox.convert_dt(cfg, 'splicing_table', 'dbscSNV, SpliceAI and AbSplice', 'table_subtitle', doc2);
  assert.strictEqual(capturedExportOpts['#splicing_table'], cfg.exportOptions, 'Other tables keep original exportOptions');
  var splBody = doc2.content[3].table.body;
  assert.strictEqual(splBody[1][1].color, '#FF0000', 'splicing_table AbSplice 0.25 -> red');
  assert.strictEqual(splBody[2][1].color, '#FF6020', 'splicing_table SpliceAI1 0.54 -> orange');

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
  assert.ok(svgStr.indexOf('fill="#475569">-0.84</text>') !== -1, 'Complete loss pill displays signed delta -0.84 using residual score');
  assert.ok(svgStr.indexOf('fill="#475569">-0.81</text>') !== -1, 'Strong-site non-ghost collapse renders as complete loss -0.81');
  assert.ok(svgStr.indexOf('Lost, \u0394 -0.84, from 0.85 to 0.01') !== -1, 'Tooltip preserves exact 0.85 -> 0.01 score');

  // Partial losses emit single solid arc + dual-colored pill when wide enough
  assert.ok(svgStr.indexOf('stroke="#2b6cb0"') !== -1);
  assert.ok(svgStr.indexOf('<tspan fill="#2b6cb0">0.35</tspan><tspan fill="#475569"> (-0.50)</tspan>') !== -1, 'Canonical partial loss renders dual pill');
  assert.ok(svgStr.indexOf('<tspan fill="#64748b">0.25</tspan><tspan fill="#475569"> (-0.30)</tspan>') !== -1, 'Non-canonical partial loss preserves #64748b');

  // Unscored RefSeq arcs use distinct lighter #cbd5e1 dashed stroke and zero numeric pill
  assert.ok(svgStr.indexOf('stroke="#cbd5e1" stroke-width="1.15" stroke-dasharray="3,3" stroke-opacity="0.72"') !== -1, 'Unscored RefSeq arcs stay visually lighter (#cbd5e1)');

  // Inline ALT legend uses #64748b for Lost delta and #cbd5e1 for Unscored
  assert.ok(svgStr.indexOf('>Lost \u0394</text>') !== -1);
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

  // Narrow span fallback (36 <= vis_w < 92): hides (-0.50) delta suffix AND renders plain >0.35</text>
  h.ctx.sai2_state.view_min = -400;
  h.ctx.sai2_state.view_max = 2600;
  h.ctx.render_spliceai2_sashimi();
  var narrowSvg = h.elements.sai2_svg.innerHTML;
  assert.strictEqual(narrowSvg.indexOf('<tspan fill="#2b6cb0">0.35</tspan>'), -1, 'Narrow partial-loss arc hides wide dual pill');
  assert.ok(narrowSvg.indexOf('>0.35</text>') !== -1, 'Narrow partial-loss arc in 36..91 px range renders plain 0.35 pill');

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
  assert.ok(noDeltaSvg.indexOf('>-0.84</text>') !== -1, 'lostGhost pill derives signed delta when ref present');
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

console.log('All ' + passed + ' SpliceAI2 A/C/G/T Node.js tests passed!');
