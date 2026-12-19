# Passaggio di consegne TEST_FITTIZIO-HO-001 · revisione 2

**TEST_FITTIZIO_titolo_passaggio_001**

Data: 2026-01-15 · Autore: TEST_FITTIZIO_autore_A · Cartella di lavoro: `TEST_FITTIZIO_lavoro`

> Le prove sono classificate dallo strumento, non dall'autore. **Osservata**: verificata ora nella cartella di lavoro (file presente, impronta o testo atteso confermati). **Riferita**: dichiarata ma non verificabile qui. **Mancante**: la verifica era possibile ed è fallita. "Osservata" conferma il file, non la verità di ciò che il file afferma.

## Sintesi

TEST_FITTIZIO_sintesi_001

## Stato delle prove

| Osservate | Riferite | Mancanti |
|---:|---:|---:|
| 2 | 3 | 3 |

## File

| File | Stato | Byte | SHA-256 | Nota |
|---|---|---:|---|---|
| `TEST_FITTIZIO_documento_01.txt` | presente | 69 | `5c0cc3be80e16b76` | TEST_FITTIZIO_nota_file_01 |
| `TEST_FITTIZIO_documento_02.txt` | presente | 46 | `fa74b94a737f34f1` | TEST_FITTIZIO_nota_file_02 |
| `TEST_FITTIZIO_documento_03.txt` | non trovato |  |  | TEST_FITTIZIO_nota_file_03 |

## Decisioni

- **[decisa]** TEST_FITTIZIO_decisione_001 (motivo: TEST_FITTIZIO_motivo_001)
- **[aperta]** TEST_FITTIZIO_decisione_002

## Prove

### Osservate (2)

- **E1** TEST_FITTIZIO_affermazione_001 (file con impronta) — file presente, impronta SHA-256 confermata; percorso `TEST_FITTIZIO_documento_01.txt`
- **E2** TEST_FITTIZIO_affermazione_002 (output con testo atteso) — testo atteso trovato nell'output; percorso `TEST_FITTIZIO_output_test.txt`

### Riferite (3)

- **E3** TEST_FITTIZIO_affermazione_003 (riferimento esterno dichiarato osservato) — riferimento esterno, non verificabile qui; fonte: TEST_FITTIZIO_fonte_esterna_001; l'autore la indicava come "observed": non promossa
- **E4** TEST_FITTIZIO_affermazione_004 (output senza testo atteso) — output presente ma nessun testo atteso indicato: l'affermazione non è verificata; percorso `TEST_FITTIZIO_log.txt`; l'autore la indicava come "observed": non promossa
- **E5** TEST_FITTIZIO_affermazione_005 (percorso fuori dalla cartella) — percorso fuori dalla cartella di lavoro: non controllato; percorso `../TEST_FITTIZIO_fuori_cartella.txt`

### Mancanti (3)

- **E6** TEST_FITTIZIO_affermazione_006 (file assente) — file non trovato; percorso `TEST_FITTIZIO_documento_03.txt`
- **E7** TEST_FITTIZIO_affermazione_007 (impronta diversa) — il file esiste ma l'impronta SHA-256 è diversa da quella indicata; percorso `TEST_FITTIZIO_documento_02.txt`; impronta attuale `fa74b94a737f34f1`
- **E8** TEST_FITTIZIO_affermazione_008 (testo atteso assente) — testo atteso non trovato; percorso `TEST_FITTIZIO_output_test.txt`: `TEST_FITTIZIO_ESITO: 13 passati`

## Prossimo passo

1. Recuperare o rifare le prove mancanti prima di proseguire: E6, E7, E8.
2. TEST_FITTIZIO_passo_001 (chi: TEST_FITTIZIO_autore_B)
3. Prima di basarsi sulle prove riferite, verificarle alla fonte: E3, E4, E5.

## Integrità

- File di input: `handoff.toml`, SHA-256 `4eaa5c9de9f1621872cfa55f75a05918f15b4f6a9b9f91b477339d8f7e6fc7cf`
- Scheda generata da handoff-kit 0.1.0. Nessuna data di generazione: la scheda dipende solo dall'input e dai file.
