for (const name of ['title','idea']) {
  const input = document.querySelector('[name="'+name+'"]');
  const count = () => {
    document.getElementById(name).textContent = input.value.length.toLocaleString('en-CA') + ' / ' + input.maxLength.toLocaleString('en-CA');
  };
  input.addEventListener('input',count);
  count();
}
const upload = document.querySelector('[type=file]');
upload.addEventListener('change', () => {
  const files = Array.from(upload.files);
  const mb = 1024 ** 2;
  const valid = files.length <= 6 && files.every(f => f.size <= 5*mb) && files.reduce((n,f)=>n+f.size,0) <= 20*mb;
  upload.setCustomValidity(valid ? '' : document.getElementById('limits').textContent);
  upload.reportValidity();
});
document.querySelector('a[href="#about"]').onclick = () => { document.getElementById('about').open = true; };
