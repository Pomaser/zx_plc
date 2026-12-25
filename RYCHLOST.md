# Rychlost uživatelského rozhraní

Měření menu a editorů před optimalizací a po ní. Výchozí stav je commit `62ecc68`.

**Výsledek:** měří se 75 operací. 70 z nich je aspoň o 30 % rychlejších, zbylých 5 se vejde do 1 snímku. Žádná se nezpomalila.

## Jak se měří

`tools/speed.py` pouští snapshot v emulátoru `tools/zxrun.py` s ukázkovým projektem. Měří T-stavy od přerušení,
které přečte klávesu, do chvíle, kdy program zase čeká na další klávesu. V čase je tedy i obsluha přerušení.

- 1 snímek = 69 888 T.
- Emulátor nemá zpomalení sdílené paměti (contention). Skutečné Spectrum je pomalejší před úpravou i po ní, poměr
  na něm změřený není.
- Každé měření začíná ve stejné fázi blikání kurzoru, takže opakované měření dává stejná čísla.

```
.scratch/venv/bin/python tools/speed.py zxplc.sna --json po.json
.scratch/venv/bin/python tools/speed.py --compare pred.json po.json
.scratch/venv/bin/python tools/speed.py --profile "ST: open the editor"
.scratch/venv/bin/python tools/speed.py zxplc.sna --fuzz 1,350 puvodni.sna
```

## Před a po

Od původně nejpomalejší operace.

| Operace | před (T) | snímků | po (T) | snímků | úspora |
|---|--:|--:|--:|--:|--:|
| ST: open the editor | 2 341 890 | 33.51 | 1 302 993 | 18.64 | 44 % |
| ST: page down (redraw) | 2 275 990 | 32.57 | 1 292 074 | 18.49 | 43 % |
| ST: page up (redraw) | 2 240 382 | 32.06 | 1 266 119 | 18.12 | 43 % |
| Global vars: open | 2 046 635 | 29.28 | 1 174 993 | 16.81 | 43 % |
| FBD: scroll by one row | 2 029 036 | 29.03 | 825 286 | 11.81 | 59 % |
| ST: SS+ENTER, new line | 1 780 860 | 25.48 | 1 061 001 | 15.18 | 40 % |
| Global vars: filter (redraw) | 1 696 506 | 24.27 | 1 056 746 | 15.12 | 38 % |
| Global vars: page up (redraw) | 1 566 372 | 22.41 | 935 313 | 13.38 | 40 % |
| Global vars: page down (redraw) | 1 560 825 | 22.33 | 899 902 | 12.88 | 42 % |
| LD: open the editor | 1 452 310 | 20.78 | 876 762 | 12.55 | 40 % |
| IL: DELETE an empty line | 1 420 800 | 20.33 | 851 330 | 12.18 | 40 % |
| LD: scroll by one row | 1 405 176 | 20.11 | 871 558 | 12.47 | 38 % |
| ST: name completion | 1 396 011 | 19.97 | 612 907 | 8.77 | 56 % |
| LD: page up (redraw) | 1 340 374 | 19.18 | 847 142 | 12.12 | 37 % |
| LD: scroll back by one row | 1 317 216 | 18.85 | 837 041 | 11.98 | 36 % |
| FBD: scroll back by one row | 1 280 856 | 18.33 | 730 334 | 10.45 | 43 % |
| Popup: open (Help > Controls) | 1 263 571 | 18.08 | 621 080 | 8.89 | 51 % |
| LD: page down (redraw) | 1 254 595 | 17.95 | 774 909 | 11.09 | 38 % |
| IL: open the editor | 1 252 576 | 17.92 | 742 657 | 10.63 | 41 % |
| FBD: open the editor | 1 206 176 | 17.26 | 664 818 | 9.51 | 45 % |
| IL: page up (redraw) | 1 170 026 | 16.74 | 731 861 | 10.47 | 37 % |
| IL: ENTER, new line | 1 012 590 | 14.49 | 684 141 | 9.79 | 32 % |
| IL: page down (redraw) | 955 801 | 13.68 | 621 804 | 8.90 | 35 % |
| Command palette: open | 859 264 | 12.29 | 383 502 | 5.49 | 55 % |
| POU list: open | 757 938 | 10.85 | 390 506 | 5.59 | 48 % |
| FBD: element picker | 750 390 | 10.74 | 483 924 | 6.92 | 36 % |
| LD: element picker | 670 470 | 9.59 | 335 843 | 4.81 | 50 % |
| ST: cursor up | 582 403 | 8.33 | 316 320 | 4.53 | 46 % |
| ST: cursor down | 557 191 | 7.97 | 294 284 | 4.21 | 47 % |
| Command palette: a letter | 538 185 | 7.70 | 291 960 | 4.18 | 46 % |
| Menu: next title (Edit, 11 items) | 463 748 | 6.64 | 245 072 | 3.51 | 47 % |
| FBD: cursor down | 457 732 | 6.55 | 86 272 | 1.23 | 81 % |
| IL: scroll by one line | 424 641 | 6.08 | 275 225 | 3.94 | 35 % |
| Command palette: next item | 397 393 | 5.69 | 161 336 | 2.31 | 59 % |
| ST: scroll back by one line | 366 781 | 5.25 | 239 611 | 3.43 | 35 % |
| Menu: next title (POUs) | 335 199 | 4.80 | 171 773 | 2.46 | 49 % |
| ST: a letter in a longer line | 327 136 | 4.68 | 133 917 | 1.92 | 59 % |
| Global vars: scroll back by one line | 322 780 | 4.62 | 215 858 | 3.09 | 33 % |
| IL: scroll back by one line | 308 881 | 4.42 | 215 079 | 3.08 | 30 % |
| IL: menu open | 308 311 | 4.41 | 185 799 | 2.66 | 40 % |
| Global vars: scroll by one line | 300 868 | 4.31 | 203 619 | 2.91 | 32 % |
| ST: scroll by one line | 289 827 | 4.15 | 166 721 | 2.39 | 42 % |
| Menu: open (POU list, File) | 244 033 | 3.49 | 142 365 | 2.04 | 42 % |
| ST: DELETE | 227 965 | 3.26 | 98 052 | 1.40 | 57 % |
| LD: picker close | 225 492 | 3.23 | 95 506 | 1.37 | 58 % |
| FBD: picker close | 216 718 | 3.10 | 119 301 | 1.71 | 45 % |
| Global vars: cursor down | 175 087 | 2.51 | 108 394 | 1.55 | 38 % |
| IL: cursor down | 175 045 | 2.50 | 109 500 | 1.57 | 37 % |
| Global vars: cursor up | 174 986 | 2.50 | 108 353 | 1.55 | 38 % |
| Command palette: close | 166 510 | 2.38 | 58 716 | 0.84 | 65 % |
| IL: cursor up | 154 943 | 2.22 | 105 292 | 1.51 | 32 % |
| ST: cursor left | 152 185 | 2.18 | 62 587 | 0.90 | 59 % |
| ST: a letter | 145 601 | 2.08 | 51 005 | 0.73 | 65 % |
| LD: insert a wire | 141 975 | 2.03 | 62 523 | 0.89 | 56 % |
| ST: cursor right | 120 031 | 1.72 | 63 792 | 0.91 | 47 % |
| Global vars: a letter | 110 058 | 1.57 | 60 345 | 0.86 | 45 % |
| Global vars: DELETE | 108 200 | 1.55 | 54 531 | 0.78 | 50 % |
| POU list: cursor down | 94 142 | 1.35 | 42 313 | 0.61 | 55 % |
| FBD: cursor up | 91 520 | 1.31 | 62 032 | 0.89 | 32 % |
| FBD: cursor left | 89 602 | 1.28 | 61 600 | 0.88 | 31 % |
| Menu: close | 88 518 | 1.27 | 42 051 | 0.60 | 52 % |
| LD: cursor right | 80 219 | 1.15 | 52 376 | 0.75 | 35 % |
| LD: cursor up | 77 675 | 1.11 | 50 768 | 0.73 | 35 % |
| LD: cursor down | 76 125 | 1.09 | 48 401 | 0.69 | 36 % |
| LD: cursor left | 74 716 | 1.07 | 50 004 | 0.72 | 33 % |
| IL: menu close | 51 508 | 0.74 | 28 805 | 0.41 | 44 % |
| IL: a letter | 43 916 | 0.63 | 18 658 | 0.27 | 58 % |
| IL: DELETE | 40 458 | 0.58 | 17 174 | 0.25 | 58 % |
| FBD: cursor right | 35 327 | 0.51 | 30 485 | 0.44 | 14 % (do 1 snímku) |
| Menu: previous item | 17 844 | 0.26 | 10 468 | 0.15 | 41 % |
| Menu: next item | 17 827 | 0.26 | 10 485 | 0.15 | 41 % |
| Global vars: cursor right | 15 529 | 0.22 | 13 650 | 0.20 | 12 % (do 1 snímku) |
| Global vars: cursor left | 14 314 | 0.20 | 12 470 | 0.18 | 13 % (do 1 snímku) |
| IL: cursor right | 10 057 | 0.14 | 9 260 | 0.13 | 8 % (do 1 snímku) |
| IL: cursor left | 9 728 | 0.14 | 8 866 | 0.13 | 9 % (do 1 snímku) |

### Klávesy se změněnou funkcí

SS+DOWN a SS+UP ve FBD teď skáčou na další / předchozí síť. Dřív SS+DOWN kvůli chybě skákal většinou na začátek
a SS+UP listoval o obrazovku. Čísla proto neporovnávají stejnou práci a do výsledku nahoře se nepočítají.

| Operace | před (T) | snímků | po (T) | snímků |
|---|--:|--:|--:|--:|
| FBD: SS+DOWN | 592 196 | 8.47 | 538 376 | 7.70 |
| FBD: SS+UP | 1 180 696 | 16.89 | 118 221 | 1.69 |

## Co operace brzdilo

Podíl na čase původní verze z `--profile` (vlastní čas nejvytíženějších rutin). Pořadí je stejné jako výš.

| Operace | snímků | největší brzdy |
|---|--:|---|
| ST: open the editor | 33.51 | znaky textu 21 %, hledání symbolů 20 %, mazání obrazovky (`scr_cls`) 7 % |
| ST: page down (redraw) | 32.57 | hledání symbolů 21 %, znaky textu 19 %, klíčová slova ST (`lx_kwfind`) 10 % |
| ST: page up (redraw) | 32.06 | hledání symbolů 23 %, znaky textu 19 %, klíčová slova ST (`lx_kwfind`) 9 % |
| Global vars: open | 29.28 | znaky textu 59 %, mazání obrazovky (`scr_cls`) 8 %, hledání symbolů 6 % |
| FBD: scroll by one row | 29.03 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 38 %, znaky textu 17 %, plochy a čáry (`px_span`) 15 % |
| ST: SS+ENTER, new line | 25.48 | hledání symbolů 20 %, znaky textu 16 %, klíčová slova ST (`lx_kwfind`) 9 % |
| Global vars: filter (redraw) | 24.27 | znaky textu 67 %, hledání symbolů 10 %, mazání řádků (`pt_clear_row`) 5 % |
| Global vars: page up (redraw) | 22.41 | znaky textu 70 %, hledání symbolů 7 %, mazání řádků (`pt_clear_row`) 5 % |
| Global vars: page down (redraw) | 22.33 | znaky textu 60 %, hledání symbolů 18 %, mazání řádků (`pt_clear_row`) 5 % |
| LD: open the editor | 20.78 | znaky textu 23 %, záznamy LD / FBD (`ld_find`, `ld_rlen`) 16 %, mazání obrazovky (`scr_cls`) 11 % |
| IL: DELETE an empty line | 20.33 | znaky textu 37 %, undo 30 %, mazání řádků (`pt_clear_row`) 5 % |
| LD: scroll by one row | 20.11 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 26 %, znaky textu 20 %, hledání symbolů 9 % |
| ST: name completion | 19.97 | seznam našeptávače 53 %, klíčová slova ST (`lx_kwfind`) 10 %, rozbor a rozvržení řádku ST 8 % |
| LD: page up (redraw) | 19.18 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 24 %, znaky textu 21 %, značky LD 9 % |
| LD: scroll back by one row | 18.85 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 23 %, znaky textu 21 %, značky LD 9 % |
| FBD: scroll back by one row | 18.33 | znaky textu 27 %, plochy a čáry (`px_span`) 23 %, mazání řádků (`pt_clear_row`) 6 % |
| Popup: open (Help > Controls) | 18.08 | znaky textu 39 %, uložení / obnova okna 33 %, adresy obrazovky a atributy 9 % |
| LD: page down (redraw) | 17.95 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 28 %, znaky textu 19 %, hledání symbolů 9 % |
| IL: open the editor | 17.92 | znaky textu 53 %, mazání obrazovky (`scr_cls`) 13 %, mazání řádků (`pt_clear_row`) 6 % |
| FBD: open the editor | 17.26 | znaky textu 30 %, plochy a čáry (`px_span`) 17 %, mazání obrazovky (`scr_cls`) 13 % |
| IL: page up (redraw) | 16.74 | znaky textu 51 %, hledání symbolů 13 %, mazání řádků (`pt_clear_row`) 7 % |
| IL: ENTER, new line | 14.49 | znaky textu 48 %, undo 8 %, mazání řádků (`pt_clear_row`) 7 % |
| IL: page down (redraw) | 13.68 | znaky textu 53 %, mazání řádků (`pt_clear_row`) 8 %, procházení POU a řádků 6 % |
| Command palette: open | 12.29 | plochy a čáry (`px_span`) 31 %, uložení / obnova okna 28 %, znaky textu 14 % |
| POU list: open | 10.85 | znaky textu 46 %, mazání obrazovky (`scr_cls`) 21 %, plochy a čáry (`px_span`) 6 % |
| FBD: element picker | 10.74 | uložení / obnova okna 38 %, znaky textu 31 %, adresy obrazovky a atributy 10 % |
| LD: element picker | 9.59 | uložení / obnova okna 32 %, znaky textu 26 %, adresy obrazovky a atributy 9 % |
| ST: cursor up | 8.33 | hledání symbolů 20 %, klíčová slova ST (`lx_kwfind`) 16 %, znaky textu 11 % |
| ST: cursor down | 7.97 | hledání symbolů 21 %, klíčová slova ST (`lx_kwfind`) 16 %, znaky textu 11 % |
| Command palette: a letter | 7.70 | plochy a čáry (`px_span`) 38 %, znaky textu 30 %, seznam našeptávače 16 % |
| Menu: next title (Edit, 11 items) | 6.64 | uložení / obnova okna 32 %, znaky textu 28 %, plochy a čáry (`px_span`) 15 % |
| FBD: cursor down | 6.55 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 73 %, znaky textu 8 %, procházení POU a řádků 4 % |
| IL: scroll by one line | 6.08 | posun řádků (`scr_rowcp`) 36 %, hledání symbolů 21 %, znaky textu 16 % |
| Command palette: next item | 5.69 | plochy a čáry (`px_span`) 52 %, znaky textu 35 %, adresy obrazovky a atributy 6 % |
| ST: scroll back by one line | 5.25 | posun řádků (`scr_rowcp`) 42 %, klíčová slova ST (`lx_kwfind`) 11 %, rozbor a rozvržení řádku ST 6 % |
| Menu: next title (POUs) | 4.80 | uložení / obnova okna 33 %, znaky textu 25 %, plochy a čáry (`px_span`) 17 % |
| ST: a letter in a longer line | 4.68 | klíčová slova ST (`lx_kwfind`) 21 %, rozbor a rozvržení řádku ST 16 %, hledání symbolů 13 % |
| Global vars: scroll back by one line | 4.62 | posun řádků (`scr_rowcp`) 47 %, znaky textu 33 %, adresy obrazovky a atributy 4 % |
| IL: scroll back by one line | 4.42 | posun řádků (`scr_rowcp`) 49 %, znaky textu 18 %, hledání symbolů 4 % |
| IL: menu open | 4.41 | znaky textu 36 %, uložení / obnova okna 18 %, plochy a čáry (`px_span`) 13 % |
| Global vars: scroll by one line | 4.31 | posun řádků (`scr_rowcp`) 50 %, znaky textu 25 %, hledání symbolů 5 % |
| ST: scroll by one line | 4.15 | hledání symbolů 20 %, klíčová slova ST (`lx_kwfind`) 17 %, rozbor a rozvržení řádku ST 10 % |
| Menu: open (POU list, File) | 3.49 | znaky textu 36 %, uložení / obnova okna 23 %, plochy a čáry (`px_span`) 14 % |
| ST: DELETE | 3.26 | klíčová slova ST (`lx_kwfind`) 24 %, rozbor a rozvržení řádku ST 18 %, plochy a čáry (`px_span`) 12 % |
| LD: picker close | 3.23 | uložení / obnova okna 48 %, záznamy LD / FBD (`ld_find`, `ld_rlen`) 23 %, adresy obrazovky a atributy 13 % |
| FBD: picker close | 3.10 | uložení / obnova okna 66 %, adresy obrazovky a atributy 18 %, přerušení (klávesy, zvuk) 5 % |
| Global vars: cursor down | 2.51 | znaky textu 67 %, adresy obrazovky a atributy 4 %, mazání řádků (`pt_clear_row`) 4 % |
| IL: cursor down | 2.50 | znaky textu 50 %, plochy a čáry (`px_span`) 7 %, šířky textu 7 % |
| Global vars: cursor up | 2.50 | znaky textu 67 %, adresy obrazovky a atributy 4 %, mazání řádků (`pt_clear_row`) 4 % |
| Command palette: close | 2.38 | uložení / obnova okna 72 %, adresy obrazovky a atributy 20 %, přerušení (klávesy, zvuk) 6 % |
| IL: cursor up | 2.22 | znaky textu 39 %, plochy a čáry (`px_span`) 8 %, hledání symbolů 8 % |
| ST: cursor left | 2.18 | klíčová slova ST (`lx_kwfind`) 21 %, hledání symbolů 19 %, rozbor a rozvržení řádku ST 18 % |
| ST: a letter | 2.08 | hledání symbolů 25 %, plochy a čáry (`px_span`) 19 %, klíčová slova ST (`lx_kwfind`) 18 % |
| LD: insert a wire | 2.03 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 82 %, přerušení (klávesy, zvuk) 6 %, plochy a čáry (`px_span`) 4 % |
| ST: cursor right | 1.72 | hledání symbolů 24 %, klíčová slova ST (`lx_kwfind`) 21 %, rozbor a rozvržení řádku ST 13 % |
| Global vars: a letter | 1.57 | znaky textu 51 %, plochy a čáry (`px_span`) 25 %, šířky textu 7 % |
| Global vars: DELETE | 1.55 | znaky textu 51 %, plochy a čáry (`px_span`) 26 %, šířky textu 7 % |
| POU list: cursor down | 1.35 | plochy a čáry (`px_span`) 58 %, znaky textu 18 %, přerušení (klávesy, zvuk) 7 % |
| FBD: cursor up | 1.31 | znaky textu 44 %, plochy a čáry (`px_span`) 12 %, záznamy LD / FBD (`ld_find`, `ld_rlen`) 6 % |
| FBD: cursor left | 1.28 | znaky textu 45 %, plochy a čáry (`px_span`) 12 %, záznamy LD / FBD (`ld_find`, `ld_rlen`) 5 % |
| Menu: close | 1.27 | uložení / obnova okna 66 %, adresy obrazovky a atributy 18 %, přerušení (klávesy, zvuk) 9 % |
| LD: cursor right | 1.15 | znaky textu 52 %, plochy a čáry (`px_span`) 14 %, přerušení (klávesy, zvuk) 6 % |
| LD: cursor up | 1.11 | znaky textu 48 %, plochy a čáry (`px_span`) 15 %, přerušení (klávesy, zvuk) 6 % |
| LD: cursor down | 1.09 | znaky textu 37 %, plochy a čáry (`px_span`) 16 %, záznamy LD / FBD (`ld_find`, `ld_rlen`) 8 % |
| LD: cursor left | 1.07 | znaky textu 50 %, plochy a čáry (`px_span`) 16 %, přerušení (klávesy, zvuk) 7 % |
| IL: menu close | 0.74 | uložení / obnova okna 57 %, adresy obrazovky a atributy 16 %, přerušení (klávesy, zvuk) 12 % |
| IL: a letter | 0.63 | plochy a čáry (`px_span`) 63 %, přerušení (klávesy, zvuk) 11 %, adresy obrazovky a atributy 7 % |
| IL: DELETE | 0.58 | plochy a čáry (`px_span`) 68 %, přerušení (klávesy, zvuk) 14 %, adresy obrazovky a atributy 8 % |
| FBD: cursor right | 0.51 | záznamy LD / FBD (`ld_find`, `ld_rlen`) 28 %, plochy a čáry (`px_span`) 24 %, přerušení (klávesy, zvuk) 13 % |
| Menu: previous item | 0.26 | plochy a čáry (`px_span`) 58 %, přerušení (klávesy, zvuk) 32 %, adresy obrazovky a atributy 5 % |
| Menu: next item | 0.26 | plochy a čáry (`px_span`) 58 %, přerušení (klávesy, zvuk) 31 %, adresy obrazovky a atributy 5 % |
| Global vars: cursor right | 0.22 | šířky textu 38 %, přerušení (klávesy, zvuk) 33 %, plochy a čáry (`px_span`) 10 % |
| Global vars: cursor left | 0.20 | šířky textu 40 %, přerušení (klávesy, zvuk) 36 %, plochy a čáry (`px_span`) 10 % |
| IL: cursor right | 0.14 | přerušení (klávesy, zvuk) 44 %, šířky textu 15 %, plochy a čáry (`px_span`) 13 % |
| IL: cursor left | 0.14 | přerušení (klávesy, zvuk) 47 %, šířky textu 16 %, plochy a čáry (`px_span`) 14 % |

## Co se změnilo

| Brzda | Úprava |
|---|---|
| Znaky textu | `pt_ch` má zvláštní smyčku pro každý posun o 0-7 bodů, adresa řádku se počítá jednou na text a prázdná horní linka znaku se nekreslí |
| Plochy a čáry | `px_span` zapisuje celé bajty, masky jen na krajích |
| Mazání | `scr_cls` a `pt_clear_row` plní přes `PUSH`; přerušení má proto vlastní zásobník (`ISR_STACK`) |
| Okna | celé řádky přes `LDIR` místo buněk po 9 B |
| Posun o řádek | souvislé bloky až 7 řádků, rozepsané `LDI` a `LDD` (`scroll.asm`, `scrolldn.asm`) |
| Symboly | hledání v jedné smyčce, jiné první písmeno se hned přeskočí |
| Klíčová slova ST | tabulka podle délky slova (`st_kw.asm`), porovnají se jen slova stejné délky |
| Kurzor a stavový řádek ST | řádek se rozvrhne jednou za bliknutí, slovo pod kurzorem se rozebere jen jednou |
| Záznamy LD / FBD | `ld_find` s tabulkou délek, `fb_nrows` jedním průchodem |
| Našeptávač | jména se při řazení porovnávají přímo v projektu, bez kopírování |
| Undo | porovnání po 8 bajtech, hlavička přes `CPI` |

Místo na nový kód: osmibodové písmo, které používaly jen testy, je teď v `tests.asm`. Tabulky klíčových slov a část
našeptávače leží na 0xFF01-0xFFFF nad tabulkou IM2, kde bylo v každé bance volných 255 B.

## Operace s úsporou pod 30 %

Všechny skončí do 1 snímku, takže rychlejší reakci už není vidět. Velkou část jejich času tvoří čtení klávesnice a zvuk v přerušení.

- FBD: cursor right: 0.44 snímku
- Global vars: cursor right: 0.20 snímku
- Global vars: cursor left: 0.18 snímku
- IL: cursor right: 0.13 snímku
- IL: cursor left: 0.13 snímku

## Ověření

Soubor `TESTY.md` v repozitáři ani v jeho historii není. Použily se tyto kontroly:

- `make`, `make tap`, `make test` a `make uitest`.
- Obrazovka po každé z měřených operací byla po optimalizaci bajt po bajtu stejná jako v původní verzi. Pozdější
  opravy (skok na síť ve FBD, kurzor v Global vars) chování záměrně mění.
- Náhodné klávesy (`--fuzz`): po každé klávese se porovná obrazovka i projekt s původní verzí.
- Scénáře obrázků z manuálu; lišily se jen věci závislé na čase (běžící simulace, hvězdy v okně About, blikání kurzoru).
- Uložení na pásku a na SD kartu dává stejná data jako původní verze, načtení z SD karty a myš také fungují.
- Program nahraný z `zxplc.tap` běží.

Na skutečném Spectru ani v JSSpeccy se neměřilo.

## Cyklus PLC (cíl: pod 40 ms)

Měří `tools/cycle.py`: demo projekt v RUN, na každé stránce simulace v klidu i při mačkání kláves. Cyklus je doba
mezi začátky dvou scanů, rozlišení `%SW0-2` je 1 snímek (20 ms).

| | před | po |
|---|--:|--:|
| cyklus v klidu | 60-80 ms | 20 ms |
| nejdelší cyklus (kreslení, posun, menu) | až 440 ms | 20,4 ms |
| délka scanu dema | 41 ms | 11 ms |

- Scan spouští přerušení na začátku každého snímku, nezávisle na tom, co se kreslí.
- Bytecode se po překladu převede na adresy rutin (`vm_link`), časté dvojice instrukcí mají společnou rutinu.
- PLC tak bere asi polovinu času procesoru i během kreslení: přepnutí stránky simulace v RUN trvá déle
  (Watch 180-220 -> 420-600 ms, Trend 100-140 -> 240-400 ms). Posun monitoru proto kreslí jen nový řádek
  (IL 180 -> 100 ms, ST 420 -> 260 ms, LD a FBD beze změny).
- Program, jehož scan je delší než 1 snímek, limit 20 ms nedodrží (např. smyčka FOR s 300 průchody: 340 ms).
  Během ukládání a načítání z pásky nebo SD karty PLC stojí.
- 14 400 náhodných programů dalo ve starém a novém interpretu stejná data.
