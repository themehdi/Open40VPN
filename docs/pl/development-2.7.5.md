# Funkcje rozwojowe Open40VPN v2.7.5

Opis dotyczy gałęzi rozwojowej, a nie opublikowanego pakietu. Stabilnym
wydaniem pozostaje v2.7.4 do zakończenia procesu wydania v2.7.5.

- **Diagnostics:** wybierz aktywny profil i uruchom diagnostykę. Inspektor
  tras pokazuje IPv4/IPv6 dla potencjalnego interfejsu SSL VPN lub tablicy
  IPsec 220. Inspektor Split DNS pokazuje serwery DNS, domeny routingu
  i flagi domyślnej trasy DNS z systemd-resolved. Dane nie potwierdzają
  własności tras ani dostarczenia pakietów. Diagnostyka nie zmienia ustawień.
- **Test MTU:** opcjonalnie podaj adres IPv4/IPv6 i rozmiar całego pakietu IP.
  Wysyłane jest jedno żądanie ICMP bez fragmentacji, zgodnie z trasą systemu.
  Brak odpowiedzi nie dowodzi problemu MTU. Odpowiedź nie potwierdza
  maksymalnego MTU ścieżki ani szyfrowania VPN.
- **Import XML:** można jawnie zaktualizować zgodne profile lub utworzyć
  osobne kopie. Podgląd pokazuje zmieniane ustawienia. Aktualizacje zachowują
  identyfikator, profil domyślny, lokalne metadane, pin certyfikatu,
  rozmiar fragmentu IKE oraz zapisane dane uwierzytelniające. PSK z XML
  jest zapisywany tylko dla nowych profili. Inna brama lub metoda
  uwierzytelniania oznacza nowy profil. Anulowanie nie wprowadza zmian.
- **Połączenie:** wyświetlane są zaobserwowane etapy i wskazówki dotyczące
  błędów. Negocjowane algorytmy IKE/ESP pochodzą z prywatnego demona
  strongSwan, jeśli dane są dostępne. Klucze, tożsamości i surowe dane SA
  nie są przesyłane. Wykres RX/TX obejmuje ostatnie 60 sekund; brak próbki
  nie oznacza zerowego ruchu. Liczniki mogą resetować się przy wymianie SA.
- **Odzyskiwanie połączenia:** opcja wznowienia po uśpieniu lub zmianie
  domyślnej trasy sieciowej jest domyślnie wyłączona. Wymaga automatycznego
  ponawiania dla aktywnego profilu, może przerwać działający tunel i nie
  omija SAML ani zatwierdzania certyfikatu. Nie wszystkie zmiany sieci
  zostaną wykryte.
- **Historia:** do 100 zakończonych prób, nazwa profilu, czas rozpoczęcia,
  czas trwania, wynik i kod błędu. Zapis między sesjami jest opcjonalny.
  Historię można wyczyścić. Nie obejmuje logów ani danych
  uwierzytelniających.
- **Organizacja profili:** wyszukiwarka, grupy i ulubione. Są to lokalne
  preferencje pulpitu, niezależne od schematu profilu i eksportu/kopii
  zapasowej.

- **Ponowne uruchomienie:** jedna instancja GUI na użytkownika Linuksa.
  Ponowne otwarcie przywraca okno z zasobnika bez tworzenia drugiej ikony
  ani ponownego zestawiania VPN. Autostart nie przywraca istniejącego okna.
  Aktywacja okna zależy od reguł kompozytora pulpitu.

- **Kanały aktualizacji:** Development odczytuje gałąź `development` i
  buduje dokładnie wskazany commit. Stable releases nadal odczytuje stabilne
  wydania GitHub. W oryginalnych pakietach DEB/RPM v2.7.4 wymagane jest
  jednorazowe dostosowanie lokalnego mechanizmu aktualizacji; instrukcja
  znajduje się w wersji angielskiej. Gentoo wymaga ręcznej aktualizacji.

- **Instalacja:** kompilacja używa katalogu pamięci podręcznej użytkownika,
  a nie `/tmp`. Zmienna `OPEN40VPN_BUILD_DIR` pozwala wybrać inny dostępny
  system plików. Aktualizator wskazuje konkretną ścieżkę stanu VPN, która
  blokuje aktualizację, i nie usuwa tego stanu.

Przed udostępnieniem diagnostyki sprawdź adresy sieciowe, domeny DNS i nazwy
profili. Przed stabilnym wydaniem wymagane są testy połączeń z rzeczywistą
bramą FortiGate, testy wznowienia i zmiany sieci oraz pełna macierz budowy,
instalacji i aktualizacji pakietów. Szczegóły:
[wersja angielska](../en/development-2.7.5.md).
