import re, sqlite3
from flask import Flask, request, render_template_string
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)  # IP asli pengunjung di belakang Render
KATEGORI = ["Penipuan", "Judi online", "Pinjol / penagih", "Telemarketing", "Spam lain"]

def db():
    c = sqlite3.connect("spam.db")
    c.execute("CREATE TABLE IF NOT EXISTS laporan(nomor TEXT, kategori TEXT, pelapor TEXT, "
              "UNIQUE(nomor, pelapor))")
    return c

def rapikan(n):
    n = re.sub(r"[^\d+]", "", n)
    if n.startswith("0"):
        n = "+62" + n[1:]
    elif n.startswith("62"):
        n = "+" + n
    return n if re.fullmatch(r"\+\d{8,15}", n) else None

HTML = """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cek Nomor Spam</title>
<style>body{font-family:sans-serif;max-width:420px;margin:auto;padding:16px}
input,select,button{width:100%;padding:12px;margin:4px 0;font-size:16px;box-sizing:border-box}</style>
<h2>Cek Nomor Spam</h2>
<form method="post">
<input name="nomor" type="tel" placeholder="08xxxxxxxxxx" value="{{nomor}}" required>
<button name="aksi" value="cek">Cek</button>
<select name="kategori">{% for k in kategori %}<option>{{k}}</option>{% endfor %}</select>
<button name="aksi" value="lapor">Laporkan</button>
</form>
<p>{{pesan}}</p>
<ul>{% for k, j in hasil %}<li>{{k}}: {{j}} laporan</li>{% endfor %}</ul>
<small>Data dari laporan pengguna, belum diverifikasi.</small>"""

@app.route("/", methods=["GET", "POST"])
def index():
    pesan, hasil, nomor = "", [], ""
    if request.method == "POST":
        nomor = request.form.get("nomor", "")
        n = rapikan(nomor)
        if not n:
            pesan = "Nomor tidak valid."
        else:
            c = db()
            if request.form.get("aksi") == "lapor" and request.form.get("kategori") in KATEGORI:
                c.execute("INSERT OR REPLACE INTO laporan VALUES(?,?,?)",
                          (n, request.form["kategori"], request.remote_addr))
                c.commit()
            hasil = c.execute("SELECT kategori, COUNT(*) FROM laporan WHERE nomor=? "
                              "GROUP BY kategori ORDER BY 2 DESC", (n,)).fetchall()
            c.close()
            pesan = f"Hasil untuk {n}:" if hasil else f"Belum ada laporan untuk {n}."
    return render_template_string(HTML, pesan=pesan, hasil=hasil, nomor=nomor, kategori=KATEGORI)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
