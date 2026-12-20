/* SmClips PC: quita los emojis de la interfaz clásica (los iconos de la app nueva son de línea). */
(function(){
  var re=/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B50}\u{2B55}\u{231A}-\u{23FF}\u{2190}-\u{21FF}️‍]/gu;
  function fix(s){return s.replace(re,"").replace(/^\s{2,}/,"")}
  function clean(n){
    if(n.nodeType===3){var v=n.nodeValue;if(v&&/[^\x00- ]/.test(v)){var w=fix(v);if(w!==v)n.nodeValue=w}return}
    if(n.nodeType!==1)return;var t=n.tagName;if(t==="SCRIPT"||t==="STYLE"||t==="TEXTAREA"||t==="INPUT"||n.isContentEditable)return;
    ["title","placeholder","aria-label"].forEach(function(a){var x=n.getAttribute&&n.getAttribute(a);if(x){var y=fix(x);if(y!==x)n.setAttribute(a,y)}});
    for(var c=n.firstChild;c;c=c.nextSibling)clean(c)
  }
  function go(){clean(document.body);new MutationObserver(function(ms){ms.forEach(function(m){if(m.type==="characterData")clean(m.target);m.addedNodes&&m.addedNodes.forEach(clean)})}).observe(document.body,{childList:true,subtree:true,characterData:true})}
  if(document.body)go();else document.addEventListener("DOMContentLoaded",go)
})();
