(function(){
  try{var t=localStorage.getItem('docs-theme');if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t);}catch(e){}
  document.addEventListener('DOMContentLoaded',function(){
    var b=document.querySelector('.theme-btn'); if(!b) return;
    b.addEventListener('click',function(){
      var cur=document.documentElement.getAttribute('data-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
      var nx=cur==='dark'?'light':'dark'; document.documentElement.setAttribute('data-theme',nx);
      try{localStorage.setItem('docs-theme',nx);}catch(e){}
    });
  });
})();
