<?php

namespace Tests\Feature;

use App\Auth\TwoFactor;
use App\Models\ImportRun;
use App\Models\User;
use EduKSX\Core\Auth\Totp;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use Tests\TestCase;

/** Import-Assistent Escola und CMI in der Simulation (#214, #215), Freigabe ohne bzw. mit Vier-Augen (E3), Escola-Weg «per API» (E4). */
class ImportTest extends TestCase
{
    use RefreshDatabase;

    private function csv(string $inhalt): UploadedFile
    {
        return UploadedFile::fake()->createWithContent('klasse.csv', $inhalt);
    }

    public function test_escola_import_von_datei_bis_kontrolle(): void
    {
        $editor = $this->signIn('editor');
        $this->post('/importe', [
            'api' => 'escola',
            'title' => 'Klasse Test',
            'target_ref' => '120',
            'datei' => $this->csv("Nachname;Vorname;Geschlecht\nMuster;Lea;w\nBeispiel;Noah;m\nOhne;;w\n"),
        ])->assertRedirect();
        $run = ImportRun::query()->firstOrFail();
        $this->assertSame(['nachname' => 'Nachname', 'vorname' => 'Vorname', 'geschlecht' => 'Geschlecht'], $run->mapping);
        $this->assertSame(3, count($run->rows));

        $this->post("/importe/{$run->id}/zuordnung", ['mapping' => $run->mapping])->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/pruefen")->assertSessionHasNoErrors();
        $run->refresh();
        $this->assertSame(2, $run->check_result['counts']['neu']);
        $this->assertSame(1, $run->check_result['counts']['fehler']);

        $this->post("/importe/{$run->id}/probelauf")->assertSessionHasNoErrors();
        $run->refresh();
        $this->assertSame(2, $run->report['einfuegen_zeilen']);
        $this->assertStringContainsString("Muster\tLea\tw", $run->report['einfuegen']);
        $this->assertStringNotContainsString('Ohne', $run->report['einfuegen']);

        $this->post("/importe/{$run->id}/freigabe-anfragen")->assertSessionHasNoErrors();
        // Personendaten verschlüsselt in der Datenbank
        $roh = (string) \DB::table('import_runs')->value('rows');
        $this->assertStringNotContainsString('Muster', $roh);

        // Vier-Augen: eine andere Person der Projektleitung gibt frei
        $secret = Totp::secret();
        $admin = User::factory()->role('admin')->withTwoFactor($secret)->create();
        $this->actingAs($admin)->withSession([TwoFactor::SESSION_CONFIRMED => now()->getTimestamp()]);
        $this->post("/importe/{$run->id}/freigeben", ['code' => Totp::code($secret)])->assertSessionHasNoErrors();
        $this->assertTrue($run->refresh()->isApproved());

        $this->actingAs($editor);
        $this->post("/importe/{$run->id}/ausfuehren")->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/kontrolle")->assertSessionHasNoErrors();
        $run->refresh();
        $this->assertSame('abgeschlossen', $run->status);
        $this->assertNull($run->rows);
        $this->assertArrayHasKey('kontrolle', $run->report);
        $this->assertArrayNotHasKey('einfuegen', $run->report);
    }

    public function test_vier_augen_verhindert_selbstfreigabe_wenn_eingeschaltet(): void
    {
        config(['testplattform.import_four_eyes' => true]);
        $secret = Totp::secret();
        $admin = User::factory()->role('admin')->withTwoFactor($secret)->create();
        $this->actingAs($admin)->withSession([TwoFactor::SESSION_CONFIRMED => now()->getTimestamp()]);
        $run = ImportRun::query()->create(['api' => 'cmi', 'title' => 'Kontakte', 'columns' => ['Fremdkey', 'Name'], 'rows' => [['escola-650', 'SuS']], 'mapping' => ['fremdkey' => 'Fremdkey', 'name' => 'Name'], 'step' => 4, 'status' => 'freigabe_angefragt', 'created_by' => $admin->id]);
        $run->forceFill(['approval_requested_by' => $admin->id])->save();
        $this->post("/importe/{$run->id}/freigeben", ['code' => Totp::code($secret)])->assertSessionHasErrors('import');
        $this->assertFalse($run->refresh()->isApproved());
    }

    public function test_ohne_vier_augen_gibt_projektleitung_selbst_frei(): void
    {
        $this->assertFalse((bool) config('testplattform.import_four_eyes'));
        $secret = Totp::secret();
        $admin = User::factory()->role('admin')->withTwoFactor($secret)->create();
        $this->actingAs($admin)->withSession([TwoFactor::SESSION_CONFIRMED => now()->getTimestamp()]);
        $run = ImportRun::query()->create(['api' => 'cmi', 'title' => 'Kontakte', 'columns' => ['Fremdkey', 'Name'], 'rows' => [['escola-650', 'SuS']], 'mapping' => ['fremdkey' => 'Fremdkey', 'name' => 'Name'], 'step' => 4, 'status' => 'freigabe_angefragt', 'created_by' => $admin->id]);
        $run->forceFill(['approval_requested_by' => $admin->id])->save();
        $this->post("/importe/{$run->id}/freigeben", ['code' => Totp::code($secret)])->assertSessionHasNoErrors();
        $this->assertTrue($run->refresh()->isApproved());
    }

    public function test_escola_import_per_api_legt_schueler_und_eltern_an(): void
    {
        $secret = Totp::secret();
        $admin = User::factory()->role('admin')->withTwoFactor($secret)->create();
        $this->actingAs($admin)->withSession([TwoFactor::SESSION_CONFIRMED => now()->getTimestamp()]);
        $this->post('/importe', [
            'api' => 'escola',
            'title' => 'Klasse Test per API',
            'target_ref' => '120',
            'method' => 'api',
            'datei' => $this->csv("Nachname;Vorname;Geschlecht;Art;Schulhaus;Funktion\nMuster;Lea;w;schueler;Hinterbirch;\nMuster;Eva;w;eltern;;Mutter\nMuster;Tom;m;eltern;;Vater\nBeispiel;Noah;m;schueler;Hinterbirch;\nOhne;;w;schueler;Hinterbirch;\n"),
        ])->assertRedirect();
        $run = ImportRun::query()->firstOrFail();
        $this->assertSame('api', $run->method);
        $this->post("/importe/{$run->id}/zuordnung", ['mapping' => ['nachname' => 'Nachname', 'vorname' => 'Vorname', 'geschlecht' => 'Geschlecht', 'art' => 'Art', 'schulhaus' => 'Schulhaus', 'funktion' => 'Funktion']])->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/pruefen")->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/probelauf")->assertSessionHasNoErrors();
        $run->refresh();
        $this->assertSame(['schueler' => 2, 'bezugspersonen' => 2, 'uebersprungen' => 1], $run->report['plan']);
        $this->assertArrayNotHasKey('einfuegen', $run->report);

        $this->post("/importe/{$run->id}/freigabe-anfragen")->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/freigeben", ['code' => Totp::code($secret)])->assertSessionHasNoErrors();
        $this->post("/importe/{$run->id}/ausfuehren")->assertSessionHasNoErrors();
        $run->refresh();
        $this->assertSame(2, $run->report['angelegt']['schueler']);
        $this->assertSame(2, $run->report['angelegt']['bezugspersonen']);
        $this->assertSame([], $run->report['angelegt']['fehler']);
    }

    public function test_escola_import_per_api_braucht_schulhaus(): void
    {
        $this->signIn('editor');
        $this->post('/importe', [
            'api' => 'escola', 'title' => 'Ohne Schulhaus', 'method' => 'api',
            'datei' => $this->csv("Nachname;Vorname;Geschlecht\nMuster;Lea;w\n"),
        ]);
        $run = ImportRun::query()->firstOrFail();
        $this->post("/importe/{$run->id}/zuordnung", ['mapping' => $run->mapping]);
        $this->post("/importe/{$run->id}/pruefen");
        $this->post("/importe/{$run->id}/probelauf")->assertSessionHasErrors('import');
    }

    public function test_cmi_pruefung_findet_doppelte_fremdschluessel(): void
    {
        $this->signIn('editor');
        $this->post('/importe', [
            'api' => 'cmi',
            'title' => 'Kontakte',
            'datei' => $this->csv("Fremdkey,Name,Vorname\nescola-650,SuS,SuS\nescola-650,Doppelt,X\n,OhneKey,Y\n"),
        ]);
        $run = ImportRun::query()->firstOrFail();
        $this->post("/importe/{$run->id}/zuordnung", ['mapping' => ['fremdkey' => 'Fremdkey', 'name' => 'Name', 'vorname' => 'Vorname']]);
        $this->post("/importe/{$run->id}/pruefen");
        $this->assertSame(2, $run->refresh()->check_result['counts']['fehler']);
        $this->post("/importe/{$run->id}/probelauf")->assertSessionHasNoErrors();
    }

    public function test_live_import_nur_im_import_modus(): void
    {
        $user = $this->signIn('admin');
        $this->enableLiveTarget('cmi');
        $run = ImportRun::query()->create(['api' => 'cmi', 'title' => 'Kontakte', 'columns' => ['Fremdkey', 'Name'], 'rows' => [['escola-650', 'SuS']], 'mapping' => ['fremdkey' => 'Fremdkey', 'name' => 'Name'], 'step' => 5, 'status' => 'freigegeben', 'created_by' => $user->id]);
        $run->forceFill(['approved_by' => $user->id, 'approved_at' => now()])->save();
        $this->post('/verbindungen/cmi/modus', ['mode' => 'live_read']);
        $this->post("/importe/{$run->id}/ausfuehren")->assertSessionHasErrors('import');
        $this->assertNull($run->refresh()->executed_at);
    }

    public function test_leserin_sieht_keine_importe(): void
    {
        $this->signIn('reader');
        $this->get('/importe')->assertForbidden();
    }
}
