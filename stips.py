        periodi[roba] = stari_period

        print(
            f"\n{naziv}: "
            "nema pouzdane nove realizovane cene."
        )

        print(
            "Koristim poslednju realizovanu:",
            f"{stara_cena:.2f}"
        )

        print(
            "Period:",
            stari_period
        )

        print(
            "Izveštaj:",
            stari_izvestaj["naslov"]
        )

    # ==================================================
    # ZAVRŠNA SIGURNOSNA PROVERA
    # ==================================================

    for roba, cena in rezultati.items():

        minimum = ROBE[roba]["min"]
        maksimum = ROBE[roba]["max"]

        if cena is None:

            raise RuntimeError(
                f"{ROBE[roba]['naziv']}: "
                "cena je None."
            )

        if not (
            minimum
            <= cena
            <= maksimum
        ):

            raise RuntimeError(
                f"{ROBE[roba]['naziv']}: "
                f"sumnjiva cena {cena}. "
                "Bot je zaustavljen."
            )

    cene = {
        "psenica": rezultati["psenica"],
        "kukuruz": rezultati["kukuruz"],
        "soja": rezultati["soja"],
    }

    podaci_izvestaja = {

        "naslov":
            najnoviji["naslov"],

        "datum_objave":
            najnoviji["period"],

        "link":
            najnoviji["link"],

        "psenica_period":
            periodi["psenica"],

        "kukuruz_period":
            periodi["kukuruz"],

        "soja_period":
            periodi["soja"],
    }

    print("\n==============================")
    print("KONAČNO IZVUČENO")
    print("==============================")

    print(cene)

    print(
        "\nPERIOD POSLEDNJEG TRGOVANJA:"
    )

    print(
        "Pšenica:",
        periodi["psenica"]
    )

    print(
        "Kukuruz:",
        periodi["kukuruz"]
    )

    print(
        "Soja:",
        periodi["soja"]
    )

    print(
        "\n✅ Parser završio bez "
        "sigurnosnih grešaka."
    )

    return (
        cene,
        podaci_izvestaja
    )
