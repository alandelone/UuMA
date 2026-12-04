const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('src/uuma/observatory/static/app.js', 'utf8');
const start = source.indexOf('  function renderScholarCatalogProgress(progress) {');
const end = source.indexOf('  function renderScholarFullView(ws) {', start);
assert.ok(start >= 0 && end > start, 'Scholar renderer must exist');
const context = vm.createContext({
  scholarCatalogRefreshFailed: false,
  scholarCatalogSnapshot: null,
  scholarCatalogFreshness: () => ['fresh', 'fresh'],
  escapeHtml: value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;'),
});
vm.runInContext(source.slice(start, end), context);
const stage = {kind: 'LOCATE_PDF', completed: 0};
const html = context.renderScholarCatalogProgress({
  available: true, observed_at: new Date().toISOString(), active_papers: 1,
  total_papers: 1, stages: [stage], quarantined: 0, without_pdf: 1,
  pdf_needs_review: 0, units: {total: 0, without_propositions: 0},
  pdf_acquisition: {papers: [{title: '<script>bad</script>', doi: '', identity_status: null,
    browser: [{collection: 'Active', collection_status: 'ACTIVE', status: 'COMPLETED'}],
    searches: [{collection: 'Active', collection_status: 'ACTIVE', status: 'RETRY_WAIT',
      result: 'SEARCH_INCOMPLETE', error_code: 'REPOSITORY_SEARCH_RETRY',
      available_at: '2026-12-05T00:00:00+00:00',
      search_attempts: [{provider: 'index', outcome: 'RATE_LIMIT'}], candidates: []}]}]},
});
assert.match(html, /浏览器报告完成，PDF 尚未核验/);
assert.match(html, /等待重试/);
assert.match(html, /搜索未完成/);
assert.match(html, /index: RATE_LIMIT/);
assert.match(html, /&lt;script&gt;bad&lt;\/script&gt;/);
assert.doesNotMatch(html, /<script>bad<\/script>/);
