# Beursbaas live: opslag en continuïteit (voor de developer)

## Opslag van de student

- **SCORM 2004 (4th edition)**, één SCO. Tussenstand in `cmi.suspend_data` (max. 64.000 tekens).
  Een student met 12 weken intensief handelen zit rond de 5 à 10 kB.
- Na **elke** order, beheermoment of boeking wordt de stand weggeschreven en binnen 250 ms
  gecommit. Ook bij `visibilitychange` (tab naar achtergrond) en `pagehide` wordt gecommit.
- `cmi.exit = suspend` zolang de opdracht loopt, zodat de leeromgeving dezelfde poging hervat.
  **Controleer in de leeromgeving dat een nieuwe start dezelfde poging hervat en geen nieuwe poging maakt.**
- **Reservekopie:** elke stand staat ook in `localStorage` van het apparaat, met een teller `rev`.
  Bij openen wint de nieuwste (hoogste `rev`); wint de reservekopie, dan wordt die direct
  teruggeschreven naar de leeromgeving. Dit vangt een mislukte commit (bijv. wifi weg) op.
- **Back-up door de student:** tabblad Gegevens → back-up downloaden (JSON) en terugzetten.
  Vangnet als de leeromgeving toch een nieuwe poging start of gegevens kwijtraakt.
- **Afronden:** `cmi.completion_status = completed`, plus `cmi.score.scaled/raw` (procesScore) en
  drie `cmi.objectives` (spreiding-bewaakt, objectief-gebleven, beslissingen-onderbouwd).
  Uit te zetten met `EXTRA_SCORM = false` in het script.

## De stand is een grootboek, geen momentopname

- Elke order bewaart **datum, product, aantal, uitvoeringskoers, kosten** (en sprinterserie).
  De stand hangt dus niet af van koersen die later uit het koersbestand verdwijnen.
- Dividend, coupons van staatsleningen en knock-outs worden **één keer geboekt** (met bedrag)
  en bewaard. Een veld `gb` houdt bij tot welke beursdag er geboekt is; nooit dubbel.
- Cash, posities, gemiddelde aankoopprijs en resultaat worden telkens uit dit grootboek berekend.
- Per product wordt de laatst bekende koers (`lk`) bewaard, als vangnet als een product
  ooit uit het koersbestand verdwijnt.
- Het formaat heeft een versienummer (`v: 2`), zodat een latere versie oude standen kan omzetten.

## Koersen

- Bron: `https://<account>.github.io/aycl-koersen/koersen.json` (zie README). Bij openen en
  daarna elke 30 minuten wordt gekeken of er een nieuwer bestand is (time-out 8 s).
- Volgorde bij ophalen: online → eerder opgehaald op dit apparaat (`localStorage`) →
  meegebakken in het pakket. De student ziet altijd welke bron gebruikt wordt.
- Fondsen en sprinters worden in het koersscript **deterministisch vanaf een vaste ankerdatum**
  berekend: geen verborgen serverstand. Ankerdatum en producten niet wijzigen tijdens een schooljaar.

## Bekende grenzen

- Twee tabbladen tegelijk open: de laatste die opslaat wint. De kans is klein (elke actie slaat direct op).
- Draait de leeromgeving het pakket op een domein met een strenge Content-Security-Policy,
  dan kan `fetch` naar github.io geblokkeerd zijn. Het pakket werkt dan door met de meegebakken
  koersen; test dit één keer in de echte leeromgeving.
- `KOERSEN_URL` staat bovenin het script in `index.html` en moet naar jullie eigen GitHub Pages wijzen.
