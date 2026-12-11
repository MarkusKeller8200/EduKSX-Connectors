<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * Testlauf einer API (#213): Ergebnis je Testfall (Status erwartet/erhalten, Dauer), ohne Antwortinhalte.
 *
 * @property string $id
 * @property string $api
 * @property string $target
 * @property int $passed
 * @property int $failed
 * @property int $duration_ms
 * @property list<array<string, mixed>> $results
 * @property string|null $started_by
 */
class TestRun extends Model
{
    use HasUuids;

    /** @var list<string> */
    protected $fillable = ['api', 'target', 'passed', 'failed', 'duration_ms', 'results', 'started_by'];

    /** @return array<string, string> */
    protected function casts(): array
    {
        return ['results' => 'array'];
    }

    /** @return BelongsTo<User, $this> */
    public function starter(): BelongsTo
    {
        return $this->belongsTo(User::class, 'started_by');
    }
}
