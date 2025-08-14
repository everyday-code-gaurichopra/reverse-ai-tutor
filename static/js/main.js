
document.addEventListener('mousemove', (e)=>{
  const bg = document.querySelector('.hero-bg'); if(!bg) return;
  const amtX = (e.clientX / window.innerWidth - .5) * 8;
  const amtY = (e.clientY / window.innerHeight - .5) * 8;
  bg.style.transform = `translate(${amtX}px, ${amtY}px) scale(1.02)`;
});
