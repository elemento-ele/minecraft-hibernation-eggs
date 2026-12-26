<?php
// Run on panel host: php panel_import.php <eggs-dir> <backup-dir>
// Backs up all current eggs as export JSON, imports every egg-*.json into nest 1.
require '/var/www/pterodactyl/vendor/autoload.php';
$app = require '/var/www/pterodactyl/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use Illuminate\Http\UploadedFile;
use Pterodactyl\Models\Egg;
use Pterodactyl\Services\Eggs\Sharing\EggExporterService;
use Pterodactyl\Services\Eggs\Sharing\EggImporterService;

[$_, $eggsDir, $backupDir] = $argv;
@mkdir($backupDir, 0700, true);

$exporter = app(EggExporterService::class);
foreach (Egg::all() as $egg) {
    $name = preg_replace('/[^A-Za-z0-9]+/', '-', $egg->name);
    file_put_contents("$backupDir/egg-{$egg->id}-{$name}.json", $exporter->handle($egg->id));
    echo "BACKUP egg {$egg->id} {$egg->name}\n";
}

$importer = app(EggImporterService::class);
$files = glob("$eggsDir/egg-*.json");
sort($files);
foreach ($files as $file) {
    $json = json_decode(file_get_contents($file), true);
    $existing = Egg::where('nest_id', 1)->where('name', $json['name'])->first();
    if ($existing) {
        echo "SKIP exists egg {$existing->id} {$existing->name}\n";
        continue;
    }
    $upload = new UploadedFile($file, basename($file), 'application/json', null, true);
    $egg = $importer->handle($upload, 1);
    echo "IMPORTED egg {$egg->id} {$egg->name}\n";
}
echo "DONE\n";
