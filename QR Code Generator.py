import threading
import time
import webbrowser
from flask import Flask, request, send_file, render_template_string
import qrcode
from io import BytesIO

app = Flask(__name__)

INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>QR Code Generator</title>
  <style>
    :root { --bg-color: #fafafa; --text-color: #333; --accent-color: #007bff; --surface: #fff; --shadow: rgba(0,0,0,0.1); }
    body.dark { --bg-color: #121212; --text-color: #eee; --surface: #1e1e1e; --shadow: rgba(0,0,0,0.5); }
    body { margin:0; padding:0; font-family:'Segoe UI',sans-serif; background:var(--bg-color); color:var(--text-color); height:100vh; display:flex; flex-direction:column; overflow:hidden; transition:background .3s,color .3s; }
    #bg-canvas { position:fixed; top:0;left:0; width:100%;height:100%; z-index:-1; pointer-events: none; }
    header { position:relative; padding:1rem; background:var(--surface); box-shadow:0 2px 4px var(--shadow); display:flex; justify-content:space-between; align-items:center; z-index:1; }
    #settings-btn { background:none;border:none;font-size:1.5rem;cursor:pointer;color:var(--text-color); }
    #settings-btn:hover { color:var(--accent-color); }
    .settings-overlay { position:fixed; top:0; left:0; width:100vw; height:100vh; background:rgba(0,0,0,0.5); display:none; align-items:center; justify-content:center; z-index:1000; }
    .settings-overlay.open { display:flex; }
    .settings-modal { background:var(--surface); border-radius:12px; box-shadow:0 8px 32px var(--shadow); padding:2rem; width:320px; max-width:90vw; position:relative; animation:modalSlide 0.2s ease-out; }
    .settings-modal h3 { margin:0 0 1.5rem 0; color:var(--text-color); text-align:center; }
    .settings-modal .close-btn { position:absolute; top:10px; right:15px; background:none; border:none; font-size:1.5rem; cursor:pointer; color:var(--text-color); opacity:0.7; }
    .settings-modal .close-btn:hover { opacity:1; color:var(--accent-color); }
    @keyframes modalSlide { from { transform:scale(0.9); opacity:0; } to { transform:scale(1); opacity:1; } }
    main { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:2rem; z-index:1; }
    #form { display:flex; gap:.5rem; flex-wrap:wrap; justify-content:center; }
    input[type=text] { padding:.75rem; font-size:1rem; width:320px; border:1px solid #ccc; border-radius:4px; transition:border .3s; }
    input[type=text]:focus { border-color:var(--accent-color); outline:none; }
    .generate-btn { padding:.75rem 1.25rem; font-size:1rem; background:var(--accent-color); color:#fff; border:none; border-radius:4px; cursor:pointer; transition:opacity .3s; }
    .generate-btn:hover { opacity:.9; }
    .group { display:flex; justify-content:space-between; align-items:center; gap: 0.5rem; }
    .group input, .group select { cursor:pointer; }
    select { flex:1; padding:.25rem; border:1px solid #ccc; border-radius:4px; }
  </style>
</head>
<body>
  <canvas id="bg-canvas"></canvas>
  <header>
    <h2>QR Code Generator</h2>
    <button id="settings-btn" aria-label="Settings">⚙️</button>
  </header>
  
  <!-- Settings Modal Overlay -->
  <div id="settings-overlay" class="settings-overlay">
    <div class="settings-modal">
      <button class="close-btn" aria-label="Close">&times;</button>
      <h3>Settings</h3>
      <div class="group"><label for="theme-toggle">Dark Mode</label><input type="checkbox" id="theme-toggle" /></div>
      <div class="group"><label for="accent-picker">Accent Color</label><input type="color" id="accent-picker" value="#007bff" /></div>
      <div class="group"><label for="bg-select">Background</label><select id="bg-select"><option value="none">None</option><option value="matrix">Matrix</option><option value="snow">Snow</option><option value="custom">Custom</option></select></div>
      <div class="group" id="custom-url-group" style="display:none;"><label for="custom-url">Background URL</label><input type="text" id="custom-url" placeholder="https://..." /></div>
    </div>
  </div>
  </header>
  <main>
    <div id="form"><input id="text" type="text" placeholder="Enter text or URL…" /><button class="generate-btn" onclick="generate()">Generate</button></div>
    <div id="qr"></div>
  </main>
  <script>
    // Safe storage wrapper that falls back to memory storage
    const storage = (() => {
      let memoryStore = {};
      let useLocalStorage = true;
      
      // Test localStorage availability
      try {
        localStorage.setItem('__test__', 'test');
        localStorage.removeItem('__test__');
      } catch(e) {
        useLocalStorage = false;
        console.warn('localStorage not available, using memory storage');
      }
      
      return {
        getItem: (key) => {
          try {
            return useLocalStorage ? localStorage.getItem(key) : memoryStore[key] || null;
          } catch(e) {
            return memoryStore[key] || null;
          }
        },
        setItem: (key, value) => {
          try {
            if (useLocalStorage) {
              localStorage.setItem(key, value);
            } else {
              memoryStore[key] = value;
            }
          } catch(e) {
            memoryStore[key] = value;
          }
        }
      };
    })();

    const body = document.body;
    const btn = document.getElementById('settings-btn');
    const overlay = document.getElementById('settings-overlay');
    const modal = overlay.querySelector('.settings-modal');
    const closeBtn = overlay.querySelector('.close-btn');

    // Open settings modal
    btn.addEventListener('click', e => {
      e.stopPropagation();
      overlay.classList.add('open');
    });
    
    // Close modal when clicking close button
    closeBtn.addEventListener('click', () => {
      overlay.classList.remove('open');
    });
    
    // Close modal when clicking overlay background
    overlay.addEventListener('click', e => {
      if (e.target === overlay) {
        overlay.classList.remove('open');
      }
    });
    
    // Prevent modal from closing when clicking inside it
    modal.addEventListener('click', e => e.stopPropagation());
    
    // Close modal with Escape key
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && overlay.classList.contains('open')) {
        overlay.classList.remove('open');
      }
    });

    const theme = document.getElementById('theme-toggle');
    const accent = document.getElementById('accent-picker');
    const bgSelect = document.getElementById('bg-select');
    const customGroup = document.getElementById('custom-url-group');
    const customUrl = document.getElementById('custom-url');
    const canvas = document.getElementById('bg-canvas');
    const ctx = canvas.getContext('2d');
    let anim;

    function resize() { 
      canvas.width = window.innerWidth; 
      canvas.height = window.innerHeight; 
    }
    window.addEventListener('resize', resize);

    function matrix() {
      cancelAnimationFrame(anim);
      resize();
      const size = 16, cols = Math.floor(canvas.width/size);
      let drops = Array(cols).fill(1);
      (function draw() {
        ctx.fillStyle='rgba(0,0,0,0.05)';
        ctx.fillRect(0,0,canvas.width,canvas.height);
        ctx.fillStyle='#0F0';
        ctx.font=size+'px monospace';
        drops.forEach((d,i)=>{
          const t=String.fromCharCode(0x30A0+Math.random()*96);
          ctx.fillText(t, i*size, d*size);
          drops[i] = d*size>canvas.height && Math.random()>0.975 ? 1 : d+1;
        });
        anim = requestAnimationFrame(draw);
      })();
    }

    function snow() {
      cancelAnimationFrame(anim);
      resize();
      let flakes = Array(100).fill().map(_=>({x:Math.random()*canvas.width, y:Math.random()*canvas.height, r:Math.random()*3+1, d:Math.random()*2}));
      (function draw(){
        ctx.clearRect(0,0,canvas.width,canvas.height);
        ctx.fillStyle='rgba(255,255,255,0.8)';
        ctx.beginPath();
        flakes.forEach(f=>{ ctx.moveTo(f.x,f.y); ctx.arc(f.x,f.y,f.r,0,2*Math.PI); });
        ctx.fill();
        flakes.forEach(f=>{ f.y += f.d*f.d + 1; if(f.y>canvas.height) f.y = -f.r; });
        anim = requestAnimationFrame(draw);
      })();
    }

    function noneBg() { 
      cancelAnimationFrame(anim); 
      body.style.backgroundImage='none'; 
    }
    
    function customBg() { 
      cancelAnimationFrame(anim); 
      const url = customUrl.value.trim();
      if (url) {
        body.style.backgroundImage = `url('${url}')`;
        body.style.backgroundSize='cover';
        body.style.backgroundPosition='center';
        body.style.backgroundRepeat='no-repeat';
      }
    }

    function apply() {
      try {
        body.classList.toggle('dark', storage.getItem('dark')==='1');
        theme.checked = storage.getItem('dark')==='1';
        accent.value = storage.getItem('accent') || '#007bff';
        document.documentElement.style.setProperty('--accent-color', accent.value);
        
        const b = storage.getItem('bg') || 'none';
        bgSelect.value = b;
        customGroup.style.display = b==='custom' ? 'flex' : 'none';
        
        if (b==='custom') {
          const savedUrl = storage.getItem('custom');
          if (savedUrl) customUrl.value = savedUrl;
        }
        
        if(b==='matrix') matrix();
        else if(b==='snow') snow();
        else if(b==='custom') customBg();
        else noneBg();
      } catch(e) {
        console.error('Error applying settings:', e);
      }
    }

    theme.addEventListener('change', () => { 
      storage.setItem('dark', theme.checked?'1':'0'); 
      apply(); 
    });
    
    accent.addEventListener('input', () => { 
      storage.setItem('accent', accent.value); 
      apply(); 
    });
    
    bgSelect.addEventListener('change', () => { 
      storage.setItem('bg', bgSelect.value); 
      apply(); 
    });
    
    customUrl.addEventListener('change', () => { 
      if(bgSelect.value==='custom') { 
        storage.setItem('custom', customUrl.value); 
        apply(); 
      }
    });

    // Initialize
    resize(); 
    apply();

    async function generate() {
      const t = document.getElementById('text').value.trim();
      if(!t) {
        alert('Enter text!');
        return;
      }
      
      try {
        const res = await fetch('/generate', { 
          method:'POST', 
          headers:{'Content-Type':'application/json'}, 
          body:JSON.stringify({data:t}) 
        });
        
        if(!res.ok) {
          alert('Error generating QR code');
          return;
        }
        
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        document.getElementById('qr').innerHTML = `<img src="${url}" alt="Generated QR Code" style="max-width:100%; height:auto;"/>`;
      } catch(e) {
        console.error('Error:', e);
        alert('Error generating QR code');
      }
    }

    // Allow Enter key to generate QR code
    document.getElementById('text').addEventListener('keypress', function(e) {
      if (e.key === 'Enter') {
        generate();
      }
    });
  </script>
</body>
</html>
"""

@app.route('/')
def index(): 
    return render_template_string(INDEX_HTML)

@app.route('/generate', methods=['POST'])
def generate_qr():
    try:
        data = request.get_json()
        if not data or 'data' not in data:
            return "Missing data", 400
            
        text = data.get('data', '').strip()
        if not text:
            return "Empty data", 400
            
        qr = qrcode.QRCode(
            version=1, 
            error_correction=qrcode.constants.ERROR_CORRECT_M, 
            box_size=10, 
            border=4
        )
        qr.add_data(text)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buf = BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        print(f"Error generating QR code: {e}")
        return "Internal server error", 500

if __name__=='__main__':
    threading.Thread(
        target=lambda: (time.sleep(1), webbrowser.open("http://127.0.0.1:5000")),
        daemon=True
    ).start()
    app.run(debug=True, use_reloader=False)