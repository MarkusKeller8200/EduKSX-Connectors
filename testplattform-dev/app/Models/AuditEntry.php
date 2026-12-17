<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Support\Carbon;

/**
 * Protokoll der Aufrufe und Umschaltungen (#210): nie Parameterwerte, Inhalte oder Zugangsdaten; der Endpunkt steht
 * als Pfad-Vorlage (z. B. /api/v1/students/{pid}).
 *
 * @property int $id
 * @property string|null $user_id
 * @property string $api
 * @property string $target
 * @property string $event
 * @property string|null $method
 * @property string|null $endpoint
 * @property int|null $status
 * @property bool $dry_run
 * @property bool $writes
 * @property int|null $duration_ms
 * @property string|null $note
 * @property Carbon $created_at
 */
class AuditEntry extends Model
{
    public const UPDATED_AT = null;

    /** @var list<string> */
    protected $fillable = ['user_id', 'api', 'target', 'event', 'method', 'endpoint', 'status', 'dry_run', 'writes', 'duration_ms', 'note'];

    /** @return array<string, string> */
    protected function casts(): array
    {
        return ['dry_run' => 'boolean', 'writes' => 'boolean', 'created_at' => 'datetime'];
    }

    /** @return BelongsTo<User, $this> */
    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
