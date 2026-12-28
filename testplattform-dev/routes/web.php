<?php

use App\Http\Controllers\ApiController;
use App\Http\Controllers\AuditController;
use App\Http\Controllers\Auth\LoginController;
use App\Http\Controllers\Auth\TwoFactorController;
use App\Http\Controllers\ConnectionController;
use App\Http\Controllers\DashboardController;
use App\Http\Controllers\ImportController;
use App\Http\Controllers\LegalController;
use App\Http\Controllers\MailController;
use App\Http\Controllers\ScenarioController;
use App\Http\Controllers\StepUpController;
use App\Http\Controllers\TestRunController;
use App\Http\Controllers\UserController;
use Illuminate\Support\Facades\Route;

/*
| Testplattform DEV (#209–#217). Alles nur angemeldet mit bestätigtem zweitem Faktor, ausser Datenschutz und Impressum; Rechte aus config/eduksx.php.
| Mail-Verbindungen (JSON) kommen aus eduksx/core unter /mail/verbindungen.
*/

// Pflichtseiten der Fusszeile (MV8-O1, #299): ohne Anmeldung lesbar
Route::get('/datenschutz', [LegalController::class, 'privacy'])->name('datenschutz');
Route::get('/impressum', [LegalController::class, 'imprint'])->name('impressum');

// Anmeldung (#210): Passwort, dann TOTP bzw. Einrichtung beim ersten Mal
Route::middleware('guest')->group(function (): void {
    Route::get('/anmelden', [LoginController::class, 'create'])->name('login');
    Route::post('/anmelden', [LoginController::class, 'store'])->middleware('throttle:20,1')->name('login.store');
    Route::get('/anmelden/code', [TwoFactorController::class, 'challenge'])->name('login.code');
    Route::post('/anmelden/code', [TwoFactorController::class, 'verify'])->middleware('throttle:20,1')->name('login.code.verify');
    Route::post('/anmelden/abbrechen', [TwoFactorController::class, 'cancel'])->name('login.cancel');
    Route::get('/anmelden/einrichten', [TwoFactorController::class, 'setup'])->name('two-factor.setup');
    Route::post('/anmelden/einrichten', [TwoFactorController::class, 'confirm'])->middleware('throttle:20,1')->name('two-factor.confirm');
});
Route::get('/anmelden/wiederherstellungscodes', [TwoFactorController::class, 'codes'])->middleware(['auth', 'two-factor'])->name('two-factor.codes');

Route::middleware(['auth', 'two-factor'])->group(function (): void {
    Route::post('/abmelden', [LoginController::class, 'destroy'])->name('logout');
    Route::get('/bestaetigen', [StepUpController::class, 'show'])->name('step-up');
    Route::post('/bestaetigen', [StepUpController::class, 'verify'])->middleware('throttle:10,1')->name('step-up.verify');

    Route::middleware('can:platform.read')->group(function (): void {
        Route::get('/', DashboardController::class)->name('home');

        // Testseiten je API (#212)
        Route::get('/apis/{api}', [ApiController::class, 'show'])->where('api', '[a-z0-9_-]+')->name('apis.show');
        Route::post('/apis/{api}/beschreibung', [ApiController::class, 'refresh'])->where('api', '[a-z0-9_-]+')->middleware(['can:apis.call', 'throttle:api-call'])->name('apis.refresh');
        Route::post('/apis/{api}/aufruf', [ApiController::class, 'call'])->where('api', '[a-z0-9_-]+')
            ->middleware(['can:apis.call', 'throttle:api-call'])->name('apis.call');

        // Verbindungen (#211)
        Route::get('/verbindungen', [ConnectionController::class, 'index'])->name('verbindungen');
        Route::middleware('can:apis.call')->group(function (): void {
            Route::post('/verbindungen/{api}/modus', [ConnectionController::class, 'mode'])->name('verbindungen.modus');
            Route::post('/verbindungen/{api}/beenden', [ConnectionController::class, 'endWrite'])->name('verbindungen.beenden');
        });
        Route::post('/verbindungen/{api}/live-schreiben', [ConnectionController::class, 'enableWrite'])
            ->middleware(['can:connections.live_write', 'throttle:10,1'])->name('verbindungen.live-schreiben');

        // Protokoll (#211)
        Route::get('/protokoll', [AuditController::class, 'index'])->middleware('can:audit.read')->name('protokoll');

        // Testfälle und Testläufe (#213)
        Route::get('/testfaelle', [ScenarioController::class, 'index'])->name('testfaelle.index');
        Route::get('/testlaeufe', [TestRunController::class, 'index'])->name('testlaeufe.index');
        Route::get('/testlaeufe/{run}', [TestRunController::class, 'show'])->whereUuid('run')->name('testlaeufe.show');
        Route::middleware('can:tests.write')->group(function (): void {
            Route::post('/testfaelle', [ScenarioController::class, 'store'])->name('testfaelle.store');
            Route::delete('/testfaelle/{scenario}', [ScenarioController::class, 'destroy'])->whereUuid('scenario')->name('testfaelle.destroy');
            Route::post('/testlaeufe/{api}', [TestRunController::class, 'run'])->where('api', '[a-z0-9_-]+')->middleware('throttle:10,1')->name('testlaeufe.run');
        });

        // Importe (#214, #215)
        Route::middleware('can:imports.write')->prefix('importe')->name('importe.')->group(function (): void {
            Route::get('/', [ImportController::class, 'index'])->name('index');
            Route::post('/', [ImportController::class, 'store'])->middleware('throttle:import-upload')->name('store');
            Route::get('/{run}', [ImportController::class, 'show'])->whereUuid('run')->name('show');
            Route::delete('/{run}', [ImportController::class, 'destroy'])->whereUuid('run')->name('destroy');
            Route::post('/{run}/zuordnung', [ImportController::class, 'mapping'])->whereUuid('run')->name('zuordnung');
            Route::post('/{run}/pruefen', [ImportController::class, 'check'])->whereUuid('run')->name('pruefen');
            Route::post('/{run}/probelauf', [ImportController::class, 'dryRun'])->whereUuid('run')->name('probelauf');
            Route::post('/{run}/freigabe-anfragen', [ImportController::class, 'requestApproval'])->whereUuid('run')->name('freigabe-anfragen');
            Route::post('/{run}/ausfuehren', [ImportController::class, 'execute'])->whereUuid('run')->name('ausfuehren');
            Route::post('/{run}/kontrolle', [ImportController::class, 'control'])->whereUuid('run')->name('kontrolle');
            Route::middleware(['can:imports.approve', 'throttle:10,1'])->group(function (): void {
                Route::post('/{run}/freigeben', [ImportController::class, 'approve'])->whereUuid('run')->name('freigeben');
                Route::post('/{run}/import-modus', [ImportController::class, 'enableImportMode'])->whereUuid('run')->name('import-modus');
            });
        });

        // Mail (#216)
        Route::get('/mail', MailController::class)->middleware('can:mail.view')->name('mail');

        // Konten (#210)
        Route::middleware(['can:users.manage', 'two-factor.fresh'])->prefix('benutzer')->name('benutzer.')->group(function (): void {
            Route::get('/', [UserController::class, 'index'])->name('index');
            Route::post('/', [UserController::class, 'store'])->name('store');
            Route::put('/{user}', [UserController::class, 'update'])->whereUuid('user')->name('update');
            Route::post('/{user}/zweiter-faktor', [UserController::class, 'resetTwoFactor'])->whereUuid('user')->name('2fa');
        });
    });
});
