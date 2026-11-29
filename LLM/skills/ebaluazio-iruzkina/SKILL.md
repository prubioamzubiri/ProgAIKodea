---
name: ebaluazio-iruzkina
description: Ikasle baten notetatik ebaluazio-iruzkina idazten du. / Escribe el comentario de evaluación de un alumno a partir de sus notas (media, nivel y recomendaciones). Úsala cuando el usuario dé las notas de un alumno y pida un comentario, informe o evaluación.
---

# Ebaluazio-iruzkina

## Urratsak (DERRIGORREZKOAK, ordena honetan)
1. Atera erabiltzailearen mezutik ikaslearen izena eta notak (0-10 arteko zenbakiak).
2. Deitu `ejecutar_script_skill` tresnari:
   - skill: `ebaluazio-iruzkina`
   - script: `estatistikak.py`
   - argumentos: notak, bakoitza elementu bat (adib. `["7", "8.5", "6"]`)
   Ez kalkulatu ezer zeure kabuz: erabili scriptak ematen dituen zenbakiak.
3. Irakurri errubrika: `leer_fichero_skill("ebaluazio-iruzkina", "references/errubrika.md")`
   eta begiratu zein mailatan dagoen batez bestekoa.
4. Irakurri txantiloia: `leer_fichero_skill("ebaluazio-iruzkina", "assets/txantiloia.txt")`
5. Bete txantiloia eta itzuli BAKARRIK betetako txantiloia.

## Arauak
- Ez asmatu notarik. Notarik ez badago, eskatu erabiltzaileari.
- Gomendioak errubrikako mailari dagozkionak izan behar dira.
- Erantzun erabiltzailearen hizkuntzan (euskara edo gaztelania).
