// Hier kannst du Texte anpassen, ohne den restlichen Code anzufassen.
window.APP_CONFIG = {
  title: "Unsere Unternehmungen",
  // Wird einmalig beim ersten Öffnen angezeigt. Leer lassen ("") = kein Gruß.
  greeting: {
    heading: "Alles Liebe zum Geburtstag, Elli!",
    text: "Schön, dass du auch das letzte Rätsel gelöst und hierher gefunden hast. Mithilfe dieser App haben wir alle Veranstaltungen, Flohmärkte und Feste an einem Ort und können uns diese auch direkt abspeichern. Alles immer automatisch aktualisiert.\nIch freue mich auf die nächsten Veranstaltungen und Flohmärkte mit dir. <3",
    from: "Max"
  }
};
// Zeilenumbrüche im Gruß anzeigen
document.head.insertAdjacentHTML("beforeend", "<style>#g-t{white-space:pre-line}</style>");
