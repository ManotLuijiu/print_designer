const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('print_designer/public/js/invoice_schedule/sales_invoice_milestone_grid.js', 'utf8');
const portion = 'pd_custom_invoice_portion';
let handler;
let requests = 0;
let readable = true;
vm.runInNewContext(source, {
  $: wrapper => ({ on: (event, callback) => { wrapper[event] = callback; } }),
  URLSearchParams,
  fetch: async url => {
    assert.equal(url, '/api/method/frappe.client.get?doctype=Sales+Order&name=SO-1');
    requests++;
    return {
      ok: readable,
      json: async () => ({message: {items: [{name: 'so-line', item_code: 'BI', rate: 7500}]}}),
    };
  },
  frappe: {ui: {form: {on: (doctype, events) => { handler = events.refresh; }}}},
});
function gridFor(saved, includePortion = true) {
  const fields = ['item_code','qty','rate','amount', ...(includePortion ? [portion] : [])];
  return {
    docfields: fields.map(fieldname => ({fieldname, in_list_view:1})), resets:0, grid_rows:[],
    setup_user_defined_columns() {this.user_defined_columns = saved || [];},
    reset_grid() {this.resets++; this.setup_user_defined_columns();},
  };
}
const saved = ['item_code','qty','rate','amount'].map((fieldname,i) => ({fieldname, columns: i ? 2 : 4}));
const before = JSON.stringify(saved);
const grid = gridFor(saved);
const frm = {
  fields_dict: {items: {grid}}, wrapper: {},
  doc: {items: []},
};
handler(frm);
assert.deepEqual(Array.from(grid.user_defined_columns, f=>f.fieldname), ['item_code','qty','rate',portion,'amount']);
assert.equal(grid.user_defined_columns.find(f=>f.fieldname===portion).columns,1);
assert.ok(grid.user_defined_columns.reduce((n,f)=>n+f.columns,0)<=10);
assert.equal(JSON.stringify(saved),before);
handler(frm);
assert.equal(grid.resets,1);
grid.setup_user_defined_columns();
assert.equal(grid.user_defined_columns.filter(f=>f.fieldname===portion).length,1);
const defaults=gridFor();
handler({fields_dict:{items:{grid:defaults}}, wrapper: {}, doc: {}});
assert.deepEqual(Array.from(defaults.user_defined_columns,f=>f.fieldname),['item_code','qty','rate',portion,'amount']);
const missing=gridFor(saved,false);
handler({fields_dict:{items:{grid:missing}}});
assert.equal(missing.resets,0);
console.log('PASS: saved/default layouts, width budget, repeated refresh, preferences preserved, missing-field guard');

const item = {
  item_code: 'BI', sales_order: 'SO-1', so_detail: 'so-line',
  qty: 40, rate: 2250, [portion]: 30, amount: 90000,
};
const rateField = grid.docfields.find(field => field.fieldname === 'rate');
let shownRate;
const row = {
  grid, doc: item, _format_static_value: value => String(value),
  columns: { rate: { static_area: { html: value => { shownRate = value; } } } },
};
const render = frm.wrapper['grid-row-render.pd_milestone_rate'];
render(null, row);
assert.equal(shownRate, '2250');
grid.grid_rows = [row];
frm.doc.items = [item, {...item}];

async function checkContractRate() {
  await handler(frm);
  assert.equal(requests, 1); // One Sales Order read for both rows.
  assert.equal(shownRate, '7500');
  assert.equal(item.rate, 2250);
  assert.equal(item.amount, 90000);
  assert.equal(row._format_static_value(30, {fieldname: portion}), '30');
  assert.equal(row._format_static_value(90000, {fieldname: 'amount'}), '90000');
  item[portion] = 0;
  assert.equal(row._format_static_value(2250, rateField), '2250');
  item[portion] = 30;
  item.so_detail = 'another-line';
  assert.equal(row._format_static_value(2250, rateField), '2250');
  item.so_detail = 'so-line';
  readable = false;
  await handler(frm);
  assert.equal(shownRate, '2250');
  assert.equal(row._format_static_value(2250, rateField), '2250');
  console.log('PASS: contract rate display, existing billing rate and amount, permission fallback');
}
checkContractRate().catch(error => {
  console.error(error);
  process.exitCode = 1;
});

// A global copy of the invoice script cannot access its DocType-local WHT helper.
assert.ok(!/^import\s+.*thailand_wht_sales_invoice/m.test(fs.readFileSync('print_designer/public/js/app.js','utf8')));
const hooks=fs.readFileSync('print_designer/hooks.py','utf8');
const invoiceHooks=hooks.split('"Sales Invoice": [')[1].split('],')[0];
assert.ok(invoiceHooks.includes('thailand_wht_vat_helper.js'));
assert.ok(invoiceHooks.includes('thailand_wht_sales_invoice.js'));
console.log('PASS: WHT runs only through its complete DocType hook');
