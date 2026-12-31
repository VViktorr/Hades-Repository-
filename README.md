# Hades Repository – dodatki i skóry Kodi

Wspólne repozytorium prywatnych integracji dla LibreELEC Hades 3.0.1 / Kodi 22.

| Skóra | Wersja bazowa | Poprawka |
| --- | --- | --- |
| Arctic: Zephyr ICU | 1.0.80+final | patches/arctic-icu.patch |
| Arctic: Zephyr Martian | 4.1.13 | patches/arctic-martian.patch |
| Aeon MQ9 Piers Mod | 1.4.5 | patches/aeon-mq9.patch |

Wszystkie trzy poprawki dodają natywny pasek Hades w OSD: Dolby Vision, skalowanie, informacje, analizator, mini-info, opcjonalne PPI, przywracanie obrazu, przełączanie ekranu i ponawianie sygnału. Nie zmieniają mapowania pada i zachowują identyfikatory oraz zależności oryginalnych skór.

Repo przechowuje poprawki źródłowe skór, nie kompletne archiwa skór ani ich grafiki i muzykę. Dodatki Hades i mały instalator repozytorium są dostępne jako ZIP. Pełne paczki zostały przygotowane oddzielnie. Aby skonfigurować instalację z Internetu w Kodi, trzeba opublikować gotowe ZIP-y na dostępnym serwerze oraz wygenerować indeks. GitHub pozostaje prywatny. Dostępny jest osobny instalator offline.

## Licencje i pochodzenie

- ICU: https://git.glaser.icu/ICU83/skin.arctic.zephyr.icu — CC BY-NC-SA 3.0, bazowy commit edff7185b46c21748bc414ee335b5d5dcb246e08.
- Martian: https://github.com/martian89/skin.arctic.zephyr.martian/tree/v4.1.13 — CC BY-NC-SA 3.0, kolory Arctic Fuse 2 CC BY-NC-SA 4.0, bazowy commit c7cf0cb7a0b5b58d6be790fc452f03609205014c.
- Aeon MQ9: dostarczone archiwum 1.4.5, MarcosQui; oryginalne licencje zachowane przy budowie ze źródła. Nie publikujemy dostarczonych plików muzycznych.
- Natywne API: https://github.com/hadesdevls/LibreELEC-Hades/blob/main/docs/skins.md

Wersje nieoficjalne. Testy statyczne ukończone; testy na działającym Hadesie nadal wymagane.

## Budowanie

Wymaga Python 3 i Git. Pobierz oryginalne wersje skór (Aeon z dostarczonego archiwum), a następnie uruchom:

```bash
python build.py build icu /path/to/icu-source.zip
python build.py build martian /path/to/martian-source.zip
python build.py build aeon /path/to/skin.aeonmq9.piers.mod-1.4.5.zip
```

Skrypt sprawdza identyfikator i wersję bazową oraz poprawność zastosowania patcha. Oryginalne zasoby i licencje zachowuje w paczce lokalnej. Nie pobiera ani nie uruchamia skryptów źródłowych.

## Repozytorium dodatków Kodi

Po zbudowaniu ZIP-ów przygotuj pusty katalog do publikacji. Podaj rzeczywisty adres HTTP(S) serwera, z którego Kodi będzie pobierał dodatki:

```bash
python build.py repository dist/*.zip --out webrepo --base-url https://YOUR-HOST/path/
```

Generator tworzy addons.xml, addons.xml.md5, katalogi z paczkami o nazwach zgodnych z addon.xml oraz repository.hades/repository.hades-1.0.0.zip. Opublikuj zawartość webrepo na swoim serwerze i zainstaluj ZIP repository.hades w Kodi. Sama instalacja tego ZIP bez dostępnego serwera nie wystarczy. Repo nie zmienia widoczności GitHub ani nie uruchamia automatyzacji z prawem zapisu.

Na Hadesie nadal trzeba potwierdzić działanie OSD, nawigację oraz funkcje grafiki. Instalatory utrzymują oryginalne ID, więc nie instaluj ich równocześnie z pierwotną wersją tej samej skóry; wyłącz automatyczną aktualizację z oryginalnego repozytorium.

## Hades Repository 1.1.0 – instalacja offline

Zainstaluj `repository/repository.hades-1.1.0.zip` przez Kodi → Dodatki → Zainstaluj z pliku ZIP, następnie z repozytorium Hades Repository (offline). Zawiera Hades Universal OSD 1.0.0, Hades Pad 2.3.6 oraz Hades Pad Trace 1.0.2. Pełny wariant zawiera także trzy zmodyfikowane skóry, zbudowane lokalnie z oryginalnych plików. Wybierz tylko jeden wariant.

```bash
python build_local_repository.py repository.hades-1.1.0-full.zip packages/*.zip /path/to/icu-hades.zip /path/to/martian-hades.zip /path/to/aeon-hades.zip
```

Universal OSD domyślnie pokazuje powiadomienie przy otwarciu standardowego VideoOSD bez zabierania fokusu. W ustawieniach dodatku można włączyć automatyczny pełny panel (modalny, przejmuje fokus do zamknięcia) albo otwierać go ręcznie. Opcjonalny skrót Y/F9 w VideoOSD wymaga zgody, może zastąpić istniejące domyślne mapowanie i można go usunąć. Nie ma automatycznych zmian mapowań. Ze skórami z własnymi przełącznikami Hades zalecane jest wyłączenie automatycznego panelu, by uniknąć dublowania. PPI jest opcjonalną integracją z osobno zainstalowanym dodatkiem. Brak automatycznej aktualizacji online. Wymagane testy na urządzeniu Hades.
