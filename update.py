#!/usr/bin/env python3
"""
Bitcoin Astro Backtest — Auto Updater
Gira ogni domenica via GitHub Actions.
Scarica i prezzi BTC reali da CoinGecko,
aggiorna i rendimenti di tutti gli eventi astronomici passati,
e rigenera index.html pronto per GitHub Pages.
"""

import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from math import floor

# =====================================================================
# TUTTI GLI EVENTI ASTRONOMICI — date verificate NASA/Espenak/EarthSky
# Aggiungi qui nuovi eventi futuri quando li conosci.
# Formato: (data_ISO, tipo, nome, ora_UTC, visibilita, descrizione)
# =====================================================================
EVENTS = [
    # ---- HALVINGS ----
    ("2012-11-28","halving","Halving #1 — 50→25 BTC/blocco","Blocco #210000","Globale",""),
    ("2016-07-09","halving","Halving #2 — 25→12.5 BTC/blocco","Blocco #420000","Globale",""),
    ("2020-05-11","halving","Halving #3 — 12.5→6.25 BTC/blocco","Blocco #630000","Globale",""),
    ("2024-04-19","halving","Halving #4 — 6.25→3.125 BTC/blocco","Blocco #840000","Globale",""),
    ("2028-04-19","halving","Halving #5 — 3.125→1.5625 BTC/blocco (stima)","Blocco #1050000 stima ~apr 2028","Globale","Stima CoinWarz. Data esatta ±30gg."),

    # ---- ECLISSI LUNARI — NASA GSFC tutte (2011-2028) ----
    ("2011-06-15","lunar_eclipse","Eclissi lunare totale","20:13 UTC","S.America, Europa, Africa, Asia, Australia",""),
    ("2011-12-10","lunar_eclipse","Eclissi lunare totale","14:32 UTC","Europa, Africa est, Asia, Australia, Pacifico, N.America",""),
    ("2012-06-04","lunar_eclipse","Eclissi lunare parziale","11:04 UTC","Asia, Australia, Pacifico, Americhe",""),
    ("2012-11-28","lunar_eclipse","Eclissi lunare penombrale","14:34 UTC","Europa, Africa est, Asia, Australia, Pacifico, N.America",""),
    ("2013-04-25","lunar_eclipse","Eclissi lunare parziale","20:08 UTC","Europa, Africa, Asia, Australia",""),
    ("2013-05-25","lunar_eclipse","Eclissi lunare penombrale","04:11 UTC","Americhe, Africa",""),
    ("2013-10-18","lunar_eclipse","Eclissi lunare penombrale","23:51 UTC","Americhe, Europa, Africa, Asia",""),
    ("2014-04-15","blood_moon","Luna sangue — Tetrade 1/4","07:46 UTC","Australia, Pacifico, Americhe","Prima di 4 eclissi totali consecutive"),
    ("2014-10-08","blood_moon","Luna sangue — Tetrade 2/4","10:55 UTC","Asia, Australia, Pacifico, Americhe",""),
    ("2015-04-04","blood_moon","Luna sangue — Tetrade 3/4","12:01 UTC","Asia, Australia, Pacifico, Americhe","La più breve totale del secolo: 4min 43sec"),
    ("2015-09-28","blood_moon","Luna sangue — Tetrade 4/4","02:48 UTC","Europa, Asia, Africa, N.America, S.America","Super Luna + totale"),
    ("2016-03-23","lunar_eclipse","Eclissi lunare penombrale","11:48 UTC","Asia, Australia, Pacifico, O.Americhe",""),
    ("2016-09-16","lunar_eclipse","Eclissi lunare penombrale","18:55 UTC","Europa, Africa, Asia, Australia, Pacifico ovest",""),
    ("2017-02-11","lunar_eclipse","Eclissi lunare penombrale","00:45 UTC","Americhe, Europa, Africa, Asia",""),
    ("2017-08-07","lunar_eclipse","Eclissi lunare parziale","18:21 UTC","Europa, Africa, Asia, Australia",""),
    ("2018-01-31","blood_moon","Super Luna sangue totale","13:31 UTC","Asia, Australia, Pacifico, O.N.America","Durata totale 1h 16min"),
    ("2018-07-27","blood_moon","Luna sangue totale — più lunga del secolo","20:22 UTC","S.America, Europa, Africa, Asia, Australia","Durata totale 1h 43min"),
    ("2019-01-21","blood_moon","Super Luna sangue del lupo","05:13 UTC","Pacifico c., Americhe, Europa, Africa",""),
    ("2019-07-16","lunar_eclipse","Eclissi lunare parziale","21:31 UTC","S.America, Europa, Africa, Asia, Australia","Durata 2h 58min"),
    ("2020-01-10","lunar_eclipse","Eclissi lunare penombrale","19:11 UTC","Europa, Africa, Asia, Australia",""),
    ("2020-06-05","lunar_eclipse","Eclissi lunare penombrale","19:26 UTC","Europa, Africa, Asia, Australia",""),
    ("2020-07-05","lunar_eclipse","Eclissi lunare penombrale","04:31 UTC","Americhe, SO Europa, Africa",""),
    ("2020-11-30","lunar_eclipse","Eclissi lunare penombrale","09:44 UTC","Asia, Australia, Pacifico, Americhe",""),
    ("2021-05-26","blood_moon","Super Luna sangue totale","11:19 UTC","Asia est, Australia, Pacifico, Americhe","Durata totale 15min"),
    ("2021-11-19","lunar_eclipse","Eclissi lunare parziale 97%","09:04 UTC","Americhe, N.Europa, Asia est, Australia, Pacifico","Quasi-totale: durata 3h 28min"),
    ("2022-05-16","blood_moon","Luna sangue totale","04:12 UTC","Americhe, Europa, Africa","Durata totale 1h 25min"),
    ("2022-11-08","blood_moon","Luna sangue totale","11:00 UTC","Asia, Australia, Pacifico, Americhe","Durata totale 1h 25min — durante midterm USA"),
    ("2023-05-05","lunar_eclipse","Eclissi lunare penombrale","17:24 UTC","Africa, Asia, Australia",""),
    ("2023-10-28","lunar_eclipse","Eclissi lunare parziale","20:15 UTC","E.Americhe, Europa, Africa, Asia, Australia",""),
    ("2024-03-25","lunar_eclipse","Eclissi lunare penombrale","07:13 UTC","Americhe",""),
    ("2024-09-18","lunar_eclipse","Eclissi lunare parziale","02:45 UTC","Americhe, Europa, Africa","Durata 1h 3min"),
    ("2025-03-14","blood_moon","Luna sangue totale","06:59 UTC","Pacifico, Americhe, O.Europa, O.Africa","Durata totale 1h 5min"),
    ("2025-09-07","blood_moon","Luna sangue totale","18:12 UTC","Europa, Africa, Asia, Australia","Durata totale 1h 22min"),
    ("2026-03-03","blood_moon","Luna sangue totale — 2026","11:34 UTC","Asia est, Australia, Pacifico, Americhe","Durata totale 58min"),
    ("2026-08-28","lunar_eclipse","Eclissi lunare parziale 93% — 28 ago","04:14 UTC","Pacifico est, Americhe, Europa, Africa","Durata 3h 18min. NASA: Aug 28 non 27!"),
    ("2027-02-20","lunar_eclipse","Eclissi lunare penombrale","23:14 UTC","Americhe, Europa, Africa, Asia","93% nella penombra"),
    ("2027-07-18","lunar_eclipse","Eclissi lunare penombrale","16:04 UTC","Africa est, Asia, Australia, Pacifico","Solo 0.3% — quasi invisibile"),
    ("2027-08-17","lunar_eclipse","Eclissi lunare penombrale","07:14 UTC","Pacifico, Americhe",""),
    ("2028-01-12","lunar_eclipse","Eclissi lunare parziale 7%","04:14 UTC","Pacifico est, N.America, S.America, Atlantico, Europa, Africa, Asia ovest",""),
    ("2028-07-06","lunar_eclipse","Eclissi lunare parziale 39%","18:20 UTC","Europa, Africa, Asia, Australia, Pacifico ovest","Durata 2h 21min"),
    ("2028-12-31","blood_moon","Luna sangue totale — Capodanno!","16:53 UTC","Europa, Africa, Asia, Australia, Pacifico, NW N.America","Blue Moon + Capodanno. Totale 1h 11min."),

    # ---- ECLISSI SOLARI — NASA GSFC ----
    ("2015-03-20","solar_eclipse","Eclissi solare totale","09:45 UTC max","Europa N., Atlantico N., Artico",""),
    ("2016-03-09","solar_eclipse","Eclissi solare totale (9 mar!)","01:58 UTC max","Indonesia, Pacifico",""),
    ("2017-08-21","solar_eclipse","Grande Eclissi USA — totale","18:26 UTC max","USA costa est-ovest","Prima totale USA dal 1979"),
    ("2018-08-11","solar_eclipse","Eclissi solare parziale","09:46 UTC max","Europa N., Asia N., Artico",""),
    ("2019-07-02","solar_eclipse","Eclissi solare totale","19:23 UTC max","Cile, Argentina",""),
    ("2019-12-26","solar_eclipse","Eclissi solare anulare","05:17 UTC max","Arabia Saudita, India, SE Asia",""),
    ("2020-06-21","solar_eclipse","Eclissi solare anulare","06:41 UTC max","Africa, Medio Oriente, Asia S.",""),
    ("2020-12-14","solar_eclipse","Eclissi solare totale","16:14 UTC max","Cile, Argentina",""),
    ("2021-06-10","solar_eclipse","Eclissi solare anulare","10:43 UTC max","Canada, Groenlandia, Russia",""),
    ("2021-12-04","solar_eclipse","Eclissi solare totale","07:34 UTC max","Antartide",""),
    ("2022-04-30","solar_eclipse","Eclissi solare parziale","20:41 UTC max","SE Pacifico, S.America S.",""),
    ("2022-10-25","solar_eclipse","Eclissi solare parziale","11:01 UTC max","Europa, NE Africa, Medio Oriente, Asia O.",""),
    ("2023-04-20","solar_eclipse","Eclissi solare ibrida","04:17 UTC max","Indonesia, Australia NO, Pacifico",""),
    ("2023-10-14","solar_eclipse","Eclissi solare anulare","17:59 UTC max","USA, Messico, C.America, Colombia, Brasile",""),
    ("2024-04-08","solar_eclipse","Eclissi solare totale — Nord America","18:18 UTC max","Messico, USA, Canada",""),
    ("2026-02-17","solar_eclipse","Eclissi solare anulare","12:13 UTC max","Antartide, S.Africa, S.America",""),
    ("2026-08-12","solar_eclipse","Eclissi solare totale — Europa!","17:45 UTC max","Groenlandia, Islanda, Spagna N.","Prima totale Europa dal 1999. 2min 18sec."),
    ("2027-02-06","solar_eclipse","Eclissi solare anulare","16:00 UTC max","Africa centro-sud, S.America",""),
    ("2027-08-02","solar_eclipse","Eclissi solare totale — 6min 23sec!","10:07 UTC max","Spagna S., Gibilterra, N.Africa, Arabia Saudita, Yemen","Una delle più lunghe del secolo"),
    ("2028-01-26","solar_eclipse","Eclissi solare anulare","17:14 UTC max","SO Europa, NO Africa, SE N.America, S.America",""),
    ("2028-07-22","solar_eclipse","Eclissi solare totale — Sydney!","02:56 UTC max","Australia (Sydney!), Nuova Zelanda","Prima totale a Sydney dal 1857. 5min 10sec."),

    # ---- SOLSTIZI — Fred Espenak / Astropixels.com ----
    ("2013-06-21","solstice","Solstizio estate 2013","05:04 UTC","Tutto il mondo",""),
    ("2013-12-21","solstice","Solstizio inverno 2013","17:11 UTC","Tutto il mondo",""),
    ("2014-06-21","solstice","Solstizio estate 2014","10:52 UTC","Tutto il mondo",""),
    ("2014-12-21","solstice","Solstizio inverno 2014","23:03 UTC","Tutto il mondo",""),
    ("2015-06-21","solstice","Solstizio estate 2015","16:38 UTC","Tutto il mondo",""),
    ("2015-12-22","solstice","Solstizio inverno 2015","04:48 UTC","Tutto il mondo",""),
    ("2016-06-20","solstice","Solstizio estate 2016 (20 giu!)","22:35 UTC","Tutto il mondo","Nota: 20 giugno non 21"),
    ("2016-12-21","solstice","Solstizio inverno 2016","10:45 UTC","Tutto il mondo",""),
    ("2017-06-21","solstice","Solstizio estate 2017","04:25 UTC","Tutto il mondo",""),
    ("2017-12-21","solstice","Solstizio inverno 2017","16:29 UTC","Tutto il mondo",""),
    ("2018-06-21","solstice","Solstizio estate 2018","10:07 UTC","Tutto il mondo",""),
    ("2018-12-21","solstice","Solstizio inverno 2018","22:23 UTC","Tutto il mondo",""),
    ("2019-06-21","solstice","Solstizio estate 2019","15:54 UTC","Tutto il mondo",""),
    ("2019-12-22","solstice","Solstizio inverno 2019","04:19 UTC","Tutto il mondo",""),
    ("2020-06-20","solstice","Solstizio estate 2020 (20 giu!)","21:44 UTC","Tutto il mondo",""),
    ("2020-12-21","solstice","Solstizio inverno 2020","10:03 UTC","Tutto il mondo",""),
    ("2021-06-21","solstice","Solstizio estate 2021","03:32 UTC","Tutto il mondo",""),
    ("2021-12-21","solstice","Solstizio inverno 2021","15:59 UTC","Tutto il mondo",""),
    ("2022-06-21","solstice","Solstizio estate 2022","09:14 UTC","Tutto il mondo",""),
    ("2022-12-21","solstice","Solstizio inverno 2022","21:48 UTC","Tutto il mondo",""),
    ("2023-06-21","solstice","Solstizio estate 2023","14:57 UTC","Tutto il mondo",""),
    ("2023-12-22","solstice","Solstizio inverno 2023","03:28 UTC","Tutto il mondo",""),
    ("2024-06-20","solstice","Solstizio estate 2024 (20 giu!)","20:51 UTC","Tutto il mondo",""),
    ("2024-12-21","solstice","Solstizio inverno 2024","09:21 UTC","Tutto il mondo",""),
    ("2025-06-21","solstice","Solstizio estate 2025","02:42 UTC","Tutto il mondo",""),
    ("2025-12-21","solstice","Solstizio inverno 2025","15:03 UTC","Tutto il mondo",""),
    ("2026-06-21","solstice","Solstizio estate 2026","02:22 UTC","Tutto il mondo",""),
    ("2026-12-21","solstice","Solstizio inverno 2026","20:49 UTC","Tutto il mondo",""),
    ("2027-06-21","solstice","Solstizio estate 2027","12:11 UTC","Tutto il mondo",""),
    ("2027-12-22","solstice","Solstizio inverno 2027","00:43 UTC","Tutto il mondo",""),
    ("2028-06-20","solstice","Solstizio estate 2028 (20 giu!)","18:02 UTC","Tutto il mondo",""),
    ("2028-12-21","solstice","Solstizio inverno 2028","06:20 UTC","Tutto il mondo",""),

    # ---- EQUINOZI — Fred Espenak / Astropixels.com ----
    ("2013-03-20","equinox","Equinozio primavera 2013","11:02 UTC","Tutto il mondo",""),
    ("2013-09-22","equinox","Equinozio autunno 2013","20:44 UTC","Tutto il mondo",""),
    ("2014-03-20","equinox","Equinozio primavera 2014","16:57 UTC","Tutto il mondo",""),
    ("2014-09-23","equinox","Equinozio autunno 2014","02:29 UTC","Tutto il mondo",""),
    ("2015-03-20","equinox","Equinozio primavera 2015","22:45 UTC","Tutto il mondo",""),
    ("2015-09-23","equinox","Equinozio autunno 2015","08:21 UTC","Tutto il mondo",""),
    ("2016-03-20","equinox","Equinozio primavera 2016","04:31 UTC","Tutto il mondo",""),
    ("2016-09-22","equinox","Equinozio autunno 2016","14:21 UTC","Tutto il mondo",""),
    ("2017-03-20","equinox","Equinozio primavera 2017","10:29 UTC","Tutto il mondo",""),
    ("2017-09-22","equinox","Equinozio autunno 2017","20:02 UTC","Tutto il mondo",""),
    ("2018-03-20","equinox","Equinozio primavera 2018","16:15 UTC","Tutto il mondo",""),
    ("2018-09-23","equinox","Equinozio autunno 2018","01:55 UTC","Tutto il mondo",""),
    ("2019-03-20","equinox","Equinozio primavera 2019","21:58 UTC","Tutto il mondo",""),
    ("2019-09-23","equinox","Equinozio autunno 2019","07:50 UTC","Tutto il mondo",""),
    ("2020-03-20","equinox","Equinozio primavera 2020","03:50 UTC","Tutto il mondo",""),
    ("2020-09-22","equinox","Equinozio autunno 2020","13:31 UTC","Tutto il mondo",""),
    ("2021-03-20","equinox","Equinozio primavera 2021","09:37 UTC","Tutto il mondo",""),
    ("2021-09-22","equinox","Equinozio autunno 2021","19:21 UTC","Tutto il mondo",""),
    ("2022-03-20","equinox","Equinozio primavera 2022","15:33 UTC","Tutto il mondo",""),
    ("2022-09-23","equinox","Equinozio autunno 2022","01:04 UTC","Tutto il mondo",""),
    ("2023-03-20","equinox","Equinozio primavera 2023","21:25 UTC","Tutto il mondo",""),
    ("2023-09-23","equinox","Equinozio autunno 2023","06:50 UTC","Tutto il mondo",""),
    ("2024-03-20","equinox","Equinozio primavera 2024","03:07 UTC","Tutto il mondo",""),
    ("2024-09-22","equinox","Equinozio autunno 2024","12:44 UTC","Tutto il mondo",""),
    ("2025-03-20","equinox","Equinozio primavera 2025","09:02 UTC","Tutto il mondo",""),
    ("2025-09-22","equinox","Equinozio autunno 2025","18:20 UTC","Tutto il mondo",""),
    ("2026-03-20","equinox","Equinozio primavera 2026","14:46 UTC","Tutto il mondo",""),
    ("2026-09-22","equinox","Equinozio autunno 2026","22:05 UTC","Tutto il mondo",""),
    ("2027-03-20","equinox","Equinozio primavera 2027","08:25 UTC","Tutto il mondo",""),
    ("2027-09-23","equinox","Equinozio autunno 2027","06:02 UTC","Tutto il mondo",""),
    ("2028-03-20","equinox","Equinozio primavera 2028","14:18 UTC","Tutto il mondo",""),
    ("2028-09-22","equinox","Equinozio autunno 2028","12:45 UTC","Tutto il mondo",""),

    # ---- SCIAMI METEORICI (picco Perseidi + Geminidi) — EarthSky ----
    ("2016-08-12","meteor","Perseidi 2016 — picco","~02:00 locali","Emisfero nord",""),
    ("2016-12-14","meteor","Geminidi 2016 — picco","~02:00 locali","Tutto il mondo",""),
    ("2017-08-12","meteor","Perseidi 2017 — picco","~02:00 locali","Emisfero nord",""),
    ("2017-12-14","meteor","Geminidi 2017 — picco","~02:00 locali","Tutto il mondo",""),
    ("2018-08-12","meteor","Perseidi 2018 — picco","~02:00 locali","Emisfero nord",""),
    ("2018-12-14","meteor","Geminidi 2018 — picco","~02:00 locali","Tutto il mondo",""),
    ("2019-08-12","meteor","Perseidi 2019 — picco","~02:00 locali","Emisfero nord",""),
    ("2019-12-14","meteor","Geminidi 2019 — picco","~02:00 locali","Tutto il mondo",""),
    ("2020-08-12","meteor","Perseidi 2020 — picco","~02:00 locali","Emisfero nord",""),
    ("2020-12-14","meteor","Geminidi 2020 — picco","~02:00 locali","Tutto il mondo",""),
    ("2021-08-12","meteor","Perseidi 2021 — picco","~02:00 locali","Emisfero nord",""),
    ("2021-12-14","meteor","Geminidi 2021 — picco","~02:00 locali","Tutto il mondo",""),
    ("2022-08-13","meteor","Perseidi 2022 — picco (13 ago)","~02:00 locali","Emisfero nord",""),
    ("2022-12-14","meteor","Geminidi 2022 — picco","~02:00 locali","Tutto il mondo",""),
    ("2023-08-13","meteor","Perseidi 2023 — picco (13 ago)","~02:00 locali","Emisfero nord",""),
    ("2023-12-14","meteor","Geminidi 2023 — picco","~02:00 locali","Tutto il mondo",""),
    ("2024-08-12","meteor","Perseidi 2024 — picco","~02:00 locali","Emisfero nord",""),
    ("2024-12-13","meteor","Geminidi 2024 — picco","~02:00 locali","Tutto il mondo",""),
    ("2025-08-12","meteor","Perseidi 2025 — picco","~02:00 locali","Emisfero nord",""),
    ("2025-12-14","meteor","Geminidi 2025 — picco","~02:00 locali","Tutto il mondo",""),
    ("2026-08-13","meteor","Perseidi 2026 — picco (luna nuova!)","~02:00 locali","Emisfero nord","Luna nuova = cielo buio perfetto. Fino 100/ora"),
    ("2026-12-13","meteor","Geminidi 2026 — picco","~02:00 locali","Tutto il mondo",""),
    ("2027-08-12","meteor","Perseidi 2027 — picco","~02:00 locali","Emisfero nord",""),
    ("2027-12-14","meteor","Geminidi 2027 — picco","~02:00 locali","Tutto il mondo",""),
    ("2028-08-12","meteor","Perseidi 2028 — picco","~02:00 locali","Emisfero nord",""),
    ("2028-12-14","meteor","Geminidi 2028 — picco","~02:00 locali","Tutto il mondo",""),
]

# Cache locale prezzi BTC (si accumula nel file data.json)
CACHE_FILE = "data.json"


def load_cache():
    try:
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    except:
        return {"prices": {}, "last_updated": ""}


def save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


def fetch_btc_price(date_str, retries=3):
    """Scarica il prezzo BTC da CoinGecko per una data specifica."""
    parts = date_str.split("-")
    cg_date = f"{parts[2]}-{parts[1]}-{parts[0]}"
    url = f"https://api.coingecko.com/api/v3/coins/bitcoin/history?date={cg_date}&localization=false"
    
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "btc-astro-backtest/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
                price = data.get("market_data", {}).get("current_price", {}).get("usd")
                if price:
                    return round(price, 0)
        except Exception as e:
            print(f"  Tentativo {attempt+1} fallito per {date_str}: {e}")
            if attempt < retries - 1:
                time.sleep(3)
    return None


def calc_ret(p_start, p_end):
    """Calcola rendimento percentuale."""
    if not p_start or not p_end or p_start == 0:
        return None
    return round((p_end - p_start) / p_start * 100, 1)


def get_price_n_days_after(date_str, n_days, cache):
    """Restituisce il prezzo BTC n giorni dopo la data."""
    event_date = datetime.strptime(date_str, "%Y-%m-%d")
    target_date = event_date + timedelta(days=n_days)
    # Non cercare prezzi futuri
    if target_date.date() >= datetime.now(timezone.utc).date():
        return None
    target_str = target_date.strftime("%Y-%m-%d")
    return cache["prices"].get(target_str)


def update_prices(cache, events):
    """Scarica tutti i prezzi mancanti con rate limiting."""
    today = datetime.now(timezone.utc).date()
    dates_needed = set()
    
    for ev in events:
        date_str = ev[0]
        event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        if event_date >= today:
            continue
        dates_needed.add(date_str)
        for days in [30, 60, 90, 120, 180, 240]:
            target = (datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=days)).date()
            if target < today:
                dates_needed.add(target.strftime("%Y-%m-%d"))

    missing = [d for d in sorted(dates_needed) if d not in cache["prices"]]
    print(f"Prezzi da scaricare: {len(missing)}")
    
    for i, date_str in enumerate(missing):
        print(f"  [{i+1}/{len(missing)}] {date_str}...", end=" ")
        price = fetch_btc_price(date_str)
        if price:
            cache["prices"][date_str] = price
            print(f"${price:,.0f}")
        else:
            print("non trovato")
        
        # Rate limit: max 25 req/min su CoinGecko free
        if i < len(missing) - 1:
            time.sleep(2.5)
    
    cache["last_updated"] = datetime.now(timezone.utc).isoformat()
    save_cache(cache)
    print(f"Cache salvata: {len(cache['prices'])} prezzi totali")


def build_event_data(events, cache):
    """Costruisce l'array di eventi con rendimenti calcolati dai prezzi reali."""
    result = []
    today = datetime.now(timezone.utc).date()
    
    for ev in events:
        date_str, ev_type, name, utc_time, visibility, desc = ev
        event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        is_future = event_date >= today
        
        p = cache["prices"].get(date_str) if not is_future else None
        
        rets = {}
        for days, key in [(30,"r30"),(60,"r60"),(90,"r90"),(120,"r120"),(180,"r180"),(240,"r240")]:
            if is_future or not p:
                rets[key] = None
            else:
                p_after = get_price_n_days_after(date_str, days, cache)
                rets[key] = calc_ret(p, p_after)
        
        result.append({
            "d": date_str,
            "t": ev_type,
            "n": name,
            "utc": utc_time,
            "vis": visibility,
            "desc": desc,
            "p": p,
            **rets
        })
    
    return result


def v(x):
    """Converte valore Python in stringa JavaScript."""
    if x is None:
        return "null"
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, str):
        return f"'{x.replace(chr(39), chr(92)+chr(39))}'"
    return str(x)


def generate_html(event_data):
    """Genera il file HTML completo con i dati aggiornati."""
    
    # Leggi il template
    with open("template.html", "r", encoding="utf-8") as f:
        template = f.read()
    
    # Costruisci array JS
    js_lines = []
    for e in event_data:
        js_lines.append(
            f"  {{d:{v(e['d'])},t:{v(e['t'])},n:{v(e['n'])},utc:{v(e['utc'])},"
            f"vis:{v(e['vis'])},p:{v(e['p'])},"
            f"r30:{v(e['r30'])},r60:{v(e['r60'])},r90:{v(e['r90'])},"
            f"r120:{v(e['r120'])},r180:{v(e['r180'])},r240:{v(e['r240'])}}},"
        )
    
    js_array = "const EV=[\n" + "\n".join(js_lines) + "\n];"
    
    last_update = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    
    html = template.replace("/*EVENTS_PLACEHOLDER*/", js_array)
    html = html.replace("LAST_UPDATE_PLACEHOLDER", last_update)
    
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"index.html generato — {len(event_data)} eventi — aggiornato: {last_update}")


def main():
    print("=" * 60)
    print(f"Bitcoin Astro Updater — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)
    
    cache = load_cache()
    print(f"Cache esistente: {len(cache.get('prices', {}))} prezzi")
    
    update_prices(cache, EVENTS)
    event_data = build_event_data(EVENTS, cache)
    generate_html(event_data)
    
    print("\nDone!")


if __name__ == "__main__":
    main()
