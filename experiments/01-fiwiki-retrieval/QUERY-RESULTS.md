# Finnish word forms and search ranks

The table shows 20 searches using **inflected forms** of article titles, such as *ruuassa* (“in the food”) for *Ruoka* (“food”). Each linked article is the target assigned before scoring. Both versions used **BM25**, a keyword ranking method. The surface-form version used the words as written after Unicode normalization and case folding. The lemmatized version used an eligible **lemma** (dictionary headword) when the word analyzer agreed on one. It kept the normalized word form otherwise.

The English glosses describe the linked articles. “Unranked” means the assigned article received no positive score. Other articles could still appear in the results. [Finnish search experiment](README.md)

| Assigned article | Inflected query | Search term in lemmatized BM25 | Surface-form BM25 rank | Lemmatized BM25 rank |
| --- | --- | --- | ---: | ---: |
| [Hulluus](https://fi.wikipedia.org/w/index.php?oldid=24042451) (madness) | `Hulluudessa` | `hulluus` | Unranked | 1 |
| [Liike](https://fi.wikipedia.org/w/index.php?oldid=22265925) (movement or shop) | `Liikkeessä` | `liikkeessä` | Unranked | Unranked |
| [Räjähdys](https://fi.wikipedia.org/w/index.php?oldid=23739612) (explosion) | `Räjähdyksessä` | `räjähdys` | Unranked | 1 |
| [Kysymys](https://fi.wikipedia.org/w/index.php?oldid=24000766) (question) | `Kysymyksessä` | `kysymys` | Unranked | 1 |
| [Viesti](https://fi.wikipedia.org/w/index.php?oldid=23504287) (message or relay) | `Viestissä` | `viesti` | Unranked | 1 |
| [Syli](https://fi.wikipedia.org/w/index.php?oldid=24329662) (fathom, an old unit of measure) | `Sylissä` | `syli` | Unranked | 1 |
| [Ruoka](https://fi.wikipedia.org/w/index.php?oldid=24389903) (food) | `Ruuassa` | `ruoka` | Unranked | 1 |
| [Tulevaisuus](https://fi.wikipedia.org/w/index.php?oldid=22816838) (future) | `Tulevaisuudessa` | `tulevaisuudessa` | Unranked | Unranked |
| [Seminaari](https://fi.wikipedia.org/w/index.php?oldid=22173809) (seminar) | `Seminaarissa` | `seminaarissa` | Unranked | Unranked |
| [Totuus](https://fi.wikipedia.org/w/index.php?oldid=24181849) (truth) | `Totuudessa` | `totuus` | Unranked | 1 |
| [Ilma](https://fi.wikipedia.org/w/index.php?oldid=23701103) (air) | `Ilmassa` | `ilma` | Unranked | 1 |
| [Epävarmuus](https://fi.wikipedia.org/w/index.php?oldid=24057655) (uncertainty) | `Epävarmuudessa` | `epävarmuudessa` | Unranked | Unranked |
| [Unioni](https://fi.wikipedia.org/w/index.php?oldid=17353174) (union) | `Unionissa` | `unionissa` | Unranked | Unranked |
| [Asema](https://fi.wikipedia.org/w/index.php?oldid=23879426) (station) | `Asemassa` | `asemassa` | Unranked | Unranked |
| [Pimeys](https://fi.wikipedia.org/w/index.php?oldid=22803441) (darkness) | `Pimeydessä` | `pimeys` | Unranked | 1 |
| [Teko](https://fi.wikipedia.org/w/index.php?oldid=21734885) (Finnish word processor) | `Teossa` | `teossa` | Unranked | Unranked |
| [Sali](https://fi.wikipedia.org/w/index.php?oldid=20931871) (hall or large room) | `Salissa` | `salissa` | Unranked | Unranked |
| [Myymälä](https://fi.wikipedia.org/w/index.php?oldid=20953199) (shop) | `Myymälässä` | `myymälä` | Unranked | 1 |
| [Pahoinvointi](https://fi.wikipedia.org/w/index.php?oldid=22518706) (nausea) | `Pahoinvoinnissa` | `pahoinvointi` | Unranked | 1 |
| [Lehti](https://fi.wikipedia.org/w/index.php?oldid=22197930) (leaf or periodical) | `Lehdessä` | `lehti` | Unranked | 3 |

<a name="teossa-source-context"></a>

The source sentence in Finnish-FTB, a collection of annotated Finnish sentences, uses *heinän teossa* (“making hay”). The assigned *Teko* page describes a word processor. [How experiment 02 handled this case](../02-fiwiki-query-expansion/README.md#relevance-of-the-top-ten)

## Exact-title and made-up searches

Each article also had an exact-title comparison query and an **edit-matched nonword**, a made-up word built using the same kinds of spelling changes as the inflected query. The rank columns show the assigned article’s position for the exact-title query. The nonwords returned zero matches under both search configurations.

| Exact title | Edit-matched nonword | Exact-title rank in surface-form BM25 | Exact-title rank in lemmatized BM25 |
| --- | --- | ---: | ---: |
| `Hulluus` | `Hulluumijse` | 2 | 1 |
| `Liike` | `Liidköejpo` | 2 | 4 |
| `Räjähdys` | `Räjähdyfridsy` | 1 | 1 |
| `Kysymys` | `Kysymygfulsa` | 1 | 1 |
| `Viesti` | `Viestibwa` | 1 | 1 |
| `Syli` | `Sylidra` | 1 | 1 |
| `Ruoka` | `Reuehpa` | 1 | 1 |
| `Tulevaisuus` | `Tulevaisuutäkse` | 2 | 2 |
| `Seminaari` | `Seminaarirgo` | 1 | 1 |
| `Totuus` | `Totuuhytsö` | 1 | 1 |
| `Ilma` | `Ilmowha` | 1 | 1 |
| `Epävarmuus` | `Epävarmuuzymsi` | 1 | 1 |
| `Unioni` | `Unionizhe` | 1 | 1 |
| `Asema` | `Asemäbda` | 2 | 3 |
| `Pimeys` | `Pimeybupsy` | 1 | 1 |
| `Teko` | `Teuzpe` | 1 | 1 |
| `Sali` | `Saligpu` | 3 | 3 |
| `Myymälä` | `Myymälamvä` | 1 | 1 |
| `Pahoinvointi` | `Pahoinvoincijre` | 1 | 1 |
| `Lehti` | `Lehmordy` | 1 | 3 |

The complete scored results record all 60 searches and why the system kept particular words unchanged. [Query fixture](fiwiki-20261201-independent-triplets.json) · [Complete scored results](retrieval/fiwiki-20261201-retrieval-results.json)
