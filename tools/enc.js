// 사용: node enc.js <비밀번호> <입력 JSON> <출력 vault.json>
const fs=require('fs'),{webcrypto:c}=require('crypto');
(async()=>{const [pw,inp,out]=process.argv.slice(2);const iter=600000;
const salt=c.getRandomValues(new Uint8Array(16)),iv=c.getRandomValues(new Uint8Array(12));
const km=await c.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveKey']);
const key=await c.subtle.deriveKey({name:'PBKDF2',salt,iterations:iter,hash:'SHA-256'},km,{name:'AES-GCM',length:256},false,['encrypt']);
const ct=new Uint8Array(await c.subtle.encrypt({name:'AES-GCM',iv},key,fs.readFileSync(inp)));
const b=u=>Buffer.from(u).toString('base64');
fs.writeFileSync(out,JSON.stringify({v:1,iter,salt:b(salt),iv:b(iv),ct:b(ct)}));})();
