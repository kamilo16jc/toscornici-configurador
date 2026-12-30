# Gestinf — le foto dei modelli per i preventivi

Il gestionale della fabbrica (Gestinf98) chiama le porte col codice tecnico
(`400-5V`), il configuratore col nome commerciale (`nebraska`). Qui c'e' il
ponte, piu' le foto che finiscono nel PDF allegato ai preventivi.

- `modelli-gestinf.json` — codice Gestinf → id del modello. Viene dal listino
  dentro Gestinf (tabella `TL`), dove ogni codice porta il suo nome; controllato
  a vista contro i disegni degli ordini.
- `modelli/<modello>_<variante>.jpg` — foto frontali su bianco, per le quattro
  essenze e per i laccati bianco e avorio.
- `../tools/scatta-gestinf.py` — rifa' le foto dal visore 3D cosi' com'e'. Va
  rilanciato quando cambia un modello, una texture o un'essenza.

**Mancano:** 8 modelli del configuratore senza codice nel listino Gestinf
(Catania, Country, Manchester, Philadelphia, Pienza, Pisa, Puglia, Ragusa) e i
codici Gestinf che non hanno ancora un modello 3D. Gli elenchi sono nel JSON.

Il configuratore non cambia: questo ramo aggiunge soltanto file.
