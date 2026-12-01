# AYCL koersbestand (voor de Beursbaas-SCORM)

Deze repository doet één ding: elke werkdag de slotkoersen ophalen en ze als **`docs/koersen.json`**
online zetten via **GitHub Pages**. Het SCORM-pakket "Beursbaas live" leest dat bestand.
Er is geen server, geen database en geen API-sleutel.

## Eenmalig instellen (10 minuten)

1. Maak een nieuwe **openbare** repository, bijvoorbeeld `aycl-koersen`, en zet deze bestanden erin.
2. **Settings → Actions → General → Workflow permissions** → kies **Read and write permissions**.
3. **Settings → Pages** → *Source*: **Deploy from a branch**, *Branch*: `main`, map **`/docs`** → Save.
4. Tabblad **Actions** → "Koersen bijwerken" → **Run workflow** (eerste keer handmatig).
5. Na een paar minuten staat het bestand op
   `https://<jouw-account>.github.io/aycl-koersen/koersen.json`.
   Open `https://<jouw-account>.github.io/aycl-koersen/` om te controleren of het werkt.
6. Geef dat adres door: het moet in het SCORM-pakket bij `KOERSEN_URL` staan.

## Hoe het werkt

- `koersen_ophalen.py` haalt slotkoersen op (Yahoo Finance via `yfinance`) en rente en
  wisselkoers bij de Europese Centrale Bank.
- **Staatsleningen** krijgen een koers berekend uit de ECB-rentecurve.
- **Fondsen** zijn een mandje echte ETF's min de lopende kosten.
- **Sprinters** hebben hefboom, financieringskosten en knock-out.
- Fondsen en sprinters worden elke keer **opnieuw berekend vanaf een vaste ankerdatum** (`ANKER`
  in het script). Er is dus geen tussenstand die kwijt kan raken: draai je het script twee keer,
  dan krijg je dezelfde koersen. **Wijzig `ANKER` niet tijdens een lopend schooljaar**, anders
  verschuiven de fondskoersen en sprinterseries voor studenten die al bezig zijn.
- De Action draait twee keer per werkdag (avond en middag als vangnet).
- Het bestand bevat ruim een jaar koershistorie (voor grafieken), dividenden en knock-outs.

## Producten wijzigen

Pas `catalogus.json` aan (zelfde formaat als in de Beursbaas-app). Een nieuw product heeft
`"bron": "live"` en een Yahoo-ticker nodig. **Verwijder geen producten tijdens een schooljaar**:
studenten die het bezitten, zien dan alleen nog de laatst bekende koers.

## Continuïteit en risico's

| Risico | Wat er gebeurt | Wat je doet |
|---|---|---|
| Yahoo werkt een dag niet | De Action faalt, het oude bestand blijft staan | Niets; de middagrun probeert het opnieuw |
| Action staat stil (60 dagen geen activiteit) | Gebeurt niet, want de Action commit zelf elke dag | Zo nodig weer aanzetten via Actions |
| GitHub Pages onbereikbaar | Het SCORM-pakket gebruikt de laatst opgehaalde koersen op dat apparaat, of de koersen die erin zijn meegebakken | Niets |
| Schoolnetwerk blokkeert github.io | Zelfde als hierboven; student ziet een melding | Vraag ICT om `*.github.io` toe te staan |

Yahoo staat commercieel hergebruik van zijn data officieel niet toe. Voor een besloten
oefenomgeving is het risico klein, maar weeg het mee bij brede uitrol.
