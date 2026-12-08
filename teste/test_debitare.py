import random
import unittest
from collections import Counter
from itertools import combinations

from core.modele import Coala, Piesa
from core.optimizator import OptimizatorDebitare


class Debitare(unittest.TestCase):
    def test_comparare_orientari(self):
        cote = [(32, 16), (72, 32), (48, 32), (24, 24), (56, 32)]
        rezultat = OptimizatorDebitare(Coala(100, 100, 2, 2)).optimizeaza(
            [Piesa(str(i), l, w) for i, (l, w) in enumerate(cote)])
        self.assertEqual(len(rezultat.coli), 1)
        self.assertFalse(rezultat.piese_neincapute)

    def test_peste_50_de_coli_si_rotatie_blocata(self):
        p = Piesa("Laterală", 100, 60, 53)
        q = Piesa("Fibră", 60, 100, 2, False)
        r = OptimizatorDebitare(Coala(100, 60, 4, 0)).optimizeaza([p, q])
        self.assertEqual(len(r.coli), 53)
        self.assertEqual(r.piese_neincapute, [q, q])
        self.assertEqual(r.procent_mediu_deseu, 0)

    def test_date_invalide(self):
        for v in ("0", "-1", "nan", "inf", "abc"):
            with self.assertRaises(ValueError):
                Piesa("Raft", v, 30)
        with self.assertRaises(ValueError):
            Coala(100, 50, 4, 25)
        self.assertEqual(Piesa("Raft", "20,5", 30).lungime, 20.5)

    def test_geometrie_si_cantitati(self):
        rand = random.Random(2026)
        for _ in range(50):
            coala = Coala(120, 80, 3, 5)
            piese = [Piesa(str(i), rand.randint(8, 118), rand.randint(8, 85),
                           rand.randint(1, 4), rand.choice([True, False]))
                     for i in range(8)]
            r = OptimizatorDebitare(coala).optimizeaza(piese)
            gasite = Counter(r.piese_neincapute)
            for c in r.coli:
                for p in c.piese_amplasate:
                    gasite[p.piesa_originala] += 1
                    self.assertTrue(p.x >= 5 and p.y >= 5)
                    self.assertTrue(p.x + p.lungime <= 115 and p.y + p.latime <= 75)
                    self.assertTrue(not p.rotita or p.piesa_originala.permite_rotatie)
                for p, q in combinations(c.piese_amplasate, 2):
                    self.assertTrue(p.x + p.lungime + 3 <= q.x or q.x + q.lungime + 3 <= p.x
                                    or p.y + p.latime + 3 <= q.y or q.y + q.latime + 3 <= p.y)
            self.assertEqual(gasite, Counter({p: p.cantitate for p in piese}))
