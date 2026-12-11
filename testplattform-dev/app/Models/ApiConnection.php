<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\Carbon;

/**
 * Verbindung einer API (#211): Simulation, Live lesen oder befristet Live schreiben.
 *
 * @property string $api
 * @property string $mode
 * @property Carbon|null $write_until
 * @property string|null $write_reason
 * @property string|null $write_scope
 * @property string|null $import_run_id
 * @property string|null $changed_by
 */
class ApiConnection extends Model
{
    public const SIMULATION = 'simulation';

    public const LIVE_READ = 'live_read';

    public const LIVE_WRITE = 'live_write';

    public const MODES = [self::SIMULATION, self::LIVE_READ, self::LIVE_WRITE];

    protected $primaryKey = 'api';

    protected $keyType = 'string';

    public $incrementing = false;

    /** @var list<string> */
    protected $fillable = ['api', 'mode', 'write_until', 'write_reason', 'write_scope', 'import_run_id', 'changed_by'];

    /** @return array<string, string> */
    protected function casts(): array
    {
        return ['write_until' => 'datetime'];
    }

    /** Wirksamer Zustand: abgelaufenes «Live schreiben» gilt als «Live lesen». */
    public function effectiveMode(): string
    {
        if ($this->mode === self::LIVE_WRITE && ($this->write_until === null || $this->write_until->isPast())) {
            return self::LIVE_READ;
        }

        return in_array($this->mode, self::MODES, true) ? $this->mode : self::SIMULATION;
    }

    public function isLive(): bool
    {
        return $this->effectiveMode() !== self::SIMULATION;
    }
}
