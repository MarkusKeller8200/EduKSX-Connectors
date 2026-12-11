<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Escola-Import auf zwei Wegen (E4, Entscheid 11.12.2026): «text» = Text für das Escola-Importfeld,
 * «api» = Personen einzeln über die Escola-API anlegen.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::table('import_runs', function (Blueprint $table): void {
            $table->string('method', 10)->default('text')->after('target_ref');
        });
    }

    public function down(): void
    {
        Schema::table('import_runs', function (Blueprint $table): void {
            $table->dropColumn('method');
        });
    }
};
