# Werdens PDF

> PDF lezen en bewerken — het Acrobat-alternatief van Werdens OS.

**Werdens PDF** is het PDF-programma van **Werdens Media**, onderdeel van **Werdens OS**. Het
leest, bewerkt, vult, ondertekent, vergelijkt en optimaliseert PDF-bestanden, haalt tekst eruit
met OCR en exporteert naar andere formaten. De interface is Nederlandstalig.

## Wat het is

Een native desktop-app (Rust + egui) met een Acrobat-achtig venster: tabbladen, modusbalk,
gereedschapspaneel, documentgebied en een rechterpaneel met paginanavigatie. Er is ook een
OCR-worker, een CLI en een webvariant. Alles wat de app kan, is ook via de opdrachtregel en via
een AI-agent aan te sturen.

Het is een fork van [PdfCraft](https://github.com/storytold/pdfcraft) (Apache-2.0, © de
PdfCraft-bijdragers), afgetakt van commit `80acbd07015bf99c396e170c260bbf323f1605fe`. De engine
en het bestandsformaat zijn **ongewijzigd**; alleen naam, huisstijl, koppelingen en packaging zijn
van Werdens Media. Zie [ATTRIBUTION.md](ATTRIBUTION.md) voor de volledige herkomst en licenties.

Let op: `vendor/` is een byte-voor-byte snapshot van third-party crates met een eigen SHA-256-tabel
in `vendor/README.md`; daar is bewust niets in gewijzigd.

## Status

De app is nog **alpha** — upstream meldt zelf dat de PDF-functies nog niet klaar zijn voor
dagelijks werk. Daarom staat **LibreOffice** standaard naast de Werdens-apps op Werdens OS, tot de
forks stabiel zijn.

## Bouwen

```bash
cargo build -p werdenspdf --release
```

Op Debian/Ubuntu zijn `pkg-config`, `libasound2-dev` en een C/C++-compiler nodig.

## Huisstijl

Het icoon en het woordmerk zijn eigen werk van Werdens Media, getraceerd uit het Werdens
Media-logo, en worden gegenereerd met `tools/make_brand.py`. De rebrand zelf is reproduceerbaar
met `tools/rebrand.py` (idempotent).

## Herkomst van onderdelen

Dit is eigen werk van Werdens Media; er is geen code, tekst of asset uit andere projecten overgenomen. Genoemd ter vergelijking (niet overgenomen): Stirling-Tools/Stirling-PDF.

Onderstaande projecten zijn alleen ter vergelijking bekeken en zijn geen overgenomen werk:

- [Stirling-Tools/Stirling-PDF](https://github.com/Stirling-Tools/Stirling-PDF) — zelf-gehoste PDF-toolkit: samenvoegen, splitsen, OCR, formulieren invullen en ondertekenen. Goed referentiepunt voor wat een PDF-programma nog meer kan.

## Licentie

MIT OR Apache-2.0. De eigen huisstijl is van Werdens Media; de rest van de code en assets komt van
PdfCraft — zie [ATTRIBUTION.md](ATTRIBUTION.md).
