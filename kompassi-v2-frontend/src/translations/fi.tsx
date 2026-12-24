import { JSX, ReactNode } from "react";
import type { Translations } from "./en";

/// Mark untranslated English strings with this
/// Eg.
/// { foo: UNTRANSLATED("bar") }
function UNTRANSLATED<T>(wat: T): T {
  return wat;
}

const slugPatternDescription =
  "Käytä vain pieniä kirjaimia a–z, numeroita 0–9 ja väliviivoja (-).";
const fieldSlugPatternDescription =
  "Käytä vain pieniä kirjaimia a–z, numeroita 0–9, alaviivoja (_), väliviivoja (-) ja pisteitä (.).";

const translations: Translations = {
  Common: {
    ok: "OK",
    cancel: "Peruuta",
    submit: "Lähetä",
    search: "Haku",
    somethingWentWrong:
      "Jokin meni pieleen. JavaScript-konsolissa voi olla lisätietoja.",
    actions: "Toiminnot",
    standardActions: {
      save: "Tallenna",
      open: "Avaa",
      edit: "Muokkaa",
      delete: "Poista",
      create: "Uusi",
      close: "Sulje",
    },
  },
  Profile: {
    singleTitle: "Profiili",
    attributes: {
      displayName: "Nimi",
      firstName: "Etunimi",
      lastName: "Sukunimi",
      nick: "Nick",
      phoneNumber: "Puhelinnumero",
      email: "Sähköpostiosoite",
      discordHandle: "Discord-tunnus",
    },
    advancedAttributes: {
      displayName: {
        title: "Nimi",
      },
      firstName: {
        title: "Etunimi",
      },
      lastName: {
        title: "Sukunimi",
      },
      nick: {
        title: "Nick",
      },
      phoneNumber: {
        title: "Puhelinnumero",
      },
      email: {
        title: "Sähköpostiosoite",
      },
      discordHandle: {
        title: "Discord-tunnus",
      },
    },
    keysView: {
      title: "Salausavaimet",
      description:
        "Kompassissa säilytettävät luottamukselliset tiedot salataan tietyissä tapauksissa epäsymmetrisellä salauksella. " +
        "Jos sinun tarvitsee toimia vastaanottajana tällaisille tiedoille, tarvitset salausavainparin. " +
        "Voit luoda sellaisen alla. " +
        "Avainparin luonti edellyttää salasanaasi, koska yksityinen avain salataan sillä. " +
        "Tulevaisuudessa mahdollistamme tehokäyttäjille omilla laitteilla säilytettävien salausavainten käytön, " +
        "jotta yksityinen avain ei koskaan poistu laitteelta.",
      resetPasswordWarning: (
        <>
          <strong>Varoitus!</strong> Jos unohdat salasanasi ja resetoit sen,
          menetät salausavaimesi ja kaikki sillä salatut tiedot.
        </>
      ),
      attributes: {
        id: {
          title: "Tunniste",
        },
        createdAt: {
          title: "Luotu",
        },
        actions: {
          title: "Toiminnot",
        },
        password: {
          title: "Salasana",
          helpText: "Syötä salasanasi yksityisen avaimen salaamista varten.",
        },
      },
      actions: {
        generate: {
          title: "Luo avainpari",
          enterPassword:
            "Syötä salasanasi yksityisen avaimen salaamista varten.",
          modalActions: {
            submit: "Luo avainpari",
            cancel: "Peruuta",
          },
        },
        revoke: {
          title: "Mitätöi avainpari",
          confirmation: (formattedCreatedAt: string) => (
            <>
              Haluatko varmasti mitätöidä avainparin, joka luotiin{" "}
              <strong>{formattedCreatedAt}</strong>? Mitätöidyllä avainparilla
              salattua tietoa ei voi enää purkaa. Tätä toimintoa ei voi perua.
            </>
          ),
          modalActions: {
            submit: "Mitätöi",
            cancel: "Peruuta",
          },
        },
      },
    },
  },
  TransferConsentForm: {
    title: "Henkilötietojen luovutus",
    message: (
      <>
        Kun täytät tämän lomakkeen, henkilötietojasi siirretään rekisteristä
        toiseen seuraavasti. Lisäksi vastaanottajan rekisteriin liitetään ne
        henkilötiedot, jotka annat tällä lomakkeella.
      </>
    ),
    messageAlreadyAccepted: (
      <>
        Kun täytit tämän lomakkeen, henkilötietojasi siirrettiin rekisteristä
        toiseen seuraavasti. Lisäksi vastaanottajan rekisteriin liitettiin ne
        henkilötiedot, jotka annoit tällä lomakkeella.
      </>
    ),
    consentCheckBox:
      "Hyväksyn henkilötietojeni luovutuksen ja käsittelyn yllä kuvatulla tavalla.",
    consentAlreadyGivenAt: (formattedDate: ReactNode) => (
      <>
        Olet hyväksynyt henkilötietojesi luovutuksen ja käsittelyn yllä
        kuvatulla tavalla {formattedDate}.
      </>
    ),
    privacyPolicy: "Tietosuojaseloste",
    privacyPolicyMissing: "Tietosuojaseloste puuttuu",
    actions: {
      editProfile: {
        message:
          "Jos huomaat virheitä tai puutteita henkilötiedoissasi, korjaathan ne profiilissasi.",
        link: "Muokkaa profiilia",
      },
    },
    sourceRegistry: "Henkilötietojen lähde",
    targetRegistry: "Henkilötietojen vastaanottaja",
    dataToBeTransferred: "Luovutettavat henkilötiedot",
  },
  Modal: {
    submit: "Lähetä",
    cancel: "Peruuta",
  },
  DataTable: {
    create: "Luo uusi",
  },
  Pagination: {
    title: "Sivut",
    first: "Ensimmäinen sivu",
    previous: "Edellinen sivu",
    next: "Seuraava sivu",
    last: "Viimeinen sivu",
    pageOf: (page: number, totalPages: number) =>
      `Sivu ${page} / ${totalPages}`,
  },
  Event: {
    title: "Tapahtumat",
    headline: "Aika ja paikka",
    name: "Nimi",
    workInProgress:
      "Kompassi v2 on työn alla. Tämä ei ole vielä valmis etusivu, vaan taulukkokomponentin demo.",
  },
  UserMenu: {
    tickets: "Lipputilaukset",
    responses: "Kyselyvastaukset",
    keys: "Salausavaimet",
    program: "Ohjelmanumerot ja -tarjoukset",
    messages: "Viestit",
    signIn: "Kirjaudu sisään",
    signOut: "Kirjaudu ulos",
  },
  NotFound: {
    notFoundHeader: "Sivua ei löydy",
    notFoundMessage:
      "Annettu osoite ei noudata mitään tunnistettua muotoa. Ole hyvä ja tarkista osoite.",
  },
  SchemaForm: {
    submit: "Lähetä",
    boolean: {
      true: "Kyllä",
      false: "Ei",
    },
    checkbox: {
      checked: "Valittu",
      unchecked: "Ei valittu",
    },
    draft: {
      restored: "Lähettämättömät vastauksesi ajalta {savedAt} palautettiin.",
      filesNotRestored: "Liitetiedostot on valittava uudelleen.",
      discard: "Hylkää palautetut vastaukset",
    },
  },
  MainView: {
    defaultErrorMessage:
      "Jokin meni pieleen. JavaScript-konsolissa voi olla lisätietoja.",
  },
  FormEditor: {
    editField: "Muokkaa kenttää",
    moveUp: "Siirrä ylös",
    moveDown: "Siirrä alas",
    removeField: "Poista kenttä",
    addFieldAbove: "Lisää kenttä ylle",
    addField: "Lisää kenttä",
    save: "Tallenna lomake",
    cancel: "Palaa tallentamatta",
    open: "Avaa lomake",
    saveFailedErrorMessage:
      "Jokin meni pieleen lomaketta tallennettaessa. JavaScript-konsolissa voi olla lisätietoja.",

    tabs: {
      design: "Muokkaa",
      preview: "Esikatsele",
      properties: "Asetukset",
    },

    attributes: {
      title: {
        title: "Otsikko",
        helpText: "Ihmisluettava otsikko. Näytetään loppukäyttäjälle.",
      },
      description: {
        title: "Kuvaus",
        helpText: "Näytetään lomakkeen yläpuolella.",
      },
      thankYouMessage: {
        title: "Kiitosviesti",
        helpText:
          "Näytetään lomakkeen lähetyksen jälkeen. Mikäli kiitosviestiä ei ole asetettu, näytetään oletusviesti.",
      },
    },

    editFieldForm: {
      slug: {
        patternDescription: fieldSlugPatternDescription,
        title: "Tekninen nimi",
        helpText:
          "Kentän tekninen nimi. Ei näytetä loppukäyttäjälle. Käytä pieniä kirjaimia a-z (ei ääkkösiä åäö), numeroita 0-9 ja alaviivoja _, esim. paidan_koko. Kentän teknisen nimen tulee olla sama eri kieliversioissa. Jos muutat sitä myöhemmin, kenttään jo annetut vastaukset irtoavat siitä.",
      },
      title: {
        title: "Otsikko",
        helpText:
          "Ihmisluettava otsikko. Näytetään loppukäyttäjälle. Mikäli otsikkoa ei ole asetettu, sen tilalla näytetään kentän tekninen nimi.",
      },
      helpText: {
        title: "Ohjeteksti",
        helpText: "Näytetään kentän alla.",
      },
      required: {
        title: "Pakollinen",
      },
      isKeyField: {
        title: "Avainkenttä",
        helpText: "Avainkentät näytetään vastauslistassa.",
      },
      propagateDimensionOnCreate: {
        title: "Välitä arvo eteenpäin luotaessa",
        helpText: {
          program:
            "Kun vastaus luodaan, aseta ohjelmanumeron vastaava dimensio tähän arvoon.",
          involvement:
            "Kun vastaus luodaan, aseta osallisuuden vastaava dimensio tähän arvoon.",
        },
      },
      propagateDimensionOnEdit: {
        title: "Välitä arvo eteenpäin muokattaessa",
        helpText: {
          program:
            "Kun vastausta muokataan, päivitä ohjelmanumeron vastaava dimensio.",
          involvement:
            "Kun vastausta muokataan, päivitä osallisuuden vastaava dimensio.",
        },
      },
      propagateToAnnotation: {
        title: "Välitä arvo lisätietoon",
        helpText: {
          program: "Aseta ohjelmanumeron tämä lisätieto tämän kentän arvoon.",
          involvement: "Aseta osallisuuden tämä lisätieto tämän kentän arvoon.",
        },
        none: "(ei välitetä eteenpäin)",
      },
      propagateToAnnotationOnEdit: {
        title: "Välitä myös muokattaessa",
        helpText:
          "Päivitä lisätieto myös kun vastausta muokataan, ei vain kun se luodaan.",
      },
      choices: {
        title: "Vaihtoehdot",
        helpText:
          "Yksi vaihtoehto riviä kohden: `tekninen-nimi: Käyttäjälle näytettävä teksti`. Jokaisella vaihtoehdolla on oltava oma tekninen nimi (a-z, 0-9, -). Esimerkki:\n\n```\nyes: Kyllä\nno: Ei\n```\n\nPidä tekniset nimet samoina kaikissa kieliversioissa äläkä muuta niitä, kun vastauksia on jo tullut.",
      },
      questions: {
        title: "Kysymykset",
        helpText:
          "Yksi kysymys riviä kohden: `tekninen-nimi: Käyttäjälle näytettävä teksti`. Jokaisella kysymyksellä on oltava oma tekninen nimi (a-z, 0-9, -). Esimerkki:\n\n```\nfood: Millaista ruoka oli?\nmusic: Millaista musiikki oli?\n```\n\nPidä tekniset nimet samoina kaikissa kieliversioissa äläkä muuta niitä, kun vastauksia on jo tullut.",
      },
      dimension: {
        title: "Dimensio",
        helpText: "Mistä dimensiosta tämä kenttä saa vastausvaihtoehtonsa?",
      },
      subsetValues: {
        title: "Tarjottavat arvot",
        helpText:
          "Valitse arvot, joista vastaaja voi valita. Jätä kaikki valitsematta, jos haluat tarjota dimension kaikki arvot. Jos jätät pois arvon, joka on jo valittuna joissakin vastauksissa, vastaukset säilyttävät arvon, kunnes niitä muokataan. Muokattaessa arvo poistuu vastauksesta.",
      },
      dimensionUniverse: {
        program: "Ohjelmanumero",
        involvement: "Ohjelmanpitäjä",
      },
      maxLength: {
        title: "Enimmäispituus",
        helpText:
          "Vastaajan syöttämän tekstin enimmäispituus merkkeinä. Jätä tyhjäksi, jos rajaa ei ole.",
      },
      encryptTo: {
        title: "Salaa vastaukset",
        helpText:
          "Jos haluat salata vastaukset tähän kenttään, luettele tässä kentässä käyttäjänimet jotka saavat purkaa salauksen (yksi per rivi). Näillä käyttäjillä tulee olla avainpari luotuna.",
      },
    },

    fieldTypes: {
      SingleLineText: "Yksirivinen tekstikenttä",
      MultiLineText: "Monirivinen tekstikenttä",
      MarkdownText: "Monirivinen tekstikenttä (Markdown)",
      Divider: "Erotinviiva",
      StaticText: "Kiinteä teksti",
      Spacer: "Tyhjä tila",
      SingleCheckbox: "Yksittäinen rasti ruutuun -kenttä",
      Tristate: "Kyllä/Ei/Ei asetettu",
      DimensionSingleCheckbox: "Yksittäinen rasti ruutuun -kenttä (dimensio)",
      SingleSelect: "Valinta",
      DimensionSingleSelect: "Valinta (dimensio)",
      MultiSelect: "Monivalinta",
      DimensionMultiSelect: "Monivalinta (dimensio)",
      RadioMatrix: "Valintamatriisi",
      FileUpload: "Tiedoston lähetys",
      NumberField: "Numero",
      DecimalField: "Desimaaliluku",
      DateField: "Päivämäärä",
      DateTimeField: "Päivämäärä ja kellonaika",
      TimeField: "Kellonaika",
      MultiItemField: "Kasa alilomakejuttuja",
    },
    advancedFieldTypes: {
      SingleSelect: {
        promoteFieldToDimension: {
          title: "Muuta dimensiokentäksi",
          modalActions: {
            submit: "Toteuta muutos",
            cancel: "Sulje tekemättä muutosta",
          },
          existingDimension: (
            <>
              <p>Haluatko varmasti muuttaa tämän kentän dimensiokentäksi?</p>
              <p>
                Jos jatkat, seuraavat toimenpiteet toteutetaan tämän kyselyn{" "}
                <strong>kaikissa kieliversioissa</strong>:
              </p>
              <ol>
                <li>
                  Mahdolliset puuttuvat vaihtoehdot lisätään olemassa olevaan
                  dimensioon, jonka tekninen nimi on sama kuin tällä kentällä.
                  Niiden käännökset otetaan kaikista olemassa olevista
                  kieliversioista.
                </li>
                <li>
                  Tämä kenttä korvataan kentällä, joka saa vaihtoehtonsa edellä
                  mainitusta dimensioista. Kentän muut ominaisuudet pysyvät
                  ennallaan.
                </li>
                <li>
                  Kukin kyselyvastaus, jossa tähän kenttään on vastattu, saa
                  tämän kentän vastaukset kyseisen dimension arvoiksi.
                </li>
              </ol>
              <p>Tätä toimintoa ei voi perua.</p>
            </>
          ),
          newDimension: (
            <>
              <p>Haluatko varmasti muuttaa tämän kentän dimensiokentäksi?</p>
              <p>
                Jos jatkat, seuraavat toimenpiteet toteutetaan tämän kyselyn{" "}
                <strong>kaikissa kieliversioissa</strong>:
              </p>
              <ol>
                <li>
                  Kyselyyn luodaan uusi dimensio, jonka tekninen nimi on sama
                  kuin tällä kentällä. Vaihtoehdot käännöksineen otetaan
                  kaikista olemassa olevista kieliversioista ja yhdistetään
                  niiden teknisten nimien perusteella.
                </li>
                <li>
                  Tämä kenttä korvataan kentällä, joka saa vaihtoehtonsa edellä
                  mainitusta dimensioista. Kentän muut ominaisuudet pysyvät
                  ennallaan.
                </li>
                <li>
                  Kukin kyselyvastaus, jossa tähän kenttään on vastattu, saa
                  tämän kentän vastaukset kyseisen dimension arvoiksi.
                </li>
              </ol>
              <p>Tätä toimintoa ei voi perua.</p>
            </>
          ),
        },
      },
      DimensionSingleSelect: {
        description: (
          <>
            Tämä kenttätyyppi näyttää valintakentän, jonka vaihtoehtoina ovat
            dimension arvot. Kun vastaaja valitsee arvon tähän kenttään,
            vastaukselle asetetaan kyseinen dimension arvo.
          </>
        ),
      },
      DimensionMultiSelect: {
        description: (
          <>
            Tämä kenttätyyppi näyttää monivalintakentän, jonka vaihtoehtoina
            ovat dimension arvot. Kun vastaaja valitsee arvoja tähän kenttään,
            vastaukselle asetetaan kyseiset dimension arvot.
          </>
        ),
      },
    },

    removeFieldModal: {
      title: "Vahvista kentän poisto",
      message: "Poistetaanko kenttä?",
      actions: {
        submit: "Poista",
        cancel: "Peruuta",
      },
    },

    editFieldModal: {
      title: "Muokkaa kenttää",
      actions: {
        submit: "Tallenna",
        cancel: "Peruuta",
      },
    },
  },

  SplashView: {
    engagement: (
      <>
        Toteutamme parhaillaan{" "}
        <strong>Kompassi-tapahtumanhallintajärjestelmän</strong>{" "}
        avaintoiminnallisuutta uudelleen moderneilla web-teknologioilla
        voidaksemme tarjota paremman käyttökokemuksen ja mukautettavuuden.
      </>
    ),
    backToKompassi: "Takaisin Kompassiin",
  },

  EventsView: {
    title: "Tapahtumat",
  },

  StatsView: {
    title: "Tilastot",
  },

  Tickets: {
    title: "Osta lippuja",
    forEvent: (eventName: string) => <>tapahtumaan {eventName}</>,
    returnToTicketsPage: "Palaa lippusivulle",
    Product: {
      listTitle: "Tuotteet",
      noProducts: {
        title: "Ei tuotteita saatavilla",
        message: "Yhtään tuotetta ei ole tällä hetkellä saatavilla.",
      },
      actions: {
        editProduct: "Muokkaa tuotetta",
        newProduct: {
          title: "Uusi tuote",
          modalActions: {
            submit: "Luo tuote",
            cancel: "Peruuta",
          },
        },
        saveProduct: "Tallenna tuote",
        unpublishAllProducts: "Piilota kaikki tuotteet",
        viewOldVersion: {
          title: "Tuotteen vanha versio",
          label: "Näytä vanha versio tuotteesta",
          modalActions: {
            submit: "",
            cancel: "Sulje",
          },
        },
        deleteProduct: {
          title: "Poista tuote",
          confirmation: (productName: string) => (
            <>
              Haluatko varmasti poistaa tuotteen <strong>{productName}</strong>?
              Poistamista ei voi perua.
            </>
          ),
          modalActions: {
            submit: "Poista",
            cancel: "Peruuta",
          },
          cannotDelete:
            "Tätä tuotetta ei voi poistaa, koska siihen on tehty tilauksia.",
        },
      },
      clientAttributes: {
        product: "Tuote",
        title: "Otsikko",
        createdAt: "Luotu",
        unitPrice: {
          title: "Kappalehinta",
          helpText: "Kappalehinta euroissa.",
        },
        quantity: {
          title: "Lukumäärä",
          quantityForProduct: "Lukumäärä tuotteelle",
          unit: "kpl",
          placeholder: "Lukumäärä",
        },
        total: "Yhteensä",
        description: {
          title: "Description",
          helpText:
            "Title and description will be shown to the customer on the ticket purchase page.",
        },
        maxPerOrder: {
          title: "Maksimimäärä tilausta kohden",
          helpText:
            "Maksimimäärä tätä tuotetta jonka asiakas voi yhdellä tilauksella ostaa..",
        },
        eticketsPerProduct: {
          title: "Sähköisten lippujen määrä kappaletta kohden",
          helpText:
            "Jokaista myytyä kappaletta kohden luodaan näin monta sähköistä lippua. Jos tämä on asetettu nollaan, tuotteelle ei luoda sähköisiä lippuja.",
        },
        availableFrom: {
          title: "Tulee myyntiin",
          helpText:
            "Tuote tulee myyntiin kun tämä aika on ohitettu. Jos tätä ei ole asetettu, tuote ei näy kaupassa.",
        },
        availableUntil: {
          title: "Poistuu myynnistä",
          helpText:
            "Jos tämä on asetettu, tuote poistuu myynnistä kun tämä aika on ohitettu.",
        },
        countPaid: "Maksettu",
        countUnpaid: "Maksamatta",
        countReserved: {
          title: "Myyty",
          description:
            "Tässä näytetään maksettujen tilausten lisäksi vahvistetut tilaukset, joita ei ole vielä maksettu.",
        },
        countFlagged: {
          title: "Selvitettävä",
          description:
            "Kappaleet tilauksissa, jotka on maksettu peruutuksen jälkeen: maksettu, mutta ilman lippuja, koska maksu saapui vasta kun tilaus oli jo peruttu eikä kiintiöstä löytynyt lippuja takaisin annettavaksi. Ei lasketa myytyihin eikä maksettuihin. Nämä tilaukset vaativat ylläpitäjän toimittamaan tai hyvittämään ne.",
        },
        countAvailable: "Jäljellä",
        countTotal: "Yhteensä",
        actions: "Toiminnot",
        totalReserved: "Myyty yhteensä",
        totalPaid: "Maksettu yhteensä",
        totalFlagged: "Maksettu peruutuksen jälkeen yhteensä",
        revisions: {
          title: "Tuotteen versiot",
          description:
            "Jos tuotetta muokataan sen jälkeen kun sitä on myyty, siitä luodaan automaattisesti uusi versio joka korvaa vanhan lippukaupassa. Tuotteen saatavuusaikataulun tai kiintiöiden muuttaminen ei luo uutta versiota.",
          current: "Tämänhetkinen",
        },
        quotas: {
          title: "Kiintiöt",
          helpText:
            "Kiintiöt määrittelevät montako kappaletta tuotetta voidaan myydä. Tuote voi käyttää useampaa kiintiötä; tällöin tuotteen saatavuuden määrittelee kiintiö jota on vähiten jäljellä. Voit muokata ja luoda uusia kiintiöitä Kiintiöt-välilehdellä.",
        },
        selectedQuotas: "Valitut kiintiöt",
        soldOut: "Loppuunmyyty",
        isAvailable: "Saatavuusaika",
        vatPercentage: {
          title: "ALV-prosentti",
          helpText:
            "Tähän tuotteeseen sovellettava arvonlisäveroprosentti. Hinnat sisältävät ALV:n.",
        },
        dragToReorder: "Vedä ja pudota järjestääksesi tuotteita",
        newProductQuota: {
          title: "Kiintiö",
          helpText:
            "Voit luoda tuotteelle samannimisen kiintiön asettamalla kiintiön suuruuden tässä. Jos mieluummin jätät kiintiön luomatta ja asetat tuotteen kiintiöt myöhemmin, voit jättää tämän kentän tyhjäksi. Huomaathan, että tuote täytyy liittää vähintään yhteen kiintiöön jotta se näkyy kaupassa.",
        },
      },
      serverAttributes: {
        vatIncluded: (rate: string) => `sis. ALV ${rate}%`,
        isAvailable: {
          untilFurtherNotice: "Saatavilla toistaiseksi",
          untilTime: (formattedTime: string) =>
            `Saatavilla ${formattedTime} asti`,
          openingAt: (formattedTime: string) =>
            `Tulossa saataville ${formattedTime}`,
          notAvailable: "Ei saatavilla",
        },
      },
    },
    Quota: {
      listTitle: "Kiintiöt",
      singleTitle: "Kiintiöt",
      actions: {
        newQuota: {
          title: "Uusi kiintiö",
          modalActions: {
            submit: "Luo kiintiö",
            cancel: "Peruuta",
          },
        },
        editQuota: "Muokkaa kiintiötä",
        saveQuota: "Tallenna kiintiö",
        deleteQuota: {
          title: "Poista kiintiö",
          confirmation: (quotaName: string) => (
            <>
              Haluatko varmasti poistaa kiintiön <strong>{quotaName}</strong>?
              Poistamista ei voi perua.
            </>
          ),
          modalActions: {
            submit: "Poista",
            cancel: "Peruuta",
          },
          cannotDelete:
            "Tätä kiintiötä ei voi poistaa, koska siihen on liitetty tuotteita. Jotta kiintiö voidaan poistaa, tulee kaikki siihen liitetyt tuotteet ensin irrottaa kiintiöstä.",
        },
      },
      attributes: {
        name: "Nimi",
        countTotal: {
          title: "Kiintiön suuruus",
          helpTextNew:
            "Montako kappaletta tätä kiintiötä käyttäviä tuotteita voidaan yhteensä enintään myydä.",
          helpText: (countReserved: number) =>
            `Montako kappaletta tätä kiintiötä käyttäviä tuotteita voidaan yhteensä enintään myydä. Tästä kiintiöstä on myyty tällä hetkellä ${countReserved} yksikköä; kiintiötä ei voi asettaa tätä alemmaksi.`,
        },
        totalReserved: "Myyty yhteensä",
        products: {
          title: "Kiintiötä käyttävät tuotteet",
          helpText:
            "Tuote voi käyttää useampaa kiintiötä; tällöin tuotteen saatavuuden määrittelee kiintiö jota on vähiten jäljellä.",
        },
      },
    },
    Order: {
      listTitle: "Tilaukset",
      singleTitle: (orderNumber: string, paymentStatus: string) =>
        `Tilaus ${orderNumber} (${paymentStatus})`,
      paymentDeadlineNotice: (deadline: ReactNode) => (
        <>Maksa tilauksesi {deadline} mennessä, tai se perutaan.</>
      ),
      contactForm: {
        title: "Yhteystiedot",
      },
      profileMessage: (
        ProfileLink: ({ children }: { children: ReactNode }) => JSX.Element,
      ) => (
        <>
          Jos sinulla on käyttäjätunnus samalla sähköpostiosoitteella, jolla
          teit tämän tilauksen, voit tarkastella tilauksiasi ja ladata sähköiset
          liput myös <ProfileLink>profiilistasi</ProfileLink>.
        </>
      ),
      profileMessages: {
        confirmationEmailSent: (
          <>
            Sähköpostiosoitteeseesi on lähetetty vahvistusviesti. Tarkista
            sähköpostisi ja seuraa ohjeita vahvistaaksesi sähköpostiosoitteesi.
          </>
        ),
        cancelled: <>Tilauksesi on peruttu onnistuneesti.</>,
        emailConfirmationFailed: (
          <>Sähköpostin vahvistaminen epäonnistui. Yritä myöhemmin uudelleen.</>
        ),
      },
      cancelMessages: {
        cancelled: (
          <>
            Tilauksesi on peruttu. Jos tilaus oli maksettu, maksu palautetaan
            alkuperäiselle maksutavalle.
          </>
        ),
        failedToCancel: (
          <>Tilauksen peruminen epäonnistui. Yritä myöhemmin uudelleen.</>
        ),
        cancellationRequested: (
          <>
            Peruutuslinkki on lähetetty tilauksen sähköpostiosoitteeseen.
            Tarkista sähköpostisi ja vahvista peruutus avaamalla viestissä oleva
            linkki.
          </>
        ),
        cancellationRequestFailed: (
          <>
            Peruutuslinkin lähettäminen epäonnistui. Yritä myöhemmin uudelleen
            tai ota yhteyttä lipunmyyntiin.
          </>
        ),
        cancellationFailed: (
          <>
            Tilauksen peruminen epäonnistui. Peruutuslinkki on saattanut
            vanhentua tai se on jo käytetty. Yritä uudelleen tai ota yhteyttä
            lipunmyyntiin.
          </>
        ),
        refundFailed: (
          <>
            Tilauksesi on peruttu, mutta maksun palautusta ei voitu käynnistää.
            Ota yhteyttä lipunmyyntiin saadaksesi maksunpalautuksen.
          </>
        ),
      },
      cancelPage: {
        title: "Peruuta tilaus",
        explanation: (
          <>
            <p>
              Tilauksen peruminen täytyy vahvistaa sillä sähköpostiosoitteella,
              jolla tilaus on tehty. Alla olevaa nappia painamalla tilauksen
              sähköpostiosoitteeseen lähetetään peruutuslinkki.
            </p>
            <p>
              Tilauksesi pysyy voimassa, ellet avaa viestissä olevaa linkkiä ja
              vahvista peruutusta.
            </p>
          </>
        ),
        deadline: (deadline: ReactNode) => (
          <>Tilauksen voi peruuttaa {deadline} saakka.</>
        ),
        notCancellable: "Tätä tilausta ei voi peruuttaa.",
        actions: {
          sendConfirmationEmail: "Lähetä peruutuslinkki",
          cancellationLinkSent: "Peruutuslinkki lähetetty sähköpostiisi",
          returnToOrderPage: "Palaa tilaussivulle",
        },
        confirm: {
          title: "Vahvista tilauksen peruutus",
          warning: (
            <>
              <p>Olet peruuttamassa tilaustasi.</p>
              <p>
                Tilaukseen sisältyvät liput mitätöidään, ja mahdolliset maksut
                palautetaan alkuperäiselle maksutavalle.
              </p>
              <p>
                <strong>Tilauksen peruutusta ei voi perua.</strong>
              </p>
            </>
          ),
          actions: {
            cancelOrder: "Peruuta tilaus",
          },
        },
      },
      showingOrders: (numOrdersShown: number, numTotalOrders: number) => (
        <>
          Näytetään {numOrdersShown} tilaus{numOrdersShown === 1 ? "" : "ta"}{" "}
          (yhteensä {numTotalOrders}).
        </>
      ),
      noFiltersApplied: (
        ForceLink: ({ children }: { children: ReactNode }) => JSX.Element,
        numOrders: number,
      ) => (
        <>
          Suodattamaton lista piilotettu ({numOrders} tilaus
          {numOrders === 1 ? "" : "ta"}). Tarkenna hakua tai{" "}
          <ForceLink>käytä Voimaa</ForceLink> nähdäksesi tulokset.
        </>
      ),
      paidAfterCancellationWarning: (numOrders: number) => (
        <>
          {numOrders} tilaus{numOrders === 1 ? "" : "ta"} on merkitty maksetuksi
          peruutuksen jälkeen ja vaatii ylläpitäjän toimittamaan{" "}
          {numOrders === 1 ? "sen" : "ne"}. Napsauta tästä nähdäksesi.
        </>
      ),
      attributes: {
        orderNumberAbbr: "Tilausnro.",
        orderNumberFull: "Tilausnumero",
        createdAt: "Tilausaika",
        eventName: "Tapahtuma",
        totalPrice: "Yhteensä",
        seller: {
          title: "Myyjä",
          email: "Sähköposti",
          businessId: "Y-tunnus",
        },
        actions: "Toiminnot",
        totalOrders: (numOrders: number) => (
          <>
            Yhteensä {numOrders} tilaus{numOrders === 1 ? "" : "ta"}.
          </>
        ),
        firstName: {
          title: "Etunimi",
        },
        lastName: {
          title: "Sukunimi",
        },
        invalidNameMessage:
          "Nimi ei saa sisältää pistettä (.) tai muita erikoismerkkejä.",
        displayName: {
          title: "Asiakkaan nimi",
        },
        email: {
          title: "Sähköposti",
          helpText:
            "Tarkista sähköpostiosoite huolellisesti! Sähköiset liput lähetetään tähän osoitteeseen.",
        },
        phone: {
          title: "Puhelin",
        },
        acceptTermsAndConditions: {
          title: "Palveluehdot hyväksytty",
          checkboxLabel(url: string) {
            return (
              <>
                Hyväksyn{" "}
                <a href={url} target="_blank" rel="noopener noreferrer">
                  palveluehdot
                </a>{" "}
                (pakollinen).
              </>
            );
          },
        },
        language: {
          title: "Kieli",
          helpText: (
            <>
              Kuitti ja sähköiset liput lähetetään annettuun
              sähköpostiosoitteeseen tällä kielellä.
            </>
          ),
        },
        provider: {
          title: "Maksunvälittäjä",
          choices: {
            NONE: "Ei mitään (0-summa tai manuaalinen)",
            PAYTRAIL: "Paytrail",
            STRIPE: "Stripe",
          },
        },
        status: {
          title: "Tila",
          choices: {
            NOT_STARTED: {
              title: "Tilaus odottaa maksua",
              shortTitle: "Odottaa maksua",
              message:
                "Tilauksesi on vahvistettu ja tuotteet on varattu sinulle, mutta emme ole vielä vastaanottaneet maksuasi. Käytä alla olevaa painiketta maksaaksesi tilauksesi mahdollisimman pian. Maksamattomat tilaukset perutaan.",
            },
            PENDING: {
              title: "Tilaus odottaa maksua",
              shortTitle: "Odottaa maksua",
              message:
                "Tilauksesi on vahvistettu ja tuotteet on varattu sinulle, mutta emme ole vielä vastaanottaneet maksuasi. Käytä alla olevaa painiketta maksaaksesi tilauksesi mahdollisimman pian. Maksamattomat tilaukset perutaan.",
            },
            FAILED: {
              title: "Maksu epäonnistui",
              shortTitle: "Maksu epäonnistui",
              message:
                "Tilauksen maksu epäonnistui tai keskeytettiin. Ole hyvä ja yritä uudelleen. Maksamattomat tilaukset perutaan.",
            },
            PAID: {
              title: "Tilaus on valmis!",
              shortTitle: "Maksettu",
              message:
                "Tilauksesi on valmis ja olemme saaneet maksusi. Saat pian sähköpostiisi tilausvahvistuksen. Jos tilauksessasi on sähköisiä lippuja, ne toimitetaan tilausvahvistuksen liitteenä.",
            },
            CANCELLED: {
              title: "Tilaus on peruutettu",
              shortTitle: "Peruutettu",
              message:
                "Tilauksesi on peruutettu. Jos tilauksessa oli sähköisiä lippuja, ne on mitätöity. Jos uskot tämän olevan virhe, ota yhteyttä tapahtuman järjestäjään.",
            },
            PAID_AFTER_CANCELLATION: {
              title: "Maksusi on vastaanotettu",
              shortTitle: "Maksettu peruutuksen jälkeen",
              message:
                "Maksusi on vastaanotettu. Tilaustasi käsitellään yhä, ja saat lippusi pian.",
            },
            REFUND_REQUESTED: {
              title: "Tilauksen maksu on palautettu",
              shortTitle: "Palautusta pyydetty",
              message:
                "Tilauksesi on peruutettu ja maksu on palautettu. Jos tilauksessa oli sähköisiä lippuja, ne on mitätöity. Jos uskot tämän olevan virhe, ota yhteyttä tapahtuman järjestäjään.",
            },
            REFUND_FAILED: {
              title: "Tilauksen maksu on palautettu",
              shortTitle: "Palautus epäonnistui",
              message:
                "Tilauksesi on peruutettu ja maksu on palautettu. Jos tilauksessa oli sähköisiä lippuja, ne on mitätöity. Jos uskot tämän olevan virhe, ota yhteyttä tapahtuman järjestäjään.",
            },
            REFUNDED: {
              title: "Tilauksen maksu on palautettu",
              shortTitle: "Palautettu",
              message:
                "Tilauksesi on peruutettu ja maksu on palautettu. Jos tilauksessa oli sähköisiä lippuja, ne on mitätöity. Jos uskot tämän olevan virhe, ota yhteyttä tapahtuman järjestäjään.",
            },
          },
        },
        products: "Tuotteet",
      },
      errors: {
        NOT_ENOUGH_TICKETS: {
          title: "Lippuja ei ole riittävästi",
          message:
            "Yhtä tai useampaa tuotetta ei ole saatavissa sitä määrää jonka yritit tilata.",
        },
        INVALID_ORDER: {
          title: "Virhe tilauksen tiedoissa",
          message:
            "Antamasi tilaustiedot eivät kelpaa. Tarkista tilaus ja yritä uudelleen.",
        },
        NO_PRODUCTS_SELECTED: {
          title: "Et valinnut yhtään tuotetta",
          message: "Valitse vähintään yksi tuote.",
        },
        UNKNOWN_ERROR: {
          title: "Virhe tilauksen käsittelyssä",
          message:
            "Tilauksesi käsittelyssä tapahtui virhe. Ole hyvä ja yritä uudelleen.",
        },
        ORDER_NOT_PAYABLE: {
          title: "Tilausta ei voi maksaa",
          message:
            "Tätä tilausta ei voi enää maksaa. Se on saatettu jo maksaa, perua tai hyvittää.",
        },
        ORDER_NOT_FOUND: {
          title: "Tilausta ei löydy",
          message:
            "Tilausta ei ole olemassa tai sitä ei ole liitetty käyttäjätiliisi.",
          actions: {
            returnToOrderList: "Takaisin tilauslistaan",
            returnToTicketsPage: "Takaisin lippukauppaan",
          },
        },
      },
      actions: {
        purchase: "Vahvista tilaus ja siirry maksamaan",
        pay: "Maksa tilaus",
        viewOrderPage: "Tilaussivu",
        viewTickets: "E-liput",
        newOrder: {
          label: "Uusi tilaus",
          title: "Uuden tilauksen luominen lipunmyynnin hallinnan kautta",
          message: (
            <>
              <p>
                Tässä voit luoda uuden tilauksen. Lue ohjeet huolella
                välttääksesi asiakkaalle näkyvät virheet, jotka potentiaalisesti
                maksavat rahaa {":)"}
              </p>
              <p>
                Lipunmyyntivastaavan oikeuksin voit valita tilaukseen tuotteita
                riippumatta siitä, ovatko ne tällä hetkellä saatavilla.
                Tuotteelle asetettu maksimimäärä tilausta kohden ei rajoita
                tuotteiden määrää tätä kautta luoduissa tilauksissa.
              </p>
              <p>
                Et voi kuitenkaan ylittää tuotteiden kiintiöitä, eli
                valitsemiasi tuotteita tulee olla riittävästi saatavilla. Tätä
                kautta luodut tilaukset kuluttavat tuotteiden kiintiöitä aivan
                kuten julkisen lipunmyynnin kautta tehdyt tilaukset.
              </p>
              <p>
                Tilaus luodaan maksamattomana, jos se ei ole nollahintainen.
                Tilauksen luomisen jälkeen voit kopioida tilauksen
                hallintasivulta linkin julkisen puolen tilaussivulle, jonka
                avulla asiakas voi maksaa tilauksen. Voit myös merkitä tilauksen
                maksetuksi manuaalisesti.
              </p>
              <p>
                <strong>HUOM:</strong> Kun tilaus on maksettu, kuitti ja e-liput
                lähetetään tilaukseen liitettyyn sähköpostiosoitteeseen. Vaikka
                lippuja ei olisi tarkoitus toimittaa suoraan sähköpostilla
                asiakkaalle, käytäthän oikeaa sähköpostiosoitetta (esim.
                omaasi), jotta et vaaranna Kompassin mainetta sähköpostin
                lähettäjänä turhilla bounceilla.
              </p>
              <p>
                Tätä kautta luodut tilaukset merkitään tapahtumalokiin
                mahdollisten väärinkäytösten selvittämistä varten.
              </p>
            </>
          ),
          actions: {
            submit: "Luo tilaus",
          },
          errors: {
            noProducts: (
              ProductsLink: ({
                children,
              }: {
                children: ReactNode;
              }) => ReactNode,
            ) => (
              <>
                <h4>Ei tuotteita</h4>
                <p>
                  Tälle tapahtumalle ei ole määritelty tuotteita. Luo
                  tarvitsemasi tuotteet{" "}
                  <ProductsLink>tuotteiden hallintanäkymässä</ProductsLink>.
                </p>
              </>
            ),
          },
        },
        search: "Hae tilauksia",
        saveContactInformation: "Tallenna yhteystiedot",
        ownerCancel: {
          title: "Peruuta tilaus",
          label: "Peruuta",
          message: (
            <>
              <p>Oletko varma, että haluat peruuttaa tilauksesi?</p>
              <p>Kaikki varatut liput vapautetaan.</p>
              <p>
                Tilauksen peruminen on lopullista. Jos sinulla on kysyttävää,
                ota yhteyttä asiakastukeen.
              </p>
            </>
          ),
          modalActions: {
            submit: "Peruuta tilaus",
            cancel: "Sulje peruuttamatta",
          },
        },
        requestCancellation: {
          title: "Peruuta tilaus",
          contactTicketSales: (email: string | null) => (
            <>
              Jos haluat peruuttaa tämän tilauksen, ota yhteyttä lipunmyyntiin
              {email ? (
                <>
                  : <a href={`mailto:${email}`}>{email}</a>
                </>
              ) : (
                "."
              )}
            </>
          ),
        },
        resendOrderConfirmation: {
          title: "Lähetä uudelleen",
          message: (emailAddress: string) => (
            <>
              <p>
                Haluatko varmasti lähettää tilausvahvistuksen (sis. mahdolliset
                e-liput) uudelleen?
              </p>
              <p>
                Tilausvahvistus lähetetään tähän osoitteeseen:{" "}
                <strong>{emailAddress}</strong>
              </p>
              <p>
                <strong>HUOM:</strong> Jos olet muuttamassa tilauksen
                sähköpostiosoitetta, muistathan tallentaa muutokset ennen kuin
                lähetät tilausvahvistuksen uudelleen.
              </p>
            </>
          ),
          modalActions: {
            submit: "Lähetä",
            cancel: "Sulje lähettämättä",
          },
        },
        cancelAndRefund: {
          title: "Peruuta tilaus ja palauta maksu",
          label: "Palauta",
          message: (
            <>
              <p>Tämä toiminto tekee seuraavat toimenpiteet:</p>
              <ol>
                <li>merkitsee tilauksen perutuksi,</li>
                <li>mitätöi mahdolliset e-liput,</li>
                <li>tekee maksunvälittäjälle maksunpalautuspyynnön.</li>
              </ol>
              <p>
                Onnistuneesta maksunpalautuksesta lähetetään ilmoitus
                asiakkaalle.
              </p>
              <p>
                <strong>HUOM:</strong> Maksun palautus voi epäonnistua, jos
                maksunvälittäjän hallussa ei ole riittävästi myyjän varoja.
                Tällöin tulee siirtää varoja maksunvälittäjälle ja yrittää
                palautusta uudelleen, tai hoitaa palautus loppuun muulla tavoin.
              </p>
            </>
          ),
          modalActions: {
            submit: "Peruuta tilaus ja palauta maksu",
            cancel: "Sulje peruuttamatta tilausta",
          },
        },
        refundCancelledOrder: {
          title: "Palauta maksu",
          message: (
            <>
              <p>
                Haluatko varmasti pyytää maksunvälittäjää palauttamaan maksun?
              </p>
              <p>
                Onnistuneesta maksunpalautuksesta lähetetään ilmoitus
                asiakkaalle.
              </p>
              <p>
                <strong>HUOM:</strong> Maksun palautus voi epäonnistua, jos
                maksunvälittäjän hallussa ei ole riittävästi myyjän varoja.
                Tällöin tulee siirtää varoja maksunvälittäjälle ja yrittää
                palautusta uudelleen, tai hoitaa palautus loppuun muulla tavoin.
              </p>
            </>
          ),
          modalActions: {
            submit: "Pyydä palautusta",
            cancel: "Sulje palauttamatta maksua",
          },
        },
        cancelWithoutRefunding: {
          title: "Peruuta ilman maksun palautusta",
          label: "Peruuta",
          message: (
            <>
              <p>Tämä toiminto tekee seuraavat toimenpiteet:</p>
              <ol>
                <li>merkitsee tilauksen perutuksi, ja</li>
                <li>mitätöi mahdolliset e-liput.</li>
              </ol>
              <p>
                <strong>HUOM:</strong> Jos tilaus on maksettu, maksua ei
                palauteta automaattisesti. Jos maksu tulee palauttaa kokonaan
                tai osittain, se on tehtävä maksunvälittäjän hallintapaneelista
                tai <em>Peruuta ja palauta maksu</em> -toiminnolla.
              </p>
              <p>
                <strong>HUOM:</strong> Peruutuksesta ei lähetetä ilmoitusta
                asiakkaalle. Vastaat itse kaikesta kommunikaatiosta asiakkaan
                kanssa peruutukseen liittyen.
              </p>
            </>
          ),
          modalActions: {
            submit: "Peruuta tilaus",
            cancel: "Sulje peruuttamatta tilausta",
          },
        },
        retryRefund: {
          title: "Yritä palautusta uudelleen",
          message: (
            <>
              <p>
                Haluatko varmasti tehdä maksunvälittäjälle uuden
                maksunpalautuspyynnön?
              </p>
              <p>
                Onnistuneesta maksunpalautuksesta lähetetään ilmoitus
                asiakkaalle.
              </p>
              <p>
                <strong>HUOM:</strong> Maksun palautus voi epäonnistua, jos
                maksunvälittäjän hallussa ei ole riittävästi myyjän varoja.
                Tällöin tulee siirtää varoja maksunvälittäjälle ja yrittää
                palautusta uudelleen, tai hoitaa palautus loppuun muulla tavoin.
              </p>
            </>
          ),
          modalActions: {
            submit: "Yritä uudelleen",
            cancel: "Sulje palauttamatta maksua",
          },
        },
        refundManually: {
          title: "Merkitse palautetuksi",
          message: (
            <>
              <p>Tämä toiminto tekee seuraavat toimenpiteet:</p>
              <ol>
                <li>merkitsee tilauksen palautetuksi, ja</li>
                <li>mitätöi mahdolliset e-liput.</li>
              </ol>
              <p>
                <strong>HUOM:</strong> Tämän jälkeen maksua ei enää yritetä
                palauttaa automaattisesti. Olet vastuussa siitä, että palautus
                tulee asianmukaisesti hoidetuksi.
              </p>
              <p>
                Asiakkaalle lähetetään ilmoitus, että tilaus on peruutettu ja
                maksu palautettu.
              </p>
            </>
          ),
          modalActions: {
            submit: "Merkitse manuaalisesti palautetuksi",
            cancel: "Sulje merkitsemättä palautetuksi",
          },
        },
        markAsPaid: {
          title: "Merkitse maksetuksi",
          message: (
            <>
              <p>Haluatko varmasti merkitä tilauksen maksetuksi?</p>
              <p>
                Asiakkaalle lähetetään kuitti. Jos tilaus sisältää sähköisiä
                lippuja, ne lähetetään kuitin liitteenä.
              </p>
            </>
          ),
          modalActions: {
            submit: "Merkitse maksetuksi",
            cancel: "Sulje merkitsemättä maksetuksi",
          },
        },
        fulfilAfterCancellation: {
          title: "Toimita peruutuksesta huolimatta",
          message: (
            <>
              <p>
                Tämä tilaus on peruutettu, mutta siihen on sittemmin saapunut
                maksu. Haluatko toimittaa tilauksen siitä huolimatta?
              </p>
              <p>
                Tämä ylittää lippukiintiön sen verran kuin tilaus tarvitsee —
                raha on jo vastaanotettu, joten asiakkaan on saatava lippunsa.
                Asiakkaalle lähetetään kuitti. Jos tilaus sisältää sähköisiä
                lippuja, ne lähetetään kuitin liitteenä.
              </p>
            </>
          ),
          modalActions: {
            submit: "Toimita tilaus",
            cancel: "Sulje toimittamatta",
          },
        },
      },
    },
    PaymentStamp: {
      listTitle: "Maksutiedot",
      attributes: {
        createdAt: "Aikaleima",
        correlationId: "Tapahtumatunniste",
        type: {
          title: "Tyyppi",
          choices: {
            ZERO_PRICE: "Nollahinta",
            CREATE_PAYMENT_REQUEST: "Maksun luonti – Pyyntö",
            CREATE_PAYMENT_SUCCESS: "Maksun luonti – Onnistui",
            CREATE_PAYMENT_FAILURE: "Maksun luonti – Epäonnistui",
            PAYMENT_REDIRECT: "Uudelleenohjaus maksusta",
            PAYMENT_CALLBACK: "Jälki-ilmoitus maksusta",
            CANCEL_WITHOUT_REFUND: "Peruttu palauttamatta maksua",
            CREATE_REFUND_REQUEST: "Palautuksen luonti – Pyyntö",
            CREATE_REFUND_SUCCESS: "Palautuksen luonti – Onnistui",
            CREATE_REFUND_FAILURE: "Palautuksen luonti – Epäonnistui",
            REFUND_CALLBACK: "Jälki-ilmoitus palautuksesta",
            MANUAL_REFUND: "Manuaalinen palautus",
            MANUAL_FULFILMENT: "Toimitus",
          },
        },
      },
      actions: {
        view: {
          title: "Näytä maksutiedot",
          message: (
            <p>
              Maksutiedoista löytyy teknisiä tietoja maksuprosessista.
              Maksutiedoista voi olla hyötyä, kun epäonnistuneita maksuja
              selvitellään maksunvälittäjän kanssa.
            </p>
          ),
          modalActions: {
            cancel: "Sulje",
            submit: "Lähetä-nappia ei ole :)",
          },
        },
      },
    },
    Receipt: {
      listTitle: "Kuitit",
      attributes: {
        id: "Tapahtumatunniste",
        createdAt: "Aikaleima",
        type: {
          title: "Tyyppi",
          choices: {
            PAID: "Tilausvahvistus",
            CANCELLED: "Peruutusilmoitus",
            REFUNDED: "Palautusilmoitus",
          },
        },
        status: {
          title: "Tila",
          choices: {
            REQUESTED: "Pyydetty",
            PROCESSING: "Käsitellään",
            FAILURE: "Epäonnistui",
            SUCCESS: "Lähetetty",
          },
        },
      },
    },
    Code: {
      listTitle: "E-lippukoodit",
      attributes: {
        code: "Koodi",
        literateCode: "Kissakoodi",
        usedOn: "Käytetty",
        productText: "Tuote",
        status: {
          title: "Tila",
          choices: {
            UNUSED: "Käyttämätön",
            USED: "Käytetty",
            MANUAL_INTERVENTION_REQUIRED: "Mitätöity",
            BEYOND_LOGIC: "Perätilassa",
          },
        },
      },
    },
    profile: {
      title: "Lipputilaukset",
      message:
        "Näet tässä lipputilauksesi, jotka on tehty vuonna 2025 tai myöhemmin. Voit myös maksaa maksamattomat tilauksesi ja ladata sähköiset lippusi täällä.",
      haveUnlinkedOrders: {
        title: "Vahvista sähköpostiosoitteesi nähdäksesi lisää tilauksia",
        message:
          "Sähköpostiosoitteellasi löytyy lisää tilauksia, joita ei ole liitetty käyttäjätunnukseesi. Vahvista sähköpostiosoitteesi nähdäksesi nämä tilaukset.",
      },
      actions: {
        confirmEmail: {
          title: "Vahvista sähköpostiosoitteesi",
          description:
            "Käyttäjätunnukseesi liitettyyn sähköpostiosoitteeseen lähetetään vahvistusviesti. Seuraa sähköpostissa olevia ohjeita vahvistaaksesi sähköpostiosoitteesi ja nähdäksesi loput tilauksesi.",
          modalActions: {
            submit: "Lähetä vahvistusviesti",
            cancel: "Peruuta",
          },
        },
      },
      noOrders: "Käyttäjätunnukseesi ei ole liitetty yhtään lipputilausta.",
    },
    admin: {
      title: "Lippukaupan hallinta",
      tabs: {
        orders: "Tilaukset",
        products: "Tuotteet",
        quotas: "Kiintiöt",
        reports: "Raportit",
        preferences: "Asetukset",
        ticketControl: "Lipuntarkastus",
        webShop: "Lippukauppaan",
      },
      preferences: {
        title: "Lippukaupan asetukset",
        attributes: {
          contactEmail: {
            title: "Yhteysosoite",
            helpText:
              "Muoto: Nimi &lt;osoite@example.com&gt;. Vastaukset tilausvahvistuksiin ja muihin asiakkaille lähetettyihin sähköposteihin ohjataan tähän osoitteeseen.",
          },
          termsAndConditionsUrl: {
            en: "Toimitusehtojen osoite (englanniksi)",
            fi: "Toimitusehtojen osoite (suomeksi)",
            sv: "Toimitusehtojen osoite (ruotsiksi)",
          },
          cancellationPeriodDays: {
            title: "Peruutusaika (päivää)",
            helpText:
              "Kuinka monta päivää tilauksen tekemisestä asiakas voi itse peruuttaa maksetun tilauksen. Peruutusaika päättyy viimeistään tapahtuman alkaessa. Aseta arvoksi 0 poistaaksesi omatoimisen peruutuksen käytöstä.",
          },
          unpaidOrderCancellationDelayMinutes: {
            title: "Maksamattoman tilauksen peruutusviive (minuuttia)",
            helpText:
              "Kuinka monta minuuttia tilauksen tekemisestä maksamaton tilaus perutaan automaattisesti ja sen liput palautuvat kiintiöön. Oletusarvo on 5040 (84 tuntia eli 3½ vuorokautta). Aseta arvoksi 0 poistaaksesi maksamattomien tilausten automaattisen peruutuksen käytöstä kokonaan — huomaa, että niiden liput jäävät tällöin varatuiksi toistaiseksi.",
          },
        },
        paytrailSecret: {
          title: "Paytrailin salainen avain",
          appliesToAll: (
            organizationName: string,
            organizationNameGenitive: string,
          ) =>
            `Koskee kaikkia ${organizationNameGenitive || `organisaation ${organizationName}`} tapahtumia. Muutos vaikuttaa kaikkien organisaation tapahtumien lipunmyyntiin, hyvityksiin ja jäsenmaksuihin.`,
          notes:
            "Uusi avain tallennetaan vain, jos Paytrail hyväksyy sen. Kauppiastunnusta voi vaihtaa vain Kompassin tuki.",
          isSet: "Asetettu",
          isNotSet: "Ei asetettu",
          inputLabel: "Uusi salainen avain",
          submit: "Tallenna salainen avain",
          testMerchant:
            "Organisaatio käyttää Paytrailin julkista testikauppiasta, joten oikeita maksuja ei voi ottaa vastaan eikä salaista avainta voi vaihtaa täällä. Ota yhteyttä Kompassin tukeen Paytrailin kauppiastunnuksen asettamiseksi.",
        },
      },
      messages: {
        orderCreated: (
          <>
            Tilaus luotiin onnistuneesti. Muista merkitä se maksetuksi jos
            tarpeen tai välittää tilauslinkki asiakkaalle maksamista varten.
          </>
        ),
        failedToCreateOrder: (
          <>
            Tilauksen luominen epäonnistui. Yritä myöhemmin uudelleen tai ota
            yhteyttä tukeen.
          </>
        ),
        orderStateChanged: (
          <>
            Joku (tai jokin) muu muutti tätä tilausta samaan aikaan kun tämä
            sivu oli auki. Lataa sivu uudelleen ja yritä uudelleen.
          </>
        ),
        ticketsUnavailable: (
          <>
            Tilaukselle kuuluvia lippuja ei saatu varattua, eikä mitään
            muutettu. Lataa sivu uudelleen ja yritä uudelleen; jos tämä toistuu,
            tarkista tilauksen tuotteiden kiintiöt.
          </>
        ),
        paytrailSecretUpdated: (
          <>
            Paytrailin salainen avain päivitettiin. Lipunmyynti ottaa sen
            käyttöön 5 minuutin kuluessa.
          </>
        ),
        paytrailSecretRefused: (
          <>
            Paytrail ei hyväksynyt tätä salaista avainta kauppiastunnuksellesi.
            Tarkista, että kopioit koko avaimen. Jos se on oikein, ota yhteyttä
            Kompassin tukeen.
          </>
        ),
        paytrailUnreachable: (
          <>
            Paytrailiin ei saatu yhteyttä. Mitään ei tallennettu. Yritä
            uudelleen muutaman minuutin kuluttua.
          </>
        ),
        paymentsNotConfigured: (
          <>
            Maksuja ei ole otettu käyttöön tälle organisaatiolle. Ota yhteyttä
            Kompassin tukeen.
          </>
        ),
        invalidPaytrailSecretInput: (
          <>
            Salaisen avaimen tulee olla 1–255 merkkiä pitkä eikä se saa sisältää
            välilyöntejä.
          </>
        ),
        paytrailSecretUnknownError: (
          <>
            Salaista avainta ei voitu päivittää. Ota yhteyttä Kompassin tukeen.
          </>
        ),
        paytrailMerchantChanged: (
          <>
            Kauppiastunnus vaihtui avaimen tarkistuksen aikana. Mitään ei
            tallennettu. Yritä uudelleen.
          </>
        ),
        paytrailTestMerchant: (
          <>
            Organisaatio käyttää Paytrailin julkista testikauppiasta. Ota
            yhteyttä Kompassin tukeen kauppiastunnuksen asettamiseksi.
          </>
        ),
      },
    },
  },

  NewProgramView: {
    title: "Tarjoa ohjelmanumeroa",
    engagement: (eventName: string) => (
      <>
        Tervetuloa tarjoamaan ohjelmaa {eventName}
        {eventName.includes(" ") ? " " : ""}-tapahtumaan! Aloita valitsemalla
        tarjottavan ohjelman tyyppi alta.
      </>
    ),
    selectThisProgramType: "Valitse tämä ohjelmatyyppi",
    backToProgramFormSelection: "Takaisin ohjelmatyypin valintaan",
    forEvent: (eventName: string) => <>tapahtumaan {eventName}</>,
    submit: "Lähetä",
  },

  Program: {
    listTitle: "Ohjelma",
    singleTitle: "Ohjelmanumero",
    adminListTitle: "Ohjelmanumerot",
    inEvent: (eventName: string) => <>tapahtumassa {eventName}</>,
    tableFooter: (numPrograms: number) =>
      `${numPrograms} ohjelmanumero${numPrograms === 1 ? "" : "a"}.`,
    attributes: {
      slug: {
        patternDescription: slugPatternDescription,
        title: "Tekninen nimi",
        helpText:
          "Ohjelmanumeron tekninen nimi. Täytyy olla uniikki tapahtuman sisällä. Ei voi muuttaa luomisen jälkeen. Voi sisältää pieniä kirjaimia, numeroita ja väliviivoja (-). Tulee osaksi osoitetta: <code>/EVENT-SLUG/programs/PROGRAM-SLUG</code> (esim. <code>/tracon2025/programs/opening-ceremony</code>).",
      },
      event: "Tapahtuma",
      title: "Otsikko",
      actions: "Toiminnot",
      description: "Kuvaus",
      state: {
        title: "Tila",
        choices: {
          new: "Uusi",
          accepted: "Hyväksytty",
        },
      },
      programOffer: {
        title: "Ohjelmatarjous",
        message:
          "Tämä ohjelmanumero on luotu seuraavan ohjelmatarjouksen perusteella:",
      },
      programHosts: {
        title: "Ohjelmanpitäjät",
      },
      scheduleItems: {
        title: "Aikataulumerkinnät",
      },
      dimensions: "Ohjelmanumeron dimensiot",
      annotations: "Lisätiedot",
      cancelled: {
        title: "Peruutettu",
        message: "Tämä ohjelmanumero on peruutettu.",
      },
    },
    actions: {
      returnToProgramList: (eventName: string) =>
        `Takaisin tapahtuman ${eventName} ohjelmaan`,
      returnToProgramAdminList: (eventName: string) =>
        `Takaisin tapahtuman ${eventName} ohjelmanumeroiden hallintaan`,
      addTheseToCalendar: "Lisää nämä ohjelmanumerot kalenteriin",
      addThisToCalendar: "Lisää tämä ohjelmanumero kalenteriin",
      signUpForThisProgram: "Ilmoittaudu tähän ohjelmanumeroon",
      preview: "Esikatselu",
      editProgramItem: "Muokkaa ohjelmanumeroa",
      preferences: "Asetukset",
      create: {
        title: "Luo ohjelmanumero",
        modalActions: {
          submit: "Luo ohjelmanumero",
          cancel: "Peruuta",
        },
      },
      cancel: {
        title: "Peru tai poista ohjelmanumero",
        label: "Peru tai poista",
        message: (
          <>
            <p>Haluatko varmasti perua tai poistaa ohjelmanumeron?</p>
            <p>
              Jos merkitset ohjelmanumeron <strong>peruutetuksi</strong>, se
              säilytetään tapahtuman ohjelmalistauksessa mutta merkitään
              näkyvästi peruutetuksi. Voit palauttaa ohjelmanumeron myöhemmin,
              jos tulet toisiin ajatuksiin.
            </p>
            <p>
              Voit myös <strong>perua ja piilottaa</strong> ohjelmanumeron.
              Tällöin ohjelmanumeron tiedot säilytetään sisäisesti, mutta se
              piilotetaan ohjelmalistauksesta. Voit palauttaa ohjelmanumeron
              myöhemmin.
            </p>
            <p>
              Voit myös <strong>poistaa ohjelmanumeron kokonaan</strong>.
              Harkitse kuitenkin, riittäisikö ohjelmanumeron peruminen.
              Poistettua ohjelmanumeroa ei voi palauttaa.
            </p>
            <p>
              Jos tämä ohjelmanumero luotiin ohjelmatarjouksen perusteella, saat
              päättää ohjelmatarjouksen kohtalosta seuraavassa vaiheessa.
            </p>
          </>
        ),
        modalActions: {
          submit: "Toteuta valittu toiminto",
          cancel: "Sulje perumatta",
        },
        attributes: {
          resolution: {
            title: "Ratkaisu",
            choices: {
              CANCEL: "Merkitse ohjelmanumero peruutetuksi",
              CANCEL_AND_HIDE:
                "Peru ja piilota ohjelmanumero (ohjelmien näkyvyyttä ei ole vielä toteutettu)",
              DELETE: "Poista ohjelmanumero kokonaan",
            },
          },
        },
      },
      delete: {
        title: "Poista peruutettu ohjelmanumero",
        label: "Poista",
        message: (
          <>
            <p>
              Haluatko varmasti poistaa tämän peruutetun ohjelmanumeron? Tätä
              toimintoa ei voi perua.
            </p>
            <p>
              Jos tämä ohjelmanumero luotiin ohjelmatarjouksen perusteella, saat
              päättää ohjelmatarjouksen kohtalosta seuraavassa vaiheessa.
            </p>
          </>
        ),
        modalActions: {
          submit: "Poista",
          cancel: "Sulje poistamatta",
        },
      },
      restore: {
        title: "Palauta peruutettu ohjelmanumero",
        label: "Palauta",
        message: (
          <>
            <p>
              Haluatko varmasti palauttaa tämän peruutetun ohjelmanumeron
              aktiiviseksi?
            </p>
          </>
        ),
        modalActions: {
          submit: "Palauta",
          cancel: "Sulje palauttamatta",
        },
      },
      exportAsExcel: {
        title: "Lataa Excel-tiedostona",
        scheduleItems: "Aikataulumerkinnät",
        programItems: "Ohjelmanumerot",
      },
    },
    messages: {
      failedToCreateProgram: "Ohjelmanumeron luonti epäonnistui.",
      programRestored: "Ohjelmanumero palautettu.",
      programCancelled: "Ohjelmanumero merkitty peruutetuksi.",
      programCancelledAndHidden: "Ohjelmanumero peruttu ja piilotettu.",
      programDeleted: "Ohjelmanumero poistettu.",
      offerCancelled: "Ohjelmatarjous merkitty peruutetuksi.",
      offerRejected: "Ohjelmatarjous hylätty.",
      offerDeleted: "Ohjelmatarjous poistettu.",
      spawnCancelled: (
        <p>
          Tästä ohjelmatarjouksesta luotu ohjelmanumero peruttiin. Nyt
          ohjelmatarjouksen kohtalo on käsissäsi. Voit jättää sen sikseen,
          merkitä sen peruutetuksi tai hylätyksi tai poistaa sen kokonaan.
          Valitse viisaasti.
        </p>
      ),
      spawnDeleted: (
        <p>
          Tästä ohjelmatarjouksesta luotu ohjelmanumero poistettiin. Nyt
          ohjelmatarjouksen kohtalo on käsissäsi. Voit jättää sen sikseen,
          merkitä sen peruutetuksi tai hylätyksi tai poistaa sen kokonaan.
          Valitse viisaasti.
        </p>
      ),
      hostDeleted: "Ohjelmanpitäjä poistettu ohjelmanumerosta.",
      hostUpdated: "Ohjelmanpitäjän tiedot päivitetty.",
      invitationSent: "Ohjelmanpitäjäkutsu lähetetty.",
      invitationResent: "Ohjelmanpitäjäkutsu lähetettiin uudelleen.",
      invitationRevoked: "Ohjelmanpitäjäkutsu peruttiin.",
      scheduleItemCreated: "Aikataulumerkintä luotu.",
      scheduleItemUpdated: "Aikataulumerkintä päivitetty.",
      scheduleItemRemoved: "Aikataulumerkintä poistettu.",
    },
    favorites: {
      markAsFavorite: "Merkitse suosikiksi",
      unmarkAsFavorite: "Poista suosikeista",
      signInToAddFavorites:
        "Kirjautumalla sisään voit merkitä ohjelmanumeroita suosikeiksi, suodattaa näkymää näyttämään vain suosikit ja lisätä suosikkiohjelmanumerot kalenteriisi.",
    },
    scheduleNotPublic: "Tämän tapahtuman ohjelmaa ei ole vielä julkaistu.",
    filters: {
      showOnlyFavorites: "Näytä vain suosikit",
      hidePastPrograms: "Piilota menneet ohjelmat",
    },
    tabs: {
      cards: "Kortit",
      table: "Taulukko",
    },
    feedback: {
      viewTitle: "Anna palautetta",
      notAcceptingFeedback: "Tämä ohjelmanumero ei ota vastaan palautetta.",
      fields: {
        feedback: {
          title: "Palaute",
          helpText:
            "Mitä pidit ohjelmanumerosta? Olethan rakentava ja empaattinen ohjelmanpitäjää kohtaan :) Palautteesi toimitetaan ohjelmanumeron järjestäjälle.",
        },
        kissa: {
          title: "Mikä eläin sanoo miau?",
          helpText: "Tällä varmistamme, että et ole robotti. Vihje: Kissa.",
        },
      },
      actions: {
        returnToProgram: "Palaa ohjelmanumeron sivulle",
        submit: "Lähetä palaute",
      },
      anonymity: {
        title: "Vastausten yhdistäminen sinuun",
        description:
          "Jos lähetät ohjelmapalautetta kirjautuneena, palautteesi yhdistetään käyttäjätiliisi. Käyttäjäprofiiliasi ei kuitenkaan jaeta ohjelmanumeron järjestäjälle.",
      },
      thankYou: {
        title: "Kiitos palautteestasi!",
        description: "Palautteesi on tallennettu.",
      },
    },

    adminDetailTabs: {
      basicInfo: "Perustiedot",
      scheduleItems: "Aikataulutus",
      programHosts: "Ohjelmanpitäjät",
      dimensions: "Dimensiot",
      annotations: "Lisätiedot",
      preview: "Esikatselu",
    },

    profile: {
      title: "Ohjelmanumerot ja ohjelmatarjoukset",
      programItems: {
        listTitle: "Ohjelmanumerot joissa olet ohjelmanpitäjänä",
        description: (
          <>
            Tässä näet ohjelmanumerot, joihin sinut on listattu
            ohjelmanpitäjäksi ja jotka on hyväksytty tapahtuman ohjelmaan.
          </>
        ),
        tableFooter: (count: number) =>
          count === 1 ? <>Yksi ohjelmanumero.</> : <>{count} ohjelmanumeroa.</>,
      },
      programOffers: {
        listTitle: "Avoimet ohjelmatarjoukset",
        description: (
          <>
            Tässä näet tekemäsi ohjelmatarjoukset, joita ei ole vielä hyväksytty
            tai hylätty.
          </>
        ),
        tableFooter: (count: number) =>
          count === 1 ? (
            <>Yksi ohjelmatarjous.</>
          ) : (
            <>{count} ohjelmatarjousta.</>
          ),
      },
      empty: (
        <>
          Sinulla ei ole ohjelmanumeroita eikä avoimia ohjelmatarjouksia. Jos
          ilmoittaudut ohjelmanpitäjäksi tapahtumaan, joka käyttää Kompassia
          ohjelmansa hallintaan, löydät ohjelmatarjoukset ja ohjelmanumerot
          täältä.
        </>
      ),
      allProgramOffers: (
        <>
          Löydät kaikki tekemäsi ohjelmatarjoukset, mukaan lukien ne jotka on jo
          käsitelty, täältä:
        </>
      ),
    },

    ProgramForm: {
      singleTitle: "Ohjelmalomake",
      listTitle: "Lomakkeet",
      programFormForEvent: (eventName: string) => (
        <>Ohjelmalomake tapahtumalle {eventName}</>
      ),
      tableFooter: (numForms: number) =>
        `${numForms} ohjelmalomake${numForms === 1 ? "" : "tta"}.`,
      attributes: {
        slug: {
          patternDescription: slugPatternDescription,
          title: "Tekninen nimi",
          helpText: (
            <>
              Keksi ohjelmalomakkeelle tekninen nimi, joka tulee osaksi
              lomakkeen osoitetta:{" "}
              <code>/tapahtuman-tekninen-nimi/lomakkeen-tekninen-nimi</code> .
              Esimerkiksi osoitteessa <code>/tracon2025/offer-program</code>{" "}
              lomakkeen tekninen nimi on <code>offer-program</code>. Teknisen
              nimen tulee olla uniikki tapahtuman sisällä, ja sitä ei voi
              muuttaa lomakkeen luomisen jälkeen. Tekninen nimi voi sisältää{" "}
              <strong>pieniä</strong> kirjaimia, numeroita ja väliviivoja (-).
            </>
          ),
        },
        purpose: {
          title: "Käyttötarkoitus",
          shortTitle: "Tarkoitus",
          helpText: (
            <>
              Ohjelmalomakkeita voidaan käyttää eri käyttötarkoituksiin, kuten
              ohjelmatarjousten keräämiseen tai ohjelmanpitäjäkutsujen
              hyväksymiseen. Lomakkeen käyttötarkoitusta ei voi muuttaa
              lomakkeen luomisen jälkeen.
            </>
          ),
          choices: {
            DEFAULT: {
              title: "Ohjelman tarjoaminen",
              shortTitle: "Tarjous",
            },
            INVITE: {
              title: "Ohjelmanpitäjäkutsun hyväksyminen",
              shortTitle: "Kutsu",
            },
            FOLLOWUP: {
              title: "Jatkokysely ohjelmanpitäjille",
              shortTitle: "Jatkokysely",
            },
          },
        },
        programDimensionDefaults: {
          title: "Ohjelmanumeron dimensioiden oletusarvot",
          description: (
            <>
              Nämä dimensioarvot asetetaan oletusarvoisesti ohjelmatarjouksille
              ja niistä luoduille ohjelmanumeroille.
            </>
          ),
        },
        involvementDimensionDefaults: {
          title: "Ohjelmanpitäjän dimensioiden oletusarvot",
          description: (
            <>
              Nämä dimensioarvot asetetaan oletusarvoisesti ohjelmanpitäjille
              hyväksymisen yhteydessä.
            </>
          ),
        },
      },
      actions: {
        viewOffers: "Tarjoukset",
        createOfferForm: {
          title: "Luo ohjelmalomake",
          modalActions: {
            submit: "Luo",
            cancel: "Peruuta",
          },
        },
        deleteProgramForm: {
          title: "Poista ohjelmalomake",
          cannotRemove:
            "Poistaaksesi tämän ohjelmalomakkeen poista ensin kaikki sen kieliversiot.",
          confirmation: (surveyTitle: string) => (
            <>
              Haluatko varmasti poistaa ohjelmalomakkeen{" "}
              <strong>{surveyTitle}</strong>?
            </>
          ),
          modalActions: {
            submit: "Poista",
            cancel: "Peruuta",
          },
        },
        returnToProgramFormList: (eventName: string) =>
          `Takaisin tapahtuman ${eventName} ohjelmalomakkeiden listaan`,
        responsesProtected:
          "Ohjelmatarjoukset ja ohjelmalomakkeiden vastaukset on suojattu. Jos haluat poistaa vastauksia, kytke ensin vastausten suojaus pois ohjelma-asetuksista.",
      },
    },

    ProgramOffer: {
      singleTitle: "Ohjelmatarjous",
      listTitle: "Tarjoukset",

      attributes: {
        programs: {
          title: "Ohjelmanumerot",
          message: (numPrograms: number) =>
            numPrograms === 1 ? (
              <>
                Seuraava ohjelmanumero on luotu tämän ohjelmatarjouksen
                perusteella:
              </>
            ) : (
              <>
                Seuraavat ohjelmanumerot on luotu tämän ohjelmatarjouksen
                perusteella:
              </>
            ),
          acceptAgainWarning: (numPrograms: number) =>
            numPrograms === 1 ? (
              <>
                Seuraava ohjelmanumero on jo luotu tämän ohjelmatarjouksen
                perusteella. Voit hyväksyä ohjelmatarjouksen uudelleen, jolloin
                luodaan uusi ohjelmanumero. (Tämä linkki avautuu uuteen
                välilehteen.)
              </>
            ) : (
              <>
                Seuraavat ohjelmanumerot on jo luotu tämän ohjelmatarjouksen
                perusteella. Voit hyväksyä ohjelmatarjouksen uudelleen, jolloin
                luodaan uusi ohjelmanumero. (Nämä linkit avautuvat uuteen
                välilehteen.)
              </>
            ),
          dimensionsWillNotBeUpdatedOnProgramItem: (numPrograms: number) =>
            numPrograms === 1 ? (
              <>
                Jos muutat tämän ohjelmatarjouksen dimensioita, muutokset eivät
                päivity ohjelmanumeroon. Ohjelmanumero tulee päivittää erikseen.
              </>
            ) : (
              <>
                Jos muutat tämän ohjelmatarjouksen dimensioita, muutokset eivät
                päivity ohjelmanumeroihin. Ohjelmanumerot tulee päivittää
                erikseen.
              </>
            ),
        },
      },

      actions: {
        edit: {
          title: "Muokkaa ohjelmatarjousta",
          label: "Muokkaa",
          cancel: "Peru muokkaus",
          editingOthers: (
            formattedCreatedAt: ReactNode,
            createdBy: ReactNode,
          ) => (
            <>
              Muokkaat ohjelmatarjousta, jonka lähetti {formattedCreatedAt}{" "}
              <strong>{createdBy}</strong>. Muutokset astuvat voimaan vasta, kun
              lähetät lomakkeen.
            </>
          ),
          cannotEdit: (
            <>
              <h1>Ohjelmatarjousta ei voi muokata</h1>
              <p>Et voi muokata tätä ohjelmatarjousta tällä hetkellä.</p>
            </>
          ),
          success: (title: string) => (
            <>
              Ohjelmatarjous <em>{title}</em> on päivitetty.
            </>
          ),
        },
        accept: {
          title: "Hyväksy ohjelmatarjous",
          label: "Hyväksy",
          message: (
            <>
              Voit luoda ohjelmanumeron tästä ohjelmatarjouksesta tarkistamalla
              alla olevat tiedot ja valitsemalla <em>Hyväksy</em>.
              Ohjelmanumeron tietoja voi muokata myöhemmin teknistä nimeä lukuun
              ottamatta.
            </>
          ),
          modalActions: {
            submit: "Hyväksy",
            cancel: "Sulje hyväksymättä",
          },
        },
        cancel: {
          title: "Hylkää tai peru ohjelmatarjous",
          label: "Hylkää tai peru",
          message: (
            <>
              <p>Haluatko hylätä tai perua ohjelmatarjouksen?</p>
              <p>
                Merkitse ohjelmatarjous <strong>peruutetuksi</strong>, jos
                ohjelmanpitäjä pyysi itse ohjelmatarjouksensa peruuttamista.
              </p>
              <p>
                Merkitse ohjelmatarjous <strong>hylätyksi</strong>, jos päätit
                olla ottamatta ohjelmatarjousta vastaan.
              </p>
              <p>
                Voit myös <strong>poistaa</strong> ohjelmatarjouksen kokonaan.
                Harkitse kuitenkin, sopiiko jompi kumpi edellä mainituista
                ratkaisusta tähän tilanteeseen.
              </p>
              <p>
                Jos ohjelmanumero luotiin ohjelmatarjouksesta, saat päättää
                ohjelmatarjouksen kohtalon seuraavassa vaiheessa.
              </p>
            </>
          ),
          modalActions: {
            submit: "Toteuta valittu ratkaisu",
            cancel: "Sulje perumatta ohjelmatarjousta",
          },
          attributes: {
            resolution: {
              title: "Miten haluat käsitellä ohjelmatarjouksen?",
              choices: {
                CANCEL: "Merkitse ohjelmatarjous peruutetuksi",
                REJECT: "Hylkää ohjelmatarjous",
                DELETE: "Poista ohjelmatarjous kokonaan",
              },
            },
          },
        },
        deleteVisibleProgramOffers: {
          title: "Poista nämä ohjelmatarjoukset",
          confirmation(count: number) {
            return (
              <div>
                <p>
                  Haluatko varmasti poistaa kaikki {count} tällä hetkellä
                  näkyvissä olevaa ohjelmatarjousta? Tätä toimintoa ei voi
                  perua.
                </p>
                <p>
                  <strong>HUOM:</strong> Ohjelmatarjousten poistaminen ei poista
                  hyväksytyistä ohjelmatarjouksista luotuja ohjelmanumeroita.
                </p>
              </div>
            );
          },
          modalActions: {
            submit: "Poista ohjelmatarjoukset",
            cancel: "Sulje poistamatta",
          },
        },
      },

      OldVersionAlert: {
        title: "Tämä on vanha versio ohjelmatarjouksesta",
        message: "Ohjelmatarjousta on muokattu. Tämä on vanha versio.",
        actions: {
          returnToCurrentVersion: "Palaa uusimpaan versioon",
        },
      },
    },

    ProgramHost: {
      singleTitle: "Ohjelmanpitäjä",
      listTitle: "Ohjelmanpitäjät",
      attributes: {
        count: (numHosts: number) => (
          <>
            Näytetään {numHosts} ohjelmanpitäjä{numHosts === 1 ? "" : "ä"}.
          </>
        ),
        programItems: "Ohjelmanumerot",
        dimensions: "Ohjelmanpitäjän dimensiot",
        role: {
          title: "Rooli",
          choices: {
            OFFERER: {
              title: "Tarjoaja",
              description: "Ohjelmanpitäjä, joka on luonut ohjelmatarjouksen.",
            },
            INVITED: {
              title: "Kutsuttu",
              description: "Ohjelmanpitäjä, joka on kutsuttu ohjelmanumeroon.",
            },
          },
        },
      },
      actions: {
        inviteProgramHost: {
          title: "Kutsu ohjelmanpitäjä",
          attributes: {
            email: {
              title: "Sähköposti",
              helpText:
                "Tarkista sähköpostiosoite huolellisesti! Kutsu lähetetään tähän osoitteeseen.",
            },
            survey: {
              title: "Ohjelmanpitäjälomake",
              helpText:
                "Kun vastaanottaja hyväksyy kutsun, häntä pyydetään täyttämään tämä lomake.",
            },
            language: {
              title: "Kieli",
              helpText: "Millä kielellä kutsu lähetetään?",
            },
            dimensionsHeader: {
              title: "Ohjelmanpitäjän dimensiot",
              helpText:
                "Nämä dimensioarvot asetetaan ohjelmanpitäjälle kutsun hyväksymisen yhteydessä.",
            },
          },
          message: (
            <>
              Kutsu ohjelmanpitäjä syöttämällä hänen sähköpostiosoitteensa alla
              olevaan kenttään. Hänelle lähetetään kutsulinkin sisältävä
              sähköpostiviesti. Kutsun hyväksyminen edellyttää käyttäjätunnusta.
            </>
          ),
          modalActions: {
            submit: "Lähetä kutsu",
            cancel: "Peruuta",
          },
        },
        removeProgramHost: {
          title: "Poista ohjelmanpitäjä",
          label: "Poista",
          message: (programHost: string, programTitle: string) => (
            <>
              <p>
                Haluatko varmasti poistaa ohjelmanpitäjän{" "}
                <strong>{programHost}</strong> ohjelmanumerosta{" "}
                <strong>{programTitle}</strong>?
              </p>{" "}
              <p>
                Poiston peruminen edellyttää kutsun lähettämistä uudelleen.
                Ohjelmanpitäjälle ei lähetetä ilmoitusta siitä, että hänet on
                poistettu ohjelmanumerosta.
              </p>
            </>
          ),
          modalActions: {
            submit: "Poista ohjelmanpitäjä",
            cancel: "Sulje poistamatta",
          },
        },
        editProgramHost: {
          title: "Muokkaa ohjelmanpitäjää",
          label: "Muokkaa",
          modalActions: {
            submit: "Tallenna muutokset",
            cancel: "Sulje tallentamatta",
          },
        },
        exportAsExcel: {
          title: "Lataa Excel-tiedostona",
        },
      },
    },

    Message: {
      singleTitle: "Viesti",
      listTitle: "Viestit",
      attributes: {
        count: (numMessages: number) => (
          <>
            Näytetään {numMessages} viesti{numMessages === 1 ? "" : "ä"}.
          </>
        ),
        subject: {
          title: "Otsikko",
          noSubject: "(ei otsikkoa)",
        },
        body: {
          title: "Viesti",
          helpText: (
            <>
              Voit käyttää seuraavia Markdown-muotoiluja: otsikot, lihavointi,
              kursivointi, listat ja linkit. Seuraavat paikkamerkit korvataan
              vastaanottajan omilla tiedoilla: {"{FIRST_NAME}"} (vastaanottajan
              etunimi), {"{EVENT_NAME}"} (tapahtuman nimi) ja, kun viesti
              lähetetään yksi kappale per ohjelmanumero, {"{PROGRAM_TITLE}"}{" "}
              (ohjelmanumeron nimi).
            </>
          ),
        },
        dispatch: {
          title: "Lähetystapa",
          helpText: (
            <>
              Yksi viesti per henkilö lähettää yhden kappaleen kullekin osuvalle
              henkilölle, vaikka hän osuisi useamman ohjelmanumeron kautta. Yksi
              viesti per ohjelmanumero lähettää oman kappaleensa kustakin
              osuvasta ohjelmanumerosta, jota henkilö pitää, ja tekee{" "}
              {"{PROGRAM_TITLE}"}-paikkamerkin käytettäväksi.
            </>
          ),
          choices: {
            PER_PERSON: "Yksi viesti per henkilö",
            PER_INVOLVEMENT: "Yksi viesti per ohjelmanumero",
          },
        },
        replyTo: {
          title: "Vastausosoite",
          helpText:
            "Vastaukset ohjataan tähän osoitteeseen tapahtuman oletusyhteysosoitteen sijaan. " +
            "Hallitse käytettävissä olevia osoitteita tällä sivulla alempana.",
          useDefault: "Tapahtuman oletusyhteysosoite",
        },
        state: {
          title: "Tila",
          choices: {
            DRAFT: "Luonnos",
            ACTIVE: "Aktiivinen",
            EXPIRED: "Vanhentunut",
          },
        },
        createdAt: {
          title: "Luotu",
        },
        sentAt: {
          title: "Lähetetty",
        },
        recipientCount: {
          title: "Vastaanottajat",
          value: (numRecipients: number) =>
            `(${numRecipients} vastaanottaja${numRecipients === 1 ? "" : "a"})`,
          notYetKnown: "(vastaanottajien määrä näkyy tallentamisen jälkeen)",
        },
      },
      actions: {
        newMessage: {
          title: "Uusi viesti",
        },
        editRecipients: {
          title: "Muokkaa vastaanottajia",
        },
        saveDraft: "Tallenna luonnos",
        saveDraftHelpText:
          "Tämä tallentaa viestin luonnoksena. Sitä ei lähetetä kenellekään ennen kuin painat Lähetä.",
        saveChanges: "Tallenna muutokset",
        send: {
          title: "Lähetä",
          confirmation:
            "Haluatko varmasti lähettää tämän viestin sen nykyisille vastaanottajille? " +
            "Voit muokata ja lähettää sen uudelleen myöhemmin; ne, jotka ovat sen jo saaneet, " +
            "eivät saa sitä uudelleen, elleivät he täytä vastaanottajaehtoja uudelleen.",
          confirmationResend:
            "Tämä viesti on jo lähetetty. Sen lähettäminen uudelleen toimittaa nykyisen sisällön " +
            "kaikille vastaanottajaehdot täyttäville, jotka eivät ole sitä vielä saaneet. Ne, jotka " +
            "ovat sen jo saaneet, eivät saa sitä uudelleen eivätkä näe näitä muutoksia.",
          modalActions: {
            submit: "Lähetä",
            cancel: "Peruuta",
          },
        },
        expire: {
          title: "Vanhenna",
          confirmation:
            "Haluatko varmasti vanhentaa tämän viestin? Sitä ei enää lähetetä uusille osuville " +
            "vastaanottajille. Ne, jotka ovat sen jo saaneet, eivät ole tähän vaikutuksen alaisia.",
          modalActions: {
            submit: "Vanhenna",
            cancel: "Peruuta",
          },
        },
        delete: {
          title: "Poista luonnos",
          confirmation: "Haluatko varmasti poistaa tämän viestiluonnoksen?",
          modalActions: {
            submit: "Poista",
            cancel: "Peruuta",
          },
        },
        alreadySentWarning:
          "Tämä viesti on jo lähetetty. Muutoksesi koskevat vain vastaanottajia, jotka saavat " +
          "viestin tästä eteenpäin; ne, jotka ovat sen jo saaneet, näkevät alkuperäisen sisällön.",
      },
      recipientEditor: {
        currentSelection: "Nykyinen valinta",
        noFiltersYet: "Vastaanottajia ei ole vielä valittu.",
        addGroup: "Lisää vaihtoehtoinen vastaanottajaryhmä (TAI)",
        removeGroup: "Poista tämä ryhmä",
        orSeparator: "TAI täyttää kaikki näistä:",
        confirm: "Valmis",
      },
      profile: {
        title: "Viestit",
        description: (
          VolunteerMessagesLink: React.ComponentType<{
            children: React.ReactNode;
          }>,
        ) => (
          <>
            <p>
              Kun järjestät ohjelmaa tapahtumassa ja tapahtuman ohjelmavastaava
              lähettää sinulle viestejä, löydät ne täältä.
            </p>
            <p>
              Kun teet tapahtumassa vapaaehtoistyötä ja vapaaehtoisvastaava
              lähettää sinulle viestejä, löydät ne toistaiseksi{" "}
              <VolunteerMessagesLink>V1-puolelta</VolunteerMessagesLink>.
              Vapaaehtoisten Kompassi-toiminnot ovat siirtymässä Kompassi
              V2:een, joten tulevaisuudessa kaikki viestit löytyvät täältä.
            </p>
          </>
        ),
        noSubject: "(ei otsikkoa)",
        attributes: {
          sentAt: "Päivämäärä",
          event: "Tapahtuma",
          subject: "Otsikko",
        },
        tableFooter: (numMessages: number) =>
          numMessages === 1 ? <>Yksi viesti.</> : <>{numMessages} viestiä.</>,
      },
      ReplyTo: {
        listTitle: "Vastausosoitteet",
        description:
          "Määritä vastausosoitteet, joita voidaan valita viestiä laadittaessa. " +
          "Lähettäjän osoite on aina tapahtuman yhteysosoite.",
        attributes: {
          name: {
            title: "Nimi",
          },
          email: {
            title: "Sähköpostiosoite",
          },
        },
        actions: {
          create: {
            title: "Uusi vastausosoite",
          },
          edit: {
            title: "Muokkaa vastausosoitetta",
          },
          delete: {
            title: "Poista vastausosoite",
            confirmation: (name: string) => (
              <>
                Haluatko varmasti poistaa vastausosoitteen{" "}
                <strong>{name}</strong>? Sitä käyttävät viestit palaavat
                käyttämään tapahtuman oletusyhteysosoitetta.
              </>
            ),
          },
        },
      },
    },

    ScheduleItem: {
      singleTitle: "Aikataulumerkintä",
      listTitle: "Aikataulumerkinnät",
      tableFooter: (numScheduleItems: number) =>
        `${numScheduleItems} aikataulumerkintä${
          numScheduleItems === 1 ? "" : "ä"
        }.`,
      attributes: {
        slug: {
          patternDescription: slugPatternDescription,
          title: "Tekninen nimi",
          helpText: UNTRANSLATED(
            <>
              Koneellisesti luettava nimi aikataulumerkinnälle. Täytyy olla
              uniikki tapahtuman aikataulumerkintöjen joukossa. Ei voi muuttaa
              luomisen jälkeen. Voi sisältää pieniä kirjaimia, numeroita ja
              väliviivoja (-). Jos ennakoit, että ohjelmanumerolla on vain yksi
              aikataulumerkintä, on suositeltavaa käyttää ohjelmanumeron
              teknistä nimeä myös aikataulumerkinnän teknisenä nimenä.
            </>,
          ),
        },
        subtitle: {
          title: "Alaotsikko",
          helpText: (
            <>
              Jos ohjelmanumerolla on useita aikataulumerkintöjä, alaotsikkoa
              voidaan käyttää erottamaan ne toisistaan. Alaotsikko liitetään
              ohjelmanumeron otsikkoon sulkeissa. Esimerkki: Jos ohjelmanumeron
              otsikko on <em>Freedom Fighters</em>, voi sillä olla
              aikataulumerkintöjä kuten <em>Freedom Fighters (hahmonluonti)</em>
              , <em>Freedom Fighters (pelautus 1)</em> jne. missä alaotsikko on
              se mitä on sulkeissa.
            </>
          ),
          noSubtitle: "Ei alaotsikkoa",
        },
        time: {
          title: "Ajankohta",
        },
        startTime: {
          title: "Aloitusaika",
        },
        duration: {
          title: "Kesto",
        },
        durationMinutes: {
          title: "Kesto minuutteina",
        },
        location: {
          title: "Sijainti",
        },
        room: {
          title: "Sali",
          helpText: (
            DimensionsLink: ({
              children,
            }: {
              children: ReactNode;
            }) => ReactNode,
          ) => (
            <>
              Muuttaaksesi tämän kentän vaihtoehtoja muokkaa dimensiota{" "}
              <code>room</code>{" "}
              <DimensionsLink>
                ohjelman dimensioiden muokkausnäkymässä
              </DimensionsLink>{" "}
              (aukeaa uuteen välilehteen).
            </>
          ),
        },
        freeformLocation: {
          title: "Vapaamuotoinen sijainti",
          helpText: (
            <>
              Jos yllä oleva Sali-kenttä on tyhjä, tätä kenttää käytetään
              yksinään aikataulumerkinnän kävijälle näkyvänä sijaintina. Jos
              sali on asetettu ja tämä kenttä on tyhjä, käytetään pelkästään
              salin nimeä. Jos molemmat on määritetty, tämän kentän arvo
              liitetään salin nimeen sulkeissa. Esimerkkejä: Jos sali on{" "}
              <em>Pääsali</em> ja tässä kentässä lukee <em>lava</em>, kävijälle
              näkyvä sijainti on <em>Pääsali (lava)</em>.
            </>
          ),
        },
        isPublic: {
          title: "Julkinen",
          helpText: <>Näkyy yleisölle vain jos tämä on ruksattu.</>,
          notPublic: "Tämä aikataulumerkintä ei ole julkinen.",
        },
      },
      actions: {
        edit: {
          title: "Muokkaa aikataulumerkintää",
          label: "Muokkaa",
          modalActions: {
            submit: "Tallenna muutokset",
            cancel: "Peruuta",
          },
        },
        add: {
          title: "Lisää aikataulumerkintä",
          label: "Lisää",
          modalActions: {
            submit: "Luo aikataulumerkintä",
            cancel: "Peruuta",
          },
        },
        remove: {
          title: "Poista aikataulumerkintä",
          label: "Poista",
          message: (scheduleItemTitle: string) => (
            <>
              <p>
                Are you sure you want to remove the schedule item{" "}
                <strong>{scheduleItemTitle}</strong>?
              </p>
              <p>
                This action cannot be undone. You will need to create a new
                schedule item if you want to add it back.
              </p>
            </>
          ),
          modalActions: {
            submit: "Poista aikataulumerkintä",
            cancel: "Sulje poistamatta",
          },
        },
      },
    },

    admin: {
      title: "Ohjelmanhallinta",
    },

    preferencesAdmin: {
      title: "Ohjelma-asetukset",
      attributes: {
        publicFrom: {
          title: "Ohjelmakartta julkinen alkaen",
          helpText:
            "Ohjelmakartta tulee julkisesti nähtäville tänä ajankohtana. Jätä tyhjäksi pitääksesi ohjelmakartan piilossa.",
        },
        isSchedulePublic: {
          title: "Ohjelmakartta on tällä hetkellä julkinen",
        },
        protectResponses: {
          title: "Suojaa ohjelmatarjoukset ja vastaukset",
          helpText:
            "Jos tämä on valittuna, ohjelmatarjouksia ja ohjelmalomakkeiden vastauksia ei voi poistaa käyttöliittymästä. Voit käyttää tätä suojaamaan tahattomalta poistolta.",
        },
      },
    },
  },

  Dimension: {
    listTitle: "Dimensiot",
  },

  Annotation: {
    singleTitle: "Lisätieto",
    listTitle: "Lisätiedot",
    attributes: {
      slug: {
        title: "Tekninen nimi",
        helpText: (
          <>
            Koostuu <em>nimiavaruudesta</em> ja <em>vartalosta</em>, jotka on
            erotettu toisistaan kaksoispisteellä. Osat voivat sisältää pieniä ja
            isoja kirjaimia sekä numeroita käyttäen <em>camelCase</em>
            -nimentätapaa. Nimiavaruutta käytetään erottamaan lisätiedot eri
            lähteistä, kuten tapahtuman järjestäjän, Kompassin tai muun
            järjestelmän määrittelemät lisätiedot. Vartaloa käytetään erottamaan
            lisätiedot toisistaan saman nimiavaruuden sisällä. Esimerkiksi{" "}
            <code>konsti:maxParticipants</code> voisi olla lisätieto, joka
            osoittaa ohjelmaelementin enimmäisosallistujamäärän, kun
            ilmoittautuminen käsitellään Konstin kautta.
          </>
        ),
      },
      title: {
        title: "Otsikko",
      },
      description: {
        title: "Kuvaus",
      },
      isActive: {
        title: "Käytä lisätietoa tässä tapahtumassa",
        checkboxLabel: (annotationSlug: string) => (
          <>
            Käytä lisätietoa <code>{annotationSlug}</code> tässä tapahtumassa
          </>
        ),
        description: (
          <>
            Jos tämä ei ole valittuna, tätä lisätietoa ei käytetä tässä
            tapahtumassa. Jo asetetut lisätiedon arvot eivät katoa, mutta
            lisätietoa ei näytetä ohjelmaoppaassa eikä sen arvoja kaivella
            ohjelmalomakkeiden kentistä. Sisäisiä lisätietoja (
            <code>internal:</code>) ei voi poistaa käytöstä, mutta voit
            määritellä niillekin lomakekentät josta ne saavat arvonsa.
          </>
        ),
      },
      isShownInDetail: {
        title: "Näytetään ohjelmaoppaassa",
      },
      isInternal: {
        title: "Sisäinen",
      },
      properties: {
        title: "Ominaisuudet",
      },
      actions: {
        title: "Toiminnot",
      },
    },
    eventAnnotationsAdmin: {
      title: "Tapahtumassa käytettävät lisätiedot",
      message: (
        <>
          <p>
            <strong>Lisätiedot</strong> ovat <em>avain-arvopareja</em> jotka
            tarjoavat lisätietoa ohjelmanumeroista ja aikataulumerkinnöistä.
            Niitä voidaan käyttää moniin tarkoituksiin: jotkin lisätiedot
            näytetään ohjelmaoppaassa, jotkin tarjoavat lisätietoja Kompassille
            ja muille järjestelmille.
          </p>
          <p>
            Lisätietoja voidaan asettaa ohjelmanumeroille ja
            aikataulumerkinnöille manuaalisesti tai ohjelmalomakkeiden kenttien
            vastauksien perusteella.
          </p>
          <p>
            Tässä näkymässä voit määritellä, mitä lisätietoja tässä tapahtumassa
            käytetään sekä sen, minkä nimisistä ohjelmalomakkeiden kentistä
            näitä tietoja haetaan.
          </p>
        </>
      ),
      tableFooter: (numAnnotations: number, numActiveAnnotations: number) => (
        <>
          {numAnnotations} lisätieto{numAnnotations === 1 ? "" : "a"} (
          {numActiveAnnotations}{" "}
          {numActiveAnnotations === 1 ? "aktiivinen" : "aktiivista"}).
        </>
      ),
      actions: {
        saveWithoutRefresh: {
          title: "Tallenna päivittämättä arvoja",
          description: (
            <>
              Tallentaa muutokset lisätiedon asetuksiin. Tälle lisätiedolle
              aiemmin asetettuihin arvoihin ei kosketa, mutta tämän jälkeen
              lähetettäviin ohjelmalomakkeiden vastauksiin sovelletaan tässä
              määriteltyjä kenttiä.
            </>
          ),
        },
        saveAndRefresh: {
          title: "Tallenna ja päivitä arvot",
          description: (
            <>
              Tallentaa muutokset lisätietoon ja päivittää sen arvot kaikissa
              ohjelmanumeroissa ja aikataulumerkinnöissä. Tälle lisätiedolle
              aiemmin asetetut arvot ylikirjoitetaan.
            </>
          ),
          confirmationMessage:
            "Haluatko varmasti tallentaa ja päivittää tämän lisätiedon? Lisätiedon aiemmin asetetut arvot ylikirjoitetaan.",
        },
        createAnnotation: {
          title: "Luo uusi lisätieto",
          toBeImplemented: (
            <>
              Tapahtumakohtaisten lisätietojen hallinta toteutetaan myöhempiin
              tapahtumiin.
            </>
          ),
        },
      },
    },
  },

  Survey: {
    listTitle: "Kyselyt",
    singleTitle: "Kysely",
    forEvent: (eventName: string) => <>tapahtumalle {eventName}</>,
    tableFooter: (count: number) => (
      <>
        {count} kysely{count === 1 ? "" : "ä"}.
      </>
    ),
    responseListTitle: "Kyselyvastaukset",
    responseDetailTitle: "Kyselyvastaus",
    ownResponsesTitle: "Omat kyselyvastaukset",
    showingResponses: (filteredCount: number, totalCount: number) => (
      <>
        Näytetään {filteredCount} vastaus{filteredCount === 1 ? "" : "ta"}{" "}
        (yhteensä {totalCount}).
      </>
    ),
    copyDimensions: {
      open: "Kopioi toisesta tapahtumasta tai kyselystä…",
      title: "Kopioi dimensioita",
      source: {
        label: "Mistä kopioidaan",
        submit: "Valitse",
        noSources:
          "Ei muita tapahtumia tai kyselyitä, joiden dimensioita voisit kopioida.",
        notFound:
          "Kopioitavia dimensioita ei löytynyt tai sinulla ei ole niihin oikeuksia.",
        change: "Valitse toinen lähde",
      },
      dimensions: {
        title: (sourceTitle: string) => <>Dimensiot: {sourceTitle}</>,
        description:
          "Mitään täällä jo olevaa ei muuteta eikä poisteta. Täällä jo oleva dimensio säilyttää asetuksensa ja saa vain siltä puuttuvat arvot.",
        nothingToCopy: "Tästä lähteestä ei ole mitään kopioitavaa.",
        status: {
          newDimension: (countValues: number) =>
            `Uusi dimensio, ${countValues} arvo${countValues === 1 ? "" : "a"}`,
          newValues: (countValues: number) =>
            `${countValues} uusi${countValues === 1 ? "" : "a"} arvo${countValues === 1 ? "" : "a"}`,
          upToDate: "Ei kopioitavaa",
        },
      },
      submit: "Kopioi valitut",
      cancel: "Peruuta",
    },
    dimensionTableFooter: (countDimensions: number, countValues: number) => (
      <>
        Yhteensä {countDimensions} dimensio{countDimensions === 1 ? "" : "ta"},{" "}
        {countValues} arvo{countValues === 1 ? "" : "a"}.
      </>
    ),
    summaryOf: (filteredCount: number, totalCount: number) => (
      <>
        Yhteenveto {filteredCount} vastauksesta (yhteensä {totalCount}).
      </>
    ),
    attributes: {
      slug: {
        patternDescription: slugPatternDescription,
        title: "Tekninen nimi",
        helpText: (
          <>
            Koneellisesti luettava nimi kyselylle. Teknisen nimen täytyy olla
            uniikki tapahtuman sisällä. Ei voi muuttaa luomisen jälkeen.
            Tekninen nimi voi sisältää pieniä kirjaimia, numeroita ja
            väliviivoja. Tekninen nimi tulee osaksi osoitetta:{" "}
            <code>/event-slug/form-slug</code> (esim.{" "}
            <code>/tracon2025/offer-program</code>).
          </>
        ),
      },
      title: "Otsikko",
      isActive: {
        title: "Avoinna vastauksille",
        untilFurtherNotice: "Avoinna toistaiseksi",
        untilTime: (formattedTime: string) => `Avoinna ${formattedTime} asti`,
        openingAt: (formattedTime: string) => `Avautuu ${formattedTime}`,
        closed: "Suljettu",
        adminOverride: {
          title: "Kysely ei ole käytössä",
          message: (
            <>
              Tämä kysely ei tällä hetkellä ota vastaan vastauksia. Näet tämän
              sivun vain, koska sinulla on ylläpitäjän oikeudet tähän kyselyyn.
              Käyttäjät, joilla ei ole ylläpitäjän oikeuksia, näkevät ainoastaan
              viestin joka ilmoittaa, että kysely ei ole käytössä.
            </>
          ),
        },
      },
      activeFrom: {
        title: "Avautumisaika",
        helpText:
          "Jos tämä on asetettu, kysely alkaa ottaa vastaan vastauksia tähän aikaan.",
      },
      activeUntil: {
        title: "Sulkeutumisaika",
        helpText:
          "Jos tämä on asetettu, kysely lakkaa ottamasta vastaan vastauksia tähän aikaan.",
      },
      responsesEditableUntil: {
        title: "Vastaukset muokattavissa tähän asti",
        helpText: (
          <>
            Jos tämä on asetettu, käyttäjät voivat muokata vastauksiaan tähän
            aikaan asti. Jos tätä ei ole asetettu, vastauksia ei voi muokata.
            (Voit myös asettaa dimension arvolle asetuksen{" "}
            <em>Lukitse kohde muokkauksilta</em> lukitaksesi muokkauksilta
            vastaukset joilla on kyseinen arvo.)
          </>
        ),
      },
      countResponses: "Vastauksia",
      languages: "Kielet",
      actions: "Toiminnot",
      anonymity: {
        secondPerson: {
          title: "Vastausten yhdistäminen sinuun",
          choices: {
            HARD: "Vastaukset ovat anonyymejä. Et voi palata katsomaan tai muokkaamaan vastauksiasi.",
            SOFT: "Jos vastaat tähän kyselyyn kirjautuneena, se yhdistetään käyttäjätiliisi, jotta voit palata katsomaan tai muokkaamaan vastauksiasi, mutta käyttäjäprofiiliasi ei jaeta kyselyn omistajan kanssa.",
            NAME_AND_EMAIL:
              "Jos vastaat tähän kyselyyn kirjautuneena, se yhdistetään käyttäjätiliisi. Voit palata katsomaan tai muokkaamaan vastauksiasi. Seuraavat tiedot jaetaan kyselyn omistajan kanssa:",
            FULL_PROFILE:
              "Jos vastaat tähän kyselyyn kirjautuneena, se yhdistetään käyttäjätiliisi. Voit palata katsomaan tai muokkaamaan vastauksiasi. Seuraavat tiedot jaetaan kyselyn omistajan kanssa:",
          },
        },
        thirdPerson: {
          title: "Vastausten yhdistäminen käyttäjään",
          choices: {
            HARD: "Vastaukset ovat anonyymejä. Käyttäjät eivät voi palata katsomaan tai muokkaamaan vastauksiaan.",
            SOFT: "Jos käyttäjä vastaa tähän kyselyyn kirjautuneena, hänen vastauksensa yhdistetään hänen käyttäjätiliinsä, jotta hän voi palata katsomaan tai muokkaamaan vastauksiaan, mutta hänen henkilöllisyyttään ei jaeta sinulle.",
            NAME_AND_EMAIL:
              "Jos käyttäjä vastaa tähän kyselyyn kirjautuneena, hänen vastauksensa yhdistetään hänen käyttäjätiliinsä. Hänen nimensä ja sähköpostiosoitteensa jaetaan sinulle. Hän voi palata katsomaan tai muokkaamaan vastauksiaan.",
            FULL_PROFILE:
              "Jos käyttäjä vastaa tähän kyselyyn kirjautuneena, hänen vastauksensa yhdistetään hänen käyttäjätiliinsä. Koko käyttäjäprofiili jaetaan sinulle. Hän voi palata katsomaan tai muokkaamaan vastauksiaan.",
          },
        },
        admin: {
          title: "Vastausten yhdistäminen käyttäjään",
          helpText: "HUOM! Et voi muuttaa tätä kyselyn luonnin jälkeen!",
          choices: {
            HARD: "Täysin anonyymi",
            SOFT: "Kevyesti anonyymi",
            NAME_AND_EMAIL: "Nimi ja sähköpostiosoite",
            FULL_PROFILE: "Koko profiili",
          },
        },
      },
      dimensions: "Dimensiot",
      dimension: "Dimensio",
      dimensionDefaults: {
        title: "Oletusdimensiot",
        description: (
          <>
            Nämä dimensioiden arvot asetetaan automaattisesti uusille
            kyselyvastauksille. Teknisten dimensioiden arvoja ei voi muuttaa.
          </>
        ),
        technicalDimensionsCannotBeChanged:
          "Teknisten dimensioiden arvoja ei voi muuttaa.",
      },
      values: "Arvot",
      value: "Arvo",
      sequenceNumber: "Järjestysnumero",
      originalCreatedAt: "Luotu (alkuperäinen versio)",
      originalCreatedBy: "Lähettäjä (alkuperäinen versio)",
      currentVersionCreatedAt: "Luotu (uusin versio)",
      currentVersionCreatedBy: "Lähettäjä (uusin versio)",
      editedByAnother: {
        shortTitle: "Ylläpitäjän muokkaama",
        title: "Tämän vastauksen uusinta versiota on muokannut ylläpitäjä",
      },
      versionHistory: "Versiohistoria",
      event: "Tapahtuma",
      formTitle: "Kyselyn otsikko",
      language: "Kieli",
      choice: "Vaihtoehto",
      question: "Kysymys",
      countMissingResponses: "Ei vastausta",
      percentageOfResponses: "Osuus vastauksista",
      technicalDetails: "Tekniset tiedot",
      loginRequired: {
        title: "Sisäänkirjautuminen vaaditaan",
        helpText:
          "Jos tämä on valittuna, kyselyyn vastaaminen vaatii sisäänkirjautumisen.",
      },
      protectResponses: {
        title: "Suojaa vastaukset",
        helpText:
          "Jos tämä on valittuna, kyselyn vastauksia ei voi poistaa. Voit käyttää tätä suojaamaan kyselyn vastauksia tahattomalta poistolta.",
      },
      maxResponsesPerUser: {
        title: "Käyttäjän vastausten maksimimäärä",
        helpText:
          "Yksittäisen käyttäjän vastausten maksimimäärä tähän kyselyyn. Jos arvoksi on asetettu 0, määrää ei rajoiteta. Huomaathan, että tämä vaikuttaa ainoastaan sisäänkirjautuneisiin käyttäjiin. Jotta rajoitus toimisi, kyselyyn vastaaminen tulee olla rajoitettu sisäänkirjautuneille käyttäjille.",
      },
      alsoAvailableInThisLanguage: (
        LanguageLink: ({ children }: { children: ReactNode }) => JSX.Element,
      ) => (
        <>
          Tämä lomake on saatavilla myös <LanguageLink>suomeksi</LanguageLink>.
        </>
      ),
      cloneFrom: {
        title: "Kopioi olemassaolevasta",
        helpText: (
          <>
            Jos tämä on valittuna, uusi kysely luodaan kopiona valitusta
            kyselystä. Vastauksia ei kopioida.
          </>
        ),
      },
    },
    actions: {
      createSurvey: "Luo kysely",
      fillIn: {
        title: "Täytä",
        disabledTooltip: "Suljettua kyselyä ei voi täyttää",
      },
      share: {
        title: "Jaa",
        tooltip: "Kopioi linkki leikepöydälle",
        success: "Linkki kyselyyn on kopioitu leikepöydälle.",
      },
      viewResponse: {
        title: "Näytä vastaus",
        label: "Näytä",
      },
      viewResponses: "Vastaukset",
      toggleSubscription: "Ilmoita vastauksista",
      submit: "Lähetä",
      deleteVisibleResponses: {
        title: "Poista vastaukset",
        confirmation: (countResponses: number) => (
          <>
            Haluatko varmasti poistaa parhaillaan näkyvissä olevat{" "}
            <strong>{countResponses}</strong> vastausta?
          </>
        ),
        noResponsesToDelete: "Ei vastauksia poistettavaksi.",
        reasons: {
          // Ei koskaan näytetä: poisto on sallittu, joten syytä ei tarvitse näyttää.
          YES: "",
          NO_PROTECTED:
            "Tämän kyselyn vastaukset on suojattu. Jos haluat poistaa vastauksia, kytke ensin vastausten suojaus pois kyselyn asetuksista.",
          NO_OLD_VERSION:
            "Tämä on vastauksen vanha versio, eikä sitä voi poistaa suoraan.",
          NO_UNAUTHORIZED: "Vastauksia ei voi poistaa.",
        },
        modalActions: {
          submit: "Poista vastaukset",
          cancel: "Peruuta poistamatta",
        },
      },
      deleteResponse: {
        title: "Poista vastaus",
        label: "Poista",
        confirmation: "Haluatko varmasti poistaa tämän vastauksen?",
        cannotDelete: "Tätä vastausta ei voi poistaa.",
        modalActions: {
          submit: "Poista vastaus",
          cancel: "Peruuta poistamatta",
        },
      },
      editResponse: {
        title: "Muokkaa vastausta",
        label: "Muokkaa",
        cancel: "Peru muokkaus",
        editingOwn: (formattedCreatedAt: ReactNode) => (
          <>
            Muokkaat vastausta, jonka lähetit {formattedCreatedAt}. Muokkauksesi
            astuvat voimaan vasta kun lähetät lomakkeen.
          </>
        ),
        editingOthers: (
          formattedCreatedAt: ReactNode,
          createdBy: ReactNode,
        ) => (
          <>
            Muokkaat vastausta, jonka on lähettänyt <strong>{createdBy}</strong>{" "}
            {formattedCreatedAt}. Muokkauksesi astuvat voimaan vasta kun lähetät
            lomakkeen.
          </>
        ),
        cannotEdit: (
          <>
            <h1>Vastausta ei voi muokata</h1>
            <p>Et voi muokata tätä vastausta tällä hetkellä.</p>
          </>
        ),
      },
      exportDropdown: {
        dropdownHeader: "Lataa vastaukset",
        excel: "Lataa Excel-tiedostona",
        zip: "Lataa liitteineen (zip)",
      },
      returnToResponseList: "Palaa vastauslistaukseen",
      returnToSurveyList: "Palaa kyselylistaukseen",
      returnToDimensionList: "Palaa dimensiolistaukseen",
      saveDimensions: "Tallenna dimensiot",
      saveProperties: "Tallenna asetukset",
      addDimension: "Lisää dimensio",
      addDimensionValue: "Lisää arvo",
      deleteDimension: {
        title: "Poista dimensio",
        cannotRemove:
          "Dimensiota ei voi poistaa, jos se on jo liitetty kyselyvastaukseen.",
        confirmation: (dimensionTitle: string) => (
          <>
            Poista dimensio <strong>{dimensionTitle}</strong> kaikkine
            arvoineen?
          </>
        ),
        modalActions: {
          submit: "Poista",
          cancel: "Peruuta",
        },
      },
      deleteDimensionValue: {
        title: "Poista arvo",
        cannotRemove:
          "Arvoa ei voi poistaa, jos se on jo liitetty kyselyvastaukseen.",
        confirmation: (dimensionTitle: string, valueTitle: string) => (
          <>
            Poista arvo <strong>{dimensionTitle}</strong> dimensionsta{" "}
            <strong>{valueTitle}</strong>?
          </>
        ),
      },
      deleteSurvey: {
        title: "Poista kysely",
        cannotRemove:
          "Poistaaksesi tämän kyselyn poista ensin kaikki sen kieliversiot.",
        confirmation: (surveyTitle: string) => (
          <>
            Haluatko varmasti poistaa kyselyn <strong>{surveyTitle}</strong>?
          </>
        ),
        modalActions: {
          submit: "Poista",
          cancel: "Peruuta",
        },
      },
      editDimensions: "Muokkaa dimensioita ja arvoja",
      editDimension: "Muokkaa dimensiota",
      editDimensionValue: "Muokkaa arvoa",
      editSurvey: "Muokkaa",
      viewProfile: {
        title: "Näytä käyttäjäprofiili",
        modalActions: {
          submit: "Tässä modaalissa ei ole sulkunappia :)",
          cancel: "Sulje",
        },
      },
    },
    errors: {
      noLanguageVersions: {
        title: "Kyselyllä ei ole kieliversioita",
        message: (
          <>
            Tällä kyselyllä ei ole yhtään kieliversiota. Kyselyyn ei voi vastata
            ennen kuin kyselyn omistaja lisää vähintään yhden kieliversion.
          </>
        ),
      },
      surveyNotActive: {
        title: "Kysely ei ole avoinna",
        message: <>Tämä kysely ei tällä hetkellä ota vastaan vastauksia.</>,
      },
    },
    messages: {
      responseEdited: "Muokkaus tallennettiin.",
    },
    tabs: {
      summary: "Yhteenveto",
      responses: "Vastaukset",
      properties: "Kyselyn asetukset",
      addLanguage: "Lisää kieliversio",
      texts: (languageName: string) => `Tekstit (${languageName})`,
      fields: (languageName: string) => `Kentät (${languageName})`,
      access: "Käyttöoikeudet",
    },
    accessPage: {
      title: "Käyttöoikeudet",
      description: (
        <>
          Nämä käyttäjät voivat hallinnoida tätä kyselyä ja sen vastauksia.
          Lisäksi kyselyä ja sen vastauksia voivat hallinnoida ne käyttäjät,
          joilla on tähän tapahtumaan kyselytyökalun ylläpitäjäoikeudet.
        </>
      ),
      noGrants: "Kenellekään ei ole myönnetty oikeutta juuri tähän kyselyyn.",
      tableFooter: (count: number) => (
        <>
          {count} käyttöoikeu{count === 1 ? "s" : "tta"}.
        </>
      ),
      attributes: {
        person: "Henkilö",
        email: "Sähköposti",
        validUntil: "Voimassa asti",
        grantedAt: "Myönnetty",
      },
      grantForm: {
        title: "Myönnä käyttöoikeus",
        personPlaceholder: "Hae henkilöä…",
        searching: "Haetaan…",
        noResults:
          "Tapahtumaan osallistuvia hakua vastaavia henkilöitä ei löytynyt.",
        clear: "Tyhjennä",
        submit: "Myönnä käyttöoikeus",
      },
      actions: {
        revoke: {
          title: "Poista käyttöoikeus",
          confirmation: (name: string) => (
            <>
              Haluatko varmasti poistaa käyttäjän <strong>{name}</strong>{" "}
              käyttöoikeuden tähän kyselyyn?
            </>
          ),
          modalActions: {
            submit: "Poista",
            cancel: "Peruuta",
          },
        },
      },
    },
    thankYou: {
      title: "Kiitos vastauksistasi!",
      defaultMessage:
        "Vastauksesi on tallennettu. Voit nyt sulkea tämän välilehden.",
    },
    maxResponsesPerUserReached: {
      title: "Olet jo vastannut tähän kyselyyn",
      defaultMessage: (
        maxResponsesPerUser: number,
        countResponsesByCurrentUser: number,
      ) =>
        `Olet jo vastannut tähän kyselyyn${
          countResponsesByCurrentUser === 1
            ? ""
            : " " + countResponsesByCurrentUser + " kertaa"
        }. Voit vastata tähän kyselyyn enintään ${maxResponsesPerUser} ${
          maxResponsesPerUser === 1 ? "kerran" : "kertaa"
        }.`,
    },
    followupAlreadyConsented:
      "Olet jo antanut suostumuksesi henkilötietojesi käsittelyyn ohjelmanpitäjänä. Nämä ovat samat tiedot, jotka tämä jatkokyselylomake jakaa järjestäjille.",
    specialPurposeSurvey: {
      title: "Kyselyyn ei voi vastata tätä kautta",
      defaultMessage: (
        <>
          Tämän kyselyn käyttötarkoitusta on rajoitettu, eikä siihen voi vastata
          tämän näkymän kautta.
        </>
      ),
    },
    warnings: {
      choiceNotFound:
        "Vaihtoehtoa ei löydy. Se on voitu poistaa tämän vastauksen lähettämisen jälkeen.",
    },
    addLanguageModal: {
      language: {
        title: "Kieli",
        helpText: "Vain tuettuja kieliä voi lisätä.",
      },
      copyFrom: {
        title: "Alusta kieliversiosta",
        helpText:
          "Uusi kieliversio luodaan valitun kieliversion pohjalta. Voit myös valita lähteä liikkeelle tyhjällä lomakkeella.",
      },
      actions: {
        submit: "Jatka",
        cancel: "Peruuta",
      },
    },
    deleteLanguageModal: {
      title: "Poista kieliversio",
      confirmation: (languageName: string) => (
        <>
          Haluatko varmasti poistaa kieliversion <strong>{languageName}</strong>
          ?
        </>
      ),
      modalActions: {
        submit: "Poista",
        cancel: "Peruuta",
      },
    },
    editDimensionModal: {
      editTitle: "Muokkaa dimensiota",
      addTitle: "Lisää dimensio",
      actions: {
        submit: "Tallenna dimensio",
        cancel: "Peruuta",
      },
      attributes: {
        slug: {
          patternDescription: slugPatternDescription,
          title: "Tekninen nimi",
          helpText: (
            <>
              Koneluettava, lyhyt nimi dimensiolle. Teknistä nimeä ei voi
              muuttaa dimension luomisen jälkeen. Voi sisältää pieniä kirjaimia,
              numeroita ja väliviivoja (-). Tulee osaksi osoitetta
              suodatettaessa: <code>dimensio=arvo</code> (esim.{" "}
              <code>program-type=panel</code>).
            </>
          ),
        },
        localizedTitleHeader: {
          title: "Otsikko lokalisoituna",
          helpText:
            "Dimensiolle voi antaa otsikon eri kielillä. Otsikkoa ei tarvitse antaa kaikilla tuetuilla kielillä: jos otsikkoa ei ole annettu valitulla kielellä, käytetään tilalla oletuskieltä, ja jos sitäkään ei ole asetettu, teknistä nimeä.",
        },
        title: {
          fi: "Otsikko suomeksi",
          en: "Otsikko englanniksi",
          sv: "Otsikko ruotsiksi",
        },
        isKeyDimension: {
          title: "Avaindimensio",
          helpText: "Avaindimensioiden arvot näytetään vastauslistassa.",
        },
        isMultiValue: {
          title: "Moniarvoinen",
          helpText:
            "Jos tämä on valittuna, tähän dimensioon voidaan valita useita arvoja.",
        },
        isPublic: {
          title: "Julkinen",
          helpText:
            "Jos tämä on valittuna, tämän dimension arvoja voidaan näyttää käyttäjille jotka eivät ole ylläpitäjiä.",
        },
        behaviourFlagsHeader: {
          title: "Toiminta",
          helpText:
            "Nämä asetukset muokkaavat dimension toimintaa eri näkymissä. Voit useimmissa tapauksissa jättää nämä asetukset oletusarvoihinsa.",
        },
        isListFilter: {
          title: "Luettelonäkymän suodatin",
          helpText:
            "Jos tämä on valittuna, tämä dimensio näytetään luettelonäkymissä luetteloa suodattavana alasvetovalikkona.",
        },
        isShownInDetail: {
          title: "Näytetään yksityiskohtanäkymissä",
          helpText:
            "Jos tämä on valittuna, tämän dimension arvot näytetään yksittäistä kohdetta käsittelevissä yksityiskohtanäkymissä.",
        },
        isNegativeSelection: {
          title: "Käänteinen valinta",
          helpText:
            "Jos tämä on valittuna, tämä dimensio näytetään suodattimena siten, että oletuksena kaikki dimension arvot ovat valittuna, ja käyttäjän oletetaan ruksaavan niistä pois ne joita hän ei halua. Huomaathan, että tämä on vain vihje käyttöliittymän toteutukselle ja kaikki käyttöliittymät eivät välttämättä tue tätä.",
        },
        valueOrdering: {
          title: "Arvojen järjestys",
          helpText:
            "Määrittää, missä järjestyksessä tämän dimension arvot esitetään käyttöliittymässä.",
          choices: {
            MANUAL: "Manuaalinen (vedä ja pudota järjestääksesi)",
            TITLE: "Otsikko (lokalisoitu)",
            SLUG: "Tekninen nimi",
          },
        },
      },
    },
    editValueModal: {
      editTitle: "Muokkaa arvoa",
      addTitle: "Lisää arvo",
      actions: {
        submit: "Tallenna arvo",
        cancel: "Peruuta",
      },
      attributes: {
        slug: {
          patternDescription: slugPatternDescription,
          title: "Tekninen nimi",
          helpText: (
            <>
              Koneluettava, lyhyt nimi arvolle. Teknistä nimeä ei voi muuttaa
              arvon luomisen jälkeen. Voi sisältää pieniä kirjaimia, numeroita
              ja väliviivoja (-). Tulee osaksi osoitetta suodatettaessa:{" "}
              <code>dimensio=arvo</code> (esim. <code>program-type=panel</code>
              ).
            </>
          ),
        },
        color: {
          title: "Väri",
          helpText:
            "Arvon väri vastauslistassa. Käytä kirkkaita värejä: ne vaalenevat tai tummenevat tarvittaessa.",
        },
        isSubjectLocked: {
          title: "Lukitse kohde muokkauksilta",
          helpText:
            "Jos tämä on asetettu, tämän arvon liittäminen kohteeseen lukitsee kohteen muokkauksilta.",
        },
        localizedTitleHeader: {
          title: "Otsikko lokalisoituna",
          helpText:
            "Arvolle voi antaa otsikon eri kielillä. Otsikkoa ei tarvitse antaa kaikilla tuetuilla kielillä: jos otsikkoa ei ole annettu valitulla kielellä, käytetään tilalla oletuskieltä, ja jos sitäkään ei ole asetettu, teknistä nimeä.",
        },
        title: {
          fi: "Otsikko suomeksi",
          en: "Otsikko englanniksi",
          sv: "Otsikko ruotsiksi",
        },
      },
    },
    createSurveyModal: {
      title: "Luo uusi kysely",
      actions: {
        submit: "Luo kysely",
        cancel: "Peruuta",
      },
    },
    editSurveyPage: {
      title: "Muokkaa kyselyä",
      actions: {
        submit: "Tallenna kentät",
      },
    },
    ResponseHistory: {
      title: "Vanhat versiot",
      message:
        "Tätä vastausta on muokattu. Tämä on vastauksen ajantasaisin versio. Alta löydät vanhat versiot.",
    },
    OldVersionAlert: {
      title: "Tämä on vanha versio vastauksesta",
      message: "Vastausta on muokattu. Tämä on vanha versio.",
      actions: {
        returnToCurrentVersion: "Palaa uusimpaan versioon",
      },
    },
  },

  Involvement: {
    adminTitle: "Henkilötietojen hallinta",
    listTitle: "Henkilöhaku",
    forEvent(eventName: string) {
      return <>tapahtumalle {eventName}</>;
    },
    attributes: {
      involvement: {
        title: "Osallistuminen",
        involvementInThisEvent: "Osallistuminen tähän tapahtumaan",
      },
      count: (numPeople: number, numInvolvements: number) => (
        <>
          Näytetään {numPeople} {numPeople === 1 ? "henkilö" : "henkilöä"}{" "}
          joilla on yhteensä {numInvolvements} osallistumista.
        </>
      ),
      title: {
        title: "Otsikko",
        missing: "Ei otsikkoa",
      },
      type: {
        title: "Tyyppi",
        choices: {
          COMBINED_PERKS: "Yhdistetyt edut",
          PROGRAM_HOST: "Ohjelmanumero",
          PROGRAM_OFFER: "Ohjelmatarjous",
          SURVEY_RESPONSE: "Kyselyvastaus",
          LEGACY_SIGNUP: "Vapaaehtoinen (V1)",
        },
      },
      isActive: {
        title: "Tila",
        choices: {
          active: "Aktiivinen",
          inactive: "Ei aktiivinen",
        },
      },
      combinedPerks: {
        title: "Yhdistetyt edut",
        message: (
          <>
            Henkilö voi saada etuja useista lähteistä. Tässä näet
            automaattisesti yhdistetyt edut. Voit myös ylikirjoittaa
            automaattisesti yhdistetyt edut valitsemillasi.
          </>
        ),
        override: "Ylikirjoita",
        automatic: "automaattinen",
        manuallyOverridden: "ylikirjoitettu",
        saveButton:
          "Tallenna ylikirjoitetut edut ja laske automaattiset edut uudelleen",
      },
    },
    preferencesAdmin: {
      title: "Asetukset",
      attributes: {
        shirtsFrozenAt: {
          title: "Paitojen jäädytysaika",
          helpText: "Kun paidat on tilattu, paitakoot jäädytetään.",
        },
      },
    },
    messages: {},
    filters: {
      searchPlaceholder: "Hae nimellä tai sähköpostilla",
    },
    noFiltersApplied: (
      ForceLink: ({ children }: { children: ReactNode }) => ReactNode,
    ) => (
      <>
        Suodattamaton lista piilotettu. Tarkenna hakua nähdäksesi tulokset tai{" "}
        <ForceLink>käytä Voimaa</ForceLink>.
      </>
    ),
  },

  Registry: {
    singleTitle: "Henkilörekisteri",
    listTitle: "Henkilörekisterit",
    attributes: {
      slug: "Tunniste",
      slugPatternDescription,
      title: {
        en: "Nimi (englanniksi)",
        fi: "Nimi (suomeksi)",
        sv: "Nimi (ruotsiksi)",
      },
      policyUrl: {
        en: "Tietosuojaselosteen osoite (englanniksi)",
        fi: "Tietosuojaselosteen osoite (suomeksi)",
        sv: "Tietosuojaselosteen osoite (ruotsiksi)",
      },
      defaultRetentionPeriodDays: {
        title: "Oletussäilytysaika (päivää)",
        helpText:
          "Kuinka monta päivää tapahtuman päättymisvuoden lopun jälkeen tähän rekisteriin kuuluvia henkilötietoja säilytetään. Jätä tyhjäksi, jos tietoja säilytetään toistaiseksi. Voidaan ylikirjoittaa lomakekohtaisesti.",
      },
      actions: "Toiminnot",
      peopleInThisEvent: "Henkilöt tässä tapahtumassa",
    },
    actions: {
      newRegistry: {
        title: "Uusi rekisteri",
        modalActions: {
          submit: "Luo rekisteri",
          cancel: "Peruuta",
        },
      },
      editRegistry: "Muokkaa rekisteriä",
      saveRegistry: "Tallenna rekisteri",
      deleteRegistry: {
        title: "Poista rekisteri",
        confirmation: (registryTitle: string) => (
          <>
            Haluatko varmasti poistaa rekisterin{" "}
            <strong>{registryTitle}</strong>? Tätä toimintoa ei voi perua.
          </>
        ),
        modalActions: {
          submit: "Poista",
          cancel: "Peruuta",
        },
        cannotDelete:
          "Tätä rekisteriä ei voi poistaa, koska se on yhä käytössä. Poistaaksesi sen, poista ensin kaikki sitä käyttävät osallistumiset, lomakkeet ja badget, ja vaihda tapahtumien oletusrekisteri joksikin toiseksi.",
      },
    },
  },

  EventLog: {
    listTitle: "Tapahtumaloki",
    attributes: {
      createdAt: "Aika",
      actor: {
        title: "Tekijä",
        missing: "Järjestelmä",
      },
      entryType: "Tyyppi",
      message: "Viesti",
      otherFields: "Lisätiedot",
      count: (numEntries: number) =>
        numEntries === 1 ? <>Yksi tapahtuma.</> : <>{numEntries} tapahtumaa.</>,
    },
    filters: {
      month: "Kuukausi",
      type: "Tyyppi",
      actor: "Tekijä",
    },
    actions: {
      viewDetails: {
        modalActions: {
          submit: "Tässä ei ole lähetyspainiketta :)",
          cancel: "Sulje",
        },
      },
    },
  },

  Invitation: {
    tabHeader: "Kutsut",
    listTitle: "Avoimet kutsut",
    listDescription: (
      <>
        Nämä henkilöt on kutsuttu ohjelmanpitäjiksi tähän ohjelmanumeroon, mutta
        he eivät ole vielä hyväksyneet kutsua.
      </>
    ),
    attributes: {
      createdAt: "Lähetysaika",
      email: "Sähköposti",
      count: (numInvitations: number) =>
        numInvitations === 1 ? (
          <>Yksi avoin kutsu.</>
        ) : (
          <>{numInvitations} avointa kutsua.</>
        ),
      program: {
        title: "Ohjelmanumeron tiedot",
        editLater: "Pääset muokkaamaan ohjelmanumeron tietoja myöhemmin.",
      },
    },
    errors: {
      alreadyUsed: {
        title: "Kutsu on jo käytetty",
        message: "Tämä kutsu on jo käytetty. Kutsun voi käyttää vain kerran.",
      },
    },
    actions: {
      revoke: {
        title: "Peru kutsu",
        label: "Peru",
        message: (email: string) => (
          <>
            Haluatko varmasti perua osoitteeseen <strong>{email}</strong>{" "}
            lähetetyn kutsun? Vastaanottajalle ei lähetetä ilmoitusta
            peruutuksesta. Jos tulet toisiin ajatuksiin, on sinun lähetettävä
            vastaanottajalle uusi kutsu.
          </>
        ),
        modalActions: {
          submit: "Peru kutsu",
          cancel: "Sulje perumatta",
        },
      },
      resend: {
        title: "Kutsun uudelleenlähetys",
        label: "Lähetä uudelleen",
        message: (email: string) => (
          <>
            Haluatko lähettää osoitteeseen <strong>{email}</strong> lähetetyn
            kutsun uudelleen? Vastaanottaja saa uuden sähköpostiviestin, joka on
            sisällöltään sama kuin alkuperäinen kutsuviesti.
          </>
        ),
        modalActions: {
          submit: "Lähetä uudelleen",
          cancel: "Sulje uudelleenlähettämättä",
        },
      },
    },
  },

  Report: {
    singleTitle: "Raportti",
    listTitle: "Raportit",
    actions: {
      exportDropdown: {
        title: "Vie",
        csv: "CSV",
        xlsx: "Excel",
      },
    },
  },

  SignInRequired: {
    metadata: {
      title: "Kirjautuminen vaaditaan – Kompassi",
    },
    title: "Kirjautuminen vaaditaan",
    message: "Tämä sivu edellyttää sisäänkirjautumista.",
  },

  PermissionDenied: {
    metadata: {
      title: "Pääsy estetty – Kompassi",
    },
    title: "Pääsy estetty",
    message: "Sinulla ei ole käyttöoikeutta tähän näkymään.",
  },

  Sudo: {
    metadata: {
      title: "Käyttöoikeustarkastuksen ohitus – Kompassi",
    },
    title: "Käyttöoikeustarkastuksen ohitus",
    warning:
      "Sinulla ei ole käyttöoikeutta tähän näkymään, mutta pääkäyttäjänä voit ohittaa käyttöoikeustarkastuksen. Jos jatkat, sinulle kirjataan väliaikainen käyttöoikeus alla näkyvin rajauksin. Ohitus kirjataan tapahtumalokiin.",
    claimHeading: "Rajaus",
    valueHeading: "Arvo",
    confirm: "Ohita",
  },

  UserAdmin: {
    listTitle: "Käyttäjähallinta",
    personTitle: "Käyttäjä",
    yes: "Kyllä",
    no: "Ei",
    filters: {
      searchPlaceholder:
        "Hae nimellä, sähköpostilla, käyttäjätunnuksella tai ID:llä",
    },
    noFiltersApplied: (
      ForceLink: ({ children }: { children: ReactNode }) => ReactNode,
    ) => (
      <>
        Rajaamaton lista piilotettu. Näyttääksesi tulokset rajaa hakua tai{" "}
        <ForceLink>käytä Voimaa</ForceLink>.
      </>
    ),
    combineHint:
      "Yhdistääksesi tuplatilit valitse ne käyttäjälistassa ja valitse Yhdistä valitut.",
    attributes: {
      id: "ID",
      username: "Käyttäjätunnus",
      noUser: "Ei käyttäjätiliä",
      isActive: "Aktiivinen",
      isSuperuser: "Pääkäyttäjä",
      emailVerifiedAt: "Sähköposti vahvistettu",
      dateJoined: "Liittynyt",
      lastLogin: "Viimeisin kirjautuminen",
      groups: "Ryhmät",
      noGroups: "Ei ryhmiä",
      notes: "Merkinnät",
      count: (numPeople: number) =>
        numPeople === 1 ? "1 henkilö." : `${numPeople} henkilöä.`,
    },
    actions: {
      select: "Valitse",
      combineSelected: "Yhdistä valitut",
      backToList: "Takaisin käyttäjälistaan",
    },
    merge: {
      title: "Yhdistä tuplatilit",
      explanation:
        "Kaikki muihin tileihin viittaava siirretään säilyvälle tilille, ja muut tilit poistetaan kirjautumistunnuksineen.",
      survivor: "Säilyvä",
      survivorMarker: "Säilyy",
      chooseSurvivor: "Valitse säilyväksi",
      references: "Siirrettävät tietueet",
      noReferences: "Muilla tileillä ei ole siirrettäviä tietueita.",
      model: "Malli",
      field: "Kenttä",
      count: "Lukumäärä",
      description: "Tietue",
      conflicts: "Ristiriidat",
      cannotMerge:
        "Tilejä ei voi yhdistää, koska alla olevat tietueet ovat olemassa molemmilla. Selvitä ne ensin käsin.",
      warning: "Tätä ei voi perua. Toimenpide kirjataan tapahtumalokiin.",
      confirm: "Yhdistä tilit",
    },
    messages: {
      merged: "Tilit yhdistettiin.",
      mergeConflict:
        "Tilejä ei voitu yhdistää ristiriitaisten tietueiden vuoksi.",
    },
  },

  Brand: {
    appName: (
      <>
        Kompassi<sup>v2</sup>
      </>
    ),
    plainAppName: "Kompassi",
  },

  LanguageSwitcher: {
    supportedLanguages: {
      fi: "suomi",
      en: "englanti",
      sv: "ruotsi",
    },
    // NOTE: value always in target language
    switchTo: {
      fi: "suomeksi",
      en: "In English",
      sv: "på svenska",
    },
  },
};

export default translations;
