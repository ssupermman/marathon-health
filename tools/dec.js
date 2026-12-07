// 사용: node dec.js <비밀번호> <vault.json> <출력 JSON>
const fs=require('fs'),{webcrypto:c}=require('crypto');
(async()=>{const [pw,inp,out]=process.argv.slice(2);const v=JSON.parse(fs.readFileSync(inp,'utf8'));
const b=s=>Uint8Array.from(Buffer.from(s,'base64'));
const km=await c.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveKey']);
const key=await c.subtle.deriveKey({name:'PBKDF2',salt:b(v.salt),iterations:v.iter,hash:'SHA-256'},km,{name:'AES-GCM',length:256},false,['decrypt']);
const pt=await c.subtle.decrypt({name:'AES-GCM',iv:b(v.iv)},key,b(v.ct));fs.writeFileSync(out,Buffer.from(pt));})().catch(e=>{console.error('복호화 실패:',e.message);process.exit(1)});
