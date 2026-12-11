<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;

/**
 * Gespeicherter Aufruf mit erwartetem Status (#213). Werte nur erfundene Testdaten bzw. Testobjekte.
 *
 * @property string $id
 * @property string $name
 * @property string $api
 * @property string $method
 * @property string $path
 * @property array<string, string>|null $query
 * @property mixed $body
 * @property int $expect_status
 * @property string|null $created_by
 */
class TestScenario extends Model
{
    use HasUuids;

    /** @var list<string> */
    protected $fillable = ['name', 'api', 'method', 'path', 'query', 'body', 'expect_status', 'created_by'];

    /** @return array<string, string> */
    protected function casts(): array
    {
        return ['query' => 'array', 'body' => 'array', 'expect_status' => 'integer'];
    }
}
