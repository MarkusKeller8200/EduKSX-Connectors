<?php

namespace Tests\Feature;

use App\Imports\ImportFile;
use Illuminate\Http\UploadedFile;
use OpenSpout\Common\Entity\Row;
use OpenSpout\Writer\XLSX\Writer;
use Tests\TestCase;

/** Excel-Datei lesen mit OpenSpout (#313): erstes Blatt, Umlaute, Zahlen, leere Zeilen und fehlende Zellen. */
class ImportFileTest extends TestCase
{
    public function test_xlsx_liefert_spalten_und_zeilen(): void
    {
        $pfad = (string) tempnam(sys_get_temp_dir(), 'import');
        try {
            $writer = new Writer;
            $writer->openToFile($pfad);
            $writer->addRow(Row::fromValues(['Nachname', 'Vorname', 'PLZ', 'Aktiv']));
            $writer->addRow(Row::fromValues(['Müster', ' Léa ', 8180, true]));
            $writer->addRow(Row::fromValues(['', '', '', '']));
            $writer->addRow(Row::fromValues(['Beispiel & Co', 'Noah', '0800']));
            $writer->addNewSheetAndMakeItCurrent();
            $writer->addRow(Row::fromValues(['Zweites Blatt']));
            $writer->close();

            $daten = ImportFile::read(new UploadedFile($pfad, 'klasse.xlsx', test: true));
        } finally {
            unlink($pfad);
        }

        $this->assertSame(['Nachname', 'Vorname', 'PLZ', 'Aktiv'], $daten['columns']);
        $this->assertSame([
            ['Müster', 'Léa', '8180', '1'],
            ['Beispiel & Co', 'Noah', '0800', ''],
        ], $daten['rows']);
    }
}
