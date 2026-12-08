import csv
import json
import tkinter as tk
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk
from core.modele import Coala, Piesa
from core.optimizator import OptimizatorDebitare


PROFILURI = {"Fără": (0, 0), "│": (1, 0), "║": (2, 0), "─": (0, 1),
             "═": (0, 2), "└": (1, 1), "⊐": (1, 2), "⊔": (2, 1), "□": (2, 2)}
CAMPURI_COALA = ("lungime", "latime", "grosime_panza", "margine_tivire")
CAMPURI_PIESA = ("nume", "lungime", "latime", "cantitate", "permite_rotatie",
                 "cant_lungime", "cant_latime", "laturi_cant_l", "laturi_cant_w")


def date_obiect(obiect, campuri):
    return {camp: getattr(obiect, camp) for camp in campuri}


def schita(coala, pagina, dimensiuni):
    w, h = dimensiuni
    imagine = Image.new("RGB", (w, h), "#f4f6f5")
    draw = ImageDraw.Draw(imagine)
    font = ImageFont.load_default(size=max(12, min(w // 65, 26)))
    scara = min((w - 32) / coala.lungime, (h - 68) / coala.latime)
    ox, oy = (w - coala.lungime * scara) / 2, 44 + (h - 60 - coala.latime * scara) / 2
    draw.text((12, 8), f"Coala {pagina.index}   {coala.lungime:g} × {coala.latime:g} mm"
              f"    |    Utilizare {100 - pagina.procent_deseu:.1f}%", font=font, fill="#192d34")
    dreapta, jos = ox + coala.lungime * scara, oy + coala.latime * scara
    draw.rectangle((ox, oy, dreapta, jos), fill="#e1ceb0", outline="#857257")
    t = coala.margine_tivire * scara
    draw.rectangle((ox+t, oy+t, dreapta-t, jos-t), outline="#ab997d")
    culori = ("#276a76", "#40705b", "#4a6890", "#755874", "#88603e")
    for p in pagina.piese_amplasate:
        x, y = ox + p.x * scara, oy + p.y * scara
        x2, y2 = x + p.lungime * scara, y + p.latime * scara
        culoare = culori[sum(map(ord, p.nume)) % len(culori)]
        draw.rectangle((x, y, x2, y2), fill=culoare, outline="white")
        sursa = p.piesa_originala
        nl, nw = sursa.laturi_cant_l, sursa.laturi_cant_w
        # Ordine circulară: sus, dreapta, jos, stânga. O rotație este orară.
        laturi = [nw == 2, nl == 2 or (nl, nw) == (1, 2), nw >= 1,
                  nl >= 1 and (nl, nw) != (1, 2)]
        if p.rotita:
            laturi = laturi[-1:] + laturi[:-1]
        colturi = [(x,y), (x2,y), (x2,y2), (x,y2)]
        for i, cant in enumerate(laturi):
            if cant:
                draw.line([colturi[i], colturi[(i+1) % 4]], fill="#ffcc47", width=3)
        eticheta = f"{p.nume}\n{p.lungime:g} × {p.latime:g}"
        bbox = draw.multiline_textbbox((0, 0), eticheta, font=font)
        if bbox[2] + 8 < x2-x and bbox[3] + 8 < y2-y:
            draw.multiline_text((x+4, y+3), eticheta, font=font, fill="white")
    return imagine


class AplicatieAutoCut(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AutoCut · Debitare PAL")
        self.geometry("1140x720")
        self.lista_piese = []
        self.rezultat = None
        self.pagina_curenta = 0
        self._redesenare = None
        self.coala = [tk.StringVar(value=v) for v in ("2800", "2070", "4", "10")]
        self.piesa = [tk.StringVar(value=v) for v in ("", "", "", "1")]
        self.rotire = tk.BooleanVar(value=True)
        self.profil = tk.StringVar(value="Fără")
        self.grosime = tk.StringVar(value="2")
        self.mesaj = tk.StringVar(value="Adaugă piesele de debitat.")
        self._interfata()
        for v in self.coala:
            v.trace_add("write", lambda *_: self._invalideaza())

    def _interfata(self):
        meniu = tk.Menu(self)
        fisier = tk.Menu(meniu, tearoff=False)
        fisier.add_command(label="Deschide proiect…", command=self.deschide)
        fisier.add_command(label="Salvează proiect…", command=self.salveaza)
        meniu.add_cascade(label="Proiect", menu=fisier)
        self.configure(menu=meniu)
        stanga = ttk.Frame(self, padding=10)
        stanga.pack(side="left", fill="y")
        def campuri(titlu, nume, valori):
            cadru = ttk.LabelFrame(stanga, text=titlu, padding=8)
            cadru.pack(fill="x", pady=4)
            for i, (n, v) in enumerate(zip(nume, valori)):
                r, c = divmod(i, 2)
                ttk.Label(cadru, text=n).grid(row=r, column=2*c, sticky="w")
                ttk.Entry(cadru, textvariable=v, width=11).grid(row=r, column=2*c+1, padx=4, pady=3)
            return cadru
        campuri("Coala de PAL · mm", ("Lungime", "Lățime", "Pânză", "Tivire/latură"), self.coala)
        form = campuri("Piesă · cote de debitare în mm", ("Denumire", "Lungime", "Lățime", "Bucăți"), self.piesa)
        ttk.Label(form, text="Profil cant").grid(row=2, column=0)
        ttk.Combobox(form, values=list(PROFILURI), textvariable=self.profil, width=8,
                     state="readonly").grid(row=2, column=1)
        ttk.Label(form, text="Cant (mm)").grid(row=2, column=2)
        ttk.Combobox(form, values=("0.4", "0.8", "1", "2"), textvariable=self.grosime, width=8).grid(row=2,column=3)
        ttk.Checkbutton(form, text="Permite rotirea piesei cu 90°", variable=self.rotire).grid(row=3,columnspan=4,sticky="w")
        ttk.Button(form, text="Adaugă piesa", command=self.adauga_piesa).grid(row=4,columnspan=4,sticky="ew")
        ttk.Label(stanga, text="Lista pieselor · dimensiuni în mm").pack(anchor="w", pady=(8,2))
        cadru = ttk.Frame(stanga)
        cadru.pack(fill="both", expand=True)
        cols = ("Piesă", "Debitare", "Buc.", "Cant", "Finisată")
        self.tabel = ttk.Treeview(cadru, columns=cols, show="headings", selectmode="extended", height=7)
        for n, marime in zip(cols, (90,90,35,62,92)):
            self.tabel.heading(n, text=n)
            self.tabel.column(n, width=marime)
        scroll = ttk.Scrollbar(cadru, command=self.tabel.yview)
        scroll.pack(side="right", fill="y")
        self.tabel.configure(yscrollcommand=scroll.set)
        self.tabel.pack(side="left", fill="both", expand=True)
        ttk.Button(stanga,text="Șterge selecția",command=self.sterge_piesa).pack(fill="x", pady=4)
        ttk.Button(stanga,text="Calculează planul",command=self.calculeaza).pack(fill="x")
        dreapta = ttk.Frame(self,padding=10)
        dreapta.pack(fill="both",expand=True)
        nav = ttk.Frame(dreapta)
        nav.pack(fill="x")
        self.inapoi = ttk.Button(nav,text="◀",width=4,command=lambda:self.pagina(-1))
        self.inainte = ttk.Button(nav,text="▶",width=4,command=lambda:self.pagina(1))
        self.export = ttk.Button(nav,text="Schiță PNG…",command=self.exporta_schita)
        self.csv = ttk.Button(nav,text="Lista CSV…",command=self.exporta_csv)
        for b in (self.inapoi,self.inainte,self.export,self.csv):
            b.pack(side="left",padx=2)
            b.configure(state="disabled")
        ttk.Label(dreapta,textvariable=self.mesaj,wraplength=550).pack(anchor="w",pady=8)
        self.canvas = tk.Canvas(dreapta,bg="#f4f6f5",highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",self._redimensionare)

    def _redimensionare(self, event):
        if self._redesenare:
            self.after_cancel(self._redesenare)
        self._redesenare = self.after(80,self.deseneaza)

    def _invalideaza(self):
        self.rezultat = None
        self.pagina_curenta = 0
        self.canvas.delete("all")
        self.mesaj.set("Calculează planul pentru lista curentă.")
        for b in (self.inapoi,self.inainte,self.export,self.csv):
            b.configure(state="disabled")

    def _insereaza(self,p):
        profil = next(k for k,v in PROFILURI.items() if v == (p.laturi_cant_l,p.laturi_cant_w))
        self.lista_piese.append(p)
        self.tabel.insert("","end",values=(p.nume,f"{p.lungime:g} × {p.latime:g}",p.cantitate,
                              profil,f"{p.lungime_finita:g} × {p.latime_finita:g}"))

    def adauga_piesa(self):
        nl,nw = PROFILURI[self.profil.get()]
        try:
            p = Piesa(*(v.get() for v in self.piesa),self.rotire.get(),self.grosime.get(),self.grosime.get(),nl,nw)
        except ValueError as e:
            messagebox.showerror("Piesă invalidă",str(e))
            return
        self._insereaza(p)
        self._invalideaza()

    def sterge_piesa(self):
        for item in self.tabel.selection():
            del self.lista_piese[self.tabel.index(item)]
            self.tabel.delete(item)
        self._invalideaza()

    def _coala(self):
        return Coala(*(v.get() for v in self.coala))

    def calculeaza(self):
        if not self.lista_piese:
            messagebox.showinfo("Lista este goală","Adaugă cel puțin o piesă.")
            return
        try:
            self.coala_setari = self._coala()
        except ValueError as e:
            messagebox.showerror("Coală invalidă",str(e))
            return
        self._invalideaza()
        self.rezultat = OptimizatorDebitare(self.coala_setari).optimizeaza(self.lista_piese)
        self.pagina(0)
        if self.rezultat.piese_neincapute:
            lipsa = Counter((p.nume,p.lungime,p.latime) for p in self.rezultat.piese_neincapute)
            detalii = "\n".join(f"{n} ({l:g} × {a:g} mm) — {nr} buc." for (n,l,a),nr in lipsa.items())
            messagebox.showwarning("Piese care nu încap",detalii)

    def pagina(self,delta):
        r = self.rezultat
        if not r or not r.coli:
            self.mesaj.set("Nicio piesă nu încape în suprafața utilă a colii.")
            return
        self.pagina_curenta = max(0,min(self.pagina_curenta+delta,len(r.coli)-1))
        self.inapoi.configure(state="normal" if self.pagina_curenta else "disabled")
        self.inainte.configure(state="normal" if self.pagina_curenta+1<len(r.coli) else "disabled")
        self.csv.configure(state="normal")
        self.export.configure(state="normal")
        self.mesaj.set(f"Coala {self.pagina_curenta+1}/{len(r.coli)}   ·   Material neutilizat: "
                       f"{r.procent_mediu_deseu:.1f}%   ·   Piese neîncăpute: {len(r.piese_neincapute)}")
        self.deseneaza()

    def deseneaza(self):
        self._redesenare = None
        w,h = self.canvas.winfo_width(),self.canvas.winfo_height()
        if not self.rezultat or not self.rezultat.coli or w<60 or h<90:
            return
        pagina = self.rezultat.coli[self.pagina_curenta]
        self.imagine = ImageTk.PhotoImage(schita(self.coala_setari,pagina,(w,h)))
        self.canvas.delete("all")
        self.canvas.create_image(0,0,image=self.imagine,anchor="nw")

    def exporta_schita(self):
        cale = filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("Schiță PNG","*.png")])
        if cale:
            try:
                schita(self.coala_setari,self.rezultat.coli[self.pagina_curenta],(2200,1500)).save(cale,"PNG")
            except OSError as e:
                messagebox.showerror("Export nereușit",str(e))

    def exporta_csv(self):
        cale = filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("Lista CSV","*.csv")])
        if cale:
            try:
                with open(cale,"w",newline="",encoding="utf-8-sig") as f:
                    tabel = csv.writer(f,delimiter=";")
                    tabel.writerow(["Coala","Piesă","X (mm)","Y (mm)","L (mm)","l (mm)","Rotită"])
                    for pagina in self.rezultat.coli:
                        for p in pagina.piese_amplasate:
                            tabel.writerow([pagina.index,p.nume,p.x,p.y,p.lungime,p.latime,"Da" if p.rotita else "Nu"])
                    for p in self.rezultat.piese_neincapute:
                        tabel.writerow(["Neîncăpută",p.nume,"","",p.lungime,p.latime,""])
            except OSError as e:
                messagebox.showerror("Export nereușit",str(e))

    def salveaza(self):
        try:
            proiect = {"versiune":1,"coala":date_obiect(self._coala(),CAMPURI_COALA),
                       "piese":[date_obiect(p,CAMPURI_PIESA) for p in self.lista_piese]}
        except ValueError as e:
            messagebox.showerror("Coală invalidă",str(e))
            return
        cale = filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Proiect AutoCut","*.json")])
        if cale:
            temporar = None
            try:
                with NamedTemporaryFile("w",encoding="utf-8",dir=Path(cale).parent,delete=False) as f:
                    temporar = Path(f.name)
                    json.dump(proiect,f,ensure_ascii=False,indent=2)
                temporar.replace(cale)
            except OSError as e:
                messagebox.showerror("Salvare nereușită",str(e))
            finally:
                if temporar:
                    temporar.unlink(missing_ok=True)

    def deschide(self):
        cale = filedialog.askopenfilename(filetypes=[("Proiect AutoCut","*.json")])
        if not cale:
            return
        try:
            proiect = json.loads(Path(cale).read_text(encoding="utf-8-sig"))
            if proiect["versiune"] != 1 or not isinstance(proiect["piese"],list):
                raise ValueError("Format de proiect necunoscut.")
            coala = Coala(**proiect["coala"])
            piese = [Piesa(**item) for item in proiect["piese"]]
        except (ValueError,TypeError,KeyError,OSError) as e:
            messagebox.showerror("Proiect invalid",str(e))
            return
        self.tabel.delete(*self.tabel.get_children())
        self.lista_piese.clear()
        for v,camp in zip(self.coala,CAMPURI_COALA):
            v.set(str(getattr(coala,camp)))
        for p in piese:
            self._insereaza(p)
        self._invalideaza()
