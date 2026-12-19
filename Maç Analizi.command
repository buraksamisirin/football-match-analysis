#!/bin/bash
# Çift tıklayınca maç sitesini başlatır ve tarayıcıda açar. Bu pencere kapanınca site de kapanır.
cd "$(dirname "$0")" || exit 1
ADRES=http://localhost:8770
if curl -s -o /dev/null "$ADRES"; then echo "Site zaten açık, tarayıcıda açılıyor."; open "$ADRES"; exit; fi
PY=/opt/homebrew/bin/python3.12; [ -x "$PY" ] || PY=python3
(for i in $(seq 40); do curl -s -o /dev/null "$ADRES" && { open "$ADRES"; break; }; sleep .25; done) &
echo "Maç sitesi açılıyor. İşin bitene kadar bu pencereyi açık bırak, kapatınca site de kapanır."
exec "$PY" arayuz/sunucu.py 8770 --ev
