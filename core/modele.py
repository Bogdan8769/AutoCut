from math import isfinite


def masura(valoare, nume, minim_zero=False):
    try:
        n = float(str(valoare).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"{nume}: introduceți un număr.") from None
    if not isfinite(n) or n < 0 or (not minim_zero and n == 0):
        conditie = "pozitivă sau zero" if minim_zero else "pozitivă"
        raise ValueError(f"{nume}: valoarea trebuie să fie {conditie}.")
    return n


def intreg(valoare, minim, maxim=None):
    if isinstance(valoare, bool):
        raise ValueError("Număr întreg invalid.")
    try:
        n = int(str(valoare))
    except (TypeError, ValueError):
        raise ValueError("Cantitatea și numărul laturilor trebuie să fie întregi.") from None
    if n < minim or (maxim is not None and n > maxim):
        raise ValueError("Cantitate sau număr de laturi în afara intervalului permis.")
    return n


class Coala:
    def __init__(self, lungime, latime, grosime_panza=4, margine_tivire=10):
        self.lungime = masura(lungime, "Lungimea colii")
        self.latime = masura(latime, "Lățimea colii")
        self.grosime_panza = masura(grosime_panza, "Pânza", True)
        self.margine_tivire = masura(margine_tivire, "Tivirea", True)
        self.lungime_utila = self.lungime - 2 * self.margine_tivire
        self.latime_utila = self.latime - 2 * self.margine_tivire
        if min(self.lungime_utila, self.latime_utila) <= 0:
            raise ValueError("Tivirea consumă întreaga coală.")


class Piesa:
    def __init__(self, nume, lungime, latime, cantitate=1, permite_rotatie=True,
                 cant_lungime=0, cant_latime=0, laturi_cant_l=0, laturi_cant_w=0):
        if not isinstance(nume, str) or not nume.strip():
            raise ValueError("Introduceți numele piesei.")
        self.nume = nume.strip()
        self.lungime = masura(lungime, "Lungimea piesei")
        self.latime = masura(latime, "Lățimea piesei")
        self.cantitate = intreg(cantitate, 1)
        if not isinstance(permite_rotatie, bool):
            raise ValueError("Opțiunea de rotire este invalidă.")
        self.permite_rotatie = permite_rotatie
        self.cant_lungime = masura(cant_lungime, "Cantul pe lungime", True)
        self.cant_latime = masura(cant_latime, "Cantul pe lățime", True)
        self.laturi_cant_l = intreg(laturi_cant_l, 0, 2)
        self.laturi_cant_w = intreg(laturi_cant_w, 0, 2)
        self.lungime_finita = self.lungime + self.laturi_cant_l * self.cant_lungime
        self.latime_finita = self.latime + self.laturi_cant_w * self.cant_latime


class PiesaAmplasata:
    def __init__(self, nume, x, y, lungime, latime, rotita=False, piesa_originala=None):
        self.nume = nume
        self.x, self.y = x, y
        self.lungime, self.latime = lungime, latime
        self.rotita = rotita
        self.piesa_originala = piesa_originala
