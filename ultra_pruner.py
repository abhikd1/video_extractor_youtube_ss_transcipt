import http.server
import socketserver
import json
import os
import shutil
import webbrowser
from pathlib import Path

# --- CONFIG ---
PORT = 8085

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>ULTRA PRUNER V1</title>
    <style>
        body { font-family: sans-serif; background: #121212; color: white; padding: 20px; }
        .header { position: sticky; top: 0; background: #1e1e1e; padding: 20px; z-index: 1000; border-radius: 10px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #333; margin-bottom: 30px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(400px, 1fr)); gap: 15px; }
        .card { background: #1e1e1e; border: 4px solid transparent; border-radius: 8px; overflow: hidden; cursor: pointer; transition: all 0.1s; position: relative; }
        .card:hover { transform: scale(1.02); background: #252525; }
        .card.selected { border-color: #2ecc71; box-shadow: 0 0 20px rgba(46, 204, 113, 0.4); }
        .card.selected::after { content: '✓'; position: absolute; top: 10px; right: 10px; background: #2ecc71; color: white; width: 30px; height: 30px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: bold; }
        img { width: 100%; display: block; border-bottom: 1px solid #333; }
        .info { padding: 8px; font-size: 12px; color: #888; text-align: center; }
        .btn { padding: 12px 25px; border: none; border-radius: 5px; font-weight: bold; cursor: pointer; transition: 0.2s; }
        .btn-keep { background: #2ecc71; color: white; }
        .btn-keep:hover { background: #27ae60; }
        .btn-red { background: #e74c3c; color: white; margin-left: 10px; }
        .stats { font-size: 14px; }
        #toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); background: #2ecc71; color: white; padding: 15px 30px; border-radius: 50px; display: none; z-index: 2000; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <div class="stats">
            <span id="label-num">0</span> selected / <span id="label-total">0</span> total
            <div style="font-size: 10px; color: #555; margin-top: 5px;">Hotkeys: [A] Select All | [N] Select None</div>
        </div>
        <div>
            <button class="btn btn-keep" onclick="process('keep')">KEEP SELECTED & DELETE OTHERS</button>
            <button class="btn btn-red" onclick="process('delete')">DELETE SELECTED & KEEP OTHERS</button>
        </div>
    </div>

    <div id="grid" class="grid"></div>
    <div id="toast">PRUNING COMPLETE!</div>

    <script>
        const imageNames = {{IMAGES_JSON}};
        const targetDir = "{{TARGET_DIR}}";
        let selected = new Set();

        const grid = document.getElementById('grid');
        document.getElementById('label-total').innerText = imageNames.length;

        imageNames.forEach(name => {
            const card = document.createElement('div');
            card.className = 'card';
            card.innerHTML = `<img src="/img/${name}"><div class="info">${name}</div>`;
            card.onclick = () => {
                if (selected.has(name)) {
                    selected.delete(name);
                    card.classList.remove('selected');
                } else {
                    selected.add(name);
                    card.classList.add('selected');
                }
                document.getElementById('label-num').innerText = selected.size;
            };
            grid.appendChild(card);
        });

        async function process(action) {
            if (selected.size === 0) {
                alert("Please select at least one slide.");
                return;
            }
            
            const payload = {
                action: action,
                selected: Array.from(selected),
                target: targetDir
            };

            const resp = await fetch('/apply', {
                method: 'POST',
                body: JSON.stringify(payload)
            });

            if (resp.ok) {
                document.getElementById('toast').style.display = 'block';
                setTimeout(() => window.close(), 2000);
            }
        }

        window.onkeydown = (e) => {
            if (e.key.toLowerCase() === 'a') {
                imageNames.forEach(n => selected.add(n));
                document.querySelectorAll('.card').forEach(c => c.classList.add('selected'));
            }
            if (e.key.toLowerCase() === 'n') {
                selected.clear();
                document.querySelectorAll('.card').forEach(c => c.classList.remove('selected'));
            }
            document.getElementById('label-num').innerText = selected.size;
        };
    </script>
</body>
</html>
"""

class UltraHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args): return # Silent

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            
            target = Path(self.server.parent.target_dir)
            images = [f.name for f in sorted(target.glob("*.png"))]
            
            html = HTML_TEMPLATE.replace("{{IMAGES_JSON}}", json.dumps(images))
            html = html.replace("{{TARGET_DIR}}", str(target).replace("\\", "\\\\"))
            self.wfile.write(html.encode())
            return

        if self.path.startswith("/img/"):
            fname = self.path[5:]
            fpath = Path(self.server.parent.target_dir) / fname
            if fpath.exists():
                self.send_response(200)
                self.send_header("Content-type", "image/png")
                self.end_headers()
                with open(fpath, "rb") as f:
                    self.wfile.write(f.read())
            return

    def do_POST(self):
        if self.path == "/apply":
            content_length = int(self.headers['Content-Length'])
            data = json.loads(self.rfile.read(content_length))
            
            action = data['action']
            selected_names = set(data['selected'])
            target_dir = Path(data['target'])
            
            final_clean = target_dir.parent / "final_clean"
            trash = target_dir.parent / "trash"
            
            if final_clean.exists(): shutil.rmtree(final_clean)
            final_clean.mkdir(parents=True)
            trash.mkdir(exist_ok=True)
            
            all_files = list(target_dir.glob("*.png"))
            for f in all_files:
                is_selected = f.name in selected_names
                keep = is_selected if action == 'keep' else not is_selected
                
                if keep:
                    shutil.copy2(f, final_clean / f.name)
                else:
                    shutil.move(f, trash / f.name)
            
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
            # Kill server
            import threading
            threading.Timer(1, self.server.parent.shutdown).start()

def launch(path):
    print(f"[ULTRA PRUNER] Scanning: {path}")
    httpd = socketserver.TCPServer(("", PORT), UltraHandler)
    httpd.target_dir = path
    # Handle both Python 3.12+ and older where target_dir might need to be on server not httpd
    class ServerWrapper:
        def __init__(self, srv, p):
            self.parent = srv
            self.target_dir = p
        def shutdown(self):
            self.parent.shutdown()

    httpd.parent = ServerWrapper(httpd, path)
    
    print(f"[ULTRA PRUNER] Running at http://localhost:{PORT}")
    webbrowser.open(f"http://localhost:{PORT}")
    httpd.serve_forever()

if __name__ == "__main__":
    import sys
    path = "runs/yMx69eH9R-s/frames/final"
    if len(sys.argv) > 1: path = sys.argv[1]
    launch(path)
