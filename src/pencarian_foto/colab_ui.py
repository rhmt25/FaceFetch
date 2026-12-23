"""Grid interaktif Colab yang menunggu konfirmasi pengguna."""

import base64
import io
import json


_GRID = r"""
(function(cards, mode, labels) {
  return new Promise(function(resolve) {
    const root = document.createElement('div');
    root.style.cssText = 'font:14px sans-serif;padding:12px;color:var(--colab-primary-text-color,#222)';
    (document.querySelector('#output-area') || document.body).appendChild(root);
    const controls = [];
    function button(text, action) {
      const b = document.createElement('button');
      b.textContent = text;
      b.style.cssText = 'padding:8px 12px;margin:4px;cursor:pointer';
      b.onclick = action;
      root.appendChild(b);
      return b;
    }
    function finish(value) {
      root.querySelectorAll('button,input,select').forEach(x => x.disabled = true);
      resolve(value);
    }
    if (mode === 'reference') {
      button('Pilih semua', () => controls.forEach(c => c.check.checked = true));
      button('Kosongkan pilihan', () => controls.forEach(c => c.check.checked = false));
    }
    const grid = document.createElement('div');
    grid.style.cssText = 'display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:10px 0';
    root.appendChild(grid);
    cards.forEach(card => {
      const tile = document.createElement('div');
      tile.style.cssText = 'border:1px solid #aaa;border-radius:8px;padding:8px;overflow-wrap:anywhere';
      const img = document.createElement('img');
      if (card.image) img.src = card.image; else img.style.display = 'none';
      img.style.cssText = 'width:100%;height:135px;object-fit:contain;background:#eee';
      tile.appendChild(img);
      const title = document.createElement('div');
      title.textContent = card.title;
      title.style.cssText = 'font-weight:bold;margin:5px 0';
      tile.appendChild(title);
      const control = {id:card.id};
      if (mode === 'reference') {
        const line = document.createElement('label');
        const check = document.createElement('input');
        check.type = 'checkbox'; check.checked = true;
        line.append(check, document.createTextNode(' Gunakan wajah'));
        tile.appendChild(line); control.check = check;
        const select = document.createElement('select');
        select.style.cssText = 'display:block;width:100%;padding:5px;margin-top:5px';
        labels.forEach(label => {
          const opt = document.createElement('option');
          opt.value = label; opt.textContent = 'Identitas ' + label; select.appendChild(opt);
        });
        select.value = card.label;
        tile.appendChild(select); control.select = select;
      } else {
        control.checks = {};
        labels.forEach(label => {
          const line = document.createElement('label');
          line.style.display = 'block';
          const check = document.createElement('input');
          check.type = 'checkbox'; check.checked = card.labels.includes(label);
          line.append(check, document.createTextNode(' ' + label));
          tile.appendChild(line); control.checks[label] = check;
        });
      }
      controls.push(control); grid.appendChild(tile);
    });
    function values() {
      const result = {};
      controls.forEach(c => {
        if (mode === 'reference') {
          if (c.check.checked) result[c.id] = c.select.value;
        } else result[c.id] = labels.filter(label => c.checks[label].checked);
      });
      return result;
    }
    const message = document.createElement('div');
    root.appendChild(message);
    button(mode === 'reference' ? 'Gunakan wajah terpilih' :
      mode === 'review_last' ? 'Simpan dan salin ke Drive' : 'Simpan halaman', () => {
      const result = values();
      if (mode === 'reference' && !Object.keys(result).length) {
        message.textContent = 'Pilih minimal satu wajah.'; return;
      }
      finish({values:result, all:false});
    });
    if (mode === 'review') button('Terima semua dan salin ke Drive', () => finish({values:values(), all:true}));
    button('Batalkan', () => finish(null));
    if (typeof google !== 'undefined' && google.colab && google.colab.output) {
      const resize = () => google.colab.output.setIframeHeight(document.documentElement.scrollHeight, true);
      if (typeof ResizeObserver !== 'undefined') new ResizeObserver(resize).observe(root);
      resize();
    }
  });
})
"""


def image_url(image):
    image = image.copy()
    image.thumbnail((220, 180))
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def grid(cards, mode, labels):
    from google.colab.output import eval_js
    args = ",".join(json.dumps(x, ensure_ascii=True) for x in (cards, mode, labels))
    return eval_js(_GRID + "(" + args + ")")


def pick_references(drive, candidates):
    from .images import decode
    from .multi import group_label
    labels = [group_label(i) for i in range(len(candidates))]
    cards, image, current = [], None, None
    for face in candidates:
        if face["file_id"] != current:
            current = face["file_id"]
            image = decode(drive.read(current))
        x1, y1, x2, y2 = face["box"]
        pad = .2 * max(x2 - x1, y2 - y1)
        crop = image.crop((max(0, int(x1 - pad)), max(0, int(y1 - pad)),
                           min(image.width, int(x2 + pad)), min(image.height, int(y2 + pad))))
        cards.append({"id": str(face["number"]), "title": f"Wajah #{face['number']}",
                      "image": image_url(crop), "label": face["suggested"]})
    result = grid(cards, "reference", labels)
    return result["values"] if result else None


def review_multi(drive, session, rows):
    from .images import decode
    from .pipeline import latest, now
    labels = session.manifest["config"]["labels"]
    saved = latest(session.records("multi_review"), "id")
    threshold = session.manifest["config"]["threshold"]
    candidates = {i: r for i, r in rows.items() if r["status"] == "done" and
                  (r["labels"] or any(f["score"] >= threshold - .1 for f in r["faces"]))}
    selection = {}
    pending = []
    for ident, row in sorted(candidates.items()):
        old = saved.get(ident)
        if old and old["revision"] == row["revision"]:
            selection[ident] = old["labels"]
        else:
            pending.append(ident)
    for start in range(0, len(pending), 16):
        page = pending[start:start + 16]
        cards = []
        for ident in page:
            row = rows[ident]
            try:
                image = image_url(decode(drive.read(ident)))
            except Exception:
                image = None
            cards.append({"id": ident, "title": row["name"], "labels": row["labels"], "image": image})
        print(f"Periksa hasil {start + 1}–{min(start + 16, len(pending))} dari {len(pending)}.")
        result = grid(cards, "review_last" if start + 16 >= len(pending) else "review", labels)
        if result is None:
            return None
        updates = []
        for ident, groups in result["values"].items():
            selection[ident] = groups
            updates.append({"id": ident, "labels": groups, "revision": rows[ident]["revision"], "recorded": now()})
        session.save("multi_review", updates)
        if result["all"]:
            remaining = pending[start + 16:]
            updates = []
            for ident in remaining:
                selection[ident] = rows[ident]["labels"]
                updates.append({"id": ident, "labels": selection[ident], "revision": rows[ident]["revision"],
                                "recorded": now()})
            session.save("multi_review", updates)
            break
    if not pending and selection:
        if grid([], "review_last", labels) is None:
            return None
    return selection
