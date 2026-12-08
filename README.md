# AutoCut — plan de debitare pentru PAL

Aplicație desktop în limba română pentru distribuirea pieselor dreptunghiulare pe una sau mai multe coli identice. Dimensiunile sunt în milimetri. Fiecare proiect corespunde unui singur material, decor și tip de coală.

## Pornire pe Windows

Instalează Python 3.10 sau mai recent cu suportul Tcl/Tk inclus. Deschide terminalul în directorul care conține `main.py` și rulează:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Pe Linux sau macOS folosește `python3 -m venv .venv`, apoi `.venv/bin/python -m pip install -r requirements.txt` și `.venv/bin/python main.py`. Pentru distribuțiile Linux care separă Tkinter, instalează și pachetul Tk al distribuției (pe Debian/Ubuntu, `python3-tk`).

## Exemplu pentru un corp de mobilier

1. Setează coala la 2800 × 2070, pânza la 4 și tivirea la 10 mm pe fiecare latură.
2. Adaugă două laterale de 720 × 560, trei traverse sau polițe de 764 × 560 și două fronturi de 716 × 397 mm. Introdu cotele PAL-ului înainte de căntuire. Pentru o piesă cu fibră orientată debifează rotirea și introdu lungimea în direcția lungimii colii.
3. Alege profilul și grosimea cantului pentru fiecare tip de piesă. Tabelul arată separat dimensiunea debitată și cea finisată.
4. Apasă **Calculează planul**. Săgețile schimbă coala. Galbenul indică muchiile căntuite. Procentul neutilizat include resturile, tivirea și pierderile de tăiere. Piesele supradimensionate sunt raportate cu denumirea și cantitatea.
5. **Schiță PNG** salvează coala afișată. **Lista CSV** exportă toate exemplarele, cu numărul colii, poziția în mm față de colțul stânga-sus al colii brute, dimensiunile în orientarea desenată și rotația. Exemplarele neîncăpute au rânduri distincte.
6. Din **Proiect** poți salva sau redeschide setările și lista de piese în format JSON. După o modificare, recalculează planul.

## Cum se alege planul

Programul compară trei aranjări cu tăieri de tip ghilotină. Variază ordinea pieselor, orientarea și împărțirea dreptunghiurilor libere. Alege varianta cu cele mai puține coli. La egalitate favorizează concentrarea pieselor pe coli mai pline. Este o euristică și nu garantează minimul matematic. Schița și lista de poziții descriu așezarea pieselor. Ordinea de execuție a tăierilor la utilaj rămâne în sarcina operatorului.

Testele motorului se rulează cu `python -m unittest discover -s teste`.
