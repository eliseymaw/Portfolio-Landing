'use strict';
const $=id=>document.getElementById(id);
const esc=x=>String(x??'').replace(/[<>&"']/g,t=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[t]));
const money=cents=>new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR',minimumFractionDigits:cents%100===0?0:2,maximumFractionDigits:2}).format(cents/100);
const views={front:'Front view',side:'Three-quarter view',rear:'Back view',detail:'Collar detail'};
const shades={Flame:'#dd511c',Jet:'#282d34',Cobalt:'#233fbc'};
const url=(c=sel.color,v=sel.view)=>'/assets/'+encodeURIComponent(c)+'-'+v+'.png';
const panel=$('panel');
let s,sel={color:'Flame',size:'M',view:'front'},admin={color:'Flame',size:'M'};
let busy=false,attempt=null,screen='';
function variant(choice){
 return s.product.variants.find(x=>choice.color===x.color&&choice.size===x.size)
}
function totalAtPrice(c){return c.items.reduce((x,k)=>x+k.qty*s.product.priceCents,0)}
function showMessage(msg,ok=false){
 if(panel.open){
  let notice=$('error');
  notice.className=ok?'ok':'warn';notice.hidden=false;notice.textContent=msg;
  notice.scrollIntoView({block:'nearest'});
 }else{
  $('alert').hidden=false;$('alert').textContent=msg;
 }
}
async function request(path,data){
 if(busy)return null;
 busy=true;
 $('alert').hidden=true;
 document.body.setAttribute('aria-busy','true');
 let r;
 try{
  const args=data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{};
  const reply=await fetch('/api/'+path,args);r=await reply.json();
 } catch(e) {
  showMessage('Cannot reach the demo store. Check the local server and try again.');return null;
 }finally{busy=false;document.body.removeAttribute('aria-busy')}
 if(r.state){s=r.state;paint()}
 if(!r.ok){
  if(panel.open)renderPanel(screen);
  showMessage(r.error?.message||'Please try again.');
  return null;
 }
 return r
}
function photo(){
 let src=url();
 if($('photo').getAttribute('src')!==src)$('photo').src=src;
 $('photo').alt=s.product.name+' in '+sel.color+', '+views[sel.view].toLowerCase();
 $('viewname').textContent=views[sel.view];
 for(const p of $('pictures').querySelectorAll('button')){
  const current=p.dataset.view===sel.view;
  p.setAttribute('aria-pressed',String(current));
  const image=p.querySelector('img');let next=url(sel.color,p.dataset.view);
  if(image.getAttribute('src')!==next)image.src=next;
 }
}
function paint(){
 const {product,cart}=s;
 document.querySelector('.name h1').textContent=product.name;
 document.querySelector('.name h1').classList.toggle('longname',product.name.length>11);
 document.querySelector('.breadcrumb b').textContent=product.name;
 document.querySelector('.intro').textContent=product.summary;
 document.title=product.name+' · Field Studies';
 $('price').textContent=money(product.priceCents);
 $('count').textContent=cart.count;
 $('colorname').textContent=sel.color;
 for(let b of $('colors').children)b.setAttribute('aria-pressed',String(sel.color===b.dataset.color));
 if(!$('sizes').children.length)$('sizes').innerHTML=product.sizes.map(z=>'<button data-size="'+z+'">'+z+'</button>').join('');
 for(const b of $('sizes').children){
  const z=b.dataset.size;const qty=variant({color:sel.color,size:z}).stock;
  b.setAttribute('aria-pressed',String(z===sel.size));
  b.setAttribute('aria-label',z+(qty===0?' out of stock':''));
  b.disabled=qty===0;
 }
 const current=variant(sel),qty=cart.items.find(k=>k.color===sel.color&&k.size===sel.size)?.qty||0;
 $('variant').textContent=sel.color+' / '+sel.size;
 $('stock').textContent=current.stock?current.stock+' in stock'+(qty?' · '+qty+' in bag':''):'Out of stock';
 $('stock').classList.toggle('none',current.stock===0);
 $('add').disabled=!current.stock||qty>=current.stock;
 $('add').firstElementChild.textContent=!current.stock?'Out of stock':qty>=current.stock?'All available items in bag':'Add to bag';
 photo()
}
function items(lines,canEdit=false){
 return lines.map((k,i)=>'<div class="cartline"><img src="'+url(k.color,'front')+'" alt=""><div><div class="bar"><h3>'+esc(s.product.name)+'</h3><b>'+money(k.qty*k.priceCents)+'</b></div><small>'+esc(k.color)+' / '+esc(k.size)+' &nbsp;·&nbsp; '+money(k.priceCents)+' each</small>'+
 (canEdit?'<div class="bar" style="margin-top:11px"><div class="stepper"><button aria-label="Decrease quantity" data-change="'+i+'" data-by="-1" '+(k.qty===1||s.cart.stale?'disabled':'')+'>−</button><span>'+k.qty+'</span><button aria-label="Increase quantity" data-change="'+i+'" data-by="1" '+(k.qty>=k.stock||s.cart.stale?'disabled':'')+'>+</button></div><button class="link" data-remove="'+i+'">Remove</button></div>'+(k.qty>k.stock?'<p class="warn">Only '+k.stock+' left.</p>':''):'<p class="small">Quantity '+k.qty+'</p>')+'</div></div>').join('')
}
function showOrder(o){
 const state={paid:'Test payment recorded',cancelled:'Cancelled',pending:'Awaiting test payment'}[o.status];
 const controls=o.status==='pending'?'<button class="primary" data-pay="'+o.id+'">Simulate payment · '+money(o.totalCents)+'</button><button class="secondary" data-cancel="'+o.id+'">Cancel order</button>':'';
 return '<article class="order"><div class="bar"><b>'+o.id+'</b><span class="id '+o.status+'">'+state+'</span></div>'+items(o.items)+'<div class="bar totals"><span>Total</span><strong>'+money(o.totalCents)+'</strong></div>'+controls+'</article>'
}
function options(arr,key){return arr.map(z=>'<option '+(key===z?'selected':'')+'>'+esc(z)+'</option>').join('')}
function renderPanel(which,feedback){
 if(!s)return;
 screen=which;panel.dataset.view=which;
 let title,body='';
 const c=s.cart,p=s.product;
 if(which==='zoom'){
  title=views[sel.view];body='<img src="'+url()+'" alt="'+esc($('photo').alt)+'">';
 }else if(which==='guide'){
  title='Size guide';
  body='<p>Illustrative garment measurements in centimeters. Compare with a jacket laid flat.</p><table><thead><tr><th>Size</th><th>Chest width</th><th>Back length</th></tr></thead><tbody>'+p.sizes.map((z,i)=>'<tr><td>'+z+'</td><td>'+(53+3*i)+'</td><td>'+(65+2*i)+'</td></tr>').join('')+'</tbody></table><button class="secondary" data-next="close">Back to product</button>';
 }else if(which==='bag'){
  title='Shopping bag ('+c.count+')';
  if(!c.count)body='<p>Your bag is empty.</p><button class="secondary" data-next="close">Choose a jacket</button>';
  else body='<p>Local demo. No charges or shipments.</p>'+items(c.items,true)+
  '<div class="bar totals"><span>Total</span><strong>'+money(c.totalCents)+'</strong></div>'+
  (c.stale?'<p class="warn" style="margin-top:18px">The price changed to '+money(p.priceCents)+' per item. Confirm the new total of '+money(totalAtPrice(c))+' before checkout.</p><button class="primary" id="refresh">Accept '+money(totalAtPrice(c))+' total</button>':
    '<button class="primary" id="checkout" '+(c.shortage?'disabled':'')+'>Place demo order</button>')+
  '<button class="secondary" data-next="close">Continue shopping</button>';
 }else if(which.startsWith('order:')){
  const key=which.split(':')[1];title='Demo order';
  const o=s.orders.find(a=>a.id===key);
  body='<p>Test mode. No money changes hands.</p>'+(o?showOrder(o):'<p>Order no longer available.</p>')+'<button class="secondary" data-next="orders">All orders</button><button class="secondary" data-next="close">Back to store</button>';
 }else if(['inventory','orders','copy'].includes(which)){
  title='Store manager';
  body='<div class="tabs"><button data-next="inventory" aria-pressed="'+(which==='inventory')+'">Stock</button><button data-next="copy" aria-pressed="'+(which==='copy')+'">Listing</button><button data-next="orders" aria-pressed="'+(which==='orders')+'">Orders ('+s.orders.length+')</button></div>';
  if(which==='inventory'){
   body+='<h3>'+esc(p.name)+'</h3><p class="small">Local demo · One shared price for all 15 variants</p><form id="cost"><label for="amount">Price in euros</label><input id="amount" type="number" step=".01" min=".01" max="999999.99" value="'+(p.priceCents/100).toFixed(2)+'" required><button class="primary">Update price</button></form><hr style="border:0;border-top:1px solid #d8dbd8;margin:14px 0 18px"><h3>Inventory</h3><form id="inventory"><div class="fields"><div><label for="shade">Color</label><select id="shade">'+options(p.colors,admin.color)+'</select></div><div><label for="fit">Size</label><select id="fit">'+options(p.sizes,admin.size)+'</select></div></div><label for="qty">Available units</label><input id="qty" type="number" min="0" max="9999" step="1" required value="'+variant(admin).stock+'"><button class="secondary">Update stock</button></form><button class="link" data-next="reset">Reset demo data</button>';
  }else if(which==='copy'){
   body+='<p>Edit the name and description in this local sample.</p><form id="copy"><label for="titleText">Product name</label><input id="titleText" maxlength="24" value="'+esc(p.name)+'" required><label for="summaryText">Description</label><textarea id="summaryText" rows="5" maxlength="200" required>'+esc(p.summary)+'</textarea><button class="primary">Save listing</button></form>';
  }else{
   body+='<p>Fictional orders only. Simulating payment records a test status. Cancelling a pending order restores stock.</p>'+(s.orders.length?s.orders.map(showOrder).join(''):'<p>No orders yet.</p>')
  }
 }else if(which==='reset'){
  title='Reset demo data?';body='<p>Remove demo orders, clear the bag and restore the sample price and stock on this server.</p><button class="primary" id="resetDemo">Reset demo</button><button class="secondary" data-next="inventory">Keep current data</button>';
 }
 $('heading').textContent=title;
 $('pbody').innerHTML='<p id="error" role="status" hidden></p>'+body;
 if(!panel.open)panel.showModal();
 panel.scrollTop=0;
 if(feedback)showMessage(feedback,true)
}
$('colors').innerHTML=Object.entries(shades).map(([v,c])=>'<button aria-label="'+v+'" data-color="'+v+'" title="'+v+'"><span style="background:'+c+'"></span></button>').join('');
$('pictures').innerHTML=Object.entries(views).map(([v,label])=>'<button aria-label="'+label+'" data-view="'+v+'"><img alt="" src="'+url(sel.color,v)+'"></button>').join('');
$('pictures').onclick=e=>{let b=e.target.closest('button[data-view]');if(!b)return;sel.view=b.dataset.view;photo()};
$('colors').onclick=e=>{
 const b=e.target.closest('button[data-color]');if(!b||!s)return;
 sel.color=b.dataset.color;paint()
};
$('sizes').onclick=e=>{const b=e.target.closest('button[data-size]');if(!b||b.disabled)return;sel.size=b.dataset.size;paint()};
$('close').onclick=()=>panel.close();
panel.addEventListener('click',e=>{if(e.target===panel&&e.clientX<panel.getBoundingClientRect().left)panel.close()});
$('zoom').onclick=()=>renderPanel('zoom');
$('guide').onclick=()=>renderPanel('guide');
$('bag').onclick=async()=>{if(await request('state'))renderPanel('bag')};
$('manage').onclick=async()=>{if(await request('state')){admin={color:sel.color,size:sel.size};renderPanel('inventory')}};
window.addEventListener('focus',async()=>{if(!panel.open&&s&&!busy)await request('state')});
async function setLine(k,qty){
 let r=await request('cart',{color:k.color,size:k.size,qty,priceCents:s.product.priceCents});
 if(r||s?.cart.stale)renderPanel('bag')
}
$('add').onclick=()=>{
 if(!s||busy)return;
 const q=s.cart.items.find(k=>k.color===sel.color&&k.size===sel.size)?.qty||0;
 setLine(sel,q+1)
};
$('pbody').addEventListener('change',e=>{
 if(!['shade','fit'].includes(e.target.id))return;
 admin={color:$('shade').value,size:$('fit').value};$('qty').value=variant(admin).stock
});
$('pbody').addEventListener('submit',async e=>{
 e.preventDefault();if(busy)return;
 if(e.target.id==='copy'){
  const name=$('titleText').value.trim(),summary=$('summaryText').value.trim();
  if(!name||!summary){showMessage('Enter both a name and a description.');return}
  if(await request('admin/copy',{name,summary}))renderPanel('copy','Listing updated.');
 }else if(e.target.id==='cost'){
  const priceCents=Math.round(Number($('amount').value)*100);
  if(await request('admin/product',{priceCents}))renderPanel('inventory','Price updated to '+money(priceCents)+'.');
 }else if(e.target.id==='inventory'){
  const stock=Number($('qty').value);
  if(await request('admin/stock',{...admin,stock}))renderPanel('inventory','Saved '+stock+' units for '+admin.color+' / '+admin.size+'.')
 }
});
$('pbody').addEventListener('click',async e=>{
 let b=e.target.closest('button');if(!b||b.disabled||busy)return;
 const a=b.dataset;
 if(a.next){if(a.next==='close')panel.close();else renderPanel(a.next);return}
 if(a.change!==undefined||a.remove!==undefined){
  const k=s.cart.items[Number(a.change??a.remove)];
  return setLine(k,a.remove!==undefined?0:k.qty+Number(a.by))
 }
 if(b.id==='refresh'){if(await request('cart/refresh',{priceCents:s.product.priceCents}))renderPanel('bag','New total accepted.');return}
 if(b.id==='checkout'){
  let c=s.cart;
  if(!attempt||attempt.cartVersion!==c.version||attempt.expectedTotalCents!==c.totalCents)attempt={requestId:crypto.randomUUID(),cartVersion:c.version,expectedTotalCents:c.totalCents};
  let r=await request('checkout',attempt);
  if(r){attempt=null;renderPanel('order:'+r.order.id,r.replayed?'Existing order recovered.':'Order saved. Stock reserved.')}
  return
 }
 if(a.pay||a.cancel){
  const id=a.pay||a.cancel;
  if(await request('orders/'+id+(a.pay?'/pay':'/cancel'),{}))renderPanel(screen,a.pay?'Test payment saved. No charge.':'Order cancelled. Stock restored.');
  return
 }
 if(b.id==='resetDemo'){if(await request('reset',{})){attempt=null;renderPanel('inventory','Sample inventory restored.')}}
});
request('state');
