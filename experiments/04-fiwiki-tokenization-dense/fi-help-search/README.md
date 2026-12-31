<a name="the-printing-and-scrolling-cases"></a>

# Keep the top row visible in LibreOffice Calc

**Meghan MacKrell** · Technical writing and localization · December 2026  
[Printable writing sample (PDF, 3 pages)](Meghan-MacKrell-Calc-Guide.pdf) · [Full search study (04.1)](SEARCH-STUDY.md)

> The Finnish Calc Help article on freezing rows switches to English just as readers need to select a menu command. I revised the instructions to match the Finnish interface and proposed adding the command to the Help index so readers could find the article.

If row 1 contains your column headings, freeze it so the headings stay on screen as you scroll. This guide uses the menu bar in LibreOffice Calc 26.2.

*Jos sarakeotsikot ovat rivillä 1, kiinnitä se, jotta otsikot pysyvät näkyvissä vierittäessäsi taulukkoa. Ohjeessa käytetään LibreOffice Calc 26.2:n valikkoriviä.*

## Freeze row 1 · Kiinnitä rivi 1

Before you start, make sure the window isn’t split and no rows or columns are frozen.

*Varmista ensin, ettei ikkunaa ole jaettu. Tarkista myös, ettei rivejä eikä sarakkeita ole kiinnitetty.*

| Step | English | Suomi |
| --- | --- | --- |
| 1 | Click the row number **2** on the left. Calc freezes the rows above the row you select. | Napsauta rivinumeroa **2** vasemmalla. Calc kiinnittää valitun rivin yläpuolella olevat rivit. |
| 2 | Choose **View > Freeze Rows and Columns**. | Valitse **Näytä > Kiinnitä rivit ja sarakkeet**. |
| 3 | Scroll down. Check that row 1 stays visible as the other rows move. | Vieritä taulukkoa alaspäin. Tarkista, että rivi 1 pysyy näkyvissä, kun muut rivit liikkuvat. |

**To unfreeze the row,** choose the same command again.  
**Voit poistaa kiinnityksen** valitsemalla saman komennon uudelleen.

### What you should see · Esimerkki

In this example, rows 2–197 have scrolled out of view. The headings in row 1 are still visible above row 198.

*Rivi 1 pysyy rivin 198 yläpuolella. Rivit 2–197 ovat vierineet pois näkyvistä.*

| Row | A | B | C |
| ---: | --- | --- | ---: |
| **1** | **Kirjasto** | **Kieli** | **Vuosi** |
| 198 | Helsinki | englanti | 2020 |
| 199 | Tampere | suomi | 2021 |
| 200 | Oulu | ruotsi | 2022 |

**Printing instead?** Freezing a row affects what you see on screen. To put the headings on every printed page, [set the rows to repeat in the print range](https://help.libreoffice.org/26.2/en-US/text/scalc/guide/print_title_row.html).

*Tulostatko? Rivin kiinnittäminen ei vaikuta tulostukseen. Jos haluat sarakeotsikot jokaiselle tulostettavalle sivulle, määritä toistettavat rivit tulostusalueen asetuksissa.*

---

## Why I rewrote the instructions

While testing Finnish help search, I found the [right Calc 26.2 article](https://help.libreoffice.org/26.2/fi/text/scalc/guide/line_fix.html) for keeping headings visible. In step 2, readers had to match an English instruction to a Finnish menu.

| Original step 2 | Proposed Finnish step 2 |
| --- | --- |
| Choose View - Freeze Rows and Columns. | Valitse **Näytä > Kiinnitä rivit ja sarakkeet**. |

I checked the [help translation](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/helpcontent2/source/text/scalc/guide.po#L7877-L7884), the [View menu](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L27327-L27335) and the [command label](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/officecfg/registry/data/org/openoffice/Office/UI.po#L629-L637). The instruction had no Finnish translation, but the interface already had Finnish labels.

Although *jäädytä* is a literal translation of “freeze,” Finnish Calc uses *kiinnitä* (“pin”). I used the existing Finnish command so readers can match the instructions directly to the menu they see on screen.

I also narrowed the task to one row, explained why to select the row below it and added a way to check the result. This guide is my proposed revision for Calc 26.2.

## Could readers find the guide by its Finnish command?

In the Finnish Calc Help bookmark index, I searched for `Kiinnitä`. No entries appeared. I cleared the field and searched for `freezing`. Six entries linked to the guide. The [Finnish index terms](https://github.com/LibreOffice/translations/blob/3c46e19d1baad36f8ecafd7e2be5fde6ca2eaee1/source/fi/helpcontent2/source/text/scalc/guide.po#L7832-L7839) were untranslated. I’d add the exact command to the translated terms and repeat both searches.

The two search systems I compared in the [search study](SEARCH-STUDY.md) used article titles and text. The missing index terms could not have affected those results.

## How I’d test the revision

I’d give Finnish-speaking Calc users the same spreadsheet with headings in row 1. One group would use the original instructions and the other would use the revision. I’d use the same prompt for both groups.

> Vieritä taulukkoa riville 200 niin, että vain otsikkorivi pysyy paikallaan.  
> *Scroll to row 200 while keeping only the heading row fixed.*

For each group, I’d record the percentage of participants who reach row 200 without help and keep only row 1 fixed. I’d also record where anyone got stuck, especially which row they selected and which menu they opened. I haven’t run this test yet.
