<?php

namespace App\Imports;

use DateTimeInterface;
use Illuminate\Http\UploadedFile;
use Illuminate\Validation\ValidationException;
use OpenSpout\Reader\XLSX\Reader;
use Throwable;

/**
 * Importdatei lesen (#214, #215): CSV (Trennzeichen ; , oder Tab, UTF-8 oder Windows-1252) bzw. XLSX (erstes Blatt).
 * Erste Zeile = Spaltennamen. Leere Zeilen entfallen. Höchstens 2000 Zeilen.
 */
final class ImportFile
{
    public const MAX_ROWS = 2000;

    /** @return array{columns: list<string>, rows: list<list<string>>} */
    public static function read(UploadedFile $file): array
    {
        $ext = strtolower($file->getClientOriginalExtension());
        try {
            $zeilen = $ext === 'xlsx' ? self::xlsx((string) $file->getRealPath()) : self::csv((string) file_get_contents((string) $file->getRealPath()));
        } catch (Throwable) {
            throw ValidationException::withMessages(['datei' => 'Die Datei lässt sich nicht lesen (CSV oder XLSX).']);
        }
        $zeilen = array_values(array_filter($zeilen, fn (array $z) => implode('', $z) !== ''));
        if (count($zeilen) < 2) {
            throw ValidationException::withMessages(['datei' => 'Die Datei braucht eine Kopfzeile und mindestens eine Datenzeile.']);
        }
        if (count($zeilen) - 1 > self::MAX_ROWS) {
            throw ValidationException::withMessages(['datei' => 'Höchstens '.self::MAX_ROWS.' Zeilen pro Datei (eine Klasse pro Datei).']);
        }
        $kopf = array_map(fn ($s) => trim($s) !== '' ? trim($s) : '(leer)', array_shift($zeilen));
        $breite = count($kopf);
        $rows = array_map(fn (array $z) => array_slice(array_pad($z, $breite, ''), 0, $breite), $zeilen);

        return ['columns' => $kopf, 'rows' => $rows];
    }

    /** @return list<list<string>> */
    public static function csv(string $inhalt): array
    {
        if (str_starts_with($inhalt, "\xEF\xBB\xBF")) {
            $inhalt = substr($inhalt, 3);
        } elseif (! mb_check_encoding($inhalt, 'UTF-8')) {
            $inhalt = (string) mb_convert_encoding($inhalt, 'UTF-8', 'Windows-1252');
        }
        $erste = strtok($inhalt, "\n") ?: '';
        $trenner = ';';
        $max = -1;
        foreach ([';', ',', "\t"] as $t) {
            if (substr_count($erste, $t) > $max) {
                $max = substr_count($erste, $t);
                $trenner = $t;
            }
        }
        $aus = [];
        $h = fopen('php://memory', 'r+');
        fwrite($h, $inhalt);
        rewind($h);
        while (($z = fgetcsv($h, null, $trenner, '"', '')) !== false) {
            $aus[] = array_map(fn ($v) => trim((string) $v), $z);
        }
        fclose($h);

        return $aus;
    }

    /** @return list<list<string>> */
    private static function xlsx(string $pfad): array
    {
        $reader = new Reader;
        $reader->open($pfad);
        $aus = [];
        foreach ($reader->getSheetIterator() as $sheet) {
            foreach ($sheet->getRowIterator() as $row) {
                $aus[] = array_map(fn ($v) => match (true) {
                    $v instanceof DateTimeInterface => $v->format('d.m.Y'),
                    is_bool($v) => $v ? '1' : '0',
                    default => trim((string) $v),
                }, $row->toArray());
                if (count($aus) > self::MAX_ROWS + 1) {
                    break;
                }
            }
            break;
        }
        $reader->close();

        return $aus;
    }

    /**
     * Text zum Einfügen in den Escola-Import (WF-11): Kopfzeile und Zeilen, durch Tabulator getrennt – so wie beim
     * Kopieren aus Excel.
     *
     * @param  list<string>  $columns
     * @param  list<list<string>>  $rows
     */
    public static function pasteText(array $columns, array $rows): string
    {
        $zeile = fn (array $z) => implode("\t", array_map(fn ($v) => str_replace(["\t", "\r", "\n"], ' ', (string) $v), $z));

        return implode("\n", array_merge([$zeile($columns)], array_map($zeile, $rows)));
    }
}
