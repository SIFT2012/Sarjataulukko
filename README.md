# SIF C-tytöt 12 – ottelut ja sarjataulukko

Puhelimeen asennettava web-sovellus (PWA) Sjundeå IF:n C-tytöt 12 -kilpasarjan joukkueelle:

- **Ottelut:** tulevat ja pelatut ottelut
- **Ottelusivu:** tulos, puoliajat, heitot, torjunnat, jäähyt sekä pelaaja- ja maalivahtitilastot
- **Taulukko:** sarjataulukko, Final Four -paikat (top 4) merkittyinä
- **Pelaajat:** kauden tilastot pelaajittain

Tiedot tulevat [Aktia tulospalvelusta](https://tulospalvelu.finnhandball.net/team/104361/results).

## Miten tiedot päivittyvät

GitHub Actions ajaa `scripts/scrape.mjs`-skriptin ajastetusti: SIF:n pelipäivinä tunnin välein klo 9–20 ja lisäksi joka päivä kerran klo 22.17 (Suomen talviaikaa; kesällä tuntia myöhemmin). Skripti avaa tulospalvelun sivut oikealla selaimella (Playwright), lukee ottelut, tilastot ja taulukon, ja tallentaa ne tiedostoon `public/data.json`. Sen jälkeen sivu julkaistaan GitHub Pagesiin.

Päivityksen voi käynnistää myös käsin: **Actions → Päivitä tiedot ja julkaise → Run workflow**.

Jos haku epäonnistuu (esim. tulospalvelun sivu muuttuu), sovellus näyttää viimeisimmät onnistuneesti haetut tiedot.

## Käyttöönotto (kerran)

1. **Settings → Pages → Build and deployment → Source:** valitse **GitHub Actions**.
2. **Settings → Actions → General → Workflow permissions:** valitse **Read and write permissions** (tarvitaan, jotta päivitetty `data.json` voidaan tallentaa).
3. Käynnistä **Actions → Päivitä tiedot ja julkaise → Run workflow**.

Sovellus löytyy osoitteesta `https://sift2012.github.io/Sarjataulukko/`.

## Asentaminen puhelimeen

Sovellus ehdottaa asennusta itse ponnahdusikkunalla (Androidilla Asenna-painike, iPhonella ohjeet). Jos ikkunan sulkee, se ei näy kahteen viikkoon, mutta asennuksen voi aloittaa sivun alalaidan linkistä *Asenna sovellus*.


- **iPhone (Safari):** Jaa → Lisää Koti-valikkoon
- **Android (Chrome):** valikko ⋮ → Asenna sovellus / Lisää aloitusnäytölle

## Toinen joukkue tai kausi

Skriptin asetukset ovat ympäristömuuttujia (`TEAM_ID`, `TEAM`, `TEAM_NAME`, `CATEGORY`, `SEASON`). Uudelle kaudelle riittää yleensä vaihtaa `SEASON` ja `TEAM_ID` skriptin oletuksiin.

## Kehitys paikallisesti

```sh
npm install
npx playwright install chromium
npm run scrape   # hakee uudet tiedot public/data.json-tiedostoon
npm start        # avaa sovelluksen osoitteessa http://localhost:3000
```

## Tietosuoja

Sovellus näyttää alaikäisten pelaajien nimiä ja tilastoja, jotka ovat julkisesti tulospalvelussa. GitHub Pages -sivu on julkinen, jos repo on julkinen tai Pages-näkyvyyttä ei ole rajattu.
