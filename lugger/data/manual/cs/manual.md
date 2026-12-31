# LUGGER – manuál

LUGGER posuzuje statickou pevnost dvojstřižného spoje oka, vidlice a čepu. Počítá metodou Melcona a Hoblita, kterou
popisuje Niu (*Airframe Stress Analysis and Sizing*, kap. 9.8) a NASA TM X-73305 (odd. B2). Rozměry jsou v milimetrech,
síly v newtonech, napětí v MPa a úhly ve stupních.

Výsledky před použitím ověřte nezávislým výpočtem.

## První posouzení

![Okno programu](window.png)

Vlevo je zadání, uprostřed výkres a křivky, vpravo výsledky.

1. Zadejte rozměry vnitřního oka, vyberte materiál a směry vláken.
2. Tlačítko *Převzít z vnitřního oka* přenese hodnoty do vidlice, změňte jen tloušťku ramene.
3. Zadejte čep, mezeru a zatěžovací stavy.
4. Vpravo je nejmenší RF a kontroly vybraného stavu. Čáry porušení rozhodující kontroly jsou ve výkresu oranžově.

Hotová zadání otevře *Soubor → Příklady*.

## Zadání oka a vidlice

| Pole | Význam |
|---|---|
| Šířka W | šířka oka |
| Od středu díry k čelu a | vzdálenost ve směru osy oka |
| Tloušťka | celé vnitřní oko, u vidlice jedno rameno |
| Konec oka | zaoblený poloměrem W/2, nebo hranatý |
| Vlákna podél a napříč | směr polotovaru (L, LT, ST) v ose oka a kolmo k ní v rovině oka |
| Vnější průměr pouzdra | prázdné pole znamená oko bez pouzdra |
| Průřez výkovku | jen ruční výkovek, plocha rozhoduje o křivce |
| Dělicí rovina | jen zápustkový výkovek, zapíná mezní křivku B |

Průměr díry D je vnější průměr pouzdra, bez pouzdra průměr čepu. Vidlice má dvě stejná ramena a každé nese polovinu
síly.

Desetinná čárka i tečka fungují stejně. Změnu potvrdí Enter nebo opuštění pole, Esc ji zruší.

## Zatěžovací stavy

Úhel síly se měří od osy oka: 0° je tah v ose, 90° příčné zatížení, 180° tlak k patce. Na znaménku nezáleží. Vidlice
může mít vlastní úhel, prázdné pole znamená stejný jako u oka.

Síly jsou početní (ultimate), nebo provozní (limit). Druhé se získají přes zadaný poměr, běžně 1,5. Na početní
zatížení se posuzuje pevnost, na provozní mez kluzu.

Tabulku jde vložit z Excelu přes `Ctrl+V`: název, síla v N, úhel ve stupních a případně úhel vidlice. Se záhlavím
můžou být sloupce v jiném pořadí. Vložené stavy nahradí ty původní. Čísla musí být bez oddělovače tisíců; když některý řádek nejde přečíst, nevloží se nic.

## Výsledky a RF

RF = únosnost / (fitting factor · zatížení). Vyhovuje RF, které není menší než požadované. RF se zaokrouhluje vždy dolů.

| Kontrola | Zatížení |
|---|---|
| Smyk a otlačení, tah v oslabeném průřezu | početní, osové |
| Mez kluzu oka | provozní, osové |
| Příčné zatížení a jeho mez kluzu | početní a provozní, 90° |
| Šikmé zatížení a jeho mez kluzu | početní a provozní, mezi 0° a 90° |
| Otlačení pouzdra | provozní |
| Střih a ohyb čepu | početní |

Když některou kontrolu nejde spočítat, má místo RF pomlčku a celé posouzení je označené jako neúplné, i když ostatní
kontroly vyhoví. Důvod je v poznámkách dole.

## Fitting factor

Fitting factor zvyšuje zatížení kování a spojů, protože skutečné napětí v nich bývá méně jisté než v běžné konstrukci.
Tlačítko *Podle druhu spoje* v části *Posouzení* ukáže tabulku a vybranou hodnotu převezme.

| Druh spoje | Fitting factor | Celkem při 1,5 |
|---|---:|---:|
| Ověřený zkouškami při provozním i početním zatížení, průběžný šev | 1,00 | 1,5 |
| Nerozebíratelný: nýty, zalisovaný čep | 1,15 | 1,725 |
| Rozebíratelný bez vůle: lícovaný čep nebo šroub | 1,15 | 1,725 |
| Připevnění sedačky a pásů | 1,33 | 1,995 |
| S vůlí, působí na něj rázy nebo vibrace | 2,00 | 3 |
| Pohyblivý v lanovém řízení | 1,34 | 2,01 |
| Pohyblivý v řízení táhly | 2,22 | 3,33 |
| Závěs kormidla | 4,45 | 6,675 |

- Předpisy nerozlišují, jestli je spoj rozebíratelný. Rozhoduje vůle a pohyb.
- Součinitele se mezi sebou nenásobí, platí nejvyšší z nich.
- U pohyblivých spojů se součinitel podle FAR 23 vztahuje k otlačení nejměkčího materiálu v uložení. Program jím dělí všechna RF, pro oko a čep je tedy přísnější. Otlačení pouzdra na mezi pevnosti nepočítá, to ověřte zvlášť.
- Součinitel 1,0 platí jen tehdy, když zkoušky napodobily skutečné napětí v kování i v okolní konstrukci, nebo když návrh spoje vychází z obsáhlých zkušebních dat.
- Valivá a kloubová ložiska se posuzují podle únosnosti od výrobce.

Hodnoty jsou z FAR 23.623, 23.625, 23.657 a 23.693 před změnou 23-64 a z předpisu LAA ČR UL 2 části I, § 303, ve znění 2019.
Číslo pro spoj s vůlí uvádí jen UL 2, FAR 23.623 ho nechává na posouzení. Ověřte je v předpisu, který pro vás platí.

## Metoda

**Osové zatížení.** Smyk a otlačení: `Pbru = k_br · Ftu · D · t`. Tah v oslabeném průřezu: `Ptu = k_t · Ftu · (W − D) · t`.
Mez kluzu: `Py = C · (Fty/Ftu) · (Pu)min`, kde (Pu)min je menší z obou předchozích.

**Příčné zatížení.** `Ptru = k_tru · Ftu · D · t` a `Pty = k_try · Fty · D · t` s pevností ve směru napříč. Součinitele
závisejí na poměru Aav/Abr, kde `Aav = 6 / (3/A1 + 1/A2 + 1/A3 + 1/A4)`. Plochy A1 až A4 program odvozuje pro oko
s rovnoběžnými boky souměrné podle osy. Pro jiný tvar výsledek neplatí.

**Šikmé zatížení.** Síla se rozloží do osy a napříč a platí `Ra^1,6 + Rtr^1,6 = 1`.

**Pouzdro.** `Pbry = 1,85 · Fcy · Dp · t` na průměru čepu.

**Čep.** Střih ve dvou plochách. Ohyb na rameni `b = t1/2 + δ + γ · t2/4`, moment `M = P · b/2`. Součinitel γ vyjadřuje,
že se otlačení soustředí k okrajům oka. Dovolené ohybové napětí Fb obsahuje plastickou rezervu plného kruhu a odvozuje
se z Ftu oceli; v zadání jde přepsat.

## Křivky

![Křivka s místem odečtu](curves.png)

Karta *Křivky* ukazuje grafy s vyznačeným místem odečtu. Křivky program volí podle slitiny, polotovaru, tloušťky
a směru vláken. V zadání jde vybrat jinou, změna materiálu ruční volbu zruší.

Mimo graf se nepočítá dál směrem nahoru: hodnota zůstane na okraji grafu, nebo se kontrola nespočte. Obojí je
v poznámkách.

Křivky jsou odečtené z tištěných grafů. Odchylka odečtu bývá do 0,01, u mezních křivek A a B do 0,02.

## Kde se zdroje rozcházejí

- **Ftu pro smyk a otlačení.** NASA bere pevnost napříč okem, Niu ve svém vzorci podél osy. Program používá nižší z obou,
  volbu jde změnit v části *Posouzení*.
- **D/t menší než 2.** Graf k_br končí křivkou pro D/t = 2, ta platí i pro silnější oka.
- **7075-T73, 7050-T74 a 2024-T8.** Legendy křivek je neuvádějí. Program bere křivku pro 7075-T6, u 2024-T8 pro 2024-T6, a hlásí to.
- **Mez kluzu čepu v ohybu.** NASA ji nepožaduje, Niu ji jinde doporučuje. Kontrola je volitelná a na začátku vypnutá;
  překročení Fty při provozním zatížení se ale vždy objeví v poznámkách.
- **Ocel nad 1241 MPa.** Křivky k_tru pro ni nejsou. Příčná únosnost se spočte jen po ruční volbě křivky.

## Co program neposuzuje

- složku síly, která tlačí čep k patce oka,
- jednostřižné spoje, únavu, vícenásobná oka a excentrické zatížení,
- dutý čep, čep s kombinací tahu a střihu a sevření vidlice maticí,
- titanové slitiny,
- hliníkové oko s příčným zatížením a směrem ST v rovině oka.

## Materiály

*Úpravy → Materiály* otevře knihovnu. Pevnosti jsou z příručky MIL-HDBK-5J, u každého řádku je tabulka a základ (A, B
nebo S). Plátovaný plech 2024 má v názvu Alclad. Příručka je zrušená a nahradila ji MMPDS, pro průkaz použijte platné hodnoty.

Oceli 4130, 4140 a 4340 mají v názvu pevnost po zušlechtění v ksi (1 ksi = 6,895 MPa), N&T je normalizovaný a popuštěný
stav. Tloušťka je mez, do které se ocel prokalí, u 4340 při kalení v oleji. Hodnoty zušlechtěných ocelí jsou bez statistického
základu, pevnost dílu je potřeba doložit zkouškou. Čep silnější než tato mez program nespočítá.

Vlastní materiál vznikne tlačítkem *Upravit kopii* a v seznamu má hvězdičku. Zadání si ukládá celý materiál, takže ho
pozdější změna knihovny neovlivní.

U protlačovaných profilů, tyčí 2024 a ručních výkovků je za tloušťkou i největší průřez polotovaru. Program ho nekontroluje.
Větší profil má v příručce nižší hodnoty: u 2024-T3511 nad 161 cm² klesne Fty napříč z 269 na 248 MPa. Tyč 7075-T651 platí
do průměru 101,6 mm, čtverec do 88,9 mm, obdélník do 76 × 152 mm a při menší tloušťce do šířky 254 mm.

Meze tloušťky jsou ostré. Oko tlusté 12,7 mm už patří do řádku od 12,7 mm, i když se ten předchozí liší jen o setiny.
Stejně se hlídá i stěna pouzdra podle jeho materiálu.

U zušlechtěné oceli rozhoduje rozměr při tepelném zpracování. Program zná jen hotový díl. Když se oko nebo pouzdro obrábí
až po zušlechtění, porovnejte s mezí průměr nebo tloušťku původního polotovaru.

Oko se musí vejít do zvoleného polotovaru. U vlastního hliníkového materiálu proto vyplňte i tloušťku polotovaru. Tlustší oko než rozsah materiálu program nepočítá, protože by pevnost
i křivky byly příliš příznivé.

## Protokol a soubory

*Soubor → Uložit protokol* zapíše PDF, Word nebo HTML: zadání, výkres, RF všech stavů, mezivýsledky, odečty z křivek
a poznámky. *Soubor → Tisknout protokol* ho pošle na tiskárnu. Tlačítko *Kopírovat* u výsledků vloží všechny kontroly
do schránky pro Excel.

Zadání se ukládá do souboru `.lug`. Vzhled a jazyk se mění v nabídce *Zobrazení*.

## Klávesové zkratky

| Zkratka | Příkaz |
|---|---|
| `Ctrl+N`, `Ctrl+O`, `Ctrl+S` | nové zadání, otevřít, uložit |
| `Ctrl+Z`, `Ctrl+Y` | zpět, znovu |
| `Ctrl+D` | přidat zatěžovací stav |
| `Ctrl+K` | materiály |
| `Ctrl+R`, `Ctrl+P` | uložit protokol, tisk |
| `F1` | manuál |
