
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]+'/'+process.argv[3]+'.html',{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
await p.pdf({path:process.argv[2]+'/'+process.argv[3]+'.pdf',format:'A4',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,
headerTemplate:'<div></div>',footerTemplate:'<div style="font-family:Arial;font-size:7.5px;color:#8A847D;width:100%;padding:0 20mm;display:flex;justify-content:space-between"><span>'+process.argv[4]+'</span><span class="pageNumber"></span></div>'});
await b.close();})();