
const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]+'/Propuesta_Beristain_Asociados.html',{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
await p.pdf({path:process.argv[2]+'/Propuesta_Beristain_Asociados.pdf',format:'A4',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,
headerTemplate:'<div></div>',footerTemplate:'<div style="font-family:Arial;font-size:7.5px;color:#8A847D;width:100%;padding:0 20mm;display:flex;justify-content:space-between"><span>Beristain + Asociados · Propuesta de nuevo sitio web · Confidencial</span><span class="pageNumber"></span></div>'});
await b.close();})();