# Handoff Kit 0.1.0 - Limits / Limiti

## English

- **Observed is about files, not truth.** The tool confirms that a file exists, matches a SHA-256 or contains an expected text. A captured output can be edited by hand; a test log can come from another commit. The card does not prove that the claim behind the file is true.
- **No commands are run.** The tool never runs tests or builds: an "output" is a file someone captured. Re-running is the reader's job.
- **Workspace only.** Paths outside the workspace (absolute, `..`, symbolic links leading out) are not read and stay referenced, even if the file exists.
- **Expected text is a plain substring.** No regular expressions, no line anchoring: `0 failed` is also found inside `10 failed`. Write expected texts that are unambiguous.
- **A file with no hash** is observed as present only; any content would pass. Give `sha256` when the content matters.
- **No clock.** `date` is shown exactly as written; the tool does not check it.
- **Captured outputs over 20 MB** are not searched (stay referenced).
- **Files are opened component by component without following links** (after resolving links that stay inside the workspace), so a folder swapped for a link during the run cannot lead outside; FIFOs and other non-regular files are reported as "not a file" without blocking. Where the platform lacks `dir_fd` support (Windows) the resolved path is opened directly; Windows was not tested.
- The card is Markdown; text is escaped to stay on one line and not to break the layout, but it is not a security boundary for systems that render Markdown as HTML without sanitising it.
- Tested on Linux with Python 3.11 and 3.13. Windows paths are rejected as outside the workspace only when absolute (`C:\`); other Windows behaviour is not tested.

## Italiano

- **"Osservata" riguarda i file, non la verità.** Lo strumento conferma che un file esiste, ha una certa impronta SHA-256 o contiene un testo atteso. Un output catturato può essere modificato a mano; un registro di test può venire da un'altra versione. La scheda non dimostra che l'affermazione sia vera.
- **Nessun comando eseguito.** Lo strumento non lancia test né build: un "output" è un file catturato da qualcuno.
- **Solo la cartella di lavoro.** I percorsi esterni (assoluti, `..`, collegamenti simbolici verso l'esterno) non vengono letti e la prova resta riferita.
- **Il testo atteso è una semplice sottostringa:** `0 falliti` si trova anche in `10 falliti`. Scegliere testi attesi univoci.
- **Un file senza impronta** è confermato solo come presente; dare `sha256` quando conta il contenuto.
- **Nessun orologio:** `date` è riportata come scritta, senza controlli.
- **Output oltre 20 MB** non vengono analizzati (restano riferiti).
- **I file sono aperti un componente alla volta senza seguire collegamenti**: una cartella sostituita da un collegamento durante l'esecuzione non porta fuori dalla cartella di lavoro; FIFO e altri file non regolari risultano "non è un file" senza bloccare. Windows non è stato provato.
- Provato su Linux con Python 3.11 e 3.13; il comportamento su Windows non è verificato.
