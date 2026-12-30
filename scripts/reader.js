const requested=new URLSearchParams(location.search).get("lesson"),current=Object.hasOwn(pages,requested)?requested:"index.html",main=document.querySelector('main'),nav=document.querySelector('nav'),keys=Object.keys(pages),index=keys.indexOf(current);
document.title=labels[current]+' · Python for Animal Science';
main.innerHTML=pages[current];
if(current!=='index.html'){let f=document.createElement("footer");for(let key of [keys[index-1],keys[index+1]])if(key){let a=document.createElement('a');a.textContent=(key===keys[index-1]?'← ':'Next · ')+labels[key];a.href=key;f.append(a)}main.append(f)}
for(const a of main.querySelectorAll('a[href]')){let link=a.getAttribute("href").replace(/^\.\//,'').replace(/\.qmd(?=#|$)/,'.html');if(Object.hasOwn(pages,link.split('#')[0]))a.href='?lesson='+link;else if(link.startsWith("downloads/")){let name=link.split('/').pop();if(downloads[name]){a.href='data:application/octet-stream;base64,'+downloads[name];a.download=name}}else if(link.startsWith('https:')) {a.target='_blank';a.rel='noopener'}}
let selected=nav.querySelector('[href="?lesson='+current+'"]');selected.setAttribute("aria-current","page");nav.scrollTop=selected.offsetTop-70;nav.scrollLeft=selected.offsetLeft-30;
document.querySelector('input').oninput=e=>{let q=e.target.value.toLowerCase();for(let a of nav.children)a.hidden=!a.textContent.toLowerCase().includes(q);nav.scrollTop=0};
if(location.hash)window.addEventListener("load",()=>document.getElementById(location.hash.slice(1))?.scrollIntoView());
