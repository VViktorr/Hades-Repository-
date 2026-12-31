Hades Pad 2.3.6

Zainstaluj ZIP jako aktualizację service.hades.pad (bez usuwania 2.3.5).
Otwórz Hades Pad z dodatków programowych, wybierz „Hades Pad – funkcje filmu”.
Po wyborze sprawdź X i A w pełnoekranowym odtwarzaniu filmu.
W razie braku efektu uruchom ponownie Kodi.

Na czystej instalacji domyślny jest tryb Kodi natywny. Aktualizacja zachowuje
zapisany tryb OFF/natywny/Hades z 2.3.5. Nie otwiera automatycznie okna
konfiguracji fizycznych kontrolerów i nie zmienia sterownika xpad.
Hades jest jedynie nakładką akcji pełnoekranowego filmu: A (OSD albo pauza),
X (OSD), prawy analog (głośność), analogowe przewijanie. Blu-ray / DVD menu,
OSD, wyłączanie, ustawienia Kodi, przyciski i osie sprzętowe pozostają natywne.
Wyłączenie opcji analogowych przekazuje obsługę Kodi, nie blokuje osi.

Poprawiono przełączanie: zapis atomowy + kopia + Action(ReloadKeymaps).
Jeśli Kodi nie potwierdzi odczytu w logu, panel uczciwie o tym informuje.
Restart jest awaryjną metodą wczytania pliku. OFF oraz Kodi natywny nie mają
nakładki Hades; OFF nie wykonuje pracy przy starcie, jeśli nie ma starego
pliku nakładki. Stary injector pozostaje wyłączony, dopóki istnieje jego
flaga. Kodi peripheral.joystick pozostaje nienaruszone.

Wszystkie kasowania mapowań dostępne wyłącznie w „Kopie i reset” po
potwierdzeniu listy plików. Reset nie jest potrzebny, jeśli wszystko działa.
Przed resetem tworzona jest kopia. Nie usuwaj działających map 8BitDo.
W razie konieczności wyłączenia dodatku w Kodi wybierz najpierw OFF,
aby usunąć jego nakładkę. Użyj klawiatury, jeśli Kodi wymaga ponownego
mapowania kontrolera po resecie.

Testy lokalne modelują Kodi API i testują operacje na izolowanych plikach,
nie testują rzeczywistego Kodi/Hades.
