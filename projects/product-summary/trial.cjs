const assert = require('node:assert/strict');
const path = require('node:path');
const { Liquid }=require('liquidjs');
const engine=new Liquid({root:__dirname,extname:'.liquid'});
const snippet="{% render 'product-summary', item: product %}";
const product=(value,type='single_line_text_field')=>({metafields:{custom:{product_summary:{type,value}}}});
const gift='Two matching mugs in a gift box.';
const single='One ceramic mug.';
const wrap=s=>'<p class="product-summary">'+s+'</p>';
const cases=[
  ['bundle',product(gift),wrap(gift)],
  ['single product',product(single),wrap(single)],
  ['trim spaces',product('  '+gift+'   '),wrap(gift)],
  ['missing property',{},''],
  ['no summary field',{metafields:{custom:{}}},''],
  ['no current product',null,''],
  ['empty summary',product(''),''],
  ['unfilled value',product(null),''],
  ['spaces',product('     '),''],
  ['wrong type',product('42','number_integer'),''],
  ['plain text',product('Red & black <2>'),wrap('Red &amp; black &lt;2&gt;')],
];
const common={summary:single,settings:{summary:single},section:{settings:{text:single}}};
(async()=>{
 for(const [name,item,expected] of cases){
  const out=await engine.parseAndRender(snippet,{...common,product:item});
  assert.equal(out,expected,name)
 }
 const seq="{% for product in products %}"+snippet+"|{% endfor %}";
 const result = await engine.parseAndRender(seq,{...common,products:[product(gift),{},product(single),product('   '),product(gift)]});
 assert.equal(result,[wrap(gift),'',wrap(single),'',wrap(gift),''].join('|'));
 console.log('Verified',cases.length+1,'LiquidJS cases, including consecutive products and blanks. No Shopify connection.');
})().catch(err=>{console.error(err);process.exitCode=1});
