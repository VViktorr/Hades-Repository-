# Hades Repository – Kodi skins

Wspólne repozytorium prywatnych integracji dla LibreELEC Hades 3.0.1 / Kodi 22.

| Skóra | Wersja bazowa | Poprawka |
| --- | --- | --- |
| Arctic: Zephyr ICU | 1.0.80+final | patches/arctic-icu.patch |
| Arctic: Zephyr Martian | 4.1.13 | patches/arctic-martian.patch |
| Aeon MQ9 Piers Mod | 1.4.5 | patches/aeon-mq9.patch |

Wszystkie trzy poprawki dodają natywny pasek Hades w OSD: Dolby Vision, skalowanie, informacje, analizator, mini-info, opcjonalne PPI, przywracanie obrazu, przełączanie ekranu i ponawianie sygnału. Nie zmieniają mapowania pada i zachowują identyfikatory oraz zależności oryginalnych skór.

Repo przechowuje poprawki źródłowe, nie kompletne archiwa instalacyjne ani grafiki i muzykę. Pełne paczki zostały przygotowane oddzielnie. Aby skonfigurować instalację z Internetu w Kodi, trzeba opublikować gotowe ZIP-y na dostępnym serwerze oraz wygenerować indeks. To prywatne repo GitHub nie jest jeszcze aktywnym repozytorium dodatków Kodi.

## Licencje i pochodzenie

- ICU: https://git.glaser.icu/ICU83/skin.arctic.zephyr.icu — CC BY-NC-SA 3.0, bazowy commit edff7185b46c21748bc414ee335b5d5dcb246e08.
- Martian: https://github.com/martian89/skin.arctic.zephyr.martian/tree/v4.1.13 — CC BY-NC-SA 3.0, kolory Arctic Fuse 2 CC BY-NC-SA 4.0, bazowy commit c7cf0cb7a0b5b58d6be790fc452f03609205014c.
- Aeon MQ9: dostarczone archiwum 1.4.5, MarcosQui; oryginalne licencje zachowane przy budowie ze źródła. Nie publikujemy dostarczonych plików muzycznych.
- Natywne API: https://github.com/hadesdevls/LibreELEC-Hades/blob/main/docs/skins.md

Wersje nieoficjalne. Testy statyczne ukończone; testy na działającym Hadesie nadal wymagane.
