<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\Carbon;

/**
 * Import nach Escola oder CMI (#214, #215). Spalten, Zeilen, Prüfergebnis und Bericht enthalten Personendaten und sind
 * verschlüsselt; nach «abgeschlossen» bleiben nur Zähler im Bericht (rows und columns werden geleert).
 *
 * @property string $id
 * @property string $api
 * @property string $title
 * @property string|null $target_ref
 * @property string $method
 * @property string|null $file_name
 * @property int $step
 * @property string $status
 * @property list<string>|null $columns
 * @property list<list<string>>|null $rows
 * @property array<string, string>|null $mapping
 * @property array<string, mixed>|null $check_result
 * @property array<string, mixed>|null $report
 * @property string|null $created_by
 * @property string|null $approval_requested_by
 * @property string|null $approved_by
 * @property Carbon|null $approved_at
 * @property Carbon|null $executed_at
 */
class ImportRun extends Model
{
    use HasUuids;

    /** Wege für Escola (E4): Text fürs Importfeld oder einzeln per API */
    public const METHODS = ['text' => 'Text für das Escola-Importfeld', 'api' => 'Einzeln per Escola-API'];

    public const STEPS = [1 => 'Datei', 2 => 'Zuordnung', 3 => 'Prüfen', 4 => 'Probelauf', 5 => 'Ausführen & Kontrolle'];

    /** @var list<string> */
    protected $fillable = ['api', 'title', 'target_ref', 'method', 'file_name', 'step', 'status', 'columns', 'rows', 'mapping', 'check_result', 'report', 'created_by'];

    /** @return array<string, string> */
    protected function casts(): array
    {
        return [
            'step' => 'integer',
            'columns' => 'encrypted:array',
            'rows' => 'encrypted:array',
            'mapping' => 'array',
            'check_result' => 'encrypted:array',
            'report' => 'encrypted:array',
            'approved_at' => 'datetime',
            'executed_at' => 'datetime',
        ];
    }

    public function isApproved(): bool
    {
        return $this->approved_at !== null && $this->approved_by !== null;
    }
}
