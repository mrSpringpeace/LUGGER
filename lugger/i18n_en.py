"""Anglické překlady zdrojových textů."""
from __future__ import annotations

EN: dict[str, str] = {
    # okno a nabídky
    "Soubor": "File", "Úpravy": "Edit", "Zobrazení": "View", "Nápověda": "Help", "Hlavní lišta": "Main toolbar",
    "Nový": "New", "Otevřít…": "Open…", "Naposledy otevřené": "Recent files", "Příklady": "Examples", "Uložit": "Save",
    "Uložit jako…": "Save as…", "Uložit protokol…": "Save report…", "Tisknout protokol…": "Print report…", "Konec": "Quit",
    "Zpět": "Undo", "Znovu": "Redo", "Zpět: {what}": "Undo: {what}", "Znovu: {what}": "Redo: {what}",
    "Motiv": "Theme", "Šedý": "Grey", "Světlý": "Light", "Tmavý": "Dark", "Manuál": "Manual", "O programu": "About",
    "Materiály…": "Materials…", "Výkres": "Drawing", "Křivky": "Curves", "bez názvu": "untitled", "Zavřít": "Close",
    "Zrušit": "Cancel", "Zahodit": "Discard", "Smazat": "Delete", "Použít": "Use",
    "Hledat v manuálu": "Search the manual", "V manuálu to není.": "Not found in the manual.",
    "Statická pevnost dvojstřižných ok a čepů.": "Static strength of double-shear lugs and pins.",
    "Výsledky před použitím ověřte nezávislým výpočtem.": "Verify the results with an independent method before use.",
    "Licence použitých knihoven": "Licenses of the libraries used",
    "V programu nastala neočekávaná chyba.": "An unexpected error occurred in the program.",
    "Výsledky mohou být neúplné. Uložte si zadání pod jiným jménem a program spusťte znovu.":
        "Results may be incomplete. Save your work under another name and restart the program.",
    "Podrobnosti jsou v souboru {path}.": "Details are in {path}.",
    # soubory
    "Zadání LUGGER": "LUGGER project", "Otevřít zadání": "Open project", "Uložit zadání": "Save project", "Uložit protokol": "Save report",
    "Soubor {name} nejde otevřít.": "Cannot open {name}.", "Soubor {name} nejde uložit.": "Cannot save {name}.",
    "Soubor {name} už existuje. Přepsat?": "{name} already exists. Overwrite it?", "Uloženo.": "Saved.",
    "Protokol uložen: {name}": "Report saved: {name}", "PDF se nepodařilo zapsat.": "The PDF could not be written.",
    "Zadání má neuložené změny.": "The project has unsaved changes.", "neuložené zadání": "unsaved project", "oko": "lug",
    "Není to soubor programu LUGGER.": "This is not a LUGGER file.",
    "Soubor je z novější verze programu.": "The file comes from a newer version of the program.",
    "Zadání obsahuje hodnotu, kterou by program znovu neotevřel.": "The input contains a value the program could not open again.",
    "Soubor je poškozený.": "The file is damaged.",
    "V zadání je hodnota, která není číslo.": "An input value is not a number.",
    "Opravte označené pole, nebo změnu zrušte klávesou Esc.": "Correct the marked field, or cancel the change with Esc.",
    "Zadání má chybu, výsledky nejsou k dispozici.": "The input has an error, no results are available.",
    # příklady
    "Niu 9.8, příklad 1: osové zatížení": "Niu 9.8, example 1: axial load",
    "Niu 9.8, příklad 2: příčné zatížení": "Niu 9.8, example 2: transverse load",
    "Niu 9.8, příklad 3: šikmé zatížení": "Niu 9.8, example 3: oblique load",
    "Ocelové oko bez pouzder": "Steel lug without bushings", "Více zatěžovacích stavů": "Several load cases",
    # části a kontroly
    "Vnitřní oko": "Male lug", "Rameno vidlice": "Clevis arm", "Vidlice": "Clevis", "Čep": "Pin",
    "Smyk a otlačení": "Shear-bearing", "Tah v oslabeném průřezu": "Net-section tension", "Mez kluzu oka": "Lug yield",
    "Šikmé zatížení": "Oblique load", "Šikmé zatížení, mez kluzu": "Oblique load, yield", "Příčné zatížení": "Transverse load",
    "Příčné zatížení, mez kluzu": "Transverse load, yield", "Tlak k patce": "Push towards the shank",
    "Otlačení pouzdra, mez kluzu": "Bushing bearing yield", "Střih čepu": "Pin shear", "Ohyb čepu": "Pin bending",
    "Ohyb čepu, mez kluzu": "Pin bending, yield",
    # zadání
    "Název posouzení": "Title of the analysis", "Název": "Name", "Šířka W": "Width W", "Od středu díry k čelu a": "Hole centre to end a",
    "Tloušťka t2": "Thickness t2", "Tloušťka jednoho ramene t1": "Thickness of one arm t1", "Konec oka": "Lug end",
    "zaoblený R = W/2": "round, R = W/2", "hranatý": "square", "Materiál": "Material", "Vlákna podél osy oka": "Grain along the lug",
    "Vlákna napříč okem": "Grain across the lug",
    "Směr polotovaru, který leží v ose oka.": "The stock direction that lies along the lug axis.",
    "Směr polotovaru, který leží v rovině oka kolmo k ose.":
        "The stock direction that lies in the plane of the lug, normal to its axis.",
    "Průřez výkovku": "Billet cross-section", "Plocha průřezu ručního výkovku, podle ní se volí křivka.":
        "Cross-sectional area of the hand forging; the curve depends on it.",
    "Dělicí rovina kolmo k příčnému směru": "Parting plane normal to the transverse direction",
    "Vnější průměr pouzdra": "Bushing outer diameter", "bez pouzdra": "no bushing", "Materiál pouzdra": "Bushing material",
    "Křivka k_t": "Curve k_t", "Křivka k_tru": "Curve k_tru",
    "Tah v oslabeném průřezu. Ruční volba má přednost před materiálem.":
        "Net-section tension. A manual choice overrides the material.",
    "Příčné zatížení. Ruční volba má přednost před materiálem.": "Transverse load. A manual choice overrides the material.",
    "podle materiálu ({c})": "by material ({c})", "Převzít z vnitřního oka": "Copy from the male lug",
    "Zkopíruje všechno kromě tloušťky.": "Copies everything except the thickness.", "Převzetí rozměrů": "copy from the male lug",
    "Průměr": "Diameter", "Dovolené ohybové napětí Fb": "Allowable bending stress Fb", "podle Ftu": "from Ftu",
    "Zdánlivé napětí M/W při porušení plného kruhu, včetně plastické rezervy. Prázdné znamená podle Ftu oceli.":
        "Apparent stress M/W at failure of a solid round, plastic reserve included. Empty means derived from Ftu of the steel.",
    "Mezera mezi okem a ramenem δ": "Gap between lug and arm δ", "Zatížení": "Loads", "Zadané síly jsou": "Loads are",
    "početní (ultimate)": "ultimate", "provozní (limit)": "limit", "Přidat stav": "Add load case", "Smazat stav": "Delete load case",
    "Stav": "Case", "Síla [N]": "Force [N]", "α oka [°]": "α lug [°]", "α vidlice [°]": "α clevis [°]",
    "Úhel síly od osy oka: 0° tah v ose, 90° příčně, 180° tlak k patce.":
        "Angle of the force from the lug axis: 0° axial tension, 90° transverse, 180° push towards the shank.",
    "Úhel síly od osy vidlice. Prázdné znamená stejný jako u oka.":
        "Angle of the force from the clevis axis. Empty means the same as for the lug.",
    "Nový stav": "new load case", "Smazání stavu": "delete load case", "Vložení stavů": "paste load cases",
    "Posouzení": "Assessment", "Fitting factor": "Fitting factor",
    "Zvyšuje zatížení kování a spojů, běžně 1,15. Každé RF je jím už vydělené.":
        "Raises the load of fittings and joints, usually 1.15. Every RF is already divided by it.",
    "Podle druhu spoje…": "By the kind of joint…", "Fitting factor podle druhu spoje": "Fitting factor by the kind of joint",
    "Druh spoje": "Kind of joint", "Celkem při 1,5": "Total at 1.5", "Předpis": "Regulation",
    "Spoj ověřený zkouškami při provozním i početním zatížení, průběžný šev":
        "Joint proven by limit and ultimate load tests, continuous joint",
    "Nerozebíratelný spoj: nýty, zalisovaný čep": "Permanent joint: rivets, press-fitted pin",
    "Rozebíratelný spoj bez vůle: lícovaný čep nebo šroub": "Detachable joint without clearance: close-tolerance pin or bolt",
    "Připevnění sedačky a pásů": "Attachment of a seat or harness",
    "Spoj s vůlí, na který působí rázy nebo vibrace": "Joint with clearance subject to pounding or vibration",
    "Pohyblivý spoj v lanovém řízení": "Moving joint in a cable control system",
    "Pohyblivý spoj v řízení táhly": "Moving joint in a push-pull control system", "Závěs kormidla": "Control surface hinge",
    "Předpisy nerozlišují, jestli je spoj rozebíratelný. Rozhoduje, jestli má vůli a jestli se v něm něco pohybuje.":
        "The regulations do not ask whether a joint is detachable. What counts is clearance and motion.",
    "Součinitele se mezi sebou nenásobí, platí nejvyšší z nich. Celkem je součin se součinitelem bezpečnosti 1,5.":
        "The factors are not multiplied together, the highest one applies. Total is the product with the safety factor 1.5.",
    "U pohyblivých spojů se součinitel vztahuje k otlačení nejměkčího materiálu v uložení. Program jím dělí všechna RF, "
    "pro oko a čep je tedy přísnější. Otlačení pouzdra na mezi pevnosti nepočítá, to ověřte zvlášť.":
        "For moving joints the factor refers to bearing of the softest material in the joint. The program divides every RF by it, "
        "which is stricter for the lug and the pin. It does not compute ultimate bearing of the bushing; check that separately.",
    "Součinitel 1,0 platí jen tehdy, když zkoušky napodobily skutečné napětí v kování i v okolní konstrukci, "
    "nebo když návrh spoje vychází z obsáhlých zkušebních dat.":
        "The factor 1.0 holds only if the tests simulated the actual stresses in the fitting and in the surrounding structure, "
        "or if the design of the joint is based on comprehensive test data.",
    "Číslo 2,0 pro spoj s vůlí je z UL 2. FAR 23.623 žádá dostatečný součinitel otlačení, ale jeho velikost neuvádí.":
        "The number 2.0 for a joint with clearance is from UL 2. FAR 23.623 asks for a sufficient bearing factor but gives no value.",
    "Valivá a kloubová ložiska se posuzují podle únosnosti od výrobce.":
        "Rolling and spherical bearings are checked against the rating given by their maker.",
    "Hodnoty jsou z FAR 23 před změnou 23-64 a z UL 2 části I ve znění 2019. Ověřte je v předpisu, který pro vás platí.":
        "The values are from FAR 23 before amendment 23-64 and from the Czech rule UL 2 part I, 2019. "
        "Check the regulation that applies to you.",
    "Početní / provozní zatížení": "Ultimate / limit load", "Požadované RF": "Required RF",
    "Ftu pro smyk a otlačení": "Ftu for shear-bearing", "nižší z obou směrů": "lower of both directions",
    "napříč okem (NASA)": "across the lug (NASA)", "podél osy oka (Niu)": "along the lug (Niu)",
    "Zdroje se v tom rozcházejí. Nižší hodnota je na straně bezpečnosti.": "The sources disagree here. The lower value is conservative.",
    "Posuzovat mez kluzu čepu v ohybu": "Check pin bending against yield", "Zadejte číslo.": "Enter a number.", "Vyberte…": "Choose…",
    "Zadejte číslo bez oddělovače tisíců. Esc změnu zruší.": "Enter a number without a thousands separator. Esc cancels the change.",
    "Řádek „{row}“ nejde přečíst, nic se nevložilo.": "The row “{row}” cannot be read, nothing was pasted.",
    "Sloupce jsou název, síla v N, úhel ve stupních a případně úhel vidlice. Čísla pište bez oddělovače tisíců.":
        "The columns are name, force in N, angle in degrees and optionally the clevis angle. Write numbers without a thousands separator.",
    "V prvním sloupci jsou čísla. Co znamenají?": "The first column contains numbers. What are they?",
    "Označení stavu": "Case name", "Síla": "Force",
    # popisy kroků zpět
    "šířka": "width", "vzdálenost k čelu": "end distance", "tloušťka": "thickness", "konec oka": "lug end", "materiál": "material",
    "směr vláken": "grain direction", "průřez výkovku": "billet cross-section", "pouzdro": "bushing",
    "materiál pouzdra": "bushing material",
    "křivka": "curve", "průměr čepu": "pin diameter", "materiál čepu": "pin material", "ohybová pevnost čepu": "pin bending strength",
    "mezera": "gap", "druh sil": "kind of loads", "fitting factor": "fitting factor", "součinitel bezpečnosti": "safety factor",
    "požadované RF": "required RF", "směr Ftu": "direction of Ftu",
    # materiály
    "Materiály": "Materials", "Vlastní materiál": "Own material", "Rozsah tloušťky (popis)": "Thickness range (text)",
    "Křivky podle": "Curves as for", "Polotovar": "Product form", "Největší tloušťka polotovaru [mm]": "Largest stock thickness [mm]",
    "Zdroj hodnot": "Source of the values", "Zdroj": "Source", "Tloušťka": "Thickness", "ocel": "steel",
    "Rodina a polotovar určují jen volbu křivek. Prázdná pevnost se bere jako neznámá.":
        "The family and the product form only select the curves. An empty strength is treated as unknown.",
    "Ocel má jednu pevnost pro všechny směry, zadejte nejnižší.": "Steel has one strength for all directions, enter the lowest.",
    "Podle tloušťky polotovaru se volí křivky, u hliníku ji zadejte.":
        "The stock thickness selects the curves, enter it for aluminium.",
    "Zadejte název.": "Enter a name.", "Zadejte kladné číslo.": "Enter a positive number.",
    "Fty musí být zadané spolu s Ftu a nesmí být větší.": "Fty must be given together with Ftu and must not exceed it.",
    "Soubor s vlastními materiály {path} je poškozený. Program ho nezmění.":
        "The file with your own materials, {path}, is damaged. The program will not change it.",
    "Hledat, například 7075 nebo výkovek": "Search, for example 7075 or forging", "všechny polotovary": "all product forms",
    "Upravit kopii…": "Edit a copy…", "Upravit…": "Edit…",
    "Pevnosti v MPa. MIL-HDBK-5J je zrušená příručka, pro průkaz použijte platné hodnoty.":
        "Strengths in MPa. MIL-HDBK-5J is a cancelled handbook; use current values for substantiation.",
    "Smazat vlastní materiál {name}?": "Delete your material {name}?",
    "Vlastní materiály nejde uložit: {why}": "Your materials cannot be saved: {why}",
    "plech a deska": "sheet and plate", "tyč": "bar", "protlačovaný profil": "extrusion", "zápustkový výkovek": "die forging",
    "ruční výkovek": "hand forging", "Ftu L": "Ftu L", "Ftu LT": "Ftu LT", "Ftu ST": "Ftu ST", "Fty L": "Fty L", "Fty LT": "Fty LT",
    "Fty ST": "Fty ST", "Fcy": "Fcy", "Fsu": "Fsu",
    # křivky
    "ocel podle Ftu": "steel by Ftu", "2024-T3/T4 ≤ 12,7 mm": "2024-T3/T4 ≤ 12.7 mm", "2024-T3/T4 > 12,7 mm": "2024-T3/T4 > 12.7 mm",
    "ocel 862 MPa": "steel 862 MPa", "ocel 1034 MPa": "steel 1034 MPa", "ocel 1241 MPa": "steel 1241 MPa",
    "k_br: smyk a otlačení": "k_br: shear-bearing", "k_t: tah v oslabeném průřezu": "k_t: net-section tension",
    "C: mez kluzu oka": "C: lug yield", "k_tr: příčné zatížení": "k_tr: transverse load",
    "γ: rozložení otlačení na čepu": "γ: bearing distribution on the pin", "konzola": "cantilever",
    "Řez osou čepu": "Section through the pin",
    # výsledky
    "Výsledky": "Results", "Kopírovat": "Copy", "Zkopíruje RF všech stavů do schránky, třeba pro Excel.":
        "Copies the RF of all load cases to the clipboard, for example for Excel.",
    "Min. RF {rf}, vyhovuje": "Min. RF {rf}, PASS", "Min. RF {rf}, nevyhovuje": "Min. RF {rf}, FAIL",
    "Min. RF {rf}, posouzení není úplné": "Min. RF {rf}, analysis incomplete", "Bez výsledků": "No results",
    "Min. RF": "Min. RF", "Rozhoduje": "Governing", "Kontrola": "Check", "Únosnost": "Allowable", "Část": "Part", "Jednotka": "Unit",
    "Některou kontrolu nešlo spočítat.": "Some check could not be computed.",
    "{kind} zatížení {load} {unit}": "{kind} load {load} {unit}", "provozní": "limit", "početní": "ultimate",
    "Výpočet čepu": "Pin calculation", "Výpočet v ose oka": "Axial calculation", "Výpočet v příčném směru": "Transverse calculation",
    "Výpočet pouzdra": "Bushing calculation",
    # chyby v zadání
    "Průměr čepu musí být větší než nula.": "The pin diameter must be greater than zero.",
    "Čep {x:g} mm: hodnoty materiálu {m} platí nejvýš do {s:g} mm. Vyberte jiný materiál.":
        "Pin {x:g} mm: the values of {m} hold up to {s:g} mm only. Choose another material.",
    "Mezera nesmí být záporná.": "The gap must not be negative.",
    "Fitting factor musí být aspoň 1.": "The fitting factor must be at least 1.",
    "Součinitel bezpečnosti musí být aspoň 1.": "The safety factor must be at least 1.",
    "Požadované RF musí být větší než nula.": "The required RF must be greater than zero.",
    "Zadejte aspoň jeden zatěžovací stav.": "Enter at least one load case.",
    "Stav {name}: síla musí být větší než nula.": "Case {name}: the force must be greater than zero.",
    "{part}: tloušťka musí být větší než nula.": "{part}: the thickness must be greater than zero.",
    "{part}: vnější průměr pouzdra musí být větší než průměr čepu.": "{part}: the bushing must be larger than the pin.",
    "{part}: stěna pouzdra {x:g} mm je silnější, než pro jakou platí materiál {m} (nejvýš {s:g} mm). Vyberte jiný materiál.":
        "{part}: the bushing wall of {x:g} mm is thicker than the values of {m} allow ({s:g} mm at most). Choose another material.",
    "{part}: šířka musí být větší než průměr díry.": "{part}: the width must exceed the hole diameter.",
    "{part}: v místě díry je zaoblené oko užší než díra.": "{part}: the round lug is narrower than the hole at its centre.",
    "{part}: vzdálenost k čelu musí být větší než poloměr díry.": "{part}: the end distance must exceed the hole radius.",
    "{part}: rozměr {x:g} mm se nevejde do polotovaru {m} (nejvýš {s:g} mm). Vyberte materiál pro tlustší polotovar.":
        "{part}: the dimension {x:g} mm does not fit into the stock of {m} ({s:g} mm at most). Choose a thicker stock range.",
    "{part}: materiál {m} nemá zadanou tloušťku polotovaru, podle ní se volí křivky.":
        "{part}: the stock thickness of {m} is not given; it selects the curves.",
    "{part}: směry vláken podél a napříč musí být různé.": "{part}: the grain directions along and across must differ.",
    # poznámky k výpočtu
    "a/D = {x:.2f} je menší než 0,5: díra zasahuje přes okraj oka.": "a/D = {x:.2f} is below 0.5: the hole crosses the edge of the lug.",
    "a/D = {x:.2f} je za grafem k_br, použita hodnota pro 4.": "a/D = {x:.2f} is beyond the k_br chart, the value at 4 is used.",
    "D/t = {x:.1f} je mimo graf k_br (nejvýš 30).": "D/t = {x:.1f} is outside the k_br chart (30 at most).",
    "D/t = {x:.2f} je pod grafem k_br, použita křivka D/t = 2.": "D/t = {x:.2f} is below the k_br chart, the curve D/t = 2 is used.",
    "k_br omezuje mezní křivka {c}.": "k_br is limited by the cut-off curve {c}.",
    "k_br omezeno na {x:.2f} (polotovar o tloušťce od 12,7 mm).": "k_br is limited to {x:.2f} (stock 12.7 mm thick or more).",
    "Zaoblení začíná před dírou: v průřezu středem díry se počítá se šířkou {w:.1f} mm.":
        "The rounding starts ahead of the hole: a width of {w:.1f} mm is used in the section through the hole centre.",
    "W/D = {x:.2f} je za grafem k_t, počítá se s šířkou 5·D.": "W/D = {x:.2f} is beyond the k_t chart, a width of 5·D is used.",
    "(Pu)min/(Abr·Ftu) = {x:.2f} je za grafem C, použita hodnota pro 3.":
        "(Pu)min/(Abr·Ftu) = {x:.2f} is beyond the C chart, the value at 3 is used.",
    "Aav/Abr = {x:.2f} je za grafem, použita hodnota pro 1,4.": "Aav/Abr = {x:.2f} is beyond the chart, the value at 1.4 is used.",
    "Ftu = {f:.0f} MPa je nad rozsahem křivek k_tru pro ocel (1241 MPa). Křivku můžete zvolit ručně.":
        "Ftu = {f:.0f} MPa is above the k_tru curves for steel (1241 MPa). You can choose a curve by hand.",
    "γ = {g:.2f} leží v čárkované části grafu, kterou nedokládají zkoušky.":
        "γ = {g:.2f} lies in the dashed part of the chart, which is not supported by tests.",
    "k_tru leží pod křivkou konzoly: samostatný výpočet konzoly může dát vyšší únosnost.":
        "k_tru lies below the cantilever curve: a separate cantilever analysis may give a higher strength.",
    "{m}: chybí {what} ve směru {g}.": "{m}: {what} is missing for direction {g}.",
    "{m}: legenda křivek ho neuvádí, použita křivka pro {c} stejného polotovaru.":
        "{m} is not in the legend of the curves, the curve for {c} in the same form is used.",
    "{m}: legenda křivek tento polotovar neuvádí, použita křivka podobného materiálu.":
        "{m}: this product form is not in the legend of the curves, the curve of a similar material is used.",
    "Pro ruční výkovek zadejte průřez výkovku, podle něj se volí křivka.":
        "Enter the billet cross-section of the hand forging; the curve depends on it.",
    "Křivky pro příčné zatížení neplatí pro hliník se směrem ST v rovině oka.":
        "The transverse curves do not apply to aluminium with the ST direction in the plane of the lug.",
    "Síla tlačí čep k patce oka. Tuto složku metoda neposuzuje, ověřte ji zvlášť.":
        "The force pushes the pin towards the shank. The method does not cover this component, check it separately.",
    "Chybí Fcy pouzdra.": "Fcy of the bushing is missing.",
    "Chybí Ftu čepu, zadejte ho nebo vyplňte Fb.": "Ftu of the pin is missing, enter it or fill in Fb.",
    "Chybí Fty čepu.": "Fty of the pin is missing.", "Chybí Fsu čepu.": "Fsu of the pin is missing.",
    "Pro čep z jiného materiálu než oceli je dovolené ohybové napětí Ftu, bez plastické rezervy.":
        "For a pin of a material other than steel the allowable bending stress is Ftu, without plastic reserve.",
    "Při provozním zatížení je ohybové napětí v čepu {s:.0f} MPa, víc než Fty = {f:.0f} MPa.":
        "At limit load the pin bending stress is {s:.0f} MPa, above Fty = {f:.0f} MPa.",
    "Rozložení otlačení nejde určit, počítá se γ = 1.": "The bearing distribution cannot be determined, γ = 1 is used.",
    # protokol
    "Posouzení oka": "Lug analysis", "Zadání": "Input", "Rozměry": "Dimensions", "Šířka W [mm]": "Width W [mm]",
    "Od středu díry k čelu a [mm]": "Hole centre to end a [mm]", "Tloušťka t [mm]": "Thickness t [mm]", "Pouzdro [mm]": "Bushing [mm]",
    "Vlákna podél / napříč": "Grain along / across", "Průřez výkovku [cm²]": "Billet cross-section [cm²]",
    "Průměr čepu [mm]": "Pin diameter [mm]", "Mezera mezi okem a ramenem δ [mm]": "Gap between lug and arm δ [mm]",
    "Křivka {k} zvolená ručně": "Curve {k} chosen by hand", "Materiály [MPa]": "Materials [MPa]", "Pouzdro oka": "Lug bushing",
    "Pouzdro vidlice": "Clevis bushing", "Mez kluzu čepu v ohybu": "Pin bending against yield", "posuzuje se": "checked",
    "neposuzuje se": "not checked", "Zatěžovací stavy": "Load cases", "Kontroly": "Checks", "Mezivýsledky": "Intermediate results",
    "Otazník znamená, že některou kontrolu nešlo spočítat. Taková kontrola má v tabulce pomlčku.":
        "A question mark means that some check could not be computed. Such a check has a dash in the table.",
    "RF = únosnost / (fitting factor · zatížení).": "RF = allowable / (fitting factor · load).", "Odečty z křivek": "Curve readings",
    "Působící zatížení": "Applied load", "Poznámky": "Notes", "Podklady": "References",
    "Metoda: Niu, Airframe Stress Analysis and Sizing, kap. 9.8; NASA TM X-73305, Vol. I, odd. B2 (Melcon a Hoblit).":
        "Method: Niu, Airframe Stress Analysis and Sizing, ch. 9.8; NASA TM X-73305, Vol. I, Sec. B2 (Melcon and Hoblit).",
    "Pevnosti z knihovny: MIL-HDBK-5J (2003), zrušená a nahrazená MMPDS. Pro průkaz použijte platné hodnoty.":
        "Library strengths: MIL-HDBK-5J (2003), cancelled and superseded by MMPDS. Use current values for substantiation.",
}
