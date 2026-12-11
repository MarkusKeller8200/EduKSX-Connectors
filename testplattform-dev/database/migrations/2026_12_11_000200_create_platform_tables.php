<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/*
| Testplattform DEV (#211–#215): Verbindung je API, Protokoll der Aufrufe (ohne Inhalte), Testfälle, Testläufe und
| Importe. Importzeilen enthalten Personendaten: verschlüsselt gespeichert und nach Abschluss gelöscht.
*/
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('api_connections', function (Blueprint $table): void {
            $table->string('api', 40)->primary();
            $table->string('mode', 20)->default('simulation'); // simulation | live_read | live_write
            $table->timestamp('write_until')->nullable();
            $table->string('write_reason', 200)->nullable();
            $table->string('write_scope', 20)->nullable();       // test_objects | import
            $table->foreignUuid('import_run_id')->nullable();
            $table->foreignUuid('changed_by')->nullable();
            $table->timestamps();
        });

        Schema::create('audit_entries', function (Blueprint $table): void {
            $table->id();
            $table->foreignUuid('user_id')->nullable();
            $table->string('api', 40);
            $table->string('target', 20);                         // simulation | live
            $table->string('event', 40)->default('call');         // call | blocked | connection | import
            $table->string('method', 10)->nullable();
            $table->string('endpoint', 200)->nullable();          // Pfad-Vorlage, nie konkrete Werte
            $table->unsignedSmallInteger('status')->nullable();
            $table->boolean('dry_run')->default(false);
            $table->boolean('writes')->default(false);
            $table->unsignedInteger('duration_ms')->nullable();
            $table->string('note', 300)->nullable();
            $table->timestamp('created_at')->useCurrent();
            $table->index(['api', 'created_at']);
        });

        Schema::create('test_scenarios', function (Blueprint $table): void {
            $table->uuid('id')->primary();
            $table->string('name', 160);
            $table->string('api', 40);
            $table->string('method', 10);
            $table->string('path', 300);
            $table->json('query')->nullable();
            $table->json('body')->nullable();
            $table->unsignedSmallInteger('expect_status')->default(200);
            $table->foreignUuid('created_by')->nullable();
            $table->timestamps();
            $table->index('api');
        });

        Schema::create('test_runs', function (Blueprint $table): void {
            $table->uuid('id')->primary();
            $table->string('api', 40);
            $table->string('target', 20);
            $table->unsignedInteger('passed')->default(0);
            $table->unsignedInteger('failed')->default(0);
            $table->unsignedInteger('duration_ms')->default(0);
            $table->json('results');
            $table->foreignUuid('started_by')->nullable();
            $table->timestamps();
        });

        Schema::create('import_runs', function (Blueprint $table): void {
            $table->uuid('id')->primary();
            $table->string('api', 40);                            // escola | cmi
            $table->string('title', 160);
            $table->string('target_ref', 80)->nullable();         // Escola: Klassen-ID, CMI: –
            $table->string('file_name', 200)->nullable();
            $table->unsignedTinyInteger('step')->default(1);      // 1 Datei … 5 Ausführen & Kontrolle
            $table->string('status', 30)->default('entwurf');     // entwurf | geprueft | freigabe_angefragt | freigegeben | ausgefuehrt | abgeschlossen
            $table->longText('columns')->nullable();               // verschlüsselt
            $table->longText('rows')->nullable();                  // verschlüsselt
            $table->json('mapping')->nullable();
            $table->longText('check_result')->nullable();          // verschlüsselt
            $table->longText('report')->nullable();                // verschlüsselt
            $table->foreignUuid('created_by')->nullable();
            $table->foreignUuid('approval_requested_by')->nullable();
            $table->foreignUuid('approved_by')->nullable();
            $table->timestamp('approved_at')->nullable();
            $table->timestamp('executed_at')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('import_runs');
        Schema::dropIfExists('test_runs');
        Schema::dropIfExists('test_scenarios');
        Schema::dropIfExists('audit_entries');
        Schema::dropIfExists('api_connections');
    }
};
