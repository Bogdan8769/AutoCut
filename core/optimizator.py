from core.modele import PiesaAmplasata


class CoalaCalculata:
    def __init__(self, index, piese_amplasate, suprafata_utila, procent_deseu):
        self.index = index
        self.piese_amplasate = piese_amplasate
        self.suprafata_utila = suprafata_utila
        self.procent_deseu = procent_deseu


class RezultatOptimizare:
    def __init__(self, coli, piese_neincapute, suprafata_utila, suprafata_totala, deseu_mediu):
        self.coli = coli
        self.piese_neincapute = piese_neincapute
        self.suprafata_totala_utila = suprafata_utila
        self.suprafata_totala_coli = suprafata_totala
        self.procent_mediu_deseu = deseu_mediu


class OptimizatorDebitare:
    def __init__(self, coala):
        self.coala = coala

    def optimizeaza(self, lista_piese):
        piese, respinse = [], []
        for piesa in lista_piese:
            incape = any(l <= self.coala.lungime_utila and h <= self.coala.latime_utila
                         for l, h, _ in self._orientari(piesa))
            destinatie = piese if incape else respinse
            destinatie.extend([piesa] * piesa.cantitate)

        # Păstrăm rezultatul metodei inițiale între variantele comparate.
        ordine_arie = sorted(piese, key=lambda p: p.lungime * p.latime, reverse=True)
        ordine_latura = sorted(piese, key=lambda p: (max(p.lungime, p.latime),
                                                    min(p.lungime, p.latime)), reverse=True)
        variante = (self._aseaza(ordine_arie, metoda_initiala=True),
                    self._aseaza(ordine_arie), self._aseaza(ordine_latura))
        coli = min(variante, key=lambda v: (len(v), -sum(c.suprafata_utila ** 2 for c in v)))
        total = len(coli) * self.coala.lungime * self.coala.latime
        util = sum(c.suprafata_utila for c in coli)
        deseu = 100 * (1 - util / total) if total else 0
        return RezultatOptimizare(coli, respinse, util, total, deseu)

    @staticmethod
    def _orientari(p):
        yield p.lungime, p.latime, False
        if p.permite_rotatie and p.lungime != p.latime:
            yield p.latime, p.lungime, True

    def _alege(self, spatii, p, initiala):
        best = None
        for i, (_, _, w, h) in enumerate(spatii):
            for l, a, rot in self._orientari(p):
                dw, dh = w - l, h - a
                if min(dw, dh) < 0:
                    continue
                if initiala:
                    return i, l, a, rot
                scor = (min(dw, dh), max(dw, dh), i, rot)
                if best is None or scor < best[0]:
                    best = (scor, (i, l, a, rot))
        return best[1] if best else None

    def _aseaza(self, ramase, metoda_initiala=False):
        coli = []
        coala = self.coala
        k = coala.grosime_panza
        while ramase:
            spatii = [(coala.margine_tivire, coala.margine_tivire,
                       coala.lungime_utila, coala.latime_utila)]
            amplasate, urmatoare = [], []
            for p in ramase:
                loc = self._alege(spatii, p, metoda_initiala)
                if loc is None:
                    urmatoare.append(p)
                    continue
                i, l, a, rot = loc
                x, y, w, h = spatii.pop(i)
                amplasate.append(PiesaAmplasata(p.nume, x, y, l, a, rot, p))
                dw, dh = w - l - k, h - a - k
                # Prima tăietură traversează întregul dreptunghi liber.
                verticala = not metoda_initiala and dw * h > dh * w
                if dw > 0:
                    spatii.append((x + l + k, y, dw, h if verticala else a))
                if dh > 0:
                    spatii.append((x, y + a + k, l if verticala else w, dh))
                if metoda_initiala:
                    spatii.sort(key=lambda sp: (sp[1], sp[0]))
            util = sum(p.lungime * p.latime for p in amplasate)
            deseu = 100 * (1 - util / (coala.lungime * coala.latime))
            coli.append(CoalaCalculata(len(coli) + 1, amplasate, util, deseu))
            ramase = urmatoare
        return coli
