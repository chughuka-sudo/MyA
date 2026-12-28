const API_BASE = "";
const views = ["overview","agents","tasks","chat","memory","settings"];
const labels = {overview:"Обзор",agents:"Агенты",tasks:"Задачи",chat:"Общий чат",memory:"Память и журнал",settings:"Настройки"};
const sidebar = document.querySelector("#sidebar");
const scrim = document.querySelector("#scrim");
const crumb = document.querySelector("#crumb");
function navigate(name){
  if(!views.includes(name)) return;
  document.querySelectorAll(".view").forEach(v=>v.classList.toggle("active-view",v.id==="view-"+name));
  document.querySelectorAll(".nav-item[data-view]").forEach(b=>b.classList.toggle("active",b.dataset.view===name));
  crumb.textContent=labels[name];
  sidebar.classList.remove("open");scrim.classList.remove("show");
  window.scrollTo({top:0,behavior:"smooth"});
}
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.view)));
document.querySelectorAll("[data-goto]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.goto)));
document.querySelectorAll("[data-agent]").forEach(b=>b.addEventListener("click",()=>navigate("agents")));
document.querySelector("#menu").addEventListener("click",()=>{sidebar.classList.toggle("open");scrim.classList.toggle("show")});
scrim.addEventListener("click",()=>{sidebar.classList.remove("open");scrim.classList.remove("show")});

const messages=document.querySelector("#messages");
const form=document.querySelector("#chat-form");
const promptInput=document.querySelector("#prompt");
const connection=document.querySelector("#connection");
function addMessage(role,text,label){
 const node=document.createElement("div");node.className="message "+role;
 const title=document.createElement("span");title.className="message-label";title.textContent=label||(role==="user"?"ВЫ":"AI FAMILY");
 const body=document.createElement("p");body.textContent=text;node.append(title,body);messages.append(node);messages.scrollTop=messages.scrollHeight;
}
form.addEventListener("submit",async e=>{
 e.preventDefault();const text=promptInput.value.trim();if(!text)return;
 addMessage("user",text,"ВЫ");promptInput.value="";
 if(!API_BASE){addMessage("system","Сообщение отображено только в этом окне. Backend не подключён, поэтому агенты его не получают.","СИСТЕМА");return;}
 const button=form.querySelector("button");button.disabled=true;connection.textContent="SENDING";
 try{const r=await fetch(API_BASE.replace(/\/$/,"")+"/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text})});if(!r.ok)throw new Error("HTTP "+r.status);const data=await r.json();addMessage("system",data.reply||data.message||"Пустой ответ","AI FAMILY");connection.textContent="CONNECTED";}
 catch(err){addMessage("system","Не удалось связаться с backend. Проверьте сервер и адрес API.","ОШИБКА");connection.textContent="CONNECTION ERROR";}
 finally{button.disabled=false;}
});
if("serviceWorker" in navigator && location.protocol.startsWith("http"))window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(()=>{}));